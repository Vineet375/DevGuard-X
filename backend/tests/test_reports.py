import hashlib
import json

import pytest
from app.models import Repository, Scan, Session, engine, now
from app.services.policy import assess
from sqlalchemy import event
from test_release_intelligence import missing, wait


def test_dashboard_queries(client):
    with Session.begin() as db:
        for i in range(12):
            slug = f"synthetic/sample{i}"
            repo = Repository(
                slug=slug,
                owner="synthetic",
                name=f"sample{i}",
                demo="seeded",
                branch="fixture",
                sha="a" * 64,
            )
            db.add(repo)
            db.flush()
            db.add(
                Scan(
                    repo_id=repo.id,
                    slug=slug,
                    branch="fixture",
                    sha=repo.sha,
                    status="Failed",
                    finished=now(),
                    release=assess([], []),
                )
            )
    calls = []

    def count(*args):
        calls.append(1)

    event.listen(engine, "before_cursor_execute", count)
    try:
        result = client.get("/api/dashboard").json()
    finally:
        event.remove(engine, "before_cursor_execute", count)
    print("12 repositories, SQL statements", len(calls))
    assert len(calls) <= 6
    assert (
        result["scans"] == len(result["latest"]) == result["releases"]["INCOMPLETE"] == 12
    )


@pytest.mark.parametrize("name", ["seeded", "improved"])
def test_export(client, name):
    repo = client.post("/api/repositories", json={"demo": name}).json()
    sid = client.post(f"/api/repositories/{repo['id']}/scans").json()["id"]
    original = wait(client, sid)
    path = f"/api/scans/{sid}/report"
    data = client.post(path, json={}).json()
    report = data["report"]
    assert (
        hashlib.sha256(
            json.dumps(report, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        == data["sha256"]
    )
    assert report["sha"] == original["sha"] and report["repository"] == original["slug"]
    assert report["release"]["scores"] == original["release"]["scores"]
    assert (
        report["release"]["decision"]
        == original["release"]["status"]
        == report["gate"]["outcome"]
    )
    assert report["environment"].startswith("Application worker")
    assert len(report["executions"]) == 3
    findings = client.get(f"/api/scans/{sid}/findings").json()
    assert {t["finding"]: t["file"] for t in report["tasks"] if t["finding"]} == {
        f["id"]: f["path"] for f in findings
    }
    strict = client.post(path, json={"template": "strict"}).json()["report"]
    assert strict["gate"]["outcome"] == "INCOMPLETE"
    assert report["release"] == strict["release"]
    if name == "seeded":
        quality = client.post(path, json={"template": "quality", "minimum": 97}).json()[
            "report"
        ]
        assert quality["gate"]["outcome"] == "BLOCKED"
        for field in ("maximum", "require_review"):
            custom = client.post(
                path,
                json={
                    "template": "quality",
                    field: "Informational" if field == "maximum" else True,
                },
            ).json()["report"]
            assert custom["gate"]["outcome"] == "BLOCKED"
    else:
        assert (
            client.post(path, json={"template": "quality"}).json()["report"]["gate"][
                "outcome"
            ]
            == "PASSED"
        )


@pytest.mark.parametrize(
    "data",
    [
        {"minimum": 101},
        {"minimum": True},
        {"template": "ignore"},
        {"release": "PASSED"},
        {"block_new": "false"},
        {"maximum": "Unknown"},
    ],
)
def test_invalid_policy(client, data):
    assert client.post(missing(client) + "/report", json=data).status_code == 422


def test_report_missing(client):
    url = missing(client) + "/report"
    with Session.begin() as db:
        scan = db.query(Scan).one()
        scan.branch = "token-private"
    for template in ("standard", "strict", "quality"):
        response = client.post(url, json={"template": template, "minimum": 0})
        assert response.json()["report"]["gate"]["outcome"] == "INCOMPLETE"
        assert "token-private" not in response.text


def test_new_policy(client):
    from types import SimpleNamespace as Obj

    from app.services.reports import Policy, gate

    scan = Obj(
        release=Obj(scores={"Code Quality": 96}),
        executions=[
            Obj(
                scanner="Ruff",
                status="Completed",
                coverage=Obj(state="Complete", eligible=1, analysed=1, skipped=0),
            )
        ],
    )
    task = Obj(finding=1, scanner="Ruff", severity="Low", change="New")
    plan = Obj(tasks=[task], comparison=Obj(tools=["Ruff"]))
    policy = Policy(template="quality", block_new=True)
    assert gate(scan, plan, policy)["outcome"] == "BLOCKED"
    task.change = "Persistent"
    assert gate(scan, plan, policy)["outcome"] == "PASSED"


def test_incomplete_report_with_syntax_and_inventory(client):
    from app.models import Finding, Selection

    url = missing(client)
    with Session.begin() as db:
        scan = db.query(Scan).one()
        scan.selection = Selection(
            profile="full",
            config="fixture",
            excluded=3,
            inventory=dict(
                manifests=1,
                pins=0,
                declarations=2,
                unresolved=2,
                reasons={"unpinned package": 2},
            ),
        )
        scan.files = 2
        for i, rule in enumerate(["invalid-syntax", "F811", "E722", "F401"]):
            db.add(
                Finding(
                    repo_id=scan.repo_id,
                    scan_id=scan.id,
                    scanner="Ruff",
                    category="Code Quality",
                    rule=rule,
                    path="sources/" + ("a" * 190) + ".py",
                    line=i + 1,
                    title="fixture",
                    description="fixture",
                    reference="fixture",
                    evidence="fixture",
                    severity="Medium",
                )
            )
    report = client.post(url + "/report", json={}).json()["report"]
    assert report["selected"] == 2 and report["excluded"] == 3
    assert report["inventory"]["unresolved"] == 2 and report["syntax_files"] == 1
    assert report["gate"]["outcome"] == "INCOMPLETE"
    assert report["release"]["scores"]["Overall"] is None
    assert "syntax" in report["next_step"]
    assert {t["title"] for t in report["tasks"] if t["finding"]} == {
        "Unused import",
        "Redefined unused name",
        "Bare exception handler",
        "Python syntax error",
    }
    assert len([t for t in report["tasks"] if t["priority"] == "Gap"]) == 3
    assert client.get(url + "/intelligence").json()["next_step"] == report["next_step"]
