"""A single opt-in owner capability. No user identifiers come from the browser."""

import hashlib
import os
import re
import secrets
import time

from fastapi import HTTPException

from . import core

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


def enabled():
    expiry = os.getenv("DEVGUARD_OWNER_EXPIRES", "")
    return bool(
        core.DEMO
        and re.fullmatch("[0-9a-f]{64}", os.getenv("DEVGUARD_OWNER_SHA256", ""))
        and re.fullmatch("[0-9]{10}", expiry)
        and time.time() < int(expiry)
    )


def owner(request):
    headers = request.headers.getlist("authorization")
    if not headers:
        return None
    match = re.fullmatch(r"Bearer ([0-9a-f]{64})", headers[0])
    if (
        len(headers) != 1
        or "x-devguard-session" in request.headers
        or not enabled()
        or not match
        or not secrets.compare_digest(
            hashlib.sha256(match[1].encode()).hexdigest(),
            os.environ["DEVGUARD_OWNER_SHA256"],
        )
    ):
        raise HTTPException(401, "Owner access unavailable, invalid or expired.")
    # Domain separation from the 64 hex characters of anonymous sessions.
    return "o:" + hashlib.sha256(("owner/" + match[1]).encode()).hexdigest()[:62]


def approved(slug):
    return next((name for name in APPROVED if name.lower() == slug.lower()), None)
