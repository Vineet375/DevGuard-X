"""Opt-in network smoke test. Run from the workspace root."""

import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))


def main():
    with TemporaryDirectory() as temp:
        os.environ["DEVGUARD_DATA"] = temp
        os.environ["DATABASE_URL"] = ""
        from app.main import app
        from app.models import engine
        from fastapi.testclient import TestClient

        with TestClient(app) as client:
            repo = client.post(
                "/api/repositories",
                json={"url": "https://github.com/pallets/markupsafe"},
            )
            print(repo.status_code, repo.text)
            repo.raise_for_status()
            start = client.post("/api/repositories/1/scans")
            start.raise_for_status()
            for _ in range(120):
                result = client.get("/api/scans/1").json()
                if result["finished"]:
                    break
                sleep(1)
            print(result)
            assert result["status"] == "Partially completed"
            assert result["release"]["scores"]["Code Quality"] is not None
            assert result["release"]["status"] == "INCOMPLETE"
        engine.dispose()


if __name__ == "__main__":
    main()
