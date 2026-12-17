import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from importlib.metadata import version
from pathlib import Path

from ..core import TOOLS, policy_tool
from ..models import Coverage, Finding, ScannerExecution, now
from ..services.snapshots import fixture


class Incomplete(Exception):
    pass


def run(args, folder, timeout=40, limit=2000000):
    env = {
        k: v
        for k, v in os.environ.items()
        if k.upper()
        in {
            "SYSTEMROOT",
            "WINDIR",
            "TEMP",
            "TMP",
            "HOME",
            "USERPROFILE",
            "LOCALAPPDATA",
            "APPDATA",
            "PATH",
        }
    }
    env.update(PYTHONUTF8="1", RAYON_NUM_THREADS="2")
    with subprocess.Popen(
        args,
        cwd=folder,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    ) as proc:
        data = bytearray()

        def drain():
            while chunk := proc.stdout.read(32768):
                data.extend(chunk)
                if len(data) > limit:
                    proc.kill()
                    break

        reader = threading.Thread(target=drain, daemon=True)
        reader.start()
        try:
            proc.wait(timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            raise Incomplete("Tool timed out.") from None
        finally:
            reader.join(3)
        if len(data) > limit or reader.is_alive():
            raise Incomplete("Scanner output limit exceeded.")
        if proc.returncode not in (0, 1):
            raise Incomplete("Scanner failed. Check tool installation or network access.")
        result = json.loads(data)
        if proc.returncode == 1 and not result:
            raise Incomplete("Scanner returned an error.")
        return result


def item(
    tool, path, line, rule, title, description, severity, evidence, reference, **extra
):
    identity = [tool, path, rule, line, extra.get("package")]
    return Finding(
        scanner=tool,
        category=TOOLS[policy_tool(tool)],
        path=path,
        line=line,
        rule=rule,
        title=title[:240],
        description=description[:4000],
        severity=severity,
        evidence=evidence[:1000],
        reference=reference,
        fingerprint=hashlib.sha256(json.dumps(identity).encode()).hexdigest(),
        **extra,
    )


def bandit(folder, files, demo):
    report = run(
        [
            sys.executable,
            "-I",
            "-m",
            "bandit",
            "-q",
            "--ignore-nosec",
            "-f",
            "json",
            *files,
        ],
        folder,
    )
    if report["errors"] or not isinstance(report["results"], list):
        raise Incomplete("Bandit could not parse all files.")
    for r in report["results"]:
        rule = r["test_id"]
        raw = r["issue_severity"]
        yield item(
            "Bandit",
            files[Path(r["filename"]).name],
            r["line_number"],
            rule,
            r["test_name"].replace("_", " "),
            r["issue_text"],
            raw.title() if raw in {"LOW", "MEDIUM", "HIGH"} else "Unknown",
            r["code"],
            r["more_info"]
            if r["more_info"].startswith("https://bandit.readthedocs.io/")
            else None,
            original=raw,
            confidence=r["issue_confidence"],
        )


def ruff(folder, files, demo):
    binary = Path(sys.executable).parent / ("ruff.exe" if os.name == "nt" else "ruff")
    rows = run(
        [
            str(binary),
            "check",
            "--isolated",
            "--no-cache",
            "--ignore-noqa",
            "--select",
            "E4,E7,E9,F",
            "--output-format",
            "json",
            *files,
        ],
        folder,
    )
    if not isinstance(rows, list):
        raise Incomplete("Unexpected Ruff output.")
    for r in rows:
        code = r["code"] or "syntax"
        if code in {"E902", "IOError"}:
            raise Incomplete("File access failure.")
        msg = r["message"]
        yield item(
            "Ruff",
            files[Path(r["filename"]).name],
            r["location"]["row"],
            code,
            msg,
            msg,
            "Medium" if code in {"F821", "invalid-syntax", "syntax"} else "Low",
            f"{code} at column {r['location']['column']}: {msg}",
            "https://docs.astral.sh/ruff/rules/"
            + {"F401": "unused-import/", "F821": "undefined-name/"}.get(code, ""),
        )


def audit(folder, files, demo):
    import re

    pin = fixture(demo)["requirements.txt"].decode("ascii").strip()
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,60}==\d+(?:\.\d+){1,3}", pin):
        raise Incomplete("Only one exact numeric demo pin is supported.")
    (folder / "pins.txt").write_text(pin + "\n", encoding="ascii")
    report = run(
        [
            sys.executable,
            "-I",
            "-m",
            "pip_audit",
            "--disable-pip",
            "--no-deps",
            "--timeout",
            "8",
            "-r",
            "pins.txt",
            "-f",
            "json",
            "--progress-spinner",
            "off",
        ],
        folder,
    )
    deps = report["dependencies"]
    if (
        len(deps) != 1
        or deps[0].get("skip_reason")
        or f"{deps[0]['name']}=={deps[0]['version']}" != pin
        or not isinstance(deps[0]["vulns"], list)
    ):
        raise Incomplete("Advisory lookup incomplete.")
    distinct = {}
    for v in deps[0]["vulns"]:
        rule = v["id"]
        if not re.fullmatch("[A-Za-z0-9-]+", rule):
            raise Incomplete("Unexpected advisory identifier.")
        if rule not in distinct:
            distinct[rule] = v.copy()
        else:
            existing = distinct[rule]
            for key in ("aliases", "fix_versions"):
                existing[key] = sorted(set(existing.get(key, [])) | set(v.get(key, [])))
            if not existing.get("description"):
                existing["description"] = v.get("description")
    for rule, v in distinct.items():
        yield item(
            "pip-audit",
            "requirements.txt",
            1,
            rule,
            pin,
            v.get("description") or "Advisory reported for the declared version.",
            "Unknown",
            pin + " · " + ", ".join(v.get("aliases", [])),
            "https://osv.dev/vulnerability/" + rule,
            package=deps[0]["name"],
            version=deps[0]["version"],
            fixes=v["fix_versions"],
        )


def execute(tool, folder, files, demo):
    start = time.monotonic()
    result = ScannerExecution(scanner=tool, status="Completed", version="unavailable")
    findings = []
    dependency = tool == "pip-audit"
    eligible = (1 if demo else getattr(files, "pins", 0)) if dependency else len(files)
    # Include configuration revision and the entire path set. Counts alone cannot
    # establish comparable coverage after a file is renamed or replaced.
    paths = ["requirements.txt"] if dependency else sorted(files.values())
    scope = hashlib.sha256(json.dumps(["v1", tool, paths]).encode()).hexdigest()
    state = "Complete"
    analysed = 0
    try:
        result.version = version(tool)
        if not demo and tool != "Ruff":
            state = "Unsupported"
            if dependency:
                if not getattr(files, "manifests", 0):
                    state = "Not applicable"
                    raise Incomplete(
                        "No recognised Python manifest. Dependency coverage unavailable."
                    )
                raise Incomplete(
                    f"Inventory only. {files.manifests} manifests, {files.unsupported} unsupported files or lines. Third-party repositories receive no advisory lookup."
                )
            raise Incomplete("Security checks are limited to bundled examples.")
        if not eligible:
            state = "Not applicable"
            raise Incomplete("No eligible inputs.")
        adapter = {"Ruff": ruff, "Bandit": bandit, "pip-audit": audit}[tool]
        findings = list(
            {row.fingerprint: row for row in adapter(folder, files, demo)}.values()
        )
        if len(findings) > 1500:
            raise Incomplete("Finding limit exceeded.")
        analysed = eligible
        result.detail = "1 finding" if len(findings) == 1 else f"{len(findings)} findings"
        if tool == "Ruff":
            invalid = {
                row.path for row in findings if row.rule in {"invalid-syntax", "syntax"}
            }
            if invalid:
                analysed -= len(invalid)
                result.status, state = "Incomplete", "Partial"
                result.detail = "Syntax errors limited lint coverage. Diagnostics retained."
    except Incomplete as e:
        if state == "Complete":
            state = "Failed"
        result.status = "Incomplete"
        result.detail = str(e)
        findings = []
    except Exception:
        result.status, state = "Failed", "Failed"
        result.detail = (
            "Tool unavailable or invalid output. Check installation and network."
        )
        findings = []
    result.coverage = Coverage(
        state=state,
        units="pins" if dependency else "files",
        eligible=eligible,
        analysed=analysed,
        skipped=eligible - analysed,
        findings=len(findings),
        scope=scope,
        source="PyPI via pip-audit" if dependency and demo else None,
        checked=now() if dependency and analysed else None,
    )
    result.seconds = round(time.monotonic() - start, 2)
    return result, findings
