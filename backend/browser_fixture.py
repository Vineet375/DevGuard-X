"""Loopback-only Playwright fixture outside the deployed app and Docker image."""

import os
from tempfile import TemporaryDirectory

import uvicorn

if __name__ == "__main__":
    if os.environ.get("RENDER") or os.environ.get("DATABASE_URL"):
        raise RuntimeError("Disposable browser fixture only.")
    with TemporaryDirectory(ignore_cleanup_errors=True) as scratch:
        os.environ.update(
            DEVGUARD_MODE="demo",
            DATABASE_URL="",
            DEVGUARD_DATA=scratch,
            SUPABASE_PUBLISHABLE_KEY="sb_publishable_" + "x" * 24,
            DEVGUARD_ADMIN_UUID="",
        )
        from app import identity
        from app.database import initialize
        from app.main import app
        from app.models import Account, Base, Session

        uid = "00000000-0000-4000-8000-000000000001"
        initialize(Base.metadata)
        with Session.begin() as db:
            db.add(Account(uid=uid, approved=True))

        def provider(token, key):
            if token != "test." + uid + ".fixture":
                raise identity.reject()
            return uid, "fixture"

        identity.verify = provider
        uvicorn.run(app, host="127.0.0.1", port=18000)
