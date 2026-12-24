"""Trusted Actions host. Never print request bodies, target details or subprocess output."""

import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.services import remote_protocol as wire  # noqa: E402

API = "https://devguard-x-api.onrender.com/api/worker/"
CONTAINER = "dgx-offline"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError


def request(url, headers=None, body=None, limit=65536):
    wire.require(url.startswith("https://"))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Accept-Encoding": "identity",
            "User-Agent": "DevGuard-X",
            **(headers or {}),
        },
    )
    end = time.monotonic() + 45
    raw = bytearray()
    with opener.open(req, timeout=25) as response:
        wire.require(
            response.status == 200 and not response.headers.get("Content-Encoding")
        )
        while chunk := response.read1(65536):
            wire.require(time.monotonic() < end and len(raw) + len(chunk) <= limit)
            raw.extend(chunk)
    return bytes(raw)


def post(action, data):
    body = json.dumps(data, separators=(",", ":")).encode()
    wire.require(len(body) <= wire.LIMIT)
    audience = API + action + "/" + hashlib.sha256(body).hexdigest()
    url = os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"]
    url += (
        ("&" if "?" in url else "?") + "audience=" + urllib.parse.quote(audience, safe="")
    )
    token = wire.decode(
        request(
            url, {"Authorization": "Bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]}
        )
    )["value"]
    return wire.decode(
        request(
            API + action,
            {"Authorization": "Bearer " + token, "Content-Type": "application/json"},
            body,
        )
    )


def sandbox(raw, profile):
    import resource

    wire.require(profile in ("full", "application", "tests", "fixtures"))
    args = [
        "docker",
        "run",
        "--rm",
        "--name",
        CONTAINER,
        "-i",
        "--network",
        "none",
        "--read-only",
        "--user",
        "devguard",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--pids-limit",
        "48",
        "--cpus",
        "1",
        "--memory",
        "384m",
        "--memory-swap",
        "384m",
        "--ulimit",
        "nofile=128:128",
        "--log-driver",
        "none",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,nodev,size=48m",
        "-e",
        "DEVGUARD_DATA=/tmp/data",
        "dgx-quality",
        "python",
        "-m",
        "app.isolated",
        profile,
    ]

    def bound():
        resource.setrlimit(resource.RLIMIT_FSIZE, (wire.LIMIT + 1, wire.LIMIT + 1))

    # Only the disposable Docker CLI gets the output file. No mounts or host credentials.
    options = dict(stderr=subprocess.DEVNULL, env={"PATH": "/usr/bin:/bin"})
    with tempfile.TemporaryFile() as output:
        try:
            subprocess.run(
                args,
                input=raw,
                stdout=output,
                timeout=70,
                check=True,
                preexec_fn=bound,
                **options,
            )
        finally:
            subprocess.run(
                ["docker", "rm", "-f", CONTAINER],
                stdout=subprocess.DEVNULL,
                timeout=10,
                **options,
            )
        output.seek(0)
        return wire.decode(output.read(wire.LIMIT + 1))


def self_test():
    sha = "a" * 40
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "synthetic-" + sha + "/labels.py", (ROOT / "demo/seeded/labels.py").read_bytes()
        )
    raw = buffer.getvalue()
    manifest = wire.inspect_archive(raw, sha)
    report = sandbox(raw, "full")
    wire.validate(report, manifest, "full", locked())
    wire.require(
        report["analysed"] == 1 and any(f["rule"] == "F401" for f in report["findings"])
    )


def locked():
    return next(
        line.split("==")[1]
        for line in (ROOT / "backend/requirements.txt").read_text().splitlines()
        if line.startswith("ruff==")
    )


def run():
    claim = post("claim", {})
    wire.fields(claim, "job grant binding version")
    version = claim.pop("version")
    reason = "Preparation failed"
    try:
        post("prepare", claim)
        binding = claim["binding"]
        sha = binding["sha"]
        profile = binding["profile"]
        wire.require(
            binding["slug"].lower() == "pallets/markupsafe"
            and re.fullmatch("[0-9a-f]{40}", sha)
            and version == locked()
            and binding["config"] == "python-v2"
        )
        reason = "Download failed"
        post("download", claim)
        raw = request(
            "https://codeload.github.com/pallets/markupsafe/zip/" + sha, limit=12_000_000
        )
        manifest = wire.inspect_archive(raw, sha)
        wire.scope(manifest, profile)
        post("analyze", dict(**claim, manifest=manifest))
        reason = "Analysis failed"
        report = sandbox(raw, profile)
        wire.validate(report, manifest, profile, version)
        reason = "Report rejected"
        post("assess", claim)
        wire.require(post("finish", dict(**claim, report=report)) == {"accepted": True})
    except Exception:
        post("fail", dict(**claim, reason=reason))
        raise


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["--self-test"]:
            self_test()
        else:
            wire.require(len(sys.argv) == 1)
            run()
    except Exception:
        sys.exit(
            "Independent execution did not complete. Review the private queue and deployment revision."
        )
    print("Independent execution verified.")
