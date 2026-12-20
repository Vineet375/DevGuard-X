"""Smoke-test only the disposable CI demo container on the runner's loopback."""

import json
import secrets
import time
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:18000/api"
ORIGIN = "https://devguard-x.vercel.app"


def check(path, key, post=None):
    headers = {"Origin": ORIGIN, "X-DevGuard-Session": key}
    if post is not None:
        headers["Content-Type"] = "application/json"
    req = Request(
        BASE + path,
        headers=headers,
        data=json.dumps(post).encode() if post is not None else None,
    )
    with urlopen(req, timeout=10) as response:
        assert response.headers["Access-Control-Allow-Origin"] == ORIGIN
        return json.load(response)


def main():
    key = secrets.token_hex(32)
    assert check("/health", key)["mode"] == "demo"
    repo = check("/repositories", key, {"demo": "seeded"})
    run = check(f"/repositories/{repo['id']}/scans", key, {})
    for _ in range(90):
        run = check(f"/scans/{run['id']}", key)
        if run["finished"]:
            break
        time.sleep(1)
    assert run["selection"]["profile"] == "full" and run["selection"]["excluded"] == 0
    assert [e["state"] for e in run["trace"]["events"]] == [
        "Queued",
        "Preparing",
        "Analyzing",
        "Assessing",
        run["status"],
    ]
    assert run["trace"]["discovery"]["files"] == 3
    statuses = {x["scanner"]: x["status"] for x in run["executions"]}
    print("Fixture executions", statuses)
    assert statuses["Ruff"] == statuses["Bandit"] == "Completed"
    assert "pip-audit" in statuses
    assert run["release"]["status"] == (
        "BLOCKED" if statuses["pip-audit"] == "Completed" else "INCOMPLETE"
    )
    assert check("/dashboard", key)["scans"] == 1
    assert check("/dashboard", secrets.token_hex(32))["scans"] == 0
    print("Fixture persistence and session separation passed.")


if __name__ == "__main__":
    main()
