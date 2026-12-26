"""Supabase Auth validates signatures. Only server records determine policy."""

import base64
import json
import os
import re
import time
from uuid import UUID

import httpx
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from . import core, demo
from .models import Account, Audit

PROJECT_URL = "https://jlqgrflhkamrfgcocjpw.supabase.co"
ISSUER = PROJECT_URL + "/auth/v1"


def publishable():
    key = os.getenv("SUPABASE_PUBLISHABLE_KEY", "")
    if core.DEMO and re.fullmatch(r"sb_publishable_[\w-]{20,100}", key):
        return key
    return None


def reject():
    return HTTPException(401, "Session invalid or expired. Please sign in again.")


def verify(token, key):
    try:
        # Authenticate the exact compact JWT with the project's Auth server first.
        response = httpx.get(
            ISSUER + "/user",
            headers={"apikey": key, "Authorization": "Bearer " + token},
            follow_redirects=False,
            trust_env=False,
            timeout=4,
        )
        if response.status_code == 429:
            raise HTTPException(429, "Too many requests. Try again shortly.")
        if response.status_code >= 500:
            raise httpx.RequestError("Auth unavailable")
        if response.status_code != 200:
            raise reject()
        user = response.json()
        claims = json.loads(base64.urlsafe_b64decode(token.split(".")[1] + "==="))
        uid = str(UUID(user["id"]))
        sid = str(UUID(claims["session_id"]))
        if (
            claims["sub"] != uid
            or claims["iss"] != ISSUER
            or claims["aud"] != "authenticated"
            or type(claims["exp"]) is not int
            or claims["exp"] <= time.time()
            or user.get("is_anonymous")
            or not user.get("email_confirmed_at")
            or not user.get("email")
        ):
            raise reject()
        return uid, sid, user["email"]
    except httpx.HTTPError:
        raise HTTPException(
            503, "Account service unavailable. Try again shortly."
        ) from None
    except (ValueError, KeyError, AttributeError, TypeError, IndexError, RecursionError):
        raise reject() from None


def identify(request, db):
    values = request.headers.getlist("authorization")
    if not values:
        db.info["visitor"] = demo.visitor(request)
        return
    key = publishable()
    if (
        len(values) != 1
        or not key
        or "x-devguard-session" in request.headers
        or len(values[0]) > 8192
        or not re.fullmatch(r"Bearer [\w-]+\.[\w-]+\.[\w-]+", values[0])
    ):
        raise reject()
    if not demo.auth_requests.allow():
        raise HTTPException(429, "Sign-in checks are busy. Please retry shortly.")
    uid, sid, email = verify(values[0][7:], key)
    if core.RENDER and not db.scalar(
        text(
            "SELECT 1 FROM auth.sessions WHERE id=CAST(:sid AS uuid) AND user_id=CAST(:uid AS uuid) AND (not_after IS NULL OR not_after>now())"
        ),
        {"sid": sid, "uid": uid},
    ):
        raise reject()
    account = db.get(Account, uid)
    if not account:
        # Only the winning first insert can approve a new verified identity.
        # Existing rows include legacy denials and must never be upgraded here.
        account = Account(uid=uid, approved=True, admin=False)
        db.add(account)
        db.add(Audit(actor=uid, target=uid, action="verified-workspace"))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            account = db.get(Account, uid)
            if not account:
                raise reject() from None
    if suspended(account) and not (
        request.method == "GET" and request.url.path == "/api/account"
    ):
        raise HTTPException(403, "Workspace suspended. Contact your administrator.")
    db.info.update(visitor="u:" + uid, uid=uid, account=account, email=email)


def suspended(user):
    return bool(user.restriction and user.restriction.status == "suspended")


def member(db, *, admin=False, scan=False):
    user = db.info.get("account")
    if not user:
        raise HTTPException(403, "Sign in to access this workspace.")
    if admin and (suspended(user) or not administrator(user)):
        raise HTTPException(403, "Administrator access required.")
    if scan and not user.approved:
        raise HTTPException(403, "Repository scanning requires administrator approval.")
    return user


def administrator(user):
    return user.admin or user.uid == os.getenv("DEVGUARD_ADMIN_UUID")
