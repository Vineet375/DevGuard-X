import base64
import json
import time
from uuid import uuid4

import httpx
import pytest
from app import identity
from fastapi import HTTPException


@pytest.mark.parametrize(
    "case",
    [
        "valid",
        "expired",
        "audience",
        "issuer",
        "subject",
        "anonymous",
        "unverified",
        "invalid",
        "throttle",
        "offline",
        "session",
    ],
)
def test_identity(case, monkeypatch):
    uid = str(uuid4())
    sid = str(uuid4())
    profile = dict(
        id=uid,
        email="test@example.invalid",
        email_confirmed_at="now",
        user_metadata={"admin": True},
    )
    claims = dict(
        session_id=sid,
        sub=uid,
        exp=int(time.time()) + 60,
        aud="authenticated",
        iss=identity.ISSUER,
    )
    if case == "expired":
        claims["exp"] = 0
    if case == "audience":
        claims["aud"] = "anon"
    if case == "issuer":
        claims["iss"] = "other"
    if case == "subject":
        claims["sub"] = str(uuid4())
    if case == "anonymous":
        profile["is_anonymous"] = True
    if case == "unverified":
        profile.pop("email_confirmed_at")
    if case == "session":
        claims.pop("session_id")

    def reply(url, **kw):
        assert url == identity.ISSUER + "/user" and not kw["follow_redirects"]
        if case == "offline":
            raise httpx.ReadTimeout("offline")
        return httpx.Response(
            {"invalid": 401, "throttle": 429}.get(case, 200), json=profile
        )

    monkeypatch.setattr(httpx, "get", reply)
    token = (
        "test." + base64.urlsafe_b64encode(json.dumps(claims).encode()).decode() + ".test"
    )
    if case == "valid":
        assert identity.verify(token, "test") == (uid, sid, profile["email"])
    else:
        with pytest.raises(HTTPException) as e:
            identity.verify(token, "test")
        assert e.value.status_code == {"throttle": 429, "offline": 503}.get(case, 401)


def test_migration_and_replay(client):
    from app.database import initialize
    from app.models import Account, Base, Repository, Scan, Session
    from app.services import jobs

    with Session.begin() as db:
        r = Repository(slug="legacy/repository")
        db.add(r)
        db.flush()
        scan = Scan(repo_id=r.id, status="Failed", finished="before")
        db.add(scan)
    for _ in range(2):
        initialize(Base.metadata)
    assert jobs.slots.acquire(False)
    jobs.process(scan.id)
    with Session() as db:
        assert db.get(Scan, scan.id).finished == "before"
        assert db.query(Account).count() == 0
