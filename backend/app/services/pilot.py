"""The only networked suggestion. No scan ID, user text or workspace inputs."""

import json
import os
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal, Protocol

import httpx
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select

from .. import core, demo, identity, scanners
from ..models import Audit
from . import jobs
from .snapshots import fixture

MODEL = "openai/gpt-oss-20b"
ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
CHOICES = {
    "usage": "Check for explicit and public re-export uses before removing the import.",
    "side_effects": "Check whether module initialization has required side effects before removing the import.",
}
ACTION = "synthetic-review-v1"
budget = demo.Budget(2)


class Choice(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    rule: Literal["F401"]
    severity: Literal["Low"]
    focus: Literal["usage", "side_effects"]


class Provider(Protocol):
    def choose(self) -> tuple[bytes, int | None]: ...


def configured():
    return bool(
        core.DEMO
        and core.RENDER
        and core.REVISION
        and os.getenv("DEVGUARD_GROQ_ZDR_CONFIRMED") == "true"
        and os.getenv("DEVGUARD_GROQ_PILOT_KEY", "").strip()
    )


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError
    return obj


class ProviderStatus(Exception):
    def __init__(self, status: int):
        self.status = status


class Groq:
    def choose(self):
        if not configured():
            raise ValueError
        schema = {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "rule": {"type": "string", "enum": ["F401"]},
                "severity": {"type": "string", "enum": ["Low"]},
                "focus": {"type": "string", "enum": list(CHOICES)},
            },
            "required": ["rule", "severity", "focus"],
        }
        data = dict(
            model=MODEL,
            reasoning_effort="low",
            max_completion_tokens=512,
            messages=[
                {
                    "role": "system",
                    "content": "Choose the first developer review focus for this unused import. Select usage to check references and exports or side_effects to check module initialization. Echo the given rule and severity. No other claims.",
                },
                {"role": "user", "content": '{"rule":"F401","severity":"Low"}'},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "review_focus", "strict": True, "schema": schema},
            },
        )
        end = time.monotonic() + 8
        raw = bytearray()
        with httpx.stream(
            "POST",
            ENDPOINT,
            headers={
                "Authorization": "Bearer " + os.environ["DEVGUARD_GROQ_PILOT_KEY"],
                "Accept-Encoding": "identity",
            },
            json=data,
            timeout=5,
            follow_redirects=False,
            trust_env=False,
        ) as response:
            if response.status_code != 200:
                raise ProviderStatus(response.status_code)
            if response.headers.get("content-encoding", "identity") != "identity":
                raise ValueError
            for block in response.iter_raw():
                if len(raw) + len(block) > 16384 or time.monotonic() > end:
                    raise ValueError
                raw.extend(block)
        reply = json.loads(raw, object_pairs_hook=unique)
        if reply["model"] != MODEL or len(reply["choices"]) != 1:
            raise ValueError
        answer = reply["choices"][0]
        if answer["finish_reason"] != "stop" or answer["message"].get("tool_calls"):
            raise ValueError
        usage = reply.get("usage", {}).get("total_tokens")
        if usage is not None and (type(usage) is not int or not 0 < usage <= 4096):
            raise ValueError
        return answer["message"]["content"].encode(), usage


def suggest(provider: Provider | None):
    start = time.monotonic()
    result = dict(
        mode="Deterministic",
        focus="usage",
        tokens=None,
        model=None,
        fallback="Pilot disabled",
    )
    if provider:
        try:
            raw, tokens = provider.choose()
            if len(raw) > 256:
                raise ValueError
            choice = Choice.model_validate(json.loads(raw, object_pairs_hook=unique))
            result.update(
                mode="AI-selected",
                focus=choice.focus,
                tokens=tokens,
                model=MODEL,
                fallback=None,
            )
        except ProviderStatus as exc:
            result["fallback"] = f"Provider HTTP {exc.status}"
        except (TimeoutError, httpx.TimeoutException):
            result["fallback"] = "Provider timed out"
        except (ConnectionError, httpx.RequestError):
            result["fallback"] = "Provider unreachable"
        except Exception:
            result["fallback"] = "Response rejected"
    return dict(
        **result,
        rule="F401",
        severity="Low",
        step=CHOICES[result["focus"]],
        milliseconds=round((time.monotonic() - start) * 1000),
    )


def run(db):
    with jobs.lock:
        db.expire_all()
        user = identity.member(db, admin=True, scan=True)
        if not configured():
            raise HTTPException(403, "Administrator pilot is disabled.")
        cutoff = (datetime.now(UTC) - timedelta(days=1)).isoformat()
        used = db.scalar(
            select(func.count(Audit.id)).where(
                Audit.action == ACTION, Audit.created >= cutoff
            )
        )
        if used >= 5 or not budget.allow():
            raise HTTPException(429, "Pilot quota reached. Use deterministic guidance.")
        db.add(Audit(actor=user.uid, target="bundled-seeded", action=ACTION))
        db.commit()
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "labels.py").write_bytes(fixture("seeded")["labels.py"])
        run, rows = scanners.execute("Ruff", folder, {"labels.py": "labels.py"}, True)
    if run.status != "Completed" or not any(
        (r.rule, r.severity) == ("F401", "Low") for r in rows
    ):
        raise HTTPException(409, "Bundled evidence unavailable.")
    db.expire_all()
    identity.member(db, admin=True, scan=True)
    db.rollback()
    return suggest(Groq())
