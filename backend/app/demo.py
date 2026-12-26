"""Guardrails for the single-worker, restricted service."""

import hashlib
import re
import time
from collections import deque
from datetime import UTC, datetime, timedelta
from threading import Lock

from fastapi import HTTPException
from sqlalchemy import delete, func, select

from . import access, core
from .models import Repository, RepositoryInfo, Scan


class Budget:
    def __init__(self, limit):
        self.limit = limit
        self.events = deque()
        self.lock = Lock()

    def allow(self):
        with self.lock:
            now = time.monotonic()
            while self.events and self.events[0] <= now - 60:
                self.events.popleft()
            if len(self.events) >= self.limit:
                return False
            self.events.append(now)
            return True


requests = Budget(300)
health_checks = Budget(120)
scans = Budget(8)
imports = Budget(20)
auth_requests = Budget(150)
user_limits = {}
user_lock = Lock()


def allowance(uid, action, limit):
    with user_lock:
        return user_limits.setdefault((uid, action), Budget(limit)).allow()


def visitor(request):
    key = request.headers.get("X-DevGuard-Session", "")
    if not re.fullmatch("[0-9a-f]{64}", key):
        raise HTTPException(401, "Open the public demo in a browser to start a session.")
    return hashlib.sha256(key.encode()).hexdigest()


def visible(db, model):
    # Every public read is rooted in the current visitor's fixture repositories.
    query = select(model)
    if not core.DEMO:
        return query
    scope = Repository.visitor == db.info["visitor"]
    if db.info.get("uid"):
        name = func.lower(Repository.slug)
        allowed = name.in_([slug.lower() for slug in access.names(db)])
        # Only explicitly admitted metadata rows extend repository visibility.
        # Scans, findings and reports always require current scanner permission.
        if model is Repository:
            allowed |= Repository.id.in_(
                select(RepositoryInfo.repo_id).where(
                    RepositoryInfo.details["public_metadata"].as_boolean().is_(True)
                )
            )
        scope &= (
            Repository.demo.is_(None)
            & Repository.url.is_not(None)
            & allowed
            & name.not_in(access.blocked(db))
        )
    else:
        scope &= Repository.demo.in_(("seeded", "improved")) & Repository.url.is_(None)
    if model is Repository:
        return query.where(scope)
    return query.where(model.repo_id.in_(select(Repository.id).where(scope)))


def prepare_import(db):
    if not imports.allow():
        raise HTTPException(429, "Demo is busy. Retry in a minute.")
    cutoff = (datetime.now(UTC) - timedelta(days=1)).isoformat()
    active = select(Scan.repo_id).where(Scan.finished.is_(None))
    db.execute(
        delete(Repository).where(
            Repository.demo.in_(("seeded", "improved")),
            Repository.created < cutoff,
            Repository.id.not_in(active),
        )
    )
    if (
        db.scalar(select(func.count(Repository.id)).where(Repository.demo.is_not(None)))
        >= 200
    ):
        raise HTTPException(429, "Demo storage is at capacity. Try again later.")


def budget_scan(db, repo):
    if db.info.get("uid"):
        if (
            not db.info["account"].approved
            or not access.approved(repo.slug, db)
            or repo.demo
            or not repo.url
        ):
            raise HTTPException(403, "Repository is outside the approved workspace.")
        cutoff = (datetime.now(UTC) - timedelta(days=1)).isoformat()
        # Removing an approved slug must not refund its scan quota.
        usage = (
            select(func.count(Scan.id))
            .join(Repository, Scan.repo_id == Repository.id)
            .where(Repository.visitor == db.info["visitor"])
        )
        if db.scalar(usage.where(Scan.started >= cutoff)) >= 10 or db.scalar(usage) >= 50:
            raise HTTPException(
                429,
                "Account limit reached. Ten per day and fifty stored scans per workspace.",
            )
    elif not repo.demo or repo.url or repo.demo not in {"seeded", "improved"}:
        raise HTTPException(403, "Only bundled examples are available.")
    if (
        not db.info.get("uid")
        and db.scalar(select(func.count(Scan.id)).where(Scan.repo_id == repo.id)) >= 5
    ):
        raise HTTPException(429, "The demo allows five scans per example in this session.")
    if not scans.allow():
        raise HTTPException(429, "Demo scan limit reached. Retry in a minute.")
