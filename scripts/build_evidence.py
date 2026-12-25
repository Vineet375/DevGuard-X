"""Build a review copy of the competition pack from committed files."""

import hashlib
import io
import posixpath
import re
import subprocess
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 10_000_000
SUPPLEMENTS = ("LICENSE", ".github/workflows/verify.yml")
DOCUMENTS = (
    "AGENTS.md",
    "README.md",
    "SECURITY.md",
    "START-HERE.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "docs",
    *SUPPLEMENTS,
)
EXTENSIONS = {".md", ".txt", ".png", ".jpg", ".jpeg", ".json", ".jsonl", ".csv"}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def write(archive, name, data):
    archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED, compresslevel=9)


def check_links(archive):
    """Validate local inline Markdown links and fragments in this pack."""
    names = set(archive.namelist())
    documents = {
        name: archive.read(name).decode("utf-8-sig")
        for name in names
        if name.endswith(".md")
    }
    headings = {
        name: {
            re.sub(r"[^\w -]", "", heading.strip().lower()).replace(" ", "-")
            for heading in re.findall(r"^#+ (.*)$", text, re.MULTILINE)
        }
        for name, text in documents.items()
    }
    count = 0
    for name, text in documents.items():
        for href in re.findall(r"\[[^\]\n]+\]\(([^)\s]+)\)", text):
            if href.startswith(("https:", "http:", "mailto:")):
                continue
            relative, _, anchor = href.partition("#")
            path = (
                posixpath.normpath(posixpath.join(posixpath.dirname(name), relative))
                if relative
                else name
            )
            if path not in names and path + "/README.md" in names:
                path += "/README.md"
            if path not in names or (anchor and anchor not in headings.get(path, set())):
                raise ValueError(f"Unresolved evidence link in {name}: {href}")
            count += 1
    return count


def build():
    revision = git("rev-parse", "HEAD").decode().strip()
    entries = git("ls-tree", "-rz", revision, "--", "evidence", *DOCUMENTS)
    modes = {}
    for entry in entries.split(b"\0"):
        if entry:
            metadata, name = entry.split(b"\t", 1)
            modes[name.decode()] = metadata.split()[0]
    source = git("archive", "--format=zip", revision, "evidence", *DOCUMENTS)
    output = io.BytesIO()
    inventory = []
    with ZipFile(io.BytesIO(source)) as committed, ZipFile(output, "w") as archive:
        for item in sorted(committed.infolist(), key=lambda entry: entry.filename):
            if item.is_dir():
                continue
            path = PurePosixPath(item.filename)
            if item.filename not in SUPPLEMENTS and (
                path.suffix.lower() not in EXTENSIONS
                or any(
                    part.startswith(".") or part in {"raw", "private"}
                    for part in path.parts
                )
            ):
                raise ValueError(
                    f"Unexpected evidence file: {path}. Review it before packaging."
                )
            if modes.get(item.filename) not in {b"100644", b"100755"}:
                raise ValueError(f"Expected a regular file: {path}")
            data = committed.read(item)
            write(archive, item.filename, data)
            inventory.append(f"{hashlib.sha256(data).hexdigest()}  {item.filename}")
        history = git("log", "--date=iso-strict", "--format=%h %H %aI %s", revision)
        inventory.append(f"{hashlib.sha256(history).hexdigest()}  git-history.txt")
        for name, data in (
            ("git-history.txt", history),
            (
                "MANIFEST.txt",
                ("Git revision " + revision + "\n" + "\n".join(inventory) + "\n").encode(),
            ),
        ):
            write(archive, name, data)
    if output.tell() >= LIMIT:
        raise SystemExit(
            f"Evidence ZIP is {output.tell():,} bytes. Review a smaller set before submitting."
        )
    data = output.getvalue()
    with ZipFile(io.BytesIO(data)) as check:
        if check.testzip() or set(check.namelist()) != set(modes) | {
            "MANIFEST.txt",
            "git-history.txt",
        }:
            raise ValueError("Incomplete or corrupt evidence pack.")
        entries = check.read("MANIFEST.txt").decode().splitlines()
        if entries[0] != "Git revision " + revision or len(entries) != len(modes) + 2:
            raise ValueError("Wrong revision or inventory length.")
        check_links(check)
        for entry in entries[1:]:
            digest, name = entry.split("  ", 1)
            if hashlib.sha256(check.read(name)).hexdigest() != digest:
                raise ValueError(f"Inventory mismatch: {name}")
    return revision, data


def main():
    revision, data = build()
    directory = ROOT / "dist" / "evidence"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"DevGuard-X-Evidence-{revision[:12]}.zip"
    path.write_bytes(data)
    print(
        "Verified ZIP, Git tree and SHA-256 inventory. Archive SHA-256",
        hashlib.sha256(data).hexdigest(),
    )
    print(f"Draft review copy: {path} ({len(data):,} bytes, limit < {LIMIT:,})")


if __name__ == "__main__":
    main()
