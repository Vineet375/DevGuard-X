import io
import json
import runpy
import zipfile
from pathlib import Path

import pytest
from app.quality_runner import analyse
from app.services.snapshots import Invalid

accept = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "scripts/check_report.py")
)["accept"]
repo = "Vineet375/DevGuard-X"
sha = "a" * 40
job = "123-1"


@pytest.mark.parametrize(
    "values", [("other/repo", sha, job), (repo, "main", job), (repo, sha, "bad")]
)
def test_unsupported_job(values):
    with pytest.raises(Invalid):
        analyse(*values, b"")


def test_report_binding_and_replay(tmp_path):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        z.comment = sha.encode()
        z.writestr("root/x.py", "import os\nraise RuntimeError()")
    with pytest.raises(Invalid, match="revision mismatch"):
        analyse(repo, "b" * 40, job, data.getvalue())
    report = analyse(repo, sha, job, data.getvalue())
    args = (tmp_path / "receipt", sha, job, {"x.py"}, report["version"])
    for change in [
        dict(job="122-1"),
        dict(revision="b" * 40),
        dict(findings=[dict(path="../x", line=1, rule="F401")]),
        dict(findings=report["findings"] * 2),
        dict(extra=True),
    ]:
        with pytest.raises(ValueError):
            accept(json.dumps({**report, **change}), *args)
    with pytest.raises(ValueError, match="Duplicate report field"):
        accept('{"revision":"bad",' + json.dumps(report)[1:], *args)
    assert accept(json.dumps(report), *args) == 1
    with pytest.raises(FileExistsError):
        accept(json.dumps(report), *args)
