import json
from contextlib import contextmanager

import httpx
import pytest
from app import access
from app.scanners import item, project_lock
from app.services import snapshots
from app.services.explain import explain
from app.services.policy import assess
from test_coverage import bundle
from test_platform import wait


@pytest.mark.parametrize(
    "invalid",
    ["*", "http://example/a", "x/../bad", "x/.git", "a/b,c/d.git", "a/b,", "x/y," * 11],
)
def test_expansion_fails_closed(invalid):
    assert access.configured(invalid) == access.DEFAULTS


def test_configured_repos(monkeypatch):
    extra = access.configured("example/reviewed,Example/Reviewed")
    assert len(extra) == len(access.DEFAULTS) + 1
    monkeypatch.setattr(access, "APPROVED", extra)
    assert access.approved("EXAMPLE/REVIEWED") == "example/reviewed"
    assert not access.approved("example/other")


def inventory(files):
    return snapshots.extract(bundle({"a.py": "pass", **files})).inventory


def test_nested_pins_without_resolution():
    inv = inventory(
        {
            "backend/requirements.txt": "A_B==1.2 # locked\n-r other.txt\n-e .\n",
            "requirements/dev.txt": "a-b==1.2\nb==1.1\n",
            "requirements-prod.lock": "c==2.0",
            "pyproject.toml": '[project]\ndependencies=["D == 2.0.0", "x>=5", "a @ https://example.org"]',
            "requirements.in": "q==1.2; os_name=='nt'\n--index-url https://example.org",
        }
    )
    assert set(inv.pins) == {("a-b", "1.2"), ("b", "1.1"), ("c", "2.0"), ("d", "2.0.0")}
    assert inv.count == 5 and sum(inv.reasons.values()) == 6
    assert len(inv.pins[("a-b", "1.2")]) == 2


def test_malformed_or_limited():
    inv = inventory(
        {
            "requirements.txt": "a==1.0\n" * 5000,
            "pyproject.toml": "[[[",
            "setup.py": "raise AssertionError()",
            "nested/requirements.in": b"\xff",
        }
    )
    assert not inv.pins and sum(inv.reasons.values()) == 4


def test_profiles_and_history(client, monkeypatch):
    monkeypatch.setattr(
        snapshots, "github_head", lambda _: ("main", "f" * 40, {"github_id": "9"})
    )
    monkeypatch.setattr(
        snapshots,
        "fetch",
        lambda *_: bundle(
            {
                "app/a.py": "pass",
                "tests/check.py": "pass",
                "test_main.py": "pass",
                "demo/seeded/labels.py": "import os",
                "demo/seeded/requirements.txt": "example==1.2",
                "backend/requirements.txt": "test==1.0",
                ".ruff.toml": "ignored",
                ".bandit": "ignored",
            }
        ),
    )
    repo = client.post(
        "/api/repositories", json={"url": "https://github.com/example/approved"}
    ).json()
    path = f"/api/repositories/{repo['id']}/scans"
    assert client.post(path + "?profile=unknown").status_code == 422
    for profile, n, pins in [
        ("full", 4, 2),
        ("application", 1, 1),
        ("tests", 2, 0),
        ("fixtures", 1, 1),
    ]:
        scan = wait(client, client.post(path + "?profile=" + profile).json()["id"])
        assert scan["selection"]["profile"] == profile
        assert scan["selection"]["excluded"] == 4 - n and scan["files"] == n
        assert scan["selection"]["inventory"]["pins"] == pins
        assert scan["release"]["scores"]["Overall"] is None
        if profile == "application":
            change = client.get("/api/scans/2/comparison").json()
            assert not change["compatible"] and not change["tools"]
            assert (
                change["unknown"] == 1 and change["resolved"] == 0 and not change["deltas"]
            )
    assert client.post(path + "?repeat=4&profile=full").status_code == 422
    scan = wait(client, client.post(path + "?repeat=4").json()["id"])
    assert scan["selection"]["profile"] == "fixtures"
    change = client.get("/api/scans/5/comparison").json()
    assert change["compatible"] and change["persistent"] == 1
    assert client.get("/api/scans/1").json()["selection"]["excluded"] == 0


def test_demo_profile_denied(client):
    client.post("/api/repositories", json={"demo": "seeded"})
    assert client.post("/api/repositories/1/scans?profile=application").status_code == 422


def stub(monkeypatch, replies):
    calls = []
    monkeypatch.setattr(
        project_lock, "trusted", lambda: {("alpha", "1.0"), ("beta", "2.0")}
    )

    @contextmanager
    def stream(self, method, url):
        assert method == "GET" and not self.follow_redirects and not self.trust_env
        calls.append(url)
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        code, body = reply
        yield httpx.Response(
            code, request=httpx.Request(method, url), stream=httpx.ByteStream(body)
        )

    monkeypatch.setattr(httpx.Client, "stream", stream)
    return calls


def good():
    return (
        200,
        json.dumps(
            {
                "info": {"name": "Alpha", "version": "1.0"},
                "vulnerabilities": [
                    {"id": "PYSEC-DEMO-1", "aliases": ["ID-A"], "fixed_in": ["1.1"]},
                    {"id": "ID-A", "aliases": ["ID-B"], "fixed_in": ["1.2"]},
                    {"id": "WITHDRAWN", "withdrawn": "2026-01-01", "fixed_in": []},
                ],
            }
        ).encode(),
    )


def test_partial_preserves_blocker(monkeypatch):
    calls = stub(monkeypatch, [good(), (429, b"")])
    inv = inventory({project_lock.LOCK: "# lock\nalpha==1.0\nbeta==2.0\nother==3.0"})
    run, rows = project_lock.check(inv, item)
    assert calls == [
        "https://pypi.org/pypi/alpha/1.0/json",
        "https://pypi.org/pypi/beta/2.0/json",
    ]
    assert (
        run.coverage.state == "Partial"
        and run.coverage.checked
        and run.coverage.skipped == 2
    )
    assert "rate limit" in run.detail and len(rows) == 1
    row = rows[0]
    assert row.line == 2 and row.version == "1.0" and row.severity == "Unknown"
    assert (
        row.fixes == ["1.1", "1.2"]
        and "ID-B" in row.evidence
        and row.rule == "PYSEC-DEMO-1"
    )
    assert explain(row, False)["verification"]
    release = assess([run], rows)
    assert release.status == "INCOMPLETE" and release.scores["Dependencies"] is None
    assert any(c["status"] == "BLOCKED" for c in release.checks)


@pytest.mark.parametrize(
    "reply",
    [
        (302, b""),
        (429, b""),
        (200, b"{}"),
        (200, b"x" * 750001),
        httpx.ReadTimeout("timeout"),
    ],
)
def test_unavailable_lookup(monkeypatch, reply):
    stub(monkeypatch, [reply])
    run, rows = project_lock.check(inventory({project_lock.LOCK: "alpha==1.0"}), item)
    assert run.coverage.state == "Failed" and run.coverage.analysed == 0
    assert not rows and run.status != "Completed"


def test_untrusted_pin_never_sent(monkeypatch):
    calls = stub(monkeypatch, [])
    run, _ = project_lock.check(
        inventory({"requirements.txt": "alpha==1.0", project_lock.LOCK: "other==1.0"}), item
    )
    assert not calls and run.coverage.state == "Unsupported"


def test_complete_scoped_dependency_result(monkeypatch):
    stub(monkeypatch, [good()])
    run, rows = project_lock.check(inventory({project_lock.LOCK: "alpha==1.0"}), item)
    assert run.coverage.state == "Complete" and run.status == "Completed"
    assert assess([run], rows).scores["Dependencies"] == 92


def test_distinguish_constraints_from_unpinned():
    summary = inventory(
        {"requirements-dev.txt": "one>=1.0,<2\ntwo\nthree==2.1\n-r base.txt"}
    ).summary()
    assert summary["unresolved"] == 3 and summary["pins"] == 1
    assert summary["reasons"] == {
        "unpinned package": 1,
        "version constraint": 1,
        "unresolved or unsupported declaration": 1,
    }
