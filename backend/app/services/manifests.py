"""Bounded inventory only. No resolver, includes, downloads or build hooks."""

import re
import tomllib
from collections import Counter
from pathlib import PurePosixPath

PIN = re.compile(
    r"([a-zA-Z0-9](?:[a-zA-Z0-9._-]{0,62}[a-zA-Z0-9])?)\s*==\s*([0-9]{1,8}(?:\.[0-9]{1,8}){1,3})"
)
OTHER = {
    "pipfile",
    "pipfile.lock",
    "poetry.lock",
    "uv.lock",
    "setup.py",
    "setup.cfg",
    "pdm.lock",
    "pylock.toml",
}


def normalized(name):
    return re.sub(r"[-_.]+", "-", name.lower())


def kind(path):
    file = PurePosixPath(path.lower())
    if file.name == "pyproject.toml":
        return "project"
    if file.name in OTHER:
        return "other"
    if file.suffix in {".txt", ".in", ".lock"} and (
        file.name.startswith("requirements") or "requirements" in file.parts[:-1]
    ):
        return "requirements"
    return None


class Inventory:
    def __init__(self):
        self.count = 0
        self.pins = {}
        self.reasons = Counter()
        self.bytes = 0
        self.declarations = 0

    def add(self, path, archive, entry):
        fmt = kind(path)
        if not fmt:
            return
        self.count += 1
        if fmt == "other":
            self.reasons["unsupported manifest format"] += 1
            return
        if (
            self.count > 24
            or entry.file_size > 32768
            or self.bytes + entry.file_size > 131072
        ):
            self.reasons["manifest limit"] += 1
            return
        self.bytes += entry.file_size
        try:
            text = archive.read(entry).decode("utf-8-sig")
            if fmt == "project":
                if text.count("[") > 256 or text.count("{") > 256:
                    raise ValueError
                doc = tomllib.loads(text)
                project = doc.get("project")
                if not isinstance(project, dict) or "dependencies" not in project:
                    self.reasons["no static project.dependencies"] += 1
                    return
                if any(k in project for k in ("optional-dependencies", "dynamic")) or any(
                    k in doc for k in ("dependency-groups", "build-system")
                ):
                    self.reasons["additional dependency groups not parsed"] += 1
                values = project["dependencies"]
                if not isinstance(values, list) or not all(
                    isinstance(v, str) for v in values
                ):
                    raise ValueError
                lines = [(None, v.strip()) for v in values]
            else:
                lines = [
                    (n, re.split(r"(?<=\s)#", line, maxsplit=1)[0].strip())
                    for n, line in enumerate(text.splitlines(), 1)
                    if line.strip() and not line.lstrip().startswith("#")
                ]
        except (ValueError, RecursionError, OverflowError):
            self.reasons["malformed manifest"] += 1
            return
        if not lines:
            self.reasons["no exact declarations"] += 1
        self.declarations += len(lines)
        for n, line in lines:
            match = PIN.fullmatch(line)
            if not match:
                if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", line):
                    reason = "unpinned package"
                elif re.fullmatch(
                    r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\s*(?:[<>]=?|~=|!=)[0-9.,!<>=~* ]{1,100}",
                    line,
                ):
                    reason = "version constraint"
                else:
                    reason = "unresolved or unsupported declaration"
                self.reasons[reason] += 1
                continue
            pin = normalized(match[1]), match[2]
            if len(self.pins) >= 512 and pin not in self.pins:
                self.reasons["pin limit"] += 1
                continue
            # Keep all locations internally to avoid confusing fixture and application pins.
            self.pins.setdefault(pin, []).append((path, n))

    def summary(self):
        return dict(
            declarations=self.declarations,
            unresolved=self.declarations - sum(map(len, self.pins.values())),
            manifests=self.count,
            pins=len(self.pins),
            reasons=dict(self.reasons),
        )
