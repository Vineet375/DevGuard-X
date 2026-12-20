"""Offline Ruff self-check entry point. No HTTP endpoint or dispatch credentials."""

import io
import json
import re
import sys
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from .access import PROJECT
from .scanners import execute
from .services.snapshots import Invalid, extract


def analyse(repo, revision, job, payload):
    if (
        repo != PROJECT
        or not re.fullmatch("[a-f0-9]{40}", revision)
        or not re.fullmatch("[0-9]{1,20}-[0-9]{1,6}", job)
        or len(payload) > 12_000_000
    ):
        raise Invalid("Invalid job.")
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        if archive.comment != revision.encode("ascii"):
            raise Invalid("Git archive revision mismatch.")
    files = extract(payload)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        sources = {}
        for index, (path, content) in enumerate(files.items()):
            name = f"file_{index}.py"
            (folder / name).write_bytes(content)
            sources[name] = path
        run, rows = execute("Ruff", folder, sources, False)
    if run.status != "Completed" or run.coverage.state != "Complete":
        raise Invalid("Incomplete self-check.")
    return dict(
        repo=repo,
        revision=revision,
        job=job,
        version=run.version,
        files=sorted(sources.values()),
        findings=[dict(path=r.path, rule=r.rule, line=r.line) for r in rows],
    )


if __name__ == "__main__":
    output = json.dumps(analyse(*sys.argv[1:], sys.stdin.buffer.read(12_000_001)))
    if len(output) > 1_000_000:
        raise Invalid("Report too large.")
    print(output)
