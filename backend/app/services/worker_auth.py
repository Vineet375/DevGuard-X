"""GitHub-hosted, owner-dispatched workflow identity. No user bearer tokens here."""

import hashlib
import json
import re
import threading
import time

import httpx
import jwt
from fastapi import HTTPException

from .. import core
from ..access import PROJECT

ISSUER = "https://token.actions.githubusercontent.com"
JWKS = ISSUER + "/.well-known/jwks"
AUDIENCE = "https://devguard-x-api.onrender.com/api/worker/"
REF = "refs/heads/main"
WORKFLOW = f"{PROJECT}/.github/workflows/independent.yml@{REF}"
PROJECT_ID = "1499458117"
_cache = {}
_refresh = 0.0
_guard = threading.Lock()


def signing_key(kid):
    global _refresh
    with _guard:
        if time.monotonic() >= _refresh:
            _refresh = time.monotonic() + 30
            _cache.clear()
            with httpx.stream(
                "GET",
                JWKS,
                timeout=4,
                trust_env=False,
                follow_redirects=False,
                headers={"Accept-Encoding": "identity"},
            ) as response:
                if response.status_code != 200:
                    raise ValueError
                raw = bytearray()
                for block in response.iter_raw():
                    raw.extend(block)
                    if len(raw) > 128000:
                        raise ValueError
            keys = {}
            for entry in json.loads(raw)["keys"]:
                if (
                    entry["kty"] == "RSA"
                    and entry.get("use") == "sig"
                    and entry.get("alg", "RS256") == "RS256"
                ):
                    keys[entry["kid"]] = jwt.PyJWK.from_dict(entry, algorithm="RS256").key
            _cache.update(keys)
            _refresh = time.monotonic() + 300
        return _cache[kid]


def verify(auth, action, body):
    try:
        if (
            not core.RENDER
            or not core.DEMO
            or not core.REVISION
            or not auth.startswith("Bearer ")
            or len(auth) > 8192
        ):
            raise ValueError
        token = auth[7:]
        header = jwt.get_unverified_header(token)
        if (
            header.get("alg") != "RS256"
            or {"jku", "jwk", "x5u", "crit"} & header.keys()
            or not re.fullmatch(r"[A-Za-z0-9_=-]{1,128}", header["kid"])
        ):
            raise ValueError
        audience = AUDIENCE + action + "/" + hashlib.sha256(body).hexdigest()
        claims = jwt.decode(
            token,
            signing_key(header["kid"]),
            algorithms=["RS256"],
            issuer=ISSUER,
            audience=audience,
            options={"require": ["exp", "iat", "nbf", "sub", "jti"], "strict_aud": True},
        )
        expected = dict(
            repository=PROJECT,
            repository_id=PROJECT_ID,
            repository_owner=PROJECT.split("/")[0],
            workflow_ref=WORKFLOW,
            workflow_sha=core.REVISION,
            sha=core.REVISION,
            ref=REF,
            ref_type="branch",
            event_name="workflow_dispatch",
            runner_environment="github-hosted",
            run_attempt="1",
        )
        if (
            any(claims.get(k) != v for k, v in expected.items())
            or claims["actor_id"] != claims["repository_owner_id"]
            or not re.fullmatch("[1-9][0-9]{0,19}", claims["actor_id"])
            or not re.fullmatch("[1-9][0-9]{0,19}", claims["run_id"])
            or not 0 < claims["exp"] - claims["iat"] <= 600
            or not claims["jti"]
            or claims.get("job_workflow_ref", WORKFLOW) != WORKFLOW
            or claims.get("job_workflow_sha", core.REVISION) != core.REVISION
        ):
            raise ValueError
        return claims["run_id"] + "-" + claims["run_attempt"]
    except Exception:
        raise HTTPException(401, "Worker authentication failed.") from None
