"""Workspace and administrative operations, independent of editable Auth metadata."""

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from sqlalchemy import func, select

from . import access
from .identity import administrator, member
from .models import Account, Audit, Policy, Repository, Scan
from .services.jobs import lock


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Profile(Change):
    name: str = Field(min_length=1, max_length=60, pattern=r"^[\p{L}\p{N} ._'-]+$")


class Permission(Change):
    approved: StrictBool
    admin: StrictBool


class Rule(Change):
    slug: str = Field(max_length=140)
    enabled: StrictBool


def view(user):
    return dict(
        uid=user.uid, name=user.name, admin=administrator(user), approved=user.approved
    )


def workspace(db):
    user = member(db)
    return dict(**view(user), repositories=access.names(db) if user.approved else [])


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
    return dict(
        users=[
            dict(**view(u), scans=usage.get("u:" + u.uid, 0))
            for u in db.scalars(select(Account).order_by(Account.created.desc()))
        ],
        repositories=access.names(db),
        states=states,
    )


def permission(db, uid, body):
    with lock:
        db.expire_all()
        actor = member(db, admin=True)
        target = db.get(Account, uid)
        if not target:
            raise HTTPException(404, "Account not found.")
        if body.admin != administrator(target) and (
            actor.uid == uid or not bootstrap(actor) or bootstrap(target)
        ):
            raise HTTPException(
                403, "Only the designated administrator can change another account's role."
            )
        target.approved = body.approved
        if not bootstrap(target):
            target.admin = body.admin
        db.add(
            Audit(
                actor=actor.uid,
                target=uid,
                action=f"approved={body.approved},admin={body.admin}",
            )
        )
        db.commit()
        return view(target)


def bootstrap(user):
    import os

    return user.uid == os.getenv("DEVGUARD_ADMIN_UUID")


def policy(db, body):
    with lock:
        db.expire_all()
        actor = member(db, admin=True)
        slug = body.slug
        if (
            not slug
            or slug.strip() != slug
            or "," in slug
            or slug not in access.configured(slug)
        ):
            raise HTTPException(422, "Enter a canonical owner/repository name.")
        current = access.approved(slug, db)
        if body.enabled and not current and len(access.names(db)) >= 12:
            raise HTTPException(409, "Repository policy is at capacity.")
        row = db.scalar(select(Policy).where(func.lower(Policy.slug) == slug.lower()))
        if not row:
            if not current and not body.enabled:
                raise HTTPException(404, "Unknown repository.")
            row = Policy(slug=current or slug)
            db.add(row)
        row.enabled = body.enabled
        db.add(Audit(actor=actor.uid, target=row.slug, action=f"enabled={body.enabled}"))
        db.commit()
        return dict(repositories=access.names(db))
