from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore, Lock

from ..access import PROJECT
from ..core import TOOLS
from ..models import Repository, Scan, Session, now
from ..scanners import execute, item, project_lock
from .policy import assess
from .snapshots import Invalid, snapshot

worker = ThreadPoolExecutor(max_workers=1)
slots = BoundedSemaphore(4)
lock = Lock()
ACTIVE = ("Pending", "Queued", "Preparing", "Running")


def fail(scan, reason):
    scan.status = "Failed"
    scan.error = reason
    scan.finished = now()
    scan.release = assess([], [])


def process(scan_id):
    try:
        with Session.begin() as db:
            scan = db.get(Scan, scan_id)
            if not scan or scan.status not in ("Queued", "Pending") or scan.finished:
                return
            scan.status = "Preparing"
            repo = db.get(Repository, scan.repo_id)
        runs = []
        rows = []
        with TemporaryDirectory(prefix="devguard-") as tmp:
            folder = Path(tmp)
            files = snapshot(repo, scan.sha, folder, scan.selection.profile)
            with Session.begin() as db:
                current = db.get(Scan, scan_id)
                if not current or current.status != "Preparing" or current.finished:
                    return
                current.status = "Running"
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
        with Session.begin() as db:
            current = db.get(Scan, scan_id)
            if (
                not current
                or current.status != "Running"
                or current.finished
                or current.sha != scan.sha
                or current.repo_id != repo.id
            ):
                return
            current.files = len(files)
            current.selection.excluded = files.excluded
            if not repo.demo:
                current.selection.inventory = files.inventory.summary()
            current.executions = runs
            current.findings = rows
            current.release = assess(runs, rows)
            count = sum(x.status == "Completed" for x in runs)
            current.status = (
                "Completed"
                if count == len(TOOLS)
                else "Partially completed"
                if count or rows
                else "Failed"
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
