"""Validate a bounded CI report against trusted Git data, never evaluate it."""

import json
import re
import subprocess
import sys
from pathlib import Path


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate report field")
    return result


def validate(payload, revision, job, paths, version):
    if (
        len(payload) > 1_000_001
        or not re.fullmatch("[0-9a-f]{40}", revision)
        or not re.fullmatch("[0-9]{1,20}-[0-9]{1,6}", job)
    ):
        raise ValueError("Invalid report envelope")
    report = json.loads(payload, object_pairs_hook=unique_keys)
    expected = dict(
        repo="Vineet375/DevGuard-X",
        revision=revision,
        job=job,
        version=version,
        files=sorted(paths),
    )
    if (
        not isinstance(report, dict)
        or not 1 <= len(paths) <= 400
        or set(report) != set(expected) | {"findings"}
        or any(report[k] != v for k, v in expected.items())
    ):
        raise ValueError("Unrelated report")
    rows = report["findings"]
    if not isinstance(rows, list) or len(rows) > 1500:
        raise ValueError("Invalid findings")
    seen = set()
    for row in rows:
        if (
            not isinstance(row, dict)
            or set(row) != {"path", "rule", "line"}
            or not isinstance(row["path"], str)
            or row["path"] not in paths
            or type(row["line"]) is not int
            or not 1 <= row["line"] <= 500001
            or not isinstance(row["rule"], str)
            or not re.fullmatch("[EF][0-9]{3}", row["rule"])
        ):
            raise ValueError("Invalid finding")
        seen.add((row["path"], row["line"], row["rule"]))
    if len(seen) != len(rows):
        raise ValueError("Duplicate findings")
    return len(rows)


def accept(payload, marker, *metadata):
    count = validate(payload, *metadata)
    with marker.open("x", encoding="utf8") as receipt:
        receipt.write(str(count))
    return count


if __name__ == "__main__":
    sha, job = sys.argv[1:]
    if sha != subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip():
        raise SystemExit("Commit mismatch")
    paths = {
        p
        for p in subprocess.check_output(["git", "ls-tree", "-r", "--name-only", "-z", sha])
        .decode()
        .split("\0")
        if p.endswith(".py")
    }
    version = next(
        s.split("==")[1]
        for s in Path("backend/requirements.txt").read_text().splitlines()
        if s.startswith("ruff==")
    )
    n = accept(
        sys.stdin.buffer.read(1_000_002), Path(".quality-receipt"), sha, job, paths, version
    )
    print(f"Validated isolated Ruff check. {len(paths)} files, {n} findings.")
