"""Run via test_deployment.py with a private SQLite directory."""

import io
import os
import secrets
import time
import zipfile
from pathlib import Path
from unittest.mock import patch

from app import access, core, demo
from app.main import app
from app.models import Account, Repository, Session
from app.services import snapshots
from fastapi.testclient import TestClient


def check_requests(client, headers, root, second, demo_headers):
    from app.models import Audit

    quota = "/api/admin/github-quota"
    with patch.object(snapshots, "quota", return_value={"remaining": 0}) as check:
        assert client.get(quota, headers=headers).status_code == 403
        assert client.get(quota, headers=demo_headers).status_code == 403
        check.assert_not_called()
        assert client.get(quota, headers=root).json() == {"remaining": 0}
    check = "/api/eligibility"
    public = {"url": "pallets/markupsafe"}
    for h in (second, demo_headers):
        assert client.post(check, headers=h, json=public).status_code == 403
    with patch.object(snapshots, "github_head") as github:
        assert (
            client.post(check, headers=headers, json=public).json()["status"] == "Eligible"
        )
        assert (
            client.post(check, headers=headers, json={"url": "sample/test"}).json()[
                "status"
            ]
            == "Repository blocked"
        )
        assert (
            client.post(check, headers=headers, json={"url": "unknown/sample"}).json()[
                "status"
            ]
            == "Metadata only"
        )
        assert (
            client.post(check, headers=headers, json={"url": "file:///tmp"}).status_code
            == 422
        )
        github.assert_not_called()
    path = "/api/repository-requests"
    proposal = {"url": "https://github.com/example/widget.git"}
    for h in [second, demo_headers]:
        assert client.post(path, json=proposal, headers=h).status_code == 403
    assert (
        client.post(path, json={"url": "file:///tmp"}, headers=headers).status_code == 422
    )
    with patch.object(snapshots, "github_head") as remote:
        row = client.post(path, json=proposal, headers=headers).json()[0]
        assert row["slug"] == "example/widget" and row["status"] == "Pending"
        assert (
            client.post(path, json={"url": "Example/widget"}, headers=headers).status_code
            == 409
        )
        assert client.get("/api/account", headers=second).json()["requests"] == []
        assert (
            client.get("/api/admin", headers=root).json()["requests"][0]["id"] == row["id"]
        )
        decision = "/api/admin/requests/" + str(row["id"])
        approve = {"approve": True}
        assert client.post(decision, json=approve, headers=headers).status_code == 403
        assert (
            client.post(decision, json={"approve": False}, headers=root).json()["status"]
            == "Rejected"
        )
        assert client.post(decision, json=approve, headers=root).status_code == 409
        remote.assert_not_called()
        row = client.post(path, json=proposal, headers=headers).json()[0]
        decision = "/api/admin/requests/" + str(row["id"])
        remote.side_effect = snapshots.Invalid("Private")
        assert client.post(decision, json=approve, headers=root).status_code == 422
        remote.side_effect = None
        assert (
            client.post(decision, json=approve, headers=root).json()["status"] == "Approved"
        )
        assert client.post(decision, json=approve, headers=root).status_code == 409
        account = client.get("/api/account", headers=headers).json()
        assert "example/widget" in account["repositories"]
        assert [r["status"] for r in account["requests"]] == ["Approved", "Rejected"]
    with Session() as db:
        assert db.query(Audit).filter(Audit.action.like("request=%")).count() == 2


def check_accounts(client, demo_headers):
    from uuid import uuid4

    from app import identity

    admin, dev, other = [str(uuid4()) for _ in range(3)]

    def auth(uid):
        return {"Authorization": "Bearer test." + uid + ".test"}

    root, headers, second = map(auth, (admin, dev, other))
    route = "/api/account"
    with patch.dict(
        os.environ,
        DEVGUARD_ADMIN_UUID=admin,
        SUPABASE_PUBLISHABLE_KEY="sb_publishable_" + secrets.token_hex(16),
    ):
        assert client.get("/api/workspace", headers=headers).status_code == 404
        assert (
            client.get(
                route, headers={"Authorization": "Bearer " + secrets.token_hex(32)}
            ).status_code
            == 401
        )
        assert client.get(route, headers=demo_headers).status_code == 403
        assert client.get(route, headers={**headers, **demo_headers}).status_code == 401
        with patch.object(
            identity,
            "verify",
            side_effect=lambda t, k: (
                t.split(".")[1],
                str(uuid4()),
                "demo@example.invalid",
            ),
        ):
            # Preserve an existing pending record. A completely new identity
            # receives ordinary workspace access exactly once.
            with Session.begin() as db:
                db.add(Account(uid=dev))
            for _ in range(2):
                first = client.get(route, headers=second).json()
                assert first["approved"] and not first["admin"] and first["verified"]
                assert client.get("/api/admin", headers=second).status_code == 403
            overview = client.get("/api/admin", headers=root).json()
            assert next(u for u in overview["users"] if u["uid"] == other)["automatic"]
            with Session() as db:
                from app.models import Audit

                assert (
                    db.query(Audit)
                    .filter_by(target=other, action="verified-workspace")
                    .count()
                    == 1
                )
            user = client.get(route, headers=headers).json()
            assert not user["admin"] and not user["approved"]
            assert user["status"] == "pending" and user["verified"]
            assert user["email"] == "demo@example.invalid"
            assert client.get("/api/admin", headers=headers).status_code == 403
            assert (
                client.post(
                    route, json={"name": "Dev", "admin": True}, headers=headers
                ).status_code
                == 422
            )
            assert (
                client.post(route, json={"name": "Dev"}, headers=headers).json()["name"]
                == "Dev"
            )
            path = "/api/repositories"
            assert (
                client.post(
                    path,
                    json={"url": "https://github.com/pallets/markupsafe"},
                    headers=headers,
                ).status_code
                == 403
            )
            grant = "/api/admin/accounts/" + dev
            allow = {"approved": True, "admin": False}
            assert client.post(grant, json=allow, headers=headers).status_code == 403
            assert client.post(grant, json=allow, headers=root).status_code == 200
            assert client.get("/api/admin", headers=root).status_code == 200
            assert client.get("/api/admin", headers=demo_headers).status_code == 403
            delegated = {**allow, "admin": True}
            assert client.post(grant, json=delegated, headers=root).json()["admin"]
            assert client.post(grant, json=allow, headers=headers).status_code == 403
            assert client.get(route, headers=second).status_code == 200
            assert (
                client.post(
                    "/api/admin/accounts/" + other, json=delegated, headers=headers
                ).status_code
                == 403
            )
            assert (
                client.post(
                    "/api/admin/accounts/" + admin, json=allow, headers=headers
                ).status_code
                == 403
            )
            assert client.post(grant, json=allow, headers=root).status_code == 200
            assert client.get("/api/admin", headers=headers).status_code == 403
            policy = "/api/admin/policy"
            assert (
                client.post(
                    policy, headers=root, json={"slug": "bad/name.git", "enabled": True}
                ).status_code
                == 422
            )
            with patch.object(snapshots, "github_head"):
                assert (
                    client.post(
                        policy, headers=root, json={"slug": "sample/test", "enabled": True}
                    ).status_code
                    == 200
                )
            assert (
                "sample/test" in client.get(route, headers=headers).json()["repositories"]
            )
            assert (
                client.post(
                    policy, headers=root, json={"slug": "sample/test", "enabled": False}
                ).status_code
                == 200
            )
            assert (
                "sample/test"
                not in client.get(route, headers=headers).json()["repositories"]
            )
            assert (
                client.post(
                    "/api/admin/accounts/" + other,
                    json={**allow, "approved": False},
                    headers=root,
                ).status_code
                == 200
            )
            assert client.get(route, headers=second).json()["status"] == "revoked"
            check_requests(client, headers, root, second, demo_headers)
            with (
                patch.object(demo, "user_limits", {}),
                patch.object(demo, "imports", demo.Budget(20)),
            ):
                check_public(client, headers, root, second, demo_headers)
            check_scanning(client, headers, demo_headers, second)
            assert (
                client.post(
                    grant, json={**allow, "approved": False}, headers=root
                ).status_code
                == 200
            )
            repo = client.get(path, headers=headers).json()[0]
            assert client.get(route, headers=headers).json()["status"] == "revoked"
            assert (
                client.post(
                    grant, json={**allow, "suspended": True}, headers=root
                ).status_code
                == 422
            )
            pause = dict(approved=False, admin=False, suspended=True)
            assert (
                client.post(grant, json=pause, headers=root).json()["status"] == "suspended"
            )
            assert client.get(path, headers=headers).status_code == 403
            assert (
                client.post(
                    path, headers=headers, json={"url": "sample/public"}
                ).status_code
                == 403
            )
            assert client.get(route, headers=headers).json()["status"] == "suspended"
            assert (
                client.post(
                    "/api/admin/accounts/" + admin, json=pause, headers=root
                ).status_code
                == 403
            )
            assert (
                client.post(grant, json=allow, headers=root).json()["status"] == "approved"
            )
            assert client.get(path, headers=headers).status_code == 200
            assert (
                client.post(
                    grant, json={**allow, "approved": False}, headers=root
                ).status_code
                == 200
            )
            from app.models import Audit

            with Session() as db:
                assert any(
                    "suspended=True" in row.action
                    for row in db.query(Audit).filter_by(actor=admin, target=dev)
                )
            assert (
                client.post(
                    path + "/" + str(repo["id"]) + "/scans", headers=headers
                ).status_code
                == 403
            )


def check_public(client, headers, root, revoked, guest):
    import json

    path = "/api/repositories"
    switch = "/api/admin/public-imports"
    body = {"url": "https://github.com/sample/public.git"}

    def payload(url):
        assert url.startswith("https://api.github.com/repos/sample/public")
        if "/git/trees/" in url:
            assert url.endswith("/" + "b" * 40 + "?recursive=1")
            return json.dumps(
                dict(
                    sha="b" * 40,
                    truncated=False,
                    tree=[
                        dict(type="blob", mode="100644", path="one.py"),
                        dict(type="blob", mode="100644", path=".ruff.toml"),
                        dict(type="blob", mode="120000", path="secret.py"),
                    ],
                )
            )
        if "/branches/" in url:
            return json.dumps(
                dict(
                    name="main",
                    commit=dict(sha="a" * 40, commit=dict(tree=dict(sha="b" * 40))),
                )
            )
        return json.dumps(
            dict(
                private=False,
                visibility="public",
                description=None,
                id=45,
                language="Python",
                full_name="sample/public",
                default_branch="main",
                size=1,
                updated_at="2026-01-01",
            )
        )

    with patch.object(snapshots, "fetch", side_effect=payload) as fetch:
        for h in (headers, guest, revoked):
            assert (
                client.post(switch, json={"enabled": False}, headers=h).status_code == 403
            )
        for h in (revoked, guest):
            assert client.post(path, json=body, headers=h).status_code == 403
        assert client.post(switch, json={"enabled": False}, headers=root).status_code == 200
        assert client.post(path, json=body, headers=headers).status_code == 403
        assert not client.get("/api/account", headers=headers).json()["public_imports"]
        fetch.assert_not_called()
        assert client.post(switch, json={"enabled": True}, headers=root).status_code == 200
        res = client.post(path, json=body, headers=headers)
        assert res.status_code == 201, res.text
        row = res.json()
        assert (
            row["metadata_only"]
            and row["latest"] is None
            and row["slug"] == "sample/public"
        )
        assert row["info"]["details"]["discovery"] == dict(files=2, python=1)
        owner = path + "/" + str(row["id"])
        assert client.get(owner, headers=root).status_code == 404
        assert client.get(owner, headers=headers).json()["metadata_only"]
        assert client.get(path, headers=headers).json()[0]["metadata_only"]
        for suffix in ("", "?repeat=1", "?independent=true"):
            assert (
                client.post(owner + "/scans" + suffix, headers=headers).status_code == 403
            )
        assert (
            client.post(path, json={"url": "Sample/PUBLIC"}, headers=headers).status_code
            == 409
        )
        assert client.post(path, json=body, headers=headers).status_code == 409
        assert client.post(path, json=body, headers=headers).status_code == 429
        assert (
            client.post(
                "/api/admin/policy",
                headers=root,
                json={"slug": "Sample/Public", "enabled": False},
            ).status_code
            == 200
        )
        assert client.get(owner, headers=headers).status_code == 404
        assert client.post(path, json=body, headers=headers).status_code == 403
        assert fetch.call_count == 3

    # Simulate an operator closing admissions while GitHub was responding.
    def close_during_fetch(*args, **kwargs):
        assert client.post(switch, json={"enabled": False}, headers=root).status_code == 200
        return "main", "c" * 40, dict(public_metadata=True, github_id="21")

    with (
        patch.object(demo, "user_limits", {}),
        patch.object(snapshots, "github_head", side_effect=close_during_fetch),
    ):
        assert (
            client.post(path, json={"url": "sample/race"}, headers=headers).status_code
            == 403
        )
        assert client.post(switch, json={"enabled": True}, headers=root).status_code == 200
        assert not any(
            r["slug"] == "sample/race" for r in client.get(path, headers=headers).json()
        )


def check_scanning(client, headers, demo_headers, second):
    route = "/api/account"
    assert client.get("/api/scans/1", headers=headers).status_code == 404
    path = "/api/repositories"
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("root/x.py", "import os\nraise RuntimeError()")
        z.writestr("root/.ruff.toml", "invalid")
    with (
        patch.object(
            snapshots, "github_head", return_value=("main", "a" * 40, {"github_id": "9"})
        ) as remote,
        patch.object(snapshots, "fetch", return_value=archive.getvalue()),
    ):
        for value in ["https://github.com/sample/test", "https://localhost/a/b"]:
            assert client.post(path, json={"url": value}, headers=headers).status_code in (
                403,
                422,
            )
        remote.assert_not_called()
        body = {"url": "https://github.com/pallets/markupsafe"}
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        ready = Barrier(2)

        def lookup(*args):
            ready.wait(timeout=10)
            return "main", "a" * 40, {"github_id": "9"}

        remote.side_effect = lookup
        # Isolate the two simultaneous requests from later quota scenarios.
        with (
            patch.object(demo, "user_limits", {}),
            ThreadPoolExecutor(max_workers=2) as pool,
        ):
            attempts = list(
                pool.map(lambda _: client.post(path, json=body, headers=headers), range(2))
            )
        remote.side_effect = None
        assert sorted(r.status_code for r in attempts) == [201, 409]
        response = next(r for r in attempts if r.status_code == 201)
        assert response.status_code == 201
        assert (
            client.post("/api/eligibility", headers=headers, json=body).json()["repository"]
            == response.json()["id"]
        )
        owner_path = path + "/" + str(response.json()["id"])
        assert client.post(path, json=body, headers=headers).status_code == 409
        assert client.get(owner_path, headers=demo_headers).status_code == 404
        assert client.post(owner_path + "/scans", headers=demo_headers).status_code == 404
        result = client.post(owner_path + "/scans", headers=headers)
        assert result.status_code == 202
        url = "/api/scans/" + str(result.json()["id"])
        for _ in range(100):
            scan = client.get(url, headers=headers).json()
            if scan["finished"]:
                break
            time.sleep(0.1)
        assert scan["release"]["status"] == "INCOMPLETE"
        issues = client.get(url + "/findings", headers=headers).json()
        assert len(issues) == 1 and issues[0]["rule"] == "F401"
        assert client.get(url, headers=demo_headers).status_code == 404
        assert (
            client.get(
                "/api/findings/" + str(issues[0]["id"]), headers=demo_headers
            ).status_code
            == 404
        )
        with patch.object(demo, "allowance", return_value=False):
            assert client.post(owner_path + "/scans", headers=headers).status_code == 429
        with patch.object(access, "APPROVED", access.configured("example/reviewed")):
            extra = {"url": "https://github.com/example/reviewed"}
            response = client.post(path, json=extra, headers=headers)
            assert response.status_code == 201
            extra_path = path + "/" + str(response.json()["id"])
            assert client.get(extra_path, headers=demo_headers).status_code == 404
            assert client.post(path, json=extra, headers=demo_headers).status_code == 403
            assert (
                "example/reviewed"
                in client.get(route, headers=headers).json()["repositories"]
            )
        assert client.get(extra_path, headers=headers).status_code == 404
        assert client.post(extra_path + "/scans", headers=headers).status_code == 404
        assert client.get(owner_path, headers=second).status_code == 404
        assert client.get(url, headers=second).status_code == 404
        assert client.get(url + "/comparison", headers=second).status_code == 404
        assert (
            client.get("/api/findings/" + str(issues[0]["id"]), headers=second).status_code
            == 404
        )
        assert client.get("/api/scans", headers=second).json() == []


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
            "scans/1/intelligence",
            "scans/1/release",
            "findings/1",
        ):
            assert client.get("/api/" + route, headers=other).status_code == 404
        assert (
            client.post("/api/repositories/2/scans?repeat=1", headers=other).status_code
            == 404
        )
        assert client.get("/api/scans", headers=other).json() == []
        path = "/api/scans/1/checklist"
        review = {"reference": "F-" + str(items[0]["id"]), "done": True}
        assert client.post(path, headers=other, json=review).status_code == 404
        export = "/api/scans/1/report"
        assert client.post(export, headers=other, json={}).status_code == 404
        assert client.post(export, json={}).status_code == 401
        assert client.post(export, headers=first, json={}).json()["report"]["scan"] == 1
        assert client.post(path, headers=first, json=review).status_code == 200
        assert client.post("/api/admin/synthetic-review", headers=first).status_code == 403
        assert client.get("/api/scans/1/intelligence", headers=first).status_code == 200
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
        check_accounts(client, other)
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
