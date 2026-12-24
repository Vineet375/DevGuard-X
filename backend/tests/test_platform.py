import io
import os
import stat
import sys
import time
import zipfile

import pytest
from app.core import TOOLS
from app.models import Coverage, Finding, ScannerExecution, Session
from app.scanners import Incomplete, execute, run
from app.services import jobs
from app.services import snapshots as source
from app.services.policy import assess


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/a/b",
        "https://github.com.evil/a/b",
        "https://github.com@localhost/a/b",
        "file:///etc/passwd",
        "https://github.com/a/..",
        "https://github.com/a/b?x",
        "https://github.com/a/b#x",
        "https://github.com/a/%2e",
        "https://127.0.0.1/a/b",
        "https://github.com/x/a;foo",
    ],
)
def test_url(url):
    with pytest.raises(source.Invalid):
        source.parse_url(url)


def archive(name, link=False, content=b"import os\n"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        info = zipfile.ZipInfo(name)
        info.filename = name
        if link:
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
        z.writestr(info, content)
    return buf.getvalue()


@pytest.mark.parametrize(
    "name,link",
    [
        ("x/../x.py", False),
        ("x/a.py", True),
        ("/tmp/y.py", False),
        ("x/dir\\z.py", False),
        ("x/empty.txt", False),
    ],
)
def test_archive(name, link):
    with pytest.raises(source.Invalid):
        source.extract(archive(name, link))


def test_size():
    with pytest.raises(source.Invalid):
        source.extract(archive("x/y.py", content=b"x" * 500001))


def test_limits(tmp_path):
    for program in ["import time;time.sleep(3)", "print('x'*40000)"]:
        with pytest.raises(Incomplete):
            run([sys.executable, "-I", "-c", program], tmp_path, timeout=1, limit=1000)


def test_bad_output(tmp_path, monkeypatch):
    import app.scanners as tools

    monkeypatch.setattr(tools, "version", lambda _: "test")
    monkeypatch.setattr(tools, "run", lambda *_: {"bad": True})
    result, rows = execute("Ruff", tmp_path, {}, None)
    assert not rows and result.status == "Incomplete"


def test_policy():
    tools = [ScannerExecution(scanner=x, status="Completed") for x in TOOLS]
    assert assess(tools, []).status == "INCOMPLETE"
    for tool in tools:
        tool.coverage = Coverage(state="Complete", eligible=1, analysed=1, skipped=0)
    assert assess(tools, []).status == "PASSED"
    tools[0].coverage.skipped = 1
    assert assess(tools, []).scores["Overall"] is None
    tools[0].coverage.skipped = 0
    high = Finding(scanner="Bandit", severity="High")
    assert assess(tools, [high]).status == "BLOCKED"
    assert (
        assess(tools, [Finding(scanner="pip-audit", severity="Unknown")]).status
        == "BLOCKED"
    )
    warning = assess(tools, [Finding(scanner="Ruff", severity="Low")] * 30)
    assert warning.status == "WARNING" and warning.scores["Code Quality"] == 0
    partial = assess(tools[:-1], [high])
    assert partial.status == "INCOMPLETE" and partial.scores["Overall"] is None


def wait(client, id):
    for _ in range(600):
        result = client.get(f"/api/scans/{id}").json()
        if result["status"] not in jobs.ACTIVE:
            return result
        time.sleep(0.15)
    pytest.fail("scan did not finish")


def test_api(client):
    assert client.get("/api/dashboard").json()["scans"] == 0
    assert (
        client.get("/api/health", headers={"Origin": "https://example.com"}).status_code
        == 403
    )
    assert client.post("/api/repositories", json={"url": "file:///etc"}).status_code == 422
    assert client.get("/api/scans/321").status_code == 404
    assert client.get("/openapi.json").status_code == 200


@pytest.mark.parametrize("name", ["seeded", "improved"])
def test_demo(client, name):
    path = "/api/repositories"
    body = {"demo": name}
    repo = client.post(path, json=body)
    assert repo.status_code == 201, repo.text
    assert client.post(path, json=body).status_code == 409
    url = path + "/" + str(repo.json()["id"])
    assert client.get(url).json()["latest"] is None
    created = client.post(url + "/scans")
    assert created.status_code == 202, created.text
    id = created.json()["id"]
    result = wait(client, id)
    print(name, result["status"], result["executions"], result["release"])
    assert result["files"] == 2
    assert all(
        x["status"] == "Completed"
        for x in result["executions"]
        if x["scanner"] != "pip-audit"
    )
    assert client.get(f"/api/scans/{id}/release").json() == result["release"]
    rows = client.get(f"/api/scans/{id}/findings").json()
    if name == "seeded":
        assert {"B101", "F401", "B324"} <= {f["rule"] for f in rows}
        url2 = "/api/findings/" + str(rows[0]["id"])
        assert client.get(url2).json() == rows[0]
        assert "Local" in client.post(url2 + "/explanation?generate=true").json()["source"]
    else:
        assert all(x["scanner"] == "pip-audit" for x in rows)
    if os.getenv("REQUIRE_AUDIT"):
        assert result["status"] == "Completed"
        if name == "seeded":
            assert any(f["scanner"] == "pip-audit" for f in rows)
    if result["status"] != "Completed":
        assert result["release"]["status"] == "INCOMPLETE"
    assert client.get("/api/dashboard").json()["scans"] == 1
    assert client.delete(url).status_code == 204
    assert client.get("/api/scans").json() == []
    with Session() as db:
        assert not db.query(Finding).count()


def test_public_snapshot(client, monkeypatch):
    monkeypatch.setattr(
        source, "github_head", lambda slug: ("main", "a" * 40, {"github_id": "9"})
    )
    monkeypatch.setattr(
        source,
        "fetch",
        lambda *_: archive("root/lib/app.py", content=b"import os\nraise RuntimeError()\n"),
    )
    repo = client.post(
        "/api/repositories", json={"url": "https://github.com/Example/Project.git"}
    ).json()
    assert repo["slug"] == "Example/Project"
    path = f"/api/repositories/{repo['id']}/scans"
    fingerprints = []
    for suffix in ["", "?repeat=1"]:
        id = client.post(path + suffix).json()["id"]
        scan = wait(client, id)
        assert scan["status"] == "Partially completed"
        assert scan["release"]["scores"]["Code Quality"] == 96
        rows = client.get(f"/api/scans/{id}/findings").json()
        assert rows[0]["path"] == "lib/app.py"
        fingerprints.append(rows[0]["fingerprint"])
    assert fingerprints[0] == fingerprints[1]
    change = client.get("/api/scans/2/comparison").json()
    assert (
        change["tools"] == ["Ruff"] and change["persistent"] == 1 and change["absent"] == 0
    )
    assert len(client.get("/api/scans").json()) == 2


def test_failure(client, monkeypatch):
    repo = client.post("/api/repositories", json={"demo": "seeded"}).json()

    def fail(*args):
        raise source.Invalid("Bad archive.")

    monkeypatch.setattr(jobs, "snapshot", fail)
    id = client.post(f"/api/repositories/{repo['id']}/scans").json()["id"]
    result = wait(client, id)
    assert result["release"]["status"] == "INCOMPLETE"
    assert result["error"] == "Bad archive."
    assert [e["state"] for e in result["trace"]["events"]] == [
        "Queued",
        "Preparing",
        "Failed",
    ]


def test_unsafe_manifest(tmp_path, monkeypatch):
    import app.scanners as tools

    monkeypatch.setattr(
        tools,
        "fixture",
        lambda _: {"requirements.txt": b"--extra-index-url https://example.org"},
    )
    with pytest.raises(Incomplete):
        list(tools.audit(tmp_path, {}, "seeded"))
    assert not list(tmp_path.iterdir())


def test_interrupted_recovery(client):
    from app.main import app
    from app.models import Scan
    from fastapi.testclient import TestClient

    repo = client.post("/api/repositories", json={"demo": "improved"}).json()
    with Session.begin() as db:
        db.add(
            Scan(
                repo_id=repo["id"],
                sha=repo["sha"],
                slug=repo["slug"],
                branch=repo["branch"],
                status="Running",
            )
        )
    assert client.post("/api/repositories/1/scans").status_code == 409
    assert client.delete("/api/repositories/1").status_code == 409
    with TestClient(app) as restarted:
        result = restarted.get("/api/scans/1").json()
        assert (
            result["release"]["status"] == "INCOMPLETE"
            and result["status"] == "Interrupted"
        )


def test_provider_boundary(monkeypatch):
    from app.services import explain, pilot

    calls = []

    def unavailable(*args, **kwargs):
        calls.append(kwargs["json"])
        raise TimeoutError

    monkeypatch.setattr(pilot.httpx, "stream", unavailable)
    answer = explain.explain(
        Finding(
            scanner="Ruff",
            rule="F401",
            severity="Low",
            evidence="sensitive evidence",
            description="untrusted input",
        ),
        True,
    )
    assert not calls and "Local guidance" in answer["source"]
    monkeypatch.setattr(pilot, "configured", lambda: True)
    monkeypatch.setenv("DEVGUARD_GROQ_PILOT_KEY", "synthetic")
    assert pilot.suggest(pilot.Groq())["mode"] == "Deterministic"
    assert (
        len(calls) == 1 and "sensitive" not in str(calls) and "untrusted" not in str(calls)
    )


def test_duplicate_advisories(tmp_path, monkeypatch):
    import app.scanners as tools

    pin = tools.fixture("seeded")["requirements.txt"].decode().strip()
    name, version = pin.split("==")
    duplicates = [
        {"id": "DEMO-1", "aliases": [alias], "fix_versions": [fix]}
        for alias, fix in [("A", "1"), ("B", "2")]
    ]
    monkeypatch.setattr(
        tools,
        "run",
        lambda *_: {
            "dependencies": [{"name": name, "version": version, "vulns": duplicates}]
        },
    )
    rows = list(tools.audit(tmp_path, {}, "seeded"))
    assert len(rows) == 1 and rows[0].fixes == ["1", "2"]
    assert "A, B" in rows[0].evidence
