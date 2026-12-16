import hashlib
import io
import re
import stat
import time
import zipfile

import httpx

from ..core import DEMO, ROOT


class Invalid(ValueError):
    pass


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
    deadline = time.monotonic() + 25
    data = bytearray()
    with httpx.stream(
        "GET",
        url,
        timeout=8,
        trust_env=False,
        follow_redirects=False,
        headers={"Accept-Encoding": "identity", "User-Agent": "DevGuard-X"},
    ) as res:
        if (
            res.status_code != 200
            or res.headers.get("content-encoding", "identity") != "identity"
        ):
            raise Invalid(
                f"GitHub returned HTTP {res.status_code}. Check public access, snapshot and rate limits."
            )
        for block in res.iter_raw(65536):
            data.extend(block)
            if len(data) > limit or time.monotonic() > deadline:
                raise Invalid("GitHub download exceeded the byte or time limit.")
    return bytes(data)


def github_head(slug):
    import json

    base = "https://api.github.com/repos/" + slug
    meta = json.loads(fetch(base))
    if meta["private"] or meta["full_name"].lower() != slug.lower() or meta["size"] > 50000:
        raise Invalid("Expected a public repository under 50,000 KiB.")
    branch = meta["default_branch"]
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


def extract(payload):
    # Materialise only regular Python files under generated names, never archive paths.
    files = {}
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        if len(z.filelist) > 4000 or sum(f.file_size for f in z.filelist) > 32_000_000:
            raise Invalid("Archive exceeds 4,000 entries or 32 MB expanded.")
        for f in z.filelist:
            parts = f.orig_filename.rstrip("/").split("/")
            if (
                any(
                    p in ("", ".", "..") or "\\" in p or ":" in p or not p.isprintable()
                    for p in parts
                )
                or len(f.filename) > 512
                or stat.S_ISLNK(f.external_attr >> 16)
            ):
                raise Invalid("Unsafe archive path or symlink.")
            if f.is_dir() or not f.filename.endswith(".py"):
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
    if not files:
        raise Invalid("No supported Python files found.")
    return files


def snapshot(repo, sha, folder):
    if DEMO and (repo.demo not in {"seeded", "improved"} or repo.url):
        raise Invalid("Only bundled examples are available.")
    if repo.demo:
        files = fixture(repo.demo)
        if digest(files) != sha:
            raise Invalid("Fixture changed. Reimport to refresh the snapshot.")
    else:
        slug = parse_url(repo.url)
        if not re.fullmatch("[0-9a-f]{40}", sha):
            raise Invalid("Invalid commit.")
        files = extract(fetch(f"https://codeload.github.com/{slug}/zip/{sha}", 12_000_000))
    mapping = {}
    for i, (path, data) in enumerate(files.items()):
        if path.endswith(".py"):
            local = f"source_{i:04}.py"
            (folder / local).write_bytes(data)
            mapping[local] = path
    return mapping
