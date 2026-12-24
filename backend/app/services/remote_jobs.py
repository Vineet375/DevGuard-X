"""One owner-operated lane. Serialise local producers and lock leases in PostgreSQL."""

import hashlib
import hmac
import json
import re
import secrets
from datetime import UTC, datetime, timedelta
from importlib.metadata import version
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from .. import access, core, identity
from ..models import (
    Account,
    Coverage,
    RemoteJob,
    Repository,
    Scan,
    ScannerExecution,
    Session,
    now,
)
from ..scanners import item
from . import jobs
from . import remote_protocol as wire
from .policy import assess
from .profiles import CONFIG

STEPS = {
    "prepare": ("Claimed", "Preparing"),
    "download": ("Preparing", "Downloading"),
    "analyze": ("Downloading", "Analyzing"),
    "assess": ("Analyzing", "Assessing"),
    "finish": ("Assessing", "Partially completed"),
}
ACTIONS = {"claim", "fail", *STEPS}
PILOT = "pallets/markupsafe"
ENVIRONMENT = "Independent worker · GitHub Actions · offline Linux container"


def enabled():
    return bool(core.DEMO and core.RENDER and core.REVISION)


def deadline(minutes):
    return (datetime.now(UTC) + timedelta(minutes=minutes)).isoformat()


def binding(scan):
    return dict(
        slug=scan.slug,
        branch=scan.branch,
        sha=scan.sha,
        github_id=scan.trace.github_id,
        profile=scan.selection.profile,
        config=scan.selection.config,
    )


def enqueue(db, scan, repo, previous):
    identity.member(db, admin=True, scan=True)
    if (
        not enabled()
        or repo.slug.lower() != PILOT
        or not scan.trace.github_id
        or not re.fullmatch("[0-9a-f]{40}", scan.sha)
    ):
        raise HTTPException(
            403,
            "Independent execution requires an approved MarkupSafe snapshot on the hosted service.",
        )
    if db.scalar(select(RemoteJob.job).where(RemoteJob.completed.is_(None))):
        raise HTTPException(409, "Independent queue occupied. Wait for the active job.")
    attempt = 1
    if previous and previous.remote and previous.remote.failure:
        if previous.remote.attempt >= 2 or db.scalar(
            select(Scan.id).where(Scan.repo_id == repo.id, Scan.id > previous.id)
        ):
            raise HTTPException(409, "Only the latest failed job can be retried once.")
        attempt = 2
    scan.remote = RemoteJob(
        job=uuid4().hex,
        workspace=db.info["visitor"],
        binding=binding(scan),
        revision=core.REVISION,
        expires=deadline(15),
        attempt=attempt,
        scanner_version=version("ruff"),
    )
    scan.trace.environment = ENVIRONMENT + " · " + core.REVISION[:12]


def permitted(db, job, scan):
    user = db.get(Account, job.workspace[2:])
    repo = db.get(Repository, scan.repo_id)
    return bool(
        enabled()
        and job.workspace.startswith("u:")
        and user
        and user.approved
        and not identity.suspended(user)
        and identity.administrator(user)
        and repo
        and repo.visitor == job.workspace
        and repo.slug == scan.slug
        and repo.slug.lower() == PILOT
        and not repo.demo
        and repo.url == "https://github.com/" + repo.slug
        and access.approved(repo.slug, db)
        and repo.info
        and repo.info.details["github_id"] == scan.trace.github_id
        and binding(scan) == job.binding
        and scan.selection.config == CONFIG
        and job.scanner_version == version("ruff")
    )


def close(job, scan, reason=None, state="Failed"):
    if reason:
        jobs.fail(scan, "Independent execution stopped. " + reason + ".", state)
    else:
        jobs.transition(scan, state)
        scan.finished = now()
    job.completed = scan.finished
    job.failure = reason
    job.grant_hash = None
    job.manifest = None


def active():
    return select(RemoteJob).where(RemoteJob.completed.is_(None)).with_for_update()


def revoke(db, *, workspace=None, slug=None):
    for job in db.scalars(active()):
        if job.workspace == workspace or job.binding["slug"].lower() == slug:
            close(job, db.get(Scan, job.scan_id), "Approval withdrawn", "Cancelled")


def valid(db, job, scan):
    if job.revision != core.REVISION or job.expires <= now():
        reason = (
            "Deployment changed"
            if job.revision != core.REVISION
            else "Lease expired"
            if job.claimed
            else "Dispatch window expired"
        )
        close(job, scan, reason, "Interrupted")
    elif not permitted(db, job, scan):
        close(job, scan, "Approval or snapshot changed", "Cancelled")
    else:
        return True
    return False


def sweep():
    with jobs.lock, Session.begin() as db:
        for job in db.scalars(active()):
            valid(db, job, db.get(Scan, job.scan_id))


def cancel(db, scan):
    identity.member(db, admin=True)
    job = db.scalar(
        active().where(
            RemoteJob.scan_id == scan.id, RemoteJob.workspace == db.info["visitor"]
        )
    )
    if not job or scan.finished:
        raise HTTPException(409, "Independent job no longer active.")
    close(job, scan, "Cancelled by administrator", "Cancelled")
    db.commit()
    return scan


def overview(db):
    states = dict(
        db.execute(
            select(Scan.status, func.count()).join(RemoteJob).group_by(Scan.status)
        ).all()
    )
    failures = db.scalars(
        select(RemoteJob)
        .where(RemoteJob.failure.is_not(None))
        .order_by(RemoteJob.completed.desc())
        .limit(5)
    )
    return dict(
        pending=states.get("Queued", 0),
        active=sum(states.get(s, 0) for s in jobs.ACTIVE if s != "Queued"),
        completed=states.get("Completed", 0) + states.get("Partially completed", 0),
        failed=states.get("Failed", 0) + states.get("Interrupted", 0),
        cancelled=states.get("Cancelled", 0),
        expired=db.scalar(
            select(func.count())
            .select_from(RemoteJob)
            .where(RemoteJob.failure == "Lease expired")
        ),
        recent=[dict(at=j.completed, reason=j.failure) for j in failures],
        enabled=enabled(),
    )


def ingest(scan, job, report):
    names, excluded, discovery = wire.validate(
        report, job.manifest, scan.selection.profile, job.scanner_version
    )
    rows = []
    for finding in report["findings"]:
        rule = finding["rule"]
        title = {
            "F401": "Unused import",
            "F821": "Undefined name",
            "invalid-syntax": "Invalid syntax",
        }.get(rule, "Ruff " + rule)
        row = item(
            "Ruff",
            names[finding["index"]],
            finding["line"],
            rule,
            title,
            "Review this diagnostic at the selected revision.",
            finding["severity"],
            f"{rule} on line {finding['line']}",
            "https://docs.astral.sh/ruff/rules/",
        )
        row.repo_id = scan.repo_id
        rows.append(row)
    analysed = report["analysed"]
    complete = analysed == len(names)
    coverage = Coverage(
        state="Complete" if complete else "Partial",
        units="files",
        eligible=len(names),
        analysed=analysed,
        skipped=len(names) - analysed,
        findings=len(rows),
        scope=hashlib.sha256(json.dumps(["v1", "Ruff", names]).encode()).hexdigest(),
    )
    runs = [
        ScannerExecution(
            scanner="Ruff",
            version=job.scanner_version,
            status="Completed" if complete else "Incomplete",
            detail=f"{len(rows)} diagnostics"
            if complete
            else "Syntax errors limited lint coverage.",
            seconds=report["seconds"],
            coverage=coverage,
        )
    ]
    inventory = report["inventory"]
    for tool, units, count, reason in [
        ("Bandit", "files", len(names), "Security checks are limited to bundled examples."),
        (
            "pip-audit",
            "pins",
            inventory["pins"],
            "Inventory only. Third-party repositories receive no advisory lookup.",
        ),
    ]:
        runs.append(
            ScannerExecution(
                scanner=tool,
                version="not run",
                seconds=0,
                status="Incomplete",
                detail=reason,
                coverage=Coverage(
                    state="Unsupported",
                    units=units,
                    eligible=count,
                    analysed=0,
                    skipped=count,
                    findings=0,
                    scope="unsupported",
                ),
            )
        )
    scan.trace.discovery = discovery
    scan.selection.inventory = inventory
    scan.selection.excluded = excluded
    scan.files = len(names)
    scan.executions = runs
    scan.findings = rows
    scan.release = assess(runs, rows)
    job.digest = hashlib.sha256(
        json.dumps(report, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def exchange(db, run, action, data):
    if action == "claim":
        wire.fields(data, "")
        if db.scalar(select(RemoteJob.job).where(RemoteJob.run == run)):
            return None
        job = db.scalar(
            active().where(RemoteJob.run.is_(None)).order_by(RemoteJob.scan_id).limit(1)
        )
        if not job:
            return None
        scan = db.get(Scan, job.scan_id)
        if scan.status != "Queued" or scan.finished or not valid(db, job, scan):
            return None
        grant = secrets.token_hex(32)
        job.run = run
        job.claimed = now()
        job.grant_hash = hashlib.sha256(grant.encode()).hexdigest()
        job.expires = deadline(5)
        jobs.transition(scan, "Claimed")
        return dict(
            job=job.job, grant=grant, binding=job.binding, version=job.scanner_version
        )
    wire.fields(
        data,
        "job grant binding"
        + {"analyze": " manifest", "finish": " report", "fail": " reason"}.get(action, ""),
    )
    wire.require(
        re.fullmatch("[0-9a-f]{32}", data["job"])
        and re.fullmatch("[0-9a-f]{64}", data["grant"])
    )
    job = db.scalar(active().where(RemoteJob.job == data["job"], RemoteJob.run == run))
    if (
        not job
        or not job.grant_hash
        or not hmac.compare_digest(
            job.grant_hash, hashlib.sha256(data["grant"].encode()).hexdigest()
        )
        or job.binding != data["binding"]
    ):
        return None
    scan = db.get(Scan, job.scan_id)
    if scan.finished or not valid(db, job, scan):
        return None
    if action == "fail":
        wire.require(
            data["reason"]
            in {
                "Preparation failed",
                "Download failed",
                "Analysis failed",
                "Report rejected",
            }
        )
        close(job, scan, data["reason"])
    else:
        expected, state = STEPS[action]
        if scan.status != expected:
            return None
        if action == "analyze":
            wire.scope(data["manifest"], scan.selection.profile)
            job.manifest = data["manifest"]
        if action == "finish":
            ingest(scan, job, data["report"])
            close(job, scan, state=state)
        else:
            jobs.transition(scan, state)
    return {"accepted": True}


def handle(run, action, raw):
    try:
        data = wire.decode(raw)
        with jobs.lock, Session.begin() as db:
            result = exchange(db, run, action, data)
    except (ValueError, KeyError, TypeError, RecursionError, OverflowError):
        raise HTTPException(422, "Invalid worker data.") from None
    except IntegrityError:
        result = None
    if result is None:
        raise HTTPException(409, "Job unavailable.")
    return result
