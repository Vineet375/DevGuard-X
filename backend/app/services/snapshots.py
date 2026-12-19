import hashlib
import io
import re
import stat
import time
import zipfile

import httpx

from .. import access
from ..core import DEMO, ROOT
from .manifests import Inventory
from .profiles import selected


class Invalid(ValueError):
    pass


class MetadataLimit(Invalid):
    """GitHub explicitly exhausted the public REST quota."""


def parse_url(url):
    match = re.fullmatch(
        r"https://github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?)/([A-Za-z0-9_.-]{1,100}?)(?:\.git)?/?",
        url,
    )
    if not match or match[2] in {".", "..", ".git"} or "--" in match[1]:
        raise Invalid(
            "Use https://github.com/owner/repository without credentials, query or fragment."
        )
    return "/".join(match.groups())


def fetch(url, limit=512000):
    deadline = time.monotonic() + (20 if limit > 512000 else 5)
    data = bytearray()
    with httpx.stream(
        "GET",
        url,
        timeout=5,
        trust_env=False,
        follow_redirects=False,
        headers={"Accept-Encoding": "identity", "User-Agent": "DevGuard-X"},
    ) as res:
        if (
            res.status_code in (403, 429)
            and url.startswith("https://api.github.com/repos/")
            and res.headers.get("x-ratelimit-remaining") == "0"
        ):
            raise MetadataLimit("GitHub metadata quota exhausted. Try again later.")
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


def github_head(slug):
    import json

    if parse_url("https://github.com/" + slug) != slug:
        raise Invalid("Invalid repository.")
    base = "https://api.github.com/repos/" + slug
    meta = json.loads(fetch(base))
    if meta["private"] or meta["full_name"].lower() != slug.lower() or meta["size"] > 50000:
        raise Invalid("Expected a public repository under 50,000 KiB.")
    branch = meta["default_branch"]
    if (
        not isinstance(branch, str)
        or not 1 <= len(branch) <= 250
        or branch in (".", "..")
        or not branch.isprintable()
    ):
        raise Invalid("Unsupported default branch.")
    from urllib.parse import quote

    sha = json.loads(fetch(base + "/commits/" + quote(branch, safe="")))["sha"]
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise Invalid("Invalid commit metadata.")
    return branch, sha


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
        raise Invalid("No supported Python files found.")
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
    for i, (path, data) in enumerate(files.items()):
        if path.endswith(".py"):
            if not selected(path, profile):
                mapping.excluded += 1
                continue
            local = f"source_{i:04}.py"
            (folder / local).write_bytes(data)
            mapping[local] = path
    return mapping
