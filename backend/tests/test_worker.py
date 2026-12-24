"""Disposable identities and bundled fixtures only."""

import hashlib
import io
import os
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import jwt
import pytest
from app import core
from app.isolated import analyze
from app.services import remote_protocol as wire
from app.services import worker_auth as auth
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException

SHA = "a" * 40


def archive(path="labels.py"):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        z.writestr(
            "synthetic-" + SHA + "/" + path.replace("\\", "|"),
            (core.ROOT / "demo/seeded/labels.py").read_bytes(),
        )
    # Windows ZipFile normalises backslashes before writing. Preserve the wire bytes.
    return data.getvalue().replace(b"a|demo.py", b"a\\demo.py")


@pytest.mark.parametrize(
    "path",
    [
        "../demo.py",
        "a/../demo.py",
        "a\\demo.py",
        "/demo.py",
        "c:/demo.py",
        "./demo.py",
        "a//demo.py",
    ],
)
def test_archive_rejects_unsafe_names(path):
    with pytest.raises(ValueError):
        wire.inspect_archive(archive(path), SHA)


@pytest.fixture(scope="module")
def sample():
    raw = archive()
    return wire.inspect_archive(raw, SHA), analyze(raw, "full")


def test_synthetic_isolated_path(sample):
    manifest, report = sample
    assert wire.validate(report, manifest, "full", report["version"])[0] == ["labels.py"]
    assert report["findings"][0]["rule"] == "F401"
    with pytest.raises(ValueError):
        wire.inspect_archive(archive(), "b" * 40)
    with pytest.raises(ValueError):
        wire.decode(b'{"x":1,"x":1}')


@pytest.mark.parametrize(
    "change",
    [
        {"score": 100},
        {"archive": "b" * 64},
        {"version": "x"},
        {"files": ["../x.py"]},
        {"analysed": 0},
        {"analysed": True},
        {"seconds": float("nan")},
        {"inventory": {}},
        {"findings": [{}] * 1501},
    ],
)
def test_bad_reports(sample, change):
    manifest, report = sample
    with pytest.raises(ValueError):
        wire.validate({**report, **change}, manifest, "full", report["version"])


@pytest.mark.parametrize(
    "change",
    [{"rule": "B001"}, {"severity": "High"}, {"index": 1}, {"line": 0}, {"excerpt": "x"}],
)
def test_bad_diagnostics(sample, change):
    manifest, report = sample
    with pytest.raises(ValueError):
        wire.validate(
            {**report, "findings": [{**report["findings"][0], **change}]},
            manifest,
            "full",
            report["version"],
        )


@pytest.fixture(scope="module")
def key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def token(key, **changes):
    now = int(time.time())
    fields = dict(
        sub="test",
        jti="test",
        iat=now,
        nbf=now - 10,
        exp=now + 300,
        iss=auth.ISSUER,
        aud=auth.AUDIENCE + "claim/" + hashlib.sha256(b"{}").hexdigest(),
        repository=auth.PROJECT,
        repository_id=auth.PROJECT_ID,
        repository_owner="Vineet375",
        actor_id="11",
        repository_owner_id="11",
        workflow_ref=auth.WORKFLOW,
        workflow_sha=SHA,
        sha=SHA,
        ref=auth.REF,
        ref_type="branch",
        event_name="workflow_dispatch",
        runner_environment="github-hosted",
        run_attempt="1",
        run_id="456",
    )
    return "Bearer " + jwt.encode(
        {**fields, **changes}, key, algorithm="RS256", headers={"kid": "test"}
    )


@pytest.fixture
def hosted(monkeypatch, key):
    monkeypatch.setattr(core, "DEMO", True)
    monkeypatch.setattr(core, "RENDER", True)
    monkeypatch.setattr(core, "REVISION", SHA)
    monkeypatch.setattr(auth, "signing_key", lambda kid: key.public_key())


@pytest.mark.parametrize(
    "change",
    [
        {"iss": "wrong"},
        {"aud": "wrong"},
        {"exp": 1},
        {"nbf": 4102444800},
        {"repository_id": "2"},
        {"repository": "fork/example"},
        {"workflow_ref": "another"},
        {"workflow_sha": "x"},
        {"sha": "x"},
        {"ref": "refs/heads/test"},
        {"run_attempt": "2"},
        {"run_id": "bad"},
        {"event_name": "pull_request"},
        {"actor_id": "22"},
        {"runner_environment": "self-hosted"},
        {"job_workflow_ref": "other"},
    ],
)
def test_wrong_identity(hosted, key, change):
    with pytest.raises(HTTPException) as exc:
        auth.verify(token(key, **change), "claim", b"{}")
    assert exc.value.status_code == 401


def test_signed_body_and_action(hosted, key):
    signed = token(key)
    assert auth.verify(signed, "claim", b"{}") == "456-1"
    for value, action, raw in [
        (signed, "fail", b"{}"),
        (signed, "claim", b"{ }"),
        (
            token(rsa.generate_private_key(public_exponent=65537, key_size=2048)),
            "claim",
            b"{}",
        ),
    ]:
        with pytest.raises(HTTPException):
            auth.verify(value, action, raw)


def test_desktop_worker_disabled(client):
    assert client.post("/api/worker/claim", json={}).status_code == 404


def test_restricted_queue(tmp_path):
    subprocess.run(
        [sys.executable, "-m", "tests_queue"],
        cwd=Path(__file__).resolve().parents[1],
        env={
            **os.environ,
            "DEVGUARD_DATA": str(tmp_path),
            "DEVGUARD_MODE": "demo",
            "DATABASE_URL": "",
            "DEVGUARD_ADMIN_UUID": "",
        },
        check=True,
        timeout=45,
    )


def test_host_signs_each_transition(monkeypatch, sample):
    import json
    import urllib.parse

    from scripts import independent_worker as worker

    monkeypatch.setenv(
        "ACTIONS_ID_TOKEN_REQUEST_URL", "https://example.invalid/issue?test=1"
    )
    monkeypatch.setenv("ACTIONS_ID_TOKEN_REQUEST_TOKEN", "test")
    requests = []
    audience = None

    def request(url, headers=None, body=None, limit=0):
        nonlocal audience
        if url.startswith("https://example.invalid/"):
            audience = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)["audience"][
                0
            ]
            return b'{"value":"fixture"}'
        if url.startswith("https://codeload.github.com/"):
            assert url.endswith("/pallets/markupsafe/zip/" + SHA) and not headers
            return raw
        assert (
            headers["Authorization"] == "Bearer fixture"
            and audience == url + "/" + hashlib.sha256(body).hexdigest()
        )
        requests.append(url.removeprefix(auth.AUDIENCE))
        if requests[-1] == "claim":
            return json.dumps(
                dict(
                    job="fixture",
                    grant="fixture",
                    version=worker.locked(),
                    binding=dict(
                        slug="pallets/markupsafe",
                        sha=SHA,
                        profile="full",
                        config="python-v2",
                    ),
                )
            ).encode()
        return b'{"accepted":true}'

    raw = archive()
    monkeypatch.setattr(worker, "request", request)
    monkeypatch.setattr(worker, "sandbox", analyze)
    worker.run()
    assert requests == ["claim", "prepare", "download", "analyze", "assess", "finish"]
