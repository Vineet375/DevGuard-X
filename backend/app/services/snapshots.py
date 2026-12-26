import hashlib
import io
import json
import os
import re
import stat
import time
import zipfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import PurePosixPath
from urllib.parse import quote

import httpx

from .. import access
from ..core import DEMO, RENDER, ROOT
from ..models import now
from .manifests import Inventory
from .profiles import selected


class Invalid(ValueError):
    pass


class MetadataLimit(Invalid):
    """GitHub explicitly exhausted the public REST quota."""


def parse_url(url):
    match = re.fullmatch(
        r"(?:https://github\.com/)?([A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?)/([A-Za-z0-9_][A-Za-z0-9_.-]{0,99}?)(?:\.git)?/?",
        url,
    )
    if not match or match[2].lower().endswith(".git") or "--" in match[1]:
        raise Invalid(
            "Use https://github.com/owner/repository without credentials, query or fragment."
        )
    return "/".join(match.groups())


QUOTA_URL = "https://api.github.com/rate_limit"


def github_headers(url):
    headers = {"Accept-Encoding": "identity", "User-Agent": "DevGuard-X"}
    if RENDER and (url == QUOTA_URL or url.startswith("https://api.github.com/repos/")):
        token = os.getenv("DEVGUARD_GITHUB_READ_TOKEN", "")
        if token:
            if not re.fullmatch(r"github_pat_[A-Za-z0-9_]{30,240}", token):
                raise Invalid("Invalid GitHub metadata configuration.")
            headers["Authorization"] = "Bearer " + token
    return headers


def quota():
    core = json.loads(fetch(QUOTA_URL))["resources"]["core"]
    left, total, reset = (core[k] for k in ("remaining", "limit", "reset"))
    if not all(type(n) is int for n in (left, total, reset)) or not 0 <= left <= total:
        raise Invalid("Invalid quota response.")
    return dict(
        remaining=left, limit=total, reset=datetime.fromtimestamp(reset, UTC).isoformat()
    )


def fetch(url, limit=512000):
    deadline = time.monotonic() + (20 if limit > 512000 else 5)
    data = bytearray()
    with httpx.stream(
        "GET",
        url,
        timeout=5,
        trust_env=False,
        follow_redirects=False,
        headers=github_headers(url),
    ) as res:
        if (
            res.status_code in (403, 429)
            and url.startswith("https://api.github.com/repos/")
            and res.headers.get("x-ratelimit-remaining") == "0"
        ):
            retry = "Try again later."
            reset = res.headers.get("x-ratelimit-reset", "")
            if re.fullmatch("[0-9]{10}", reset):
                utc = datetime.fromtimestamp(int(reset), UTC)
                retry = f"Retry after {utc:%d %b %Y %H:%M:%S} UTC."
            raise MetadataLimit("GitHub metadata quota exhausted. " + retry)
        if res.status_code == 404 and url.startswith("https://api.github.com/repos/"):
            raise Invalid(
                "GitHub returned HTTP 404. Repository or revision is private, missing or inaccessible."
            )
        if (
            res.status_code != 200
            or res.headers.get("content-encoding", "identity") != "identity"
        ):
            raise Invalid(
                f"GitHub returned HTTP {res.status_code}. Check public access, snapshot and rate limits."
            )
        for block in res.iter_raw():
            data.extend(block)
            if len(data) > limit or time.monotonic() > deadline:
                raise Invalid("GitHub download exceeded the byte or time limit.")
    if time.monotonic() > deadline:
        raise Invalid("GitHub transfer timed out.")
    return bytes(data)


def validate_branch(branch):
    if (
        not isinstance(branch, str)
        or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./-]{0,249}", branch)
        or ".." in branch
        or branch.endswith(".")
        or any(
            not part or part.startswith(".") or part.endswith(".lock")
            for part in branch.split("/")
        )
    ):
        raise Invalid(
            "Unsupported branch. Use letters, digits, underscores, dots, hyphens or slashes."
        )
    return branch


def github_head(slug, revision=None, *, discover=False):
    if parse_url("https://github.com/" + slug) != slug:
        raise Invalid("Invalid repository.")
    requested = revision and revision.branch
    commit = revision and revision.commit
    if requested is not None:
        validate_branch(requested)
    base = "https://api.github.com/repos/" + slug
    meta = json.loads(fetch(base))
    if meta["private"] is not False or meta["visibility"] != "public":
        raise Invalid("Private repository. Choose a public project.")
    if type(meta["size"]) is not int or not 0 <= meta["size"] <= 50000:
        raise Invalid(
            "Repository too large or missing size. Choose a project up to 50,000 KiB."
        )
    if (
        meta["full_name"].lower() != slug.lower()
        or type(meta["id"]) is not int
        or meta["id"] < 1
    ):
        raise Invalid("Repository identity changed. Check the owner and name.")
    default = validate_branch(meta["default_branch"])
    branch = requested or default
    result = json.loads(fetch(base + "/branches/" + quote(branch, safe="")))
    tip = result["commit"]["sha"]
    if result["name"] != branch or not re.fullmatch("[0-9a-f]{40}", tip):
        raise Invalid("Invalid branch metadata.")
    if commit and commit != tip:
        if not re.fullmatch("[0-9a-f]{40}", commit):
            raise Invalid("Invalid commit.")
        comparison = json.loads(fetch(f"{base}/compare/{commit}...{tip}?per_page=1"))
        if (
            comparison["status"] != "ahead"
            or comparison["merge_base_commit"]["sha"] != commit
        ):
            raise Invalid("Choose a commit on the selected branch.")
    return (
        branch,
        commit or tip,
        dict(
            **(
                dict(public_metadata=True, discovery=tree_summary(base, result["commit"]))
                if discover
                else {}
            ),
            github_id=str(meta["id"]),
            description=(meta["description"] or "")[:350],
            language=meta["language"],
            default_branch=default,
            updated=meta["updated_at"],
            visibility="public",
            tip=tip,
            refreshed=now(),
        ),
    )


def tree_summary(base, commit):
    """Count regular file names only. Never dereference a path or returned URL."""
    try:
        root = commit["commit"]["tree"]["sha"]
        if not isinstance(root, str) or not re.fullmatch("[0-9a-f]{40}", root):
            return None
        data = json.loads(fetch(f"{base}/git/trees/{root}?recursive=1"))
        entries = data["tree"]
        if (
            data["sha"] != root
            or data["truncated"] is not False
            or not isinstance(entries, list)
            or len(entries) > 4000
        ):
            return None
        files = python = 0
        for entry in entries:
            if entry["mode"] in ("040000", "120000", "160000"):
                continue
            if (
                entry["type"] != "blob"
                or entry["mode"] not in ("100644", "100755")
                or not isinstance(entry["path"], str)
            ):
                return None
            files += 1
            python += entry["path"].endswith(".py")
        return dict(files=files, python=python)
    except (Invalid, httpx.HTTPError, KeyError, TypeError, ValueError, RecursionError):
        # A quota, incomplete response or transfer limit is not evidence of zero.
        return None


def fixture(name):
    if name not in {"seeded", "improved"}:
        raise Invalid("Unknown example.")
    base = ROOT / "demo" / name
    return {
        p: (base / p).read_bytes() for p in ("labels.py", "checksum.py", "requirements.txt")
    }


def digest(files):
    return hashlib.sha256(
        b"".join(hashlib.sha256(data).digest() for data in files.values())
    ).hexdigest()


class Sources(dict):
    """Only Python entries are materialised. Manifests stay in memory."""

    def __init__(self):
        super().__init__()
        self.inventory = Inventory()
        self.excluded = 0
        self.other = Counter()

    @property
    def manifests(self):
        return self.inventory.count

    @property
    def pins(self):
        return len(self.inventory.pins)

    @property
    def unsupported(self):
        return sum(self.inventory.reasons.values())


def extract(payload, profile="full"):
    # Materialise only regular Python files under generated names, never archive paths.
    files = Sources()
    seen = set()
    deadline = time.monotonic() + 6
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        if len(z.filelist) > 4000 or sum(f.file_size for f in z.filelist) > 32_000_000:
            raise Invalid("Archive exceeds 4,000 entries or 32 MB expanded.")
        for f in z.filelist:
            if time.monotonic() > deadline:
                raise Invalid("Archive extraction timed out.")
            kind = stat.S_IFMT(f.external_attr >> 16)
            if (
                kind not in (0, stat.S_IFDIR if f.is_dir() else stat.S_IFREG)
                or f.flag_bits & 1
            ):
                raise Invalid("Unsafe archive entry type or symlink.")
            parts = f.orig_filename.rstrip("/").split("/")
            if (
                any(
                    p in ("", ".", "..") or "\\" in p or ":" in p or not p.isprintable()
                    for p in parts
                )
                or len(f.filename) > 512
                or f.orig_filename != f.filename
            ):
                raise Invalid("Unsafe archive path or symlink.")
            if f.filename in seen or f.compress_type not in (0, 8):
                raise Invalid("Duplicate path or unsupported compression.")
            seen.add(f.filename)
            if f.is_dir():
                continue
            path = "/".join(parts[1:])
            if not path:
                raise Invalid("Expected an archive root directory.")
            if selected(path, profile):
                files.inventory.add(path, z, f)
            if not f.filename.endswith(".py"):
                ext = PurePosixPath(path).suffix.lower()
                files.other[ext if re.fullmatch(r"\.[a-z0-9]{1,12}", ext) else "other"] += 1
                continue
            path = "/".join(parts[1:])
            if (
                not path
                or path in files
                or len(files) >= 400
                or f.file_size > 500000
                or f.compress_type not in (0, 8)
            ):
                raise Invalid(
                    "Expected up to 400 unique Python files of at most 500 KB each."
                )
            files[path] = z.read(f)
    if time.monotonic() > deadline:
        raise Invalid("Archive extraction timed out.")
    if not files:
        raise Invalid("No supported Python files found. Choose a Python repository.")
    return files


def snapshot(repo, sha, folder, profile="full"):
    if DEMO:
        if repo.demo:
            if (
                repo.demo not in {"seeded", "improved"}
                or repo.url
                or not re.fullmatch("[0-9a-f]{64}", repo.visitor)
            ):
                raise Invalid("Expected a bundled example.")
        elif not (
            access.permitted(repo.visitor, repo.slug)
            and parse_url(repo.url).lower() == repo.slug.lower()
        ):
            raise Invalid("Repository permission unavailable.")
    if repo.demo:
        files = fixture(repo.demo)
        if digest(files) != sha:
            raise Invalid("Fixture changed. Reimport to refresh the snapshot.")
    else:
        slug = parse_url(repo.url)
        if not re.fullmatch("[0-9a-f]{40}", sha):
            raise Invalid("Invalid commit.")
        files = extract(
            fetch(f"https://codeload.github.com/{slug}/zip/{sha}", 12_000_000), profile
        )
    mapping = Sources()
    if isinstance(files, Sources):
        mapping.inventory = files.inventory
        mapping.other = files.other
    else:
        mapping.other[".txt"] = 1
    for i, (path, data) in enumerate(files.items()):
        if path.endswith(".py"):
            if not selected(path, profile):
                mapping.excluded += 1
                continue
            local = f"source_{i:04}.py"
            (folder / local).write_bytes(data)
            mapping[local] = path
    return mapping
