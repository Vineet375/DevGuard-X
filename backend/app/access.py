"""Canonical public repository policy."""

import os
import re

from sqlalchemy import func, select

from . import core
from .models import Account, Audit, Policy, Session

PROJECT = "Vineet375/DevGuard-X"
DEFAULTS = ("pallets/markupsafe", PROJECT)


def configured(raw):
    # Reject the entire extension on invalid input without taking down the demo.
    names = list(DEFAULTS)
    if not raw.strip() or len(raw) > 1400 or raw.count(",") >= 10:
        return DEFAULTS
    for entry in raw.split(","):
        slug = entry.strip()
        if (
            not re.fullmatch(
                r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?/[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,99}",
                slug,
            )
            or "--" in slug.split("/")[0]
            or slug.lower().endswith(".git")
        ):
            return DEFAULTS
        if slug.lower() not in {name.lower() for name in names}:
            names.append(slug)
    return tuple(names)


APPROVED = configured(os.getenv("DEVGUARD_APPROVED_REPOS", ""))


def names(db=None):
    allowed = {x.lower(): x for x in APPROVED}
    if db is not None:
        for row in db.scalars(select(Policy)):
            if row.enabled:
                allowed.setdefault(row.slug.lower(), row.slug)
            else:
                allowed.pop(row.slug.lower(), None)
    return tuple(allowed.values())


def approved(slug, db=None):
    return next((n for n in names(db) if n.lower() == slug.lower()), None)


def permitted(visitor, slug):
    if not core.DEMO or not visitor.startswith("u:"):
        return False
    with Session() as db:
        user = db.get(Account, visitor[2:])
        return bool(user and user.approved and approved(slug, db))


# The reserved audit target is neither a valid slug nor a user UUID.
IMPORT_SETTING = "@public-imports"


def imports_open(db):
    latest = db.scalar(
        select(Audit.action)
        .where(Audit.target == IMPORT_SETTING)
        .order_by(Audit.id.desc())
        .limit(1)
    )
    return latest is None or latest == "public-imports:on"


def blocked(db):
    return select(func.lower(Policy.slug)).where(Policy.enabled.is_(False))


def import_mode(db, slug):
    if db.scalar(blocked(db).where(func.lower(Policy.slug) == slug.lower())):
        return "Repository blocked"
    if approved(slug, db):
        return "Eligible"
    return "Metadata only" if imports_open(db) else "Public imports disabled"
