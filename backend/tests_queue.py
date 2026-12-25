"""Integration exercise in test_worker's separate demo process with disposable storage."""

import hashlib
import io
import json
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import jwt
from app import core, demo, identity
from app.isolated import analyze
from app.main import app
from app.models import Account, RemoteJob, Repository, RepositoryInfo, Session
from app.services import remote_jobs as queue
from app.services import remote_protocol as wire
from app.services import worker_auth as auth
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

SHA = "a" * 40
key = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def identify(request, db):
    uid = request.headers.get("test-user", "one")
    db.info.update(uid=uid, account=db.get(Account, uid), visitor="u:" + uid)


def exercise(client):
    with Session.begin() as db:
        db.add_all(
            [
                Account(uid="one", admin=True, approved=True),
                Account(uid="two", approved=True),
            ]
        )
        repo = Repository(
            slug=queue.PILOT,
            visitor="u:one",
            owner="pallets",
            name="markupsafe",
            url="https://github.com/" + queue.PILOT,
            sha=SHA,
            branch="main",
            info=RepositoryInfo(details={"github_id": "123"}),
        )
        db.add(repo)
    url = f"/api/repositories/{repo.id}/scans"
    other = {"test-user": "two"}

    def create(repeat=None, expected=202):
        demo.user_limits.clear()
        demo.scans = demo.Budget(8)
        response = client.post(
            url,
            params={"repeat": repeat} if repeat else {"independent": "true"},
            json=None if repeat else {"saved": True, "branch": "main", "commit": SHA},
        )
        assert response.status_code == expected, response.text
        return response.json().get("id")

    def post(action, data, run="1", expected=200):
        raw = json.dumps(data).encode()
        now = int(time.time())
        claims = dict(
            sub="test",
            jti="test",
            iat=now,
            nbf=now - 10,
            exp=now + 300,
            iss=auth.ISSUER,
            aud=auth.AUDIENCE + action + "/" + hashlib.sha256(raw).hexdigest(),
            repository=auth.PROJECT,
            repository_id=auth.PROJECT_ID,
            repository_owner="Vineet375",
            actor_id="11",
            repository_owner_id="11",
            workflow_ref=auth.WORKFLOW,
            workflow_sha=SHA,
            sha=SHA,
            ref=auth.REF,
            ref_type="branch",
            event_name="workflow_dispatch",
            runner_environment="github-hosted",
            run_attempt="1",
            run_id=run,
        )
        signed = jwt.encode(claims, key, algorithm="RS256", headers={"kid": "test"})
        response = client.post(
            "/api/worker/" + action,
            content=raw,
            headers={
                "Authorization": "Bearer " + signed,
                "Content-Type": "application/json",
            },
        )
        if expected:
            assert response.status_code == expected, (action, response.status_code)
        return response

    def scan(i):
        return client.get(f"/api/scans/{i}").json()

    path = "/api/worker/claim"
    assert client.post(path, json={}).status_code == 401
    assert client.post(path, content=b"x" * (wire.LIMIT + 1)).status_code == 413
    assert client.get("/api/admin", headers=other).status_code == 403
    from app.services import pilot

    with (
        patch.object(pilot, "configured", return_value=True),
        patch.object(
            pilot.Groq,
            "choose",
            return_value=(b'{"rule":"F401","severity":"Low","focus":"usage"}', 12),
        ) as model,
    ):
        assert client.post("/api/admin/synthetic-review", headers=other).status_code == 403
        model.assert_not_called()
        assert client.post("/api/admin/synthetic-review").json()["mode"] == "AI-selected"
        model.assert_called_once_with()
        with patch.object(pilot, "budget", demo.Budget(0)):
            assert client.post("/api/admin/synthetic-review").status_code == 429
        model.assert_called_once_with()
    first = create()
    assert client.get(f"/api/scans/{first}", headers=other).status_code == 404
    assert client.post(f"/api/scans/{first}/cancel", headers=other).status_code == 404
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda run: post("claim", {}, run, None), ["1", "2"]))
    assert sorted(r.status_code for r in results) == [200, 409]
    winner = next(i for i, r in enumerate(results) if r.status_code == 200)
    claim = results[winner].json()
    claim.pop("version")
    run = str(winner + 1)
    assert scan(first)["status"] == "Claimed"
    assert "grant" not in json.dumps(scan(first))
    post("claim", {}, run, 409)
    post("prepare", claim, "3", 409)
    for change in [
        dict(job="b" * 32),
        dict(grant="c" * 64),
        dict(binding={**claim["binding"], "profile": "tests"}),
        dict(binding={**claim["binding"], "sha": "c" * 40}),
    ]:
        post("prepare", {**claim, **change}, run, 409)
    post("download", claim, run, 409)
    post("prepare", claim, run)
    post("prepare", claim, run, 409)
    post("download", claim, run)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(
            "synthetic-" + SHA + "/labels.py",
            (core.ROOT / "demo/seeded/labels.py").read_bytes(),
        )
    manifest = wire.inspect_archive(buf.getvalue(), SHA)
    post("analyze", dict(**claim, manifest=manifest), run)
    post("assess", claim, run)
    report = analyze(buf.getvalue(), "full")
    post("finish", dict(**claim, report=dict(**report, score=100)), run, 422)
    post("finish", dict(**claim, report=report), run)
    post("finish", dict(**claim, report=report), run, 409)
    result = scan(first)
    assert result["remote"]["digest"] and result["status"] == "Partially completed"
    assert (
        result["release"]["status"] == "INCOMPLETE"
        and result["release"]["scores"]["Overall"] is None
    )
    assert result["release"]["scores"]["Code Quality"] == 96
    assert client.get(f"/api/scans/{first}/findings").json()[0]["rule"] == "F401"
    assert client.get(f"/api/scans/{first}/findings", headers=other).status_code == 404
    report_url = f"/api/scans/{first}/intelligence"
    update = f"/api/scans/{first}/checklist"
    assert client.get(report_url, headers=other).status_code == 404
    export = f"/api/scans/{first}/report"
    assert client.post(export, headers=other, json={}).status_code == 404
    full = client.post(export, json={}).json()["report"]
    quality = client.post(export, json={"template": "quality", "minimum": 0}).json()[
        "report"
    ]
    assert full["gate"]["outcome"] == "INCOMPLETE"
    assert (
        quality["gate"]["outcome"] == "PASSED"
        and quality["release"]["decision"] == "INCOMPLETE"
    )
    assert client.post("/api/admin/synthetic-review", headers=other).status_code == 403
    assert (
        client.post("/api/admin/synthetic-review", json={"prompt": "ignored"}).status_code
        == 400
    )
    body = {"reference": "C-Bandit", "done": True}
    assert client.post(update, headers=other, json=body).status_code == 404
    assert client.post(update, json=body).status_code == 200
    intel = client.get(report_url).json()
    assert intel["decision"] == "INCOMPLETE" and intel["mode"] == "Deterministic"
    assert sum(t["done"] for t in intel["tasks"]) == 1
    assert {t["reference"] for t in intel["tasks"] if t["priority"] == "Gap"} == {
        "C-Bandit",
        "C-pip-audit",
    }
    duplicate = create(first)
    next_claim = post("claim", {}, "7").json()
    next_claim.pop("version")
    for step in ("prepare", "download", "analyze", "assess", "finish"):
        extra = {"analyze": {"manifest": manifest}, "finish": {"report": report}}.get(
            step, {}
        )
        post(step, {**next_claim, **extra}, "7")
    comparison = client.get(f"/api/scans/{duplicate}/comparison").json()
    assert comparison["persistent"] == 1 and comparison["deltas"] == {"Code Quality": 0}
    later = client.get(f"/api/scans/{duplicate}/intelligence").json()
    assert not any(t["done"] for t in later["tasks"])
    assert any(t["change"] == "Persistent" for t in later["tasks"])
    second = create(first)
    post("claim", {}, run, 409)
    active = post("claim", {}, "4").json()
    active.pop("version")
    with Session.begin() as db:
        db.get(RemoteJob, second).expires = queue.deadline(-1)
    post("prepare", active, "4", 409)
    assert scan(second)["status"] == "Interrupted"
    retry = create(second)
    assert scan(retry)["remote"]["attempt"] == 2
    active = post("claim", {}, "5").json()
    active.pop("version")
    post("fail", dict(**active, reason="Download failed"), "5")
    create(retry, 409)
    create(second, 409)
    third = create()
    assert client.post(f"/api/scans/{third}/cancel").json()["status"] == "Cancelled"
    fourth = create()
    queue.sweep()
    assert scan(fourth)["status"] == "Queued"
    with patch.object(core, "REVISION", "b" * 40):
        queue.sweep()
    assert scan(fourth)["status"] == "Interrupted"
    fifth = create()
    with Session.begin() as db:
        db.get(Account, "one").approved = False
    queue.sweep()
    assert scan(fifth)["status"] == "Cancelled"
    with Session.begin() as db:
        db.get(Account, "one").approved = True
    sixth = create()
    active = post("claim", {}, "6").json()
    active.pop("version")
    assert (
        client.post(
            "/api/admin/policy", json={"slug": queue.PILOT, "enabled": False}
        ).status_code
        == 200
    )
    post("prepare", active, "6", 409)
    with Session() as db:
        assert db.get(RemoteJob, sixth).failure == "Approval withdrawn"
    stats = client.get("/api/admin").json()["independent"]
    assert (
        stats["active"] == stats["pending"] == 0
        and stats["expired"] == 1
        and stats["completed"] == 2
    )


if __name__ == "__main__":
    assert core.DEMO and not core.RENDER
    if core.DATABASE_URL:
        from sys import argv

        from app.database import postgres_url

        url = postgres_url(core.DATABASE_URL)
        assert argv[1:] == ["--disposable-ci"] and (url.host, url.port, url.database) == (
            "127.0.0.1",
            55432,
            "dgx_queue_ci",
        )
    with (
        TestClient(app) as client,
        patch.object(core, "RENDER", True),
        patch.object(core, "REVISION", SHA),
        patch.object(auth, "signing_key", return_value=key.public_key()),
        patch.object(identity, "identify", identify),
    ):
        exercise(client)
