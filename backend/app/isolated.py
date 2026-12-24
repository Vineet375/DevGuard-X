"""Offline Ruff entry point. Only archive bytes and a profile enter the sandbox."""

import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from .scanners import execute
from .services.profiles import selected
from .services.remote_protocol import LIMIT, require
from .services.snapshots import extract


def analyze(raw, profile):
    require(
        profile in {"full", "application", "tests", "fixtures"} and len(raw) <= 12_000_000
    )
    files = extract(raw, profile)
    names = sorted(p for p in files if selected(p, profile))
    require(names)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        mapping = {}
        for index, name in enumerate(names):
            local = f"source_{index:04}.py"
            (folder / local).write_bytes(files[name])
            mapping[local] = name
        run, rows = execute("Ruff", folder, mapping, False)
    require(run.coverage.state in {"Complete", "Partial"})
    return dict(
        archive=hashlib.sha256(raw).hexdigest(),
        version=run.version,
        files=names,
        analysed=run.coverage.analysed,
        seconds=run.seconds,
        inventory=files.inventory.summary(),
        findings=[
            dict(index=names.index(r.path), line=r.line, rule=r.rule, severity=r.severity)
            for r in rows
        ],
    )


if __name__ == "__main__":
    output = json.dumps(
        analyze(sys.stdin.buffer.read(12_000_001), sys.argv[1]), separators=(",", ":")
    )
    require(len(output) <= LIMIT)
    print(output, end="")
