"""Build a review copy of the competition pack from committed files."""

import hashlib
import io
import subprocess
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 10_000_000
DOCUMENTS = ("AGENTS.md", "README.md", "SECURITY.md", "docs")
EXTENSIONS = {".md", ".txt", ".png", ".jpg", ".jpeg", ".json", ".jsonl", ".csv"}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def write(archive, name, data):
    archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED, compresslevel=9)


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
            if path.suffix.lower() not in EXTENSIONS or any(
                part.startswith(".") or part in {"raw", "private"} for part in path.parts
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
        if entries[0] != "Git revision " + revision or len(entries) != len(modes) + 1:
            raise ValueError("Wrong revision or inventory length.")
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
