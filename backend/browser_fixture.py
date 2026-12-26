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
            DEVGUARD_ADMIN_UUID="00000000-0000-4000-8000-000000000002",
        )
        from app import identity
        from app.database import initialize
        from app.main import app
        from app.models import Account, Base, Session

        uid = "00000000-0000-4000-8000-000000000001"
        initialize(Base.metadata)
        with Session.begin() as db:
            db.add(Account(uid=uid, approved=True))
            db.add(Account(uid=uid[:-1] + "3", approved=False))
            db.add(Account(uid=uid[:-1] + "2", approved=True))

        def provider(token, key):
            subject = token.split(".")[1]
            if (
                subject not in {uid, uid[:-1] + "2", uid[:-1] + "3", uid[:-1] + "4"}
                or token != "test." + subject + ".fixture"
            ):
                raise identity.reject()
            return subject, "fixture", "developer@example.invalid"

        from app.services import snapshots

        live_head = snapshots.github_head

        def head(slug, *args, **kwargs):
            if slug == "unapproved/project" and kwargs.get("discover"):
                return (
                    "main",
                    "a" * 40,
                    dict(
                        public_metadata=True,
                        github_id="19",
                        language="Python",
                        default_branch="main",
                        description="Browser fixture",
                        visibility="public",
                        tip="a" * 40,
                        updated="2026-01-01",
                        refreshed="2026-01-01",
                        discovery={"files": 2, "python": 1},
                    ),
                )
            return live_head(slug, *args, **kwargs)

        snapshots.github_head = head
        identity.verify = provider
        uvicorn.run(app, host="127.0.0.1", port=18000)
