"""Run via test_deployment.py with a private SQLite directory."""

import secrets
import time
from pathlib import Path
from unittest.mock import patch

from app import core, demo
from app.main import app
from app.models import Repository, Session
from app.services import snapshots
from fastapi.testclient import TestClient


def check():
    assert core.DEMO and not core.DATABASE_URL and core.KEY is None
    public = "https://devguard-x.vercel.app"
    first = {"X-DevGuard-Session": secrets.token_hex(32), "Origin": public}
    other = {"X-DevGuard-Session": secrets.token_hex(32)}
    with TestClient(app) as client:
        health = client.get("/api/health", headers=first)
        assert (
            health.status_code == 200
            and health.json()["mode"] == "demo"
            and not health.json()["ai"]
        )
        assert health.headers["access-control-allow-origin"] == public
        assert "access-control-allow-credentials" not in health.headers
        assert (
            client.get(
                "/api/health", headers={"Origin": "https://attacker.example"}
            ).status_code
            == 403
        )
        assert (
            client.get("/api/health", headers={"Host": "untrusted.example"}).status_code
            == 400
        )
        preflight = client.options(
            "/api/repositories",
            headers={
                "Origin": public,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "x-devguard-session, content-type",
            },
        )
        assert preflight.status_code == 200
        assert client.get("/api/dashboard").status_code == 401
        assert (
            client.post("/api/repositories", content=b"x" * 2049, headers=first).status_code
            == 413
        )
        with patch.object(snapshots, "github_head") as remote:
            assert (
                client.post(
                    "/api/repositories",
                    json={"url": "https://github.com/example/repo"},
                    headers=first,
                ).status_code
                == 403
            )
            remote.assert_not_called()
        assert (
            client.post(
                "/api/repositories", json={"demo": "other"}, headers=first
            ).status_code
            == 422
        )
        for headers in (first, other):
            result = client.post(
                "/api/repositories", json={"demo": "seeded"}, headers=headers
            )
            assert result.status_code == 201 and "visitor" not in result.text, result.text
        assert client.delete("/api/repositories/1", headers=first).status_code == 403
        assert client.post("/api/repositories/1/scans", headers=other).status_code == 404
        assert client.post("/api/repositories/1/scans", headers=first).status_code == 202
        for _ in range(400):
            status = client.get("/api/scans/1", headers=first).json()
            if status["finished"]:
                break
            time.sleep(0.20)
        assert status["status"] in {"Completed", "Partially completed"}, status
        items = client.get("/api/scans/1/findings", headers=first).json()
        assert any(item["scanner"] == "Ruff" for item in items)
        for route in (
            "repositories/1",
            "scans/1",
            "scans/1/findings",
            "scans/1/comparison",
            "scans/1/release",
            "findings/1",
        ):
            assert client.get("/api/" + route, headers=other).status_code == 404
        assert (
            client.post("/api/repositories/2/scans?repeat=1", headers=other).status_code
            == 404
        )
        assert client.get("/api/scans", headers=other).json() == []
        dashboard = client.get("/api/dashboard", headers=other)
        assert dashboard.json()["scans"] == 0 and not dashboard.json()["recent"]
        assert "no-store" in dashboard.headers["cache-control"]
        assert (
            client.post(
                "/api/findings/1/explanation?generate=true", headers=first
            ).status_code
            == 403
        )
        assert client.post("/api/findings/1/explanation", headers=other).status_code == 404
        assert client.post("/api/findings/1/explanation", headers=first).status_code == 200
        with Session.begin() as db:
            repo = db.get(Repository, 1)
            assert repo.visitor != first["X-DevGuard-Session"]
            repo.created = "2000-01-01"
        assert (
            client.post(
                "/api/repositories", json={"demo": "improved"}, headers=other
            ).status_code
            == 201
        )
        assert client.get("/api/scans/1", headers=first).status_code == 404
        demo.scans = demo.Budget(0)
        assert client.post("/api/repositories/2/scans", headers=other).status_code == 429
        demo.requests = demo.Budget(0)
        assert client.get("/api/dashboard", headers=first).status_code == 429
        assert client.get("/api/health").status_code == 200
        demo.health_checks = demo.Budget(0)
        assert client.get("/api/health").status_code == 429
        assert not (Path(core.DATA) / "devguard.db").exists()


if __name__ == "__main__":
    check()
