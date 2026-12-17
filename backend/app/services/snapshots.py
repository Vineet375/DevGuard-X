import hashlib
import io
import re
import stat
import time
import zipfile

import httpx

from .. import access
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

    manifests = 0
    pins = 0
    unsupported = 0

    def inventory(self, path, archive, entry):
        name = path[-1].lower()
        if not (
            name
            in {
                "pyproject.toml",
                "pipfile",
                "pipfile.lock",
                "poetry.lock",
                "uv.lock",
                "setup.py",
                "setup.cfg",
                "pdm.lock",
            }
            or (name.startswith("requirements") and name.endswith((".txt", ".in")))
        ):
            return
        self.manifests += 1
        if (
            len(path) != 2
            or name != "requirements.txt"
            or entry.file_size > 32768
            or self.manifests > 32
        ):
            self.unsupported += 1
            return
        pins = set()
        for raw in archive.read(entry).splitlines():
            line = raw.strip()
            if not line or line.startswith(b"#"):
                continue
            if not re.fullmatch(
                rb"[a-zA-Z0-9](?:[a-zA-Z0-9._-]{0,62}[a-zA-Z0-9])?==[0-9]{1,8}(?:\.[0-9]{1,8}){1,3}",
                line,
            ):
                self.unsupported += 1
                continue
            package, version = line.lower().split(b"==")
            pins.add((re.sub(rb"[-_.]+", b"-", package), version))
        self.pins = len(pins)


def extract(payload):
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
            files.inventory(parts, z, f)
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


def snapshot(repo, sha, folder):
    if DEMO:
        if repo.demo:
            if (
                repo.demo not in {"seeded", "improved"}
                or repo.url
                or repo.visitor.startswith("o:")
            ):
                raise Invalid("Expected a bundled example.")
        elif not (
            access.enabled()
            and repo.visitor.startswith("o:")
            and access.approved(repo.slug)
            and parse_url(repo.url).lower() == repo.slug.lower()
        ):
            raise Invalid("Owner workspace unavailable.")
    if repo.demo:
        files = fixture(repo.demo)
        if digest(files) != sha:
            raise Invalid("Fixture changed. Reimport to refresh the snapshot.")
    else:
        slug = parse_url(repo.url)
        if not re.fullmatch("[0-9a-f]{40}", sha):
            raise Invalid("Invalid commit.")
        files = extract(fetch(f"https://codeload.github.com/{slug}/zip/{sha}", 12_000_000))
    mapping = Sources()
    if isinstance(files, Sources):
        mapping.manifests, mapping.pins, mapping.unsupported = (
            files.manifests,
            files.pins,
            files.unsupported,
        )
    for i, (path, data) in enumerate(files.items()):
        if path.endswith(".py"):
            local = f"source_{i:04}.py"
            (folder / local).write_bytes(data)
            mapping[local] = path
    return mapping
