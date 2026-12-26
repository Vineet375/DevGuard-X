"""Workspace and administrative operations, independent of editable Auth metadata."""

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from sqlalchemy import func, select

from . import access, demo
from .identity import administrator, member
from .models import (
    Account,
    Audit,
    Policy,
    Repository,
    RepositoryRequest,
    Restriction,
    Scan,
    now,
)
from .services import remote_jobs, snapshots
from .services.jobs import lock


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Profile(Change):
    name: str = Field(min_length=1, max_length=60, pattern=r"^[\p{L}\p{N} ._'-]+$")


class Permission(Change):
    approved: StrictBool
    admin: StrictBool
    suspended: StrictBool = False


class ImportSetting(Change):
    enabled: StrictBool


def set_imports(db, body):
    with lock:
        db.expire_all()
        actor = member(db, admin=True)
        state = "on" if body.enabled else "off"
        db.add(
            Audit(
                actor=actor.uid,
                target=access.IMPORT_SETTING,
                action="public-imports:" + state,
            )
        )
        db.commit()
        return dict(public_imports=body.enabled)


class Rule(Change):
    slug: str = Field(max_length=140)
    enabled: StrictBool


def view(user):
    return dict(
        uid=user.uid,
        name=user.name,
        admin=administrator(user),
        approved=user.approved,
        designated=bootstrap(user),
        status="approved"
        if user.approved
        else user.restriction.status
        if user.restriction
        else "pending",
    )


def workspace(db):
    user = member(db)
    return dict(
        **view(user),
        email=db.info["email"],
        verified=True,
        requests=requests_for(db) if user.approved else [],
        public_imports=access.imports_open(db),
        repositories=access.names(db) if user.approved else [],
    )


def update(db, body):
    user = member(db)
    if not body.name.strip():
        raise HTTPException(422, "Enter a display name.")
    user.name = body.name.strip()
    db.commit()
    return workspace(db)


def overview(db):
    member(db, admin=True)
    usage = dict(
        db.execute(
            select(Repository.visitor, func.count(Scan.id))
            .join(Scan, Scan.repo_id == Repository.id)
            .where(Repository.visitor.like("u:%"))
            .group_by(Repository.visitor)
        ).all()
    )
    states = dict(db.execute(select(Scan.status, func.count()).group_by(Scan.status)).all())
    events = db.scalars(select(Audit).order_by(Audit.id.desc()).limit(25))
    provisioned = set(
        db.scalars(select(Audit.target).where(Audit.action == "verified-workspace"))
    )
    return dict(
        public_imports=access.imports_open(db),
        audit=[dict(at=e.created, action=e.action) for e in events],
        blocked=list(db.scalars(select(Policy.slug).where(Policy.enabled.is_(False)))),
        users=[
            dict(
                **view(u), automatic=u.uid in provisioned, scans=usage.get("u:" + u.uid, 0)
            )
            for u in db.scalars(select(Account).order_by(Account.created.desc()))
        ],
        repositories=access.names(db),
        states=states,
        independent=remote_jobs.overview(db),
        requests=requests_for(db, review=True),
    )


def permission(db, uid, body):
    with lock:
        db.expire_all()
        actor = member(db, admin=True)
        target = db.get(Account, uid)
        if not target:
            raise HTTPException(404, "Account not found.")
        if bootstrap(target) or actor.uid == uid:
            raise HTTPException(
                403, "Cannot edit your own or the designated administrator's access."
            )
        if administrator(target) and not bootstrap(actor):
            raise HTTPException(
                403, "Only the designated administrator can manage administrators."
            )
        if body.admin != administrator(target) and not bootstrap(actor):
            raise HTTPException(
                403, "Only the designated administrator can change another account's role."
            )
        if body.suspended and (body.approved or body.admin):
            raise HTTPException(
                422, "Remove administrator and scan access before suspension."
            )
        if body.approved:
            if target.restriction:
                db.delete(target.restriction)
                target.restriction = None
        elif body.suspended or target.approved or target.restriction:
            if not target.restriction:
                target.restriction = Restriction()
            target.restriction.status = "suspended" if body.suspended else "revoked"
        target.approved = body.approved
        target.admin = body.admin
        if not body.approved or not body.admin:
            remote_jobs.revoke(db, workspace="u:" + uid)
        db.add(
            Audit(
                actor=actor.uid,
                target=uid,
                action=f"approved={body.approved},admin={body.admin},suspended={body.suspended}",
            )
        )
        db.commit()
        return view(target)


def bootstrap(user):
    import os

    return user.uid == os.getenv("DEVGUARD_ADMIN_UUID")


def verify_public(db, actor, slug):
    if not demo.allowance(actor.uid, "review", 5):
        raise HTTPException(429, "Review limit reached. Retry in a minute.")
    db.rollback()
    try:
        snapshots.github_head(slug)
    except snapshots.Invalid as exc:
        raise HTTPException(422, str(exc)) from None
    except Exception:
        raise HTTPException(502, "GitHub verification unavailable.") from None


def policy(db, body):
    actor = member(db, admin=True)
    slug = body.slug
    if (
        not slug
        or slug.strip() != slug
        or "," in slug
        or slug not in access.configured(slug)
    ):
        raise HTTPException(422, "Enter a canonical owner/repository name.")
    if body.enabled:
        verify_public(db, actor, slug)
    with lock:
        db.expire_all()
        actor = member(db, admin=True)
        apply_rule(db, actor, slug, body.enabled)
        db.commit()
        return dict(repositories=access.names(db))


def apply_rule(db, actor, slug, enabled):
    current = access.approved(slug, db)
    if enabled and not current and len(access.names(db)) >= 12:
        raise HTTPException(409, "Repository policy is at capacity.")
    row = db.scalar(select(Policy).where(func.lower(Policy.slug) == slug.lower()))
    if not row:
        row = Policy(slug=current or slug)
        db.add(row)
    row.enabled = enabled
    if not enabled:
        remote_jobs.revoke(db, slug=slug.lower())
    db.add(Audit(actor=actor.uid, target=row.slug, action=f"enabled={enabled}"))

    if enabled:
        for pending in db.scalars(
            select(RepositoryRequest).where(
                func.lower(RepositoryRequest.slug) == slug.lower(),
                RepositoryRequest.status == "Pending",
            )
        ):
            finish(db, actor, pending, "Approved")


class Proposal(Change):
    url: str = Field(max_length=200)


class Decision(Change):
    approve: StrictBool


def requests_for(db, review=False):
    query = select(RepositoryRequest)
    if review:
        query = query.where(RepositoryRequest.status == "Pending")
    else:
        query = query.where(RepositoryRequest.uid == db.info["uid"])
    return [
        dict(
            id=r.id,
            slug=r.slug,
            status=r.status,
            created=r.created,
            decided=r.decided,
            **({"uid": r.uid} if review else {}),
        )
        for r in db.scalars(query.order_by(RepositoryRequest.id.desc()))
    ]


def eligibility(db, body):
    user = member(db, scan=True)
    if not demo.allowance(user.uid, "eligibility", 12):
        raise HTTPException(429, "Rate limit reached. Retry in a minute.")
    try:
        slug = snapshots.parse_url(body.url)
    except snapshots.Invalid as exc:
        raise HTTPException(422, str(exc)) from None
    mode = access.import_mode(db, slug)
    if mode in ("Repository blocked", "Public imports disabled"):
        return dict(status=mode)
    existing = db.scalar(
        demo.visible(db, Repository).where(func.lower(Repository.slug) == slug.lower())
    )
    return dict(
        status="Already imported" if existing else mode,
        slug=access.approved(slug, db) or slug,
        repository=existing.id if existing else None,
    )


def propose(db, body):
    with lock:
        db.expire_all()
        user = member(db, scan=True)
        try:
            slug = snapshots.parse_url(body.url)
        except snapshots.Invalid as exc:
            raise HTTPException(422, str(exc)) from None
        if access.approved(slug, db):
            raise HTTPException(409, "Already approved. Import the repository instead.")
        history = requests_for(db)
        pending = [r for r in history if r["status"] == "Pending"]
        if any(r["slug"].lower() == slug.lower() for r in pending):
            raise HTTPException(409, "Request already pending.")
        if (
            len(pending) >= 3
            or len(history) >= 50
            or not demo.allowance(user.uid, "request", 3)
        ):
            raise HTTPException(
                429,
                "Request limit reached. Up to three pending, three per minute and fifty total.",
            )
        db.add(RepositoryRequest(slug=slug, uid=user.uid))
        db.commit()
        return requests_for(db)


def finish(db, actor, row, status):
    row.status = status
    row.decided = now()
    db.add(
        Audit(
            actor=actor.uid, target=row.slug, action=f"request={row.id},decision={status}"
        )
    )


def pending_request(db, id):
    row = db.get(RepositoryRequest, id)
    if not row or row.status != "Pending":
        raise HTTPException(409, "Request unavailable or already reviewed.")
    return row


def decide(db, id, body):
    actor = member(db, admin=True)
    slug = pending_request(db, id).slug
    if body.approve:
        verify_public(db, actor, slug)
    with lock:
        db.expire_all()
        actor = member(db, admin=True)
        row = pending_request(db, id)
        if row.slug != slug:
            raise HTTPException(409, "Request changed.")
        if body.approve:
            apply_rule(db, actor, slug, True)
        else:
            finish(db, actor, row, "Rejected")
        db.commit()
        return dict(status=row.status)
