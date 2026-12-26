"""Authorized, read-only release exports and optional stricter policy checks."""

import hashlib
import json
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .. import core
from ..models import now
from . import intelligence
from .policy import complete

LEVELS = ("Informational", "Low", "Medium", "High", "Critical")
TEMPLATES = {
    "standard": ("Standard quality", 85, "Medium", False, False),
    "strict": ("Strict security", 95, "Low", True, True),
    "quality": ("Quality only", 85, "Medium", False, False),
}


class Policy(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    template: Literal["standard", "strict", "quality"] = "standard"
    minimum: int | None = Field(None, ge=0, le=100)
    maximum: Literal["Informational", "Low", "Medium", "High", "Critical"] | None = None
    block_new: bool | None = None
    require_review: bool | None = None

    def settings(self):
        name, minimum, maximum, new, review = TEMPLATES[self.template]
        return dict(
            name=name,
            version="1.0",
            template=self.template,
            minimum=minimum if self.minimum is None else self.minimum,
            maximum=self.maximum or maximum,
            block_new=new if self.block_new is None else self.block_new,
            require_review=review if self.require_review is None else self.require_review,
        )


def gate(scan, plan, policy):
    config = policy.settings()
    quality = policy.template == "quality"
    tools = {"Ruff"} if quality else set(core.TOOLS)
    checks = []

    def check(label, ok, explanation):
        checks.append(
            dict(
                name=label,
                status="INCOMPLETE" if ok is None else "PASS" if ok else "BLOCK",
                reason=explanation,
            )
        )

    measured = {core.policy_tool(x.scanner) for x in scan.executions if complete(x)}
    for tool in sorted(tools):
        ok = tool in measured
        check(
            core.TOOLS[tool],
            True if ok else None,
            "Measured all eligible inputs."
            if ok
            else "Required coverage missing or incomplete.",
        )
    if not quality:
        check(
            "Release assessment",
            None if plan.decision == "INCOMPLETE" else plan.decision == "PASSED",
            f"Stored decision is {plan.decision}. Full gates require PASSED.",
        )
    score = scan.release.scores.get("Code Quality")
    check(
        "Quality threshold",
        None if score is None else score >= config["minimum"],
        f"Score {score if score is not None else 'unavailable'}. Minimum {config['minimum']}.",
    )
    rows = [t for t in plan.tasks if t.finding and core.policy_tool(t.scanner) in tools]
    above = [
        t.reference
        for t in rows
        if t.severity not in LEVELS
        or LEVELS.index(t.severity) > LEVELS.index(config["maximum"])
    ]
    check(
        "Severity",
        not above,
        f"Maximum {config['maximum']}. {len(above)} higher or unknown.",
    )
    if config["block_new"]:
        common = (
            {core.policy_tool(x) for x in plan.comparison.tools}
            if plan.comparison
            else set()
        )
        new = sum(t.change == "New" for t in rows)
        matched = tools <= common
        check(
            "New findings",
            new == 0 if matched else None,
            f"{new} new findings in required categories."
            if matched
            else "No compatible baseline for every required category.",
        )
    if config["require_review"]:
        remaining = sum(not t.done for t in rows)
        check(
            "Manual review",
            remaining == 0,
            f"{remaining} unreviewed findings. Review cannot verify a fix.",
        )
    states = {x["status"] for x in checks}
    outcome = (
        "INCOMPLETE"
        if "INCOMPLETE" in states
        else "BLOCKED"
        if "BLOCK" in states
        else "PASSED"
    )
    return dict(
        **config,
        scope="Ruff only" if quality else "Full release",
        checks=checks,
        outcome=outcome,
    )


def safe(value):
    # Exports omit source text and free-form diagnostic messages. Mask unusual labels.
    if (
        not value
        or not re.fullmatch(r"[a-zA-Z0-9_./+ ·()-]{1,260}", value)
        or re.search(
            r"(?i)(?:gh[pousr]_|github_pat_|gsk_|sk-|AKIA|eyJ[a-z0-9_-]{8}|sb_secret_|(?:password|api[_-]?key|secret|token)[_./-]|[a-z0-9_]{32,})",
            value,
        )
    ):
        return "[withheld]"
    return value


def build(db, scan, policy):
    plan = intelligence.build(db, scan)
    rows = {f.id: f for f in scan.findings}
    executions = []
    for run in scan.executions:
        c = run.coverage
        executions.append(
            dict(
                id=run.id,
                scanner=run.scanner,
                required=policy.template != "quality"
                or core.policy_tool(run.scanner) == "Ruff",
                version=safe(run.version),
                status=run.status,
                state=c.state if c else "Unrecorded",
                analysed=c.analysed if c else None,
                eligible=c.eligible if c else None,
                skipped=c.skipped if c else None,
                units=c.units if c else None,
            )
        )
    inventory = scan.selection.inventory if scan.selection else None
    payload = dict(
        execution_status=scan.status,
        next_step=plan.next_step,
        selected=scan.files
        if scan.selection and scan.selection.excluded is not None
        else None,
        excluded=scan.selection.excluded if scan.selection else None,
        inventory=inventory,
        syntax_files=len(
            {
                f.path
                for f in scan.findings
                if f.scanner == "Ruff" and f.rule in ("syntax", "invalid-syntax")
            }
        ),
        product="DevGuard X",
        schema_version="1.1",
        generated=now(),
        scan=scan.id,
        repository=safe(scan.slug),
        branch=safe(scan.branch),
        sha=scan.sha
        if re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", scan.sha or "")
        else "unrecorded",
        started=scan.started,
        finished=scan.finished,
        profile=plan.profile,
        environment=safe(scan.trace.environment) if scan.trace else "unrecorded",
        executions=executions,
        release=dict(
            decision=plan.decision,
            scores=scan.release.scores,
            severity=scan.release.counts,
            summary=plan.summary,
            explanation=plan.explanation,
        ),
        gate=gate(scan, plan, policy),
        comparison=plan.comparison.model_dump() if plan.comparison else None,
        guidance=plan.mode,
        limitations=plan.uncertainty
        + " Static analysis covers the selected inputs only. An incomplete assessment cannot clear a release.",
        tasks=[
            dict(
                **t.model_dump(),
                file=safe(rows[t.finding].path) if t.finding else None,
                line=rows[t.finding].line if t.finding else None,
            )
            for t in plan.tasks
        ],
    )
    digest = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()
    return dict(report=payload, sha256=digest)
