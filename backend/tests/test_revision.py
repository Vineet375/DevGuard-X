import json

import pytest
from app.schemas import Revision
from app.services import snapshots
from test_coverage import bundle
from test_platform import wait

tip = "b" * 40
old = "a" * 40


def metadata(**changes):
    return {
        **dict(
            private=False,
            visibility="public",
            full_name="Sample/Widget",
            id=101,
            size=35,
            default_branch="main",
            language="Python",
            description="Widget",
            updated_at="2026-01-01T00:00:00Z",
        ),
        **changes,
    }


def remote(monkeypatch, *, ancestor=old, **changes):
    calls = []

    def fetch(url, *args):
        calls.append(url)
        if url.startswith("https://codeload.github.com/"):
            return bundle(
                {
                    "src/a.py": "pass",
                    "README.md": "read",
                    "requirements.txt": "name==1.0\nother>=2",
                }
            )
        if "/branches/" in url:
            value = dict(
                name=url.split("/branches/")[1].replace("%2F", "/"), commit=dict(sha=tip)
            )
        elif "/compare/" in url:
            value = dict(status="ahead", merge_base_commit=dict(sha=ancestor))
        else:
            value = metadata(**changes)
        return json.dumps(value).encode()

    monkeypatch.setattr(snapshots, "fetch", fetch)
    return calls


@pytest.mark.parametrize(
    "url", ["sample/widget", "https://github.com/sample/widget.git/", "sample/widget/"]
)
def test_canonical(url):
    assert snapshots.parse_url(url) == "sample/widget"


@pytest.mark.parametrize(
    "value",
    [
        "org/repo.git.git",
        "org/.git",
        "x/y/z",
        "x/%2f",
        "user@host/name",
        "a/..",
        "x/y?branch=z",
    ],
)
def test_bad_slug(value):
    with pytest.raises(snapshots.Invalid):
        snapshots.parse_url(value)


@pytest.mark.parametrize(
    "ref", ["../main", "a/.git", "a.lock", "x%2fy", "a//b", "a?b", "a..b", "a/"]
)
def test_unsafe_branch(monkeypatch, ref):
    calls = remote(monkeypatch)
    with pytest.raises(snapshots.Invalid):
        snapshots.github_head("sample/widget", Revision(branch=ref))
    assert not calls


@pytest.mark.parametrize(
    "changes",
    [
        {"private": True},
        {"size": 50001},
        {"visibility": "internal"},
        {"full_name": "other/widget"},
    ],
)
def test_metadata_rejected(monkeypatch, changes):
    calls = remote(monkeypatch, **changes)
    with pytest.raises(snapshots.Invalid):
        snapshots.github_head("sample/widget")
    assert len(calls) == 1


def test_revision_history(client, monkeypatch):
    calls = remote(monkeypatch)
    repo = client.post("/api/repositories", json={"url": "sample/widget"}).json()
    assert repo["url"] == "https://github.com/sample/widget"
    assert repo["info"]["details"]["tip"] == tip
    path = f"/api/repositories/{repo['id']}/scans"
    body = dict(branch="release/v1", commit=old)
    assert client.post(path, json={"commit": "bad"}).status_code == 422
    result = client.post(path, json=body).json()
    run = wait(client, result["id"])
    assert run["branch"] == "release/v1" and run["sha"] == old
    assert calls[-3].endswith("/branches/release%2Fv1")
    assert calls[-2].endswith(f"/compare/{old}...{tip}?per_page=1")
    assert calls[-1].endswith("/zip/" + old)
    trace = run["trace"]
    assert trace["github_id"] == "101" and "Application worker" in trace["environment"]
    assert trace["discovery"]["files"] == 3 and trace["discovery"]["non_python"] == 2
    assert [e["state"] for e in trace["events"]] == [
        "Queued",
        "Preparing",
        "Downloading",
        "Analyzing",
        "Assessing",
        "Partially completed",
    ]
    inventory = run["selection"]["inventory"]
    assert inventory["declarations"] == 2 and inventory["unresolved"] == 1
    assert run["release"]["scores"]["Overall"] is None
    assert client.post(path + "?repeat=1", json=body).status_code == 422
    second = wait(client, client.post(path).json()["id"])
    assert second["sha"] == tip
    comparison = client.get(f"/api/scans/{second['id']}/comparison").json()
    assert not comparison["compatible"] and not comparison["tools"]
    assert client.get("/api/scans/1").json()["sha"] == old
    remote(monkeypatch, ancestor=tip)
    assert client.post(path, json=body).status_code == 422
    remote(monkeypatch, id=888)
    assert client.post(path).status_code == 409


def test_empty_body_preserves_fixture_and_repeat(client, monkeypatch):
    from app.services import jobs

    def stop(*args):
        raise snapshots.Invalid("Fixture stop.")

    monkeypatch.setattr(jobs, "snapshot", stop)
    repo = client.post("/api/repositories", json={"demo": "seeded"}).json()
    path = f"/api/repositories/{repo['id']}/scans"
    for route in [path, path + "?repeat=1"]:
        assert client.post(route, json={"branch": "main"}).status_code == 422
        assert client.post(route, json={"commit": old}).status_code == 422
        response = client.post(route, json={})
        assert response.status_code == 202
        run = wait(client, response.json()["id"])
        assert run["sha"] == repo["sha"]
        assert run["error"] == "Fixture stop."


def test_saved_revision_requires_the_exact_pair(client, monkeypatch):
    remote(monkeypatch)
    repo = client.post("/api/repositories", json={"url": "sample/widget"}).json()
    path = f"/api/repositories/{repo['id']}/scans"
    body = dict(saved=True, branch="main", commit=tip)
    calls = remote(monkeypatch)
    for forged in [dict(commit=old), dict(branch="other")]:
        assert client.post(path, json={**body, **forged}).status_code == 409
    assert client.post(path + "?repeat=1", json=body).status_code == 422
    run = wait(client, client.post(path + "?profile=application", json=body).json()["id"])
    assert run["selection"]["profile"] == "application"
    assert run["sha"] == tip and run["branch"] == "main"
    assert calls == ["https://codeload.github.com/sample/widget/zip/" + tip]


def test_metadata_headers_and_limits(monkeypatch):
    import secrets

    monkeypatch.setattr(snapshots, "RENDER", True)
    monkeypatch.setenv("DEVGUARD_GITHUB_READ_TOKEN", "github_pat_" + secrets.token_hex(30))
    for url in ("https://api.github.com/repos/x/y", snapshots.QUOTA_URL):
        assert "Authorization" in snapshots.github_headers(url)
    for url in (
        "https://codeload.github.com/x/y/zip/" + tip,
        "https://api.github.com.example/repos/x/y",
    ):
        assert "Authorization" not in snapshots.github_headers(url)
    monkeypatch.setattr(
        snapshots,
        "fetch",
        lambda url: json.dumps(
            dict(
                resources=dict(
                    core=dict(limit=60, remaining=2, reset=1800000000, unused="private")
                )
            )
        ),
    )
    assert set(snapshots.quota()) == {"remaining", "limit", "reset"}
    monkeypatch.setattr(snapshots, "RENDER", False)
    assert "Authorization" not in snapshots.github_headers(snapshots.QUOTA_URL)


@pytest.mark.parametrize(
    "overrides",
    [
        {"truncated": True},
        {"sha": old},
        {"tree": [{}]},
        {"tree": [{}] * 4001},
    ],
)
def test_metadata_counts_never_guess_zero(monkeypatch, overrides):
    data = {"truncated": False, "sha": tip, "tree": [], **overrides}
    monkeypatch.setattr(snapshots, "fetch", lambda _: json.dumps(data))
    assert (
        snapshots.tree_summary(
            "https://api.github.com/repos/sample/widget", {"commit": {"tree": {"sha": tip}}}
        )
        is None
    )


def test_metadata_only_non_python(monkeypatch):
    data = {
        "truncated": False,
        "sha": tip,
        "tree": [dict(mode="100644", type="blob", path="package.json")],
    }
    monkeypatch.setattr(snapshots, "fetch", lambda _: json.dumps(data))
    assert snapshots.tree_summary(
        "https://api.github.com/repos/sample/widget", {"commit": {"tree": {"sha": tip}}}
    ) == dict(files=1, python=0)
