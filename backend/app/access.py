"""A single opt-in owner capability. No user identifiers come from the browser."""

import hashlib
import os
import re
import secrets
import time

from fastapi import HTTPException

from . import core

APPROVED = ("pallets/markupsafe", "Vineet375/DevGuard-X")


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
