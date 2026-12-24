from collections import Counter
from contextlib import nullcontext
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from . import access, accounts, core, demo, identity
from . import schemas as s
from .models import (
    Finding,
    Repository,
    RepositoryInfo,
    RunTrace,
    Scan,
    Selection,
    Session,
    now,
)
from .services import jobs, remote_jobs
from .services import snapshots as source
from .services.explain import explain
from .services.policy import PENALTIES, WEIGHTS, complete
from .services.profiles import CONFIG, Profile

router = APIRouter(prefix="/api")


def session(request: Request):
    with Session() as db:
        if core.DEMO:
            identity.identify(request, db)
        yield db


DB = Annotated[Session, Depends(session)]


def get(db, model, id):
    obj = db.scalar(demo.visible(db, model).where(model.id == id))
    if not obj:
        raise HTTPException(404, "Record not found.")
    return obj


def repo_view(db, repo):
    dto = s.Repo.model_validate(repo)
    latest = db.scalar(
        select(Scan).where(Scan.repo_id == repo.id).order_by(Scan.id.desc()).limit(1)
    )
    if latest:
        dto.latest = s.Summary.model_validate(latest)
    return dto


@router.get("/health")
def health():
    with Session() as db:
        try:
            db.execute(select(1))
        except Exception:
            raise HTTPException(503, "Database unavailable.") from None
    return dict(
        status="ok",
        accounts=bool(identity.publishable()),
        profiles=True,
        independent=remote_jobs.enabled(),
        revision=core.REVISION,
        mode=core.MODE,
        ai=core.AI,
        weights=WEIGHTS,
        penalties=PENALTIES,
    )


@router.get("/auth/config")
def config():
    key = identity.publishable()
    if not key:
        raise HTTPException(503, "Account access has not been configured.")
    return dict(url=identity.PROJECT_URL, key=key)


@router.get("/account")
def account(db: DB):
    return accounts.workspace(db)


@router.post("/account")
def profile(body: accounts.Profile, db: DB):
    return accounts.update(db, body)


@router.get("/admin")
def administration(db: DB):
    return accounts.overview(db)


@router.post("/admin/accounts/{uid}")
def permission(uid: str, body: accounts.Permission, db: DB):
    return accounts.permission(db, uid, body)


@router.post("/admin/policy")
def policy(body: accounts.Rule, db: DB):
    return accounts.policy(db, body)


@router.get("/admin/github-quota")
def github_quota(db: DB):
    actor = identity.member(db, admin=True)
    if not demo.allowance(actor.uid, "quota", 2):
        raise HTTPException(429, "Check again in a minute.")
    db.rollback()
    try:
        return source.quota()
    except Exception:
        raise HTTPException(503, "GitHub quota information unavailable.") from None


@router.post("/repository-requests", status_code=201)
def propose(body: accounts.Proposal, db: DB):
    return accounts.propose(db, body)


@router.post("/admin/requests/{id}")
def review(id: int, body: accounts.Decision, db: DB):
    return accounts.decide(db, id, body)


@router.post("/repositories", status_code=201)
def create(body: s.Import, db: DB) -> s.Repo:
    # Keep demo expiry and capacity checks atomic with respect to starting a scan.
    with jobs.lock if core.DEMO and not db.info.get("uid") else nullcontext():
        return import_repository(body, db)


def import_repository(body: s.Import, db: Session) -> s.Repo:
    if db.info.get("uid"):
        identity.member(db, scan=True)
        if not body.url or body.demo:
            raise HTTPException(403, "Use an approved public GitHub URL.")
    elif core.DEMO:
        if body.url is not None or not body.demo:
            raise HTTPException(403, "Public demo accepts only bundled examples.")
        demo.prepare_import(db)
    if (body.url is None) == (body.demo is None):
        raise HTTPException(422, "Provide one GitHub URL or one synthetic example.")
    try:
        slug = "synthetic/" + body.demo if body.demo else source.parse_url(body.url)
        if db.info.get("uid"):
            slug = access.approved(slug, db)
            if not slug:
                raise HTTPException(403, "Choose a repository from the approved list.")
            if not demo.allowance(db.info["uid"], "import", 3):
                raise HTTPException(429, "Import limit reached. Retry in a minute.")
        if db.scalar(
            demo.visible(db, Repository).where(func.lower(Repository.slug) == slug.lower())
        ):
            raise HTTPException(409, "This repository is already imported.")
        if body.demo:
            branch, sha = "fixture", source.digest(source.fixture(body.demo))
        else:
            db.rollback()
            branch, sha, details = source.github_head(slug)
    except source.MetadataLimit as exc:
        raise HTTPException(503, str(exc)) from None
    except source.Invalid as exc:
        raise HTTPException(422, str(exc)) from None
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            502, "Unable to retrieve GitHub metadata. Check network and access."
        ) from None
    if db.info.get("uid"):
        identity.member(db, scan=True)
        if not access.approved(slug, db):
            raise HTTPException(403, "Approval changed.")
    owner, name = slug.split("/")
    repo = Repository(
        slug=slug,
        name=name,
        owner=owner,
        url=None if body.demo else "https://github.com/" + slug,
        info=None if body.demo else RepositoryInfo(details=details),
        demo=body.demo,
        branch=branch,
        sha=sha,
    )
    if core.DEMO:
        repo.visitor = db.info["visitor"]
    db.add(repo)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "Already imported.") from None
    return repo_view(db, repo)


@router.get("/repositories")
def repositories(db: DB) -> list[s.Repo]:
    return [
        repo_view(db, r)
        for r in db.scalars(demo.visible(db, Repository).order_by(Repository.id.desc()))
    ]


@router.get("/repositories/{id}")
def repository(id: int, db: DB) -> s.Repo:
    return repo_view(db, get(db, Repository, id))


def check_idle(db, id):
    if db.scalar(select(Scan.id).where(Scan.repo_id == id, Scan.status.in_(jobs.ACTIVE))):
        raise HTTPException(409, "A scan is already active for this repository.")


@router.delete("/repositories/{id}", status_code=204)
def delete(id: int, db: DB):
    if core.DEMO:
        raise HTTPException(403, "Deletion is disabled in the public demo.")
    with jobs.lock:
        check_idle(db, id)
        db.delete(get(db, Repository, id))
        db.commit()


@router.post("/repositories/{id}/scans", status_code=202)
def start(
    id: int,
    db: DB,
    revision: s.Revision | None = None,
    repeat: int | None = None,
    profile: Profile | None = None,
    independent: bool = False,
) -> s.Summary:
    repo = get(db, Repository, id)
    check_idle(db, id)
    if independent:
        identity.member(db, admin=True, scan=True)
        if not remote_jobs.enabled() or repo.slug.lower() != remote_jobs.PILOT:
            raise HTTPException(403, "Independent scanning unavailable.")
    saved = bool(revision and revision.saved)
    if revision and not saved and revision.branch is None and revision.commit is None:
        revision = None
    if revision and (repeat is not None or repo.demo):
        raise HTTPException(422, "Fixtures and repeats have a fixed revision.")
    if (repeat is not None and profile is not None) or (
        repo.demo and profile not in {None, "full"}
    ):
        raise HTTPException(
            422, "Repeat preserves its original profile. Bundled scans use full coverage."
        )
    if db.info.get("uid"):
        identity.member(db, scan=True)
    if db.info.get("uid") and not demo.allowance(db.info["uid"], "scan", 2):
        raise HTTPException(429, "Account scan limit reached. Retry in a minute.")
    head = None
    if repeat is None and not repo.demo and not saved:
        slug = repo.slug
        db.rollback()
        try:
            head = (
                source.github_head(slug, revision) if revision else source.github_head(slug)
            )
        except source.MetadataLimit as exc:
            raise HTTPException(503, str(exc)) from None
        except source.Invalid as exc:
            raise HTTPException(422, str(exc)) from None
        except Exception:
            raise HTTPException(
                502, "Could not refresh HEAD. Try repeating an existing scan."
            ) from None
    else:
        db.rollback()
    with jobs.lock:
        repo = get(db, Repository, id)
        check_idle(db, id)
        if core.DEMO:
            demo.budget_scan(db, repo)
        old = None
        github_id = None
        if repeat is not None:
            old = get(db, Scan, repeat)
            if old.repo_id != id:
                raise HTTPException(422, "Scan belongs to a different repository.")
            if independent and not old.remote:
                raise HTTPException(422, "Repeat preserves its worker.")
            independent = bool(old.remote)
            github_id = old.trace.github_id if old.trace else None
            branch, sha = old.branch, old.sha
            profile = old.selection.profile if old.selection else "full"
        elif saved:
            if (revision.branch, revision.commit) != (repo.branch, repo.sha):
                raise HTTPException(409, "Saved snapshot changed. Refresh the repository.")
            branch, sha = repo.branch, repo.sha
            github_id = repo.info.details["github_id"] if repo.info else None
        elif repo.demo:
            branch, sha = repo.branch, repo.sha
        else:
            if not head or repo.slug != slug:
                raise HTTPException(409, "Repository changed. Refresh and retry.")
            branch, sha, details = head
            github_id = details["github_id"]
            if repo.info and repo.info.details["github_id"] != github_id:
                raise HTTPException(409, "GitHub repository identity changed.")
            if not repo.info:
                repo.info = RepositoryInfo()
            repo.info.details = details
            repo.branch, repo.sha = branch, sha
        if db.scalar(
            select(func.count(Scan.id)).where(Scan.status.in_(jobs.ACTIVE))
        ) >= 4 or (not independent and not jobs.slots.acquire(False)):
            raise HTTPException(429, "Scan queue full. Retry later.")
        try:
            queued = now()
            scan = Scan(
                started=queued,
                trace=RunTrace(
                    github_id=github_id,
                    environment=jobs.environment(),
                    events=[dict(state="Queued", at=queued)],
                ),
                repo_id=id,
                slug=repo.slug,
                branch=branch,
                sha=sha,
                selection=Selection(profile=profile or "full", config=CONFIG),
            )
            if independent:
                remote_jobs.enqueue(db, scan, repo, old)
            db.add(scan)
            db.commit()
            dto = s.Summary.model_validate(scan)
            if independent:
                return dto
            try:
                jobs.worker.submit(jobs.process, scan.id)
            except RuntimeError:
                jobs.fail(scan, "Worker unavailable.")
                db.commit()
                raise HTTPException(503, "Scan dispatch failed.") from None
            return dto
        except Exception:
            if not independent:
                jobs.slots.release()
            raise


@router.post("/scans/{id}/cancel")
def cancel(id: int, db: DB) -> s.Result:
    with jobs.lock:
        db.expire_all()
        return remote_jobs.cancel(db, get(db, Scan, id))


@router.get("/scans")
def history(
    db: DB,
    repo_id: int | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
) -> list[s.Summary]:
    query = (
        demo.visible(db, Scan)
        .options(selectinload(Scan.release))
        .order_by(Scan.id.desc())
        .offset(offset)
        .limit(limit)
    )
    if repo_id is not None:
        query = query.where(Scan.repo_id == repo_id)
    return list(db.scalars(query))


@router.get("/scans/{id}")
def result(id: int, db: DB) -> s.Result:
    return get(db, Scan, id)


@router.get("/scans/{id}/release")
def assessment(id: int, db: DB) -> s.Assessment:
    release = get(db, Scan, id).release
    if not release:
        raise HTTPException(409, "Assessment pending.")
    return release


@router.get("/scans/{id}/findings")
def findings(id: int, db: DB) -> list[s.Issue]:
    return get(db, Scan, id).findings


@router.get("/findings/{id}")
def finding(id: int, db: DB) -> s.Issue:
    return get(db, Finding, id)


@router.post("/findings/{id}/explanation")
def guidance(id: int, db: DB, generate: bool = False):
    if generate and core.DEMO:
        raise HTTPException(403, "External AI is disabled in the public demo.")
    return explain(get(db, Finding, id), generate)


@router.get("/dashboard")
def dashboard(db: DB):
    repos = repositories(db)
    latest = [repo.latest for repo in repos if repo.latest]
    counts = Counter()
    releases = Counter()
    for scan in latest:
        if scan.release:
            counts.update(scan.release.counts)
            releases[scan.release.status] += 1
    return dict(
        repositories=len(repos),
        scans=db.scalar(demo.visible(db, Scan).with_only_columns(func.count(Scan.id))),
        counts=counts,
        releases=releases,
        recent=history(db, None, 0, 6),
        latest=latest,
    )


@router.get("/scans/{id}/comparison")
def compare(id: int, db: DB):
    """Compare with the last earlier run of this repository. Never infer a fix."""
    current = get(db, Scan, id)
    previous = db.scalar(
        select(Scan)
        .where(Scan.repo_id == current.repo_id, Scan.id < id)
        .order_by(Scan.id.desc())
        .limit(1)
    )
    if not previous or not current.release or not previous.release:
        return None

    def covered(scan):
        return {
            (x.scanner, x.version, x.coverage.scope) for x in scan.executions if complete(x)
        }

    compatible = bool(
        current.branch == previous.branch
        and current.slug == previous.slug
        and (
            (
                current.branch == "fixture"
                and len(current.sha) == 64
                and len(previous.sha) == 64
            )
            or (
                current.trace
                and previous.trace
                and current.trace.github_id
                and current.trace.github_id == previous.trace.github_id
            )
        )
        and current.selection
        and previous.selection
        and current.selection.profile == previous.selection.profile
        and current.selection.config == previous.selection.config
    )
    common = (
        {tool for tool, _, _ in covered(current) & covered(previous)}
        if compatible
        else set()
    )

    def keys(scan):
        return {x.fingerprint for x in scan.findings if x.scanner in common}

    old, new = keys(previous), keys(current)
    before, after = previous.release, current.release
    deltas = {}
    for key, score in after.scores.items():
        prior = before.scores.get(key)
        if (
            prior is not None
            and score is not None
            and previous.files == current.files
            and (
                key in [core.TOOLS[core.policy_tool(x)] for x in common] or len(common) == 3
            )
        ):
            deltas[key] = score - prior
    return dict(
        previous=previous.id,
        compatible=compatible,
        previous_branch=previous.branch,
        current_branch=current.branch,
        previous_sha=previous.sha,
        current_sha=current.sha,
        resolved=len(old - new),
        unknown=len(
            {
                x.fingerprint
                for s in (current, previous)
                for x in s.findings
                if x.scanner not in common
            }
        ),
        tools=sorted(common),
        added=len(new - old),
        persistent=len(old & new),
        absent=len(old - new),
        deltas=deltas,
        prior=before.status,
        current=after.status,
    )
