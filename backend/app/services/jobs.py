import platform
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore, Lock

from .. import core
from ..access import PROJECT, permitted
from ..core import MODE, RENDER, REVISION, TOOLS
from ..models import Repository, Scan, Session, now
from ..scanners import execute, item, project_lock
from .policy import assess
from .snapshots import Invalid, snapshot

worker = ThreadPoolExecutor(max_workers=1)
slots = BoundedSemaphore(4)
lock = Lock()
ACTIVE = (
    "Pending",
    "Queued",
    "Claimed",
    "Preparing",
    "Running",
    "Downloading",
    "Analyzing",
    "Assessing",
)


def environment():
    location = "Render" if RENDER else MODE
    return (
        f"Application worker · {location} · {platform.system()} · Python {platform.python_version()}"
        + (f" · {REVISION[:12]}" if REVISION else "")
    )


def transition(scan, state):
    scan.status = state
    if scan.trace:
        scan.trace.events = [*scan.trace.events, dict(state=state, at=now())]


def matches(current, scan):
    return (
        current.repo_id,
        current.slug,
        current.branch,
        current.sha,
        current.selection.profile,
        current.selection.config,
    ) == (
        scan.repo_id,
        scan.slug,
        scan.branch,
        scan.sha,
        scan.selection.profile,
        scan.selection.config,
    )


def authorized(repo):
    return not core.DEMO or bool(repo.demo) or permitted(repo.visitor, repo.slug)


def advance(scan, expected, state):
    with Session.begin() as db:
        current = db.get(Scan, scan.id)
        if not current or current.finished or current.status != expected:
            return False
        if not matches(current, scan):
            fail(current, "Scan identity changed. Results discarded.")
            return False
        transition(current, state)
        return True


def fail(scan, reason, state="Failed"):
    transition(scan, state)
    scan.error = reason
    scan.finished = now()
    scan.release = assess([], [])


def process(scan_id):
    try:
        with lock, Session.begin() as db:
            scan = db.get(Scan, scan_id)
            if (
                not scan
                or scan.remote
                or scan.status not in ("Queued", "Pending")
                or scan.finished
            ):
                return
            transition(scan, "Preparing")
            repo = db.get(Repository, scan.repo_id)
        runs = []
        rows = []
        with TemporaryDirectory(prefix="devguard-") as tmp:
            folder = Path(tmp)
            stage = "Preparing"
            if not repo.demo:
                if not advance(scan, stage, "Downloading"):
                    return
                stage = "Downloading"
            files = snapshot(repo, scan.sha, folder, scan.selection.profile)
            if not authorized(repo):
                raise Invalid("Access changed before analysis.")
            if not advance(scan, stage, "Analyzing"):
                return
            for tool in TOOLS:
                if (
                    tool == "pip-audit"
                    and not repo.demo
                    and repo.slug.lower() == PROJECT.lower()
                    and scan.selection.profile in {"full", "application"}
                ):
                    result, items = project_lock.check(files.inventory, item)
                else:
                    result, items = execute(tool, folder, files, repo.demo)
                runs.append(result)
                for row in items:
                    row.repo_id = repo.id
                rows.extend(items)
        if not advance(scan, "Analyzing", "Assessing"):
            return
        assessment = assess(runs, rows)
        with lock, Session.begin() as db:
            current = db.get(Scan, scan_id)
            if not current or current.status != "Assessing" or current.finished:
                return
            if not matches(current, scan) or current.repo_id != repo.id:
                fail(current, "Scan identity changed. Results discarded.")
                return
            if not authorized(repo):
                fail(current, "Access changed. Results discarded.")
                return
            current.files = len(files)
            if current.trace:
                other = sum(files.other.values())
                current.trace.discovery = dict(
                    files=len(files) + files.excluded + other,
                    non_python=other,
                    extensions=dict(files.other.most_common(12)),
                )
            current.selection.excluded = files.excluded
            if not repo.demo:
                current.selection.inventory = files.inventory.summary()
            current.executions = runs
            current.findings = rows
            current.release = assessment
            count = sum(x.status == "Completed" for x in runs)
            transition(
                current,
                "Completed"
                if count == len(TOOLS)
                else "Partially completed"
                if count or rows
                else "Failed",
            )
            if current.status == "Failed":
                current.error = (
                    "No scanner completed. Review execution details before retrying."
                )
            current.finished = now()
    except Exception as exc:
        with Session.begin() as db:
            current = db.get(Scan, scan_id)
            if not current or current.finished:
                return
            fail(
                current,
                str(exc)
                if isinstance(exc, Invalid)
                else "Snapshot or analysis failed. Check GitHub access, archive and tool limits.",
            )
    finally:
        slots.release()
