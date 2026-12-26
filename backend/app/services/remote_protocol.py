"""Strict shared wire checks. Only standard library imports on the Actions host."""

import hashlib
import io
import json
import re
import stat
import zipfile
from collections import Counter
from pathlib import PurePosixPath

from .profiles import selected

LIMIT = 1_000_000
REASONS = {
    "unsupported manifest format",
    "manifest limit",
    "no static project.dependencies",
    "additional dependency groups not parsed",
    "malformed manifest",
    "no exact declarations",
    "unresolved or unsupported declaration",
    "pin limit",
    "unpinned package",
    "version constraint",
}


def require(condition):
    if not condition:
        raise ValueError("Invalid worker data.")


def fields(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()))


def number(n, maximum=500001):
    require(type(n) is int and 0 <= n <= maximum)


def decode(raw):
    def unique(pairs):
        d = dict(pairs)
        require(len(d) == len(pairs))
        return d

    require(0 < len(raw) <= LIMIT)
    return json.loads(raw, object_pairs_hook=unique)


def path_ok(path):
    return (
        isinstance(path, str)
        and 0 < len(path) <= 512
        and path.isprintable()
        and "\\" not in path
        and ":" not in path
        and all(p not in {"", ".", ".."} for p in path.split("/"))
    )


def inspect_archive(raw, sha):
    require(0 < len(raw) <= 12_000_000 and re.fullmatch("[0-9a-f]{40}", sha))
    paths = []
    seen = set()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(
            0 < len(z.filelist) <= 4000
            and sum(f.file_size for f in z.filelist) <= 32_000_000
        )
        root = z.filelist[0].filename.split("/")[0]
        require(root.endswith("-" + sha) and z.comment in (b"", sha.encode()))
        for f in z.filelist:
            require(
                f.filename == f.orig_filename
                and f.filename.startswith(root + "/")
                and f.filename not in seen
            )
            require(
                path_ok(f.filename.removesuffix("/"))
                and f.compress_type in (0, 8)
                and not f.flag_bits & 1
            )
            require(
                stat.S_IFMT(f.external_attr >> 16)
                in (0, stat.S_IFDIR if f.is_dir() else stat.S_IFREG)
            )
            seen.add(f.filename)
            if not f.is_dir():
                require(not f.filename.endswith(".py") or f.file_size <= 500000)
                paths.append(f.filename[len(root) + 1 :])
    return dict(archive=hashlib.sha256(raw).hexdigest(), paths=sorted(paths))


def scope(manifest, profile):
    fields(manifest, "paths archive")
    require(re.fullmatch("[0-9a-f]{64}", manifest["archive"]))
    paths = manifest["paths"]
    require(
        type(paths) is list
        and 1 <= len(paths) <= 4000
        and all(map(path_ok, paths))
        and paths == sorted(set(paths))
    )
    python = [p for p in paths if p.endswith(".py")]
    names = [p for p in python if selected(p, profile)]
    require(0 < len(names) <= len(python) <= 400)
    other = Counter()
    for path in paths:
        if not path.endswith(".py"):
            ext = PurePosixPath(path).suffix.lower()
            other[ext if re.fullmatch(r"\.[a-z0-9]{1,12}", ext) else "other"] += 1
    return (
        names,
        len(python) - len(names),
        dict(
            files=len(paths),
            non_python=sum(other.values()),
            extensions=dict(other.most_common(12)),
        ),
    )


def severity(rule):
    return "Medium" if rule in {"F821", "invalid-syntax", "syntax"} else "Low"


def validate(report, manifest, profile, version):
    fields(report, "archive version files analysed seconds findings inventory")
    names, excluded, discovery = scope(manifest, profile)
    require(
        report["archive"] == manifest["archive"]
        and report["version"] == version
        and report["files"] == names
    )
    require(type(report["seconds"]) in (int, float) and 0 <= report["seconds"] <= 70)
    inventory = report["inventory"]
    fields(inventory, "manifests declarations pins unresolved reasons")
    for k in ("manifests", "declarations", "pins", "unresolved"):
        number(inventory[k], 131072)
    require(
        inventory["manifests"] <= discovery["files"]
        and inventory["pins"]
        <= min(512, inventory["declarations"] - inventory["unresolved"])
    )
    reasons = inventory["reasons"]
    require(type(reasons) is dict and set(reasons) <= REASONS)
    for n in reasons.values():
        number(n, 131072)
    require(
        inventory["unresolved"]
        == reasons.get("unresolved or unsupported declaration", 0)
        + reasons.get("pin limit", 0)
        + reasons.get("unpinned package", 0)
        + reasons.get("version constraint", 0)
    )
    rows = report["findings"]
    require(type(rows) is list and len(rows) <= 1500)
    seen = set()
    invalid = set()
    for row in rows:
        fields(row, "index line rule severity")
        number(row["index"], len(names) - 1)
        number(row["line"])
        code = row["rule"]
        require(
            row["line"] > 0
            and re.fullmatch(r"(?:E[479]\d\d|F\d{3}|syntax|invalid-syntax)", code)
            and code != "E902"
            and row["severity"] == severity(code)
        )
        seen.add((row["index"], row["line"], code))
        if code in ("invalid-syntax", "syntax"):
            invalid.add(row["index"])
    number(report["analysed"], len(names))
    require(len(seen) == len(rows) and report["analysed"] == len(names) - len(invalid))
    return names, excluded, discovery
