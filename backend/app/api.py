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
from .services import comparison, intelligence, jobs, pilot, remote_jobs, reports
from .services import snapshots as source
from .services.explain import explain
from .services.policy import PENALTIES, WEIGHTS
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
    if db.info.get("uid") and not access.approved(repo.slug, db):
        dto.metadata_only = True
        return dto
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
        intelligence=True,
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
    return {**accounts.overview(db), "pilot": pilot.configured()}


@router.post("/admin/synthetic-review")
def synthetic_review(db: DB, request: Request):
    if request.url.query or request.headers.get("content-length", "0") != "0":
        raise HTTPException(400, "The pilot accepts no inputs.")
    return pilot.run(db)


@router.post("/admin/accounts/{uid}")
def permission(uid: str, body: accounts.Permission, db: DB):
    return accounts.permission(db, uid, body)


@router.post("/admin/public-imports")
def set_imports(body: accounts.ImportSetting, db: DB):
    return accounts.set_imports(db, body)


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


@router.post("/eligibility")
def eligibility(body: accounts.Proposal, db: DB):
    return accounts.eligibility(db, body)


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
            raise HTTPException(403, "Use a public GitHub URL.")
    elif core.DEMO:
        if body.url is not None or not body.demo:
            raise HTTPException(403, "Public demo accepts only bundled examples.")
        demo.prepare_import(db)
    if (body.url is None) == (body.demo is None):
        raise HTTPException(422, "Provide one GitHub URL or one synthetic example.")
    metadata_only = False
    try:
        slug = "synthetic/" + body.demo if body.demo else source.parse_url(body.url)
        if db.info.get("uid"):
            mode = access.import_mode(db, slug)
            if mode not in ("Eligible", "Metadata only"):
                raise HTTPException(403, mode + ". Choose a reviewed project.")
            metadata_only = mode == "Metadata only"
            slug = access.approved(slug, db) or slug
            if not demo.allowance(db.info["uid"], "import", 3) or not demo.imports.allow():
                raise HTTPException(429, "Import limit reached. Retry in a minute.")
        if db.scalar(
            demo.visible(db, Repository).where(func.lower(Repository.slug) == slug.lower())
        ):
            raise HTTPException(409, "This repository is already imported.")
        if body.demo:
            branch, sha = "fixture", source.digest(source.fixture(body.demo))
        else:
            db.rollback()
            branch, sha, details = (
                source.github_head(slug, discover=True)
                if metadata_only
                else source.github_head(slug)
            )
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
        with jobs.lock:
            db.expire_all()
            identity.member(db, scan=True)
            if access.import_mode(db, slug) != mode:
                raise HTTPException(403, "Repository policy changed. Retry import.")
            owned = select(Repository.id).where(Repository.visitor == db.info["visitor"])
            if db.scalar(owned.where(func.lower(Repository.slug) == slug.lower())):
                raise HTTPException(409, "This repository is already imported.")
            if (
                metadata_only
                and db.scalar(select(func.count()).select_from(owned.subquery())) >= 32
            ):
                raise HTTPException(
                    429, "Workspace capacity reached for public metadata imports."
                )
            return save_import(db, body, slug, branch, sha, details)
    return save_import(db, body, slug, branch, sha, None if body.demo else details)


def save_import(db, body, slug, branch, sha, details):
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
    repos = list(db.scalars(demo.visible(db, Repository).order_by(Repository.id.desc())))
    if not repos:
        return []
    ids = demo.visible(db, Scan).with_only_columns(func.max(Scan.id)).group_by(Scan.repo_id)
    query = select(Scan).where(Scan.id.in_(ids)).options(selectinload(Scan.release))
    latest = {scan.repo_id: s.Summary.model_validate(scan) for scan in db.scalars(query)}
    items = []
    approved = {n.lower() for n in access.names(db)} if db.info.get("uid") else None
    for repo in repos:
        dto = s.Repo.model_validate(repo)
        dto.metadata_only = approved is not None and repo.slug.lower() not in approved
        dto.latest = latest.get(repo.id)
        items.append(dto)
    return items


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
    if db.info.get("uid") and not access.approved(repo.slug, db):
        raise HTTPException(
            403, "Metadata only. Source analysis requires a reviewed repository."
        )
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
    return comparison.between(db, get(db, Scan, id))[0]


@router.get("/scans/{id}/intelligence")
def report(id: int, db: DB) -> intelligence.Report:
    return intelligence.build(db, get(db, Scan, id))


@router.post("/scans/{id}/checklist")
def review_task(id: int, body: intelligence.Review, db: DB):
    with jobs.lock:
        db.expire_all()
        return intelligence.update(db, get(db, Scan, id), body)


@router.post("/scans/{id}/report")
def release_report(id: int, policy: reports.Policy, db: DB):
    return reports.build(db, get(db, Scan, id), policy)
