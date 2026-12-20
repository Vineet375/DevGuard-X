import io
import stat
import zipfile
from contextlib import contextmanager

import pytest
from app.models import Finding, ScannerExecution
from app.scanners import execute
from app.services import snapshots
from app.services.policy import assess
from test_platform import wait


def bundle(items):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in items.items():
            z.writestr("root/" + name, data)
    return buf.getvalue()


def test_inventory_only(tmp_path):
    result = snapshots.extract(
        bundle(
            {
                "src/a.py": "pass",
                "requirements.txt": "Foo_bar==1.0\nfoo-bar==1.0\n-e .\nhttps://example.org\n--index-url local\nfoo>=1\n",
                "pyproject.toml": "unsupported",
            }
        )
    )
    assert list(result) == ["src/a.py"]
    assert (result.manifests, result.pins, result.unsupported) == (2, 1, 5)
    run, rows = execute("pip-audit", tmp_path, result, None)
    assert not rows and run.coverage.state == "Unsupported"
    assert run.coverage.skipped == 1 and not list(tmp_path.iterdir())


def test_special_file():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        info = zipfile.ZipInfo("root/a.py")
        info.external_attr = stat.S_IFIFO << 16
        z.writestr(info, "pass")
    with pytest.raises(snapshots.Invalid):
        snapshots.extract(buf.getvalue())


def test_redirect(monkeypatch):
    @contextmanager
    def remote(method, url, **options):
        assert not options["trust_env"] and not options["follow_redirects"]
        yield type("Response", (), {"status_code": 302})()

    monkeypatch.setattr(snapshots.httpx, "stream", remote)
    with pytest.raises(snapshots.Invalid, match="302"):
        snapshots.github_head("a/b")


@pytest.mark.parametrize("remaining", ["0", "1", None])
def test_metadata_quota(monkeypatch, remaining):
    monkeypatch.setattr(snapshots, "DEMO", True)
    calls = []

    @contextmanager
    def remote(method, url, **options):
        calls.append(url)
        headers = (
            {"x-ratelimit-remaining": remaining, "x-ratelimit-reset": "1800000000"}
            if remaining
            else {}
        )
        yield type("Response", (), {"status_code": 403, "headers": headers})()

    monkeypatch.setattr(snapshots.httpx, "stream", remote)
    with pytest.raises(snapshots.Invalid):
        snapshots.github_head("other/repo")
    assert len(calls) == 1
    message = "quota exhausted.*UTC" if remaining == "0" else "HTTP 403"
    with pytest.raises(snapshots.Invalid, match=message):
        snapshots.github_head("pallets/markupsafe")
    assert len(calls) == 2


def test_incomplete_blocker():
    row = Finding(scanner="pip-audit", severity="Unknown", fingerprint="same")
    r = assess([ScannerExecution(scanner="pip-audit", status="Incomplete")], [row, row])
    assert r.scores["Overall"] is None and r.status == "INCOMPLETE"
    assert r.counts == {"Unknown": 1}
    assert any(c["status"] == "BLOCKED" for c in r.checks)


def test_scope_changes(client, monkeypatch):
    monkeypatch.setattr(
        snapshots, "github_head", lambda slug: ("main", "d" * 40, {"github_id": "9"})
    )
    repo = client.post("/api/repositories", json={"url": "https://github.com/a/b"}).json()

    def scan(path, text):
        monkeypatch.setattr(snapshots, "fetch", lambda *_: bundle({path: text}))
        result = client.post(f"/api/repositories/{repo['id']}/scans")
        run = wait(client, result.json()["id"])
        change = client.get(f"/api/scans/{run['id']}/comparison").json()
        return run, change

    first, _ = scan("lib.py", "import os")
    assert first["release"]["scores"]["Overall"] is None
    _, change = scan("other.py", "pass")
    assert change["unknown"] == 1 and change["resolved"] == 0
    _, change = scan("other.py", "import os")
    assert change["added"] == 1
    _, change = scan("other.py", "pass")
    assert change["resolved"] == 1 and change["unknown"] == 0
    broken, change = scan("other.py", "def (")
    assert not change["tools"]
    assert any(x["coverage"]["state"] == "Partial" for x in broken["executions"])
    failed, change = scan("README.md", "empty")
    assert (
        failed["status"] == "Failed" and change["resolved"] == 0 and change["unknown"] > 0
    )
    assert len(client.get("/api/scans").json()) == 6
