"""Evidence projections only. This module cannot run tools or alter assessments."""

import re
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from sqlalchemy import select

from .. import core, demo, identity
from ..models import TaskReview
from . import comparison
from .explain import explain
from .policy import complete

DOCUMENTATION = {
    "Ruff": "https://docs.astral.sh/ruff/rules/",
    "Bandit": "https://bandit.readthedocs.io/en/latest/plugins/index.html",
    "pip-audit": "https://pypi.org/project/pip-audit/",
    "PyPI": "https://docs.pypi.org/api/json/",
}
REASONS = {
    "BLOCKED": "The policy found a blocking security issue or a dependency advisory. Review every P0 finding before release.",
    "INCOMPLETE": "Required coverage is missing. Hold release even when all measured quality checks pass.",
    "WARNING": "Quality is below the policy threshold of 85. Review the diagnostics before deciding to ship.",
    "PASSED": "All mandatory checks met policy for this snapshot and selection. Static checks cannot guarantee runtime safety.",
}
EXAMPLES = {
    "B101": 'if not text:\n    raise ValueError("Expected non-empty text")',
    "F401": "# Remove the unused import after checking side effects.\ndef label(text):\n    return text.strip()",
    "E722": "try:\n    number = int(text)\nexcept ValueError:\n    number = None",
}
writes = demo.Budget(90)


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reference: str = Field(pattern=r"^(F-[1-9][0-9]{0,18}|C-(Bandit|Ruff|pip-audit))$")
    done: StrictBool


class Task(Review):
    priority: Literal["P0", "P1", "P2", "P3", "Gap"]
    finding: int | None = None
    execution: int | None = None
    scanner: str
    rule: str | None = None
    title: str | None = None
    severity: (
        Literal["Critical", "High", "Medium", "Low", "Informational", "Unknown"] | None
    ) = None
    component: str
    impact: str
    action: str
    verify: str
    example: str | None = None
    docs: str
    change: Literal["New", "Persistent", "Uncompared"] = "Uncompared"


class Comparison(BaseModel):
    previous: int
    tools: list[str]
    added: int
    persistent: int
    absent: int
    unknown: int


class Report(BaseModel):
    mode: Literal["Deterministic"] = "Deterministic"
    scan: int
    assessment: int
    sha: str
    profile: str
    decision: Literal["BLOCKED", "INCOMPLETE", "WARNING", "PASSED"]
    summary: str
    explanation: str
    next_step: str
    uncertainty: str
    tasks: list[Task]
    comparison: Comparison | None


def priority(f):
    tool = core.policy_tool(f.scanner)
    if tool == "pip-audit" or (tool == "Bandit" and f.severity in {"Critical", "High"}):
        return "P0"
    if f.severity in {"Critical", "High", "Medium"} or f.rule in {
        "syntax",
        "invalid-syntax",
    }:
        return "P1"
    return "P3" if f.severity == "Informational" or f.rule == "F401" else "P2"


def label(row):
    if re.fullmatch(
        r"(?:[BEF][0-9]{3}|invalid-syntax|syntax|CVE-[0-9]{4}-[0-9]{4,9}|PYSEC-[0-9]{4}-[0-9]{1,8}|GHSA-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4})",
        row.rule or "",
    ):
        return row.rule
    return "Diagnostic"


def finding_task(row, change):
    guidance = explain(row, False)
    rule = label(row)
    component = (
        row.path
        if row.path
        in {"checksum.py", "labels.py", "requirements.txt", "backend/requirements.txt"}
        else core.TOOLS[core.policy_tool(row.scanner)]
    )
    return Task(
        reference=f"F-{row.id}",
        done=False,
        priority=priority(row),
        finding=row.id,
        scanner=row.scanner,
        rule=rule,
        title={
            "F401": "Unused import",
            "F811": "Redefined unused name",
            "E722": "Bare exception handler",
            "F841": "Unused variable",
            "F821": "Undefined name",
            "invalid-syntax": "Python syntax error",
            "syntax": "Python syntax error",
            "B101": "Assertion used for validation",
            "B324": "Review hash use",
        }.get(
            rule,
            "Dependency advisory"
            if core.policy_tool(row.scanner) == "pip-audit"
            else "Review diagnostic",
        ),
        severity=row.severity,
        component=f"{component} · line {row.line}",
        impact=guidance["impact"],
        action=guidance["remediation"],
        verify=guidance["verification"],
        example=EXAMPLES.get(rule),
        docs=DOCUMENTATION[row.scanner],
        change=change,
    )


def gaps(scan):
    checks = {core.policy_tool(x.scanner): x for x in scan.executions}
    for tool, category in core.TOOLS.items():
        run = checks.get(tool)
        if run and complete(run):
            continue
        cov = run.coverage if run else None
        detail = (
            f"{cov.state} · {cov.analysed} of {cov.eligible} {cov.units} checked."
            if cov
            else "No measured coverage."
        )
        if tool == "pip-audit" and scan.selection and scan.selection.inventory:
            inv = scan.selection.inventory
            detail += f" Inventory recorded {inv['manifests']} manifests and {inv['pins']} exact pins. Inventory alone cannot establish advisory coverage."
        action = {
            "Ruff": "Check Python file selection and parse errors. Repeat the same profile when inputs are readable.",
            "Bandit": "Obtain a separate approved security review of this revision. Imported code is outside bundled Bandit coverage."
            if scan.branch != "fixture"
            else "Review the bundled security scanner status and repeat the fixture after recovery.",
            "pip-audit": "Confirm the dependency scope and obtain an approved advisory review for this revision. Never install target dependencies.",
        }[tool]
        scanner = run.scanner if run else tool
        yield Task(
            reference="C-" + tool,
            priority="Gap",
            done=False,
            component=category,
            scanner=scanner,
            execution=run.id if run else None,
            impact=detail,
            action=action,
            verify="Require complete measured coverage for this category before relying on a new assessment.",
            docs=DOCUMENTATION[scanner],
        )


def ready(scan):
    if not scan.finished or not scan.release:
        raise HTTPException(409, "Wait for a recorded release assessment.")


def build(db, scan):
    ready(scan)
    prior, changes = comparison.between(db, scan)
    tasks = [finding_task(f, changes.get(f.id, "Uncompared")) for f in scan.findings]
    tasks.sort(
        key=lambda t: (
            t.priority,
            {"Critical": 0, "High": 1, "Medium": 2}.get(t.severity, 3),
            t.finding,
        )
    )
    missing = list(gaps(scan))
    blockers = sum(task.priority == "P0" for task in tasks)
    tasks[blockers:blockers] = missing
    checked = set(
        db.scalars(
            select(TaskReview.reference).where(
                TaskReview.scan_id == scan.id, TaskReview.done.is_(True)
            )
        )
    )
    for task in tasks:
        task.done = task.reference in checked
    decision = scan.release.status
    explanation = REASONS[decision]
    if blockers:
        counts = {
            tool: sum(t.scanner == tool for t in tasks[:blockers]) for tool in DOCUMENTATION
        }
        breakdown = ", ".join(
            f"{tool} ({count})" for tool, count in counts.items() if count
        )
        explanation = (
            "Hold release. " if decision == "BLOCKED" else explanation + " "
        ) + f"Review blocking findings from {breakdown}."
    if missing:
        explanation += (
            " Missing checks include "
            + ", ".join(t.component.lower() for t in missing)
            + "."
        )
    summary = f"{len(scan.findings)} findings · {blockers} blocking · {len(core.TOOLS) - len(missing)} of {len(core.TOOLS)} categories covered"
    syntax = {
        f.path
        for f in scan.findings
        if f.scanner == "Ruff" and f.rule in {"invalid-syntax", "syntax"}
    }
    if syntax:
        explanation += f" Python syntax errors affected {len(syntax)} file(s). Findings from readable code still apply."
    if missing:
        explanation += " Incomplete categories are not scored. Zero blockers cannot clear missing checks."
    next_step = (
        "Fix the first syntax error in each affected file. Repeat the same profile."
        if syntax
        else tasks[0].action
        if tasks
        else "Review the selected scope and save the release report."
    )
    uncertainty = "Manual review does not resolve scanner evidence. Compare a subsequent scan with matching coverage, version and profile. A missing fingerprint alone cannot prove a fix."
    return Report(
        scan=scan.id,
        assessment=scan.release.id,
        sha=scan.sha,
        profile=scan.selection.profile if scan.selection else "unrecorded",
        decision=decision,
        summary=summary,
        explanation=explanation,
        next_step=next_step,
        uncertainty=uncertainty,
        tasks=tasks,
        comparison=prior,
    )


def update(db, scan, body):
    ready(scan)
    if db.info.get("uid"):
        identity.member(db, scan=True)
    if body.reference.startswith("F-"):
        found = any(f.id == int(body.reference[2:]) for f in scan.findings)
    else:
        found = any(g.reference == body.reference for g in gaps(scan))
    if not found:
        raise HTTPException(404, "Task not found for this assessment.")
    if core.DEMO and (
        not writes.allow()
        or (db.info.get("uid") and not demo.allowance(db.info["uid"], "review-task", 30))
    ):
        raise HTTPException(429, "Review update limit reached. Retry in a minute.")
    record = db.get(TaskReview, (scan.id, body.reference))
    if not record:
        record = TaskReview(scan_id=scan.id, reference=body.reference)
        db.add(record)
    record.done = body.done
    db.commit()
    return body
