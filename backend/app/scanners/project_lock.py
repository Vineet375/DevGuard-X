"""Check DevGuard X's own reviewed Python lock. Imported bytes cannot select URLs."""

import hashlib
import json
import re
import time

import httpx

from .. import core
from ..models import Coverage, ScannerExecution, now
from ..services.manifests import PIN, normalized

LOCK = "backend/requirements.txt"
MAX_PACKAGES = 64


def trusted():
    pins = set()
    for line in (core.ROOT / LOCK).read_text(encoding="utf8").splitlines():
        match = PIN.fullmatch(line.strip())
        if match:
            pins.add((normalized(match[1]), match[2]))
    return pins


def advisories(data, pin):
    info = data["info"]
    if (normalized(info["name"]), info["version"]) != pin:
        raise ValueError
    entries = data["vulnerabilities"]
    if not isinstance(entries, list) or len(entries) > 128:
        raise ValueError
    groups = []
    for v in entries:
        if v.get("withdrawn") is not None:
            continue
        aliases = v.get("aliases", [])
        fixes = v["fixed_in"]
        if not isinstance(aliases, list) or not isinstance(fixes, list):
            raise ValueError
        ids = {v["id"], *aliases}
        if not all(re.fullmatch(r"[A-Za-z0-9._-]{1,100}", x) for x in ids):
            raise ValueError
        if not all(re.fullmatch(r"[A-Za-z0-9._!+-]{1,80}", x) for x in fixes):
            raise ValueError
        fixed = set(fixes)
        # Collapse transitive overlap, preserving distinct advisory IDs as aliases.
        for prior, versions in groups.copy():
            if ids & prior:
                groups.remove((prior, versions))
                ids.update(prior)
                fixed.update(versions)
        groups.append((ids, fixed))
    return groups


def check(inventory, make_item):
    start = time.monotonic()
    deadline = start + 25
    pins = inventory.pins
    paths = sorted(
        (name, ver)
        for (name, ver), locations in pins.items()
        if any(path == LOCK for path, _ in locations)
    )
    scope = hashlib.sha256(json.dumps([LOCK, paths]).encode()).hexdigest()
    run = ScannerExecution(scanner="PyPI", version="JSON v1", status="Incomplete")
    rows = []
    count = 0
    state = "Unsupported"
    detail = "No matching DevGuard X backend lock pins."
    try:
        matches = sorted(trusted().intersection(paths))
        if matches:
            detail = "Checked matching backend lock pins only. No dependency resolution."
            budget = 8000000
            with httpx.Client(
                trust_env=False,
                follow_redirects=False,
                timeout=3,
                headers={"Accept-Encoding": "identity", "User-Agent": "DevGuard-X/1"},
            ) as client:
                for pin in matches[:MAX_PACKAGES]:
                    if time.monotonic() >= deadline:
                        raise TimeoutError
                    name, version = pin
                    with client.stream(
                        "GET", f"https://pypi.org/pypi/{name}/{version}/json"
                    ) as response:
                        if response.status_code == 429:
                            detail = "PyPI rate limit reached. Retry later."
                            break
                        response.raise_for_status()
                        if (
                            response.headers.get("content-encoding", "identity")
                            != "identity"
                        ):
                            raise ValueError
                        payload = bytearray()
                        for chunk in response.iter_raw():
                            budget -= len(chunk)
                            if (
                                budget < 0
                                or len(payload) + len(chunk) > 750000
                                or time.monotonic() >= deadline
                            ):
                                raise TimeoutError
                            payload.extend(chunk)
                    groups = advisories(json.loads(payload), pin)
                    line = next(n for path, n in pins[pin] if path == LOCK)
                    if len(rows) + len(groups) > 256:
                        raise TimeoutError
                    for ids, fixes in groups:
                        rule = min(ids, key=lambda x: (not x.startswith("PYSEC-"), x))
                        rows.append(
                            make_item(
                                "PyPI",
                                LOCK,
                                line,
                                rule,
                                f"{name}=={version}",
                                "PyPI lists an advisory for this pinned backend dependency. Check the linked advisory for affected conditions.",
                                "Unknown",
                                f"{name}=={version} | " + ", ".join(sorted(ids)),
                                "https://osv.dev/vulnerability/" + rule,
                                package=name,
                                version=version,
                                fixes=sorted(fixes),
                            )
                        )
                    count += 1
            if count < len(matches) and count == MAX_PACKAGES:
                detail = "Package limit reached."
            state = "Partial" if count else "Failed"
            if count == len(pins) and not inventory.reasons and inventory.count == 1:
                state = "Complete"
                run.status = "Completed"
    except (httpx.TimeoutException, TimeoutError):
        detail = "PyPI time, byte or finding budget reached."
        state = "Partial" if count else "Failed"
    except (
        httpx.HTTPError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        RecursionError,
        OSError,
    ):
        detail = "Lock unavailable or PyPI response unavailable or invalid."
        state = "Partial" if count else "Failed"
    if count < len(pins) or inventory.reasons:
        detail += " Only exact pins matching the deployed backend lock qualify. Other declarations remain unchecked."
    run.coverage = Coverage(
        state=state,
        units="pins",
        eligible=len(pins),
        analysed=count,
        skipped=len(pins) - count,
        findings=len(rows),
        scope=scope,
        source="PyPI release JSON",
        checked=now() if count else None,
    )
    run.detail = detail
    run.seconds = round(time.monotonic() - start, 2)
    return run, rows
