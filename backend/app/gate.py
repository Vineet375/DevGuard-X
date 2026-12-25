"""Run a bundled gate against a disposable local database. No external target."""

import argparse
import json
import os
import tempfile
import time


def run(args, folder):
    os.environ.update(
        DEVGUARD_MODE="local",
        DATABASE_URL="",
        DEVGUARD_DATA=folder,
        CORS_ORIGINS="",
        PYTHON_DOTENV_DISABLED="1",
    )
    from fastapi.testclient import TestClient

    from .main import app
    from .services.reports import Policy

    policy = Policy.model_validate({k: v for k, v in vars(args).items() if k != "fixture"})
    with TestClient(app) as api:

        def post(path, data):
            response = api.post("/api/" + path, json=data)
            response.raise_for_status()
            return response.json()

        repo = post("repositories", dict(demo=args.fixture))
        scan = post(f"repositories/{repo['id']}/scans", None)
        path = f"scans/{scan['id']}"
        for _ in range(640):
            if api.get("/api/" + path).json()["finished"]:
                return post(path + "/report", policy.model_dump())
            time.sleep(0.25)
    raise TimeoutError


def main():
    parser = argparse.ArgumentParser(exit_on_error=False)
    parser.add_argument("fixture", choices=["seeded", "improved"])
    parser.add_argument(
        "--template", choices=["standard", "strict", "quality"], default="standard"
    )
    parser.add_argument("--minimum", type=int)
    parser.add_argument("--maximum")
    parser.add_argument("--block-new", action=argparse.BooleanOptionalAction)
    parser.add_argument("--require-review", action=argparse.BooleanOptionalAction)
    try:
        args = parser.parse_args()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            result = run(args, folder)
        print(json.dumps(result, ensure_ascii=True))
        return {"PASSED": 0, "BLOCKED": 1, "INCOMPLETE": 2}[
            result["report"]["gate"]["outcome"]
        ]
    except (Exception, SystemExit) as error:
        if isinstance(error, SystemExit) and error.code == 0:
            return 0
        print(
            json.dumps(
                {
                    "error": "Gate could not run. Check options, runtime and fixture availability."
                }
            )
        )
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
