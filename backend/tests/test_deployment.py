import os
import subprocess
import sys
from pathlib import Path

import pytest
from app import __main__ as startup
from app import core
from app.database import initialize, postgres_url
from app.models import Base, Repository, Session
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable


@pytest.mark.parametrize(
    "value",
    [
        "*",
        "https://*.vercel.app",
        "https://example.org/path",
        "http://bad.test",
        "https://devguard-x.vercel.app",
    ],
)
def test_local_cors_refuses_nonlocal_or_invalid(value):
    with pytest.raises(RuntimeError):
        core.origins(value)


def test_postgres_settings():
    for scheme in ["postgres", "postgresql", "postgresql+psycopg"]:
        url = postgres_url(f"{scheme}://db.example.org:5432/postgres")
        assert url.drivername == "postgresql+psycopg" and url.query["sslmode"] == "require"
    with pytest.raises(RuntimeError):
        postgres_url("postgres://db.example.org/postgres?sslmode=disable")
    with pytest.raises(RuntimeError):
        postgres_url("sqlite:///test.db")
    ddl = str(CreateTable(Repository.__table__).compile(dialect=postgresql.dialect()))
    assert "NOCASE" not in ddl


def test_sqlite_reinitialization(client):
    assert client.post("/api/repositories", json={"demo": "seeded"}).status_code == 201
    initialize(Base.metadata)
    with Session() as db:
        assert db.query(Repository).one().slug == "synthetic/seeded"


def test_render_cannot_select_local():
    result = subprocess.run(
        [sys.executable, "-c", "import app.core"],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "RENDER": "true", "DEVGUARD_MODE": "local"},
        capture_output=True,
        timeout=10,
    )
    assert result.returncode != 0 and b"DEVGUARD_MODE=demo" in result.stderr


@pytest.mark.parametrize(
    "demo, host, port", [(False, "127.0.0.1", 8000), (True, "0.0.0.0", 12345)]
)
def test_binding(monkeypatch, demo, host, port):
    monkeypatch.setenv("PORT", "12345")
    monkeypatch.delenv("DEVGUARD_CONTAINER", raising=False)
    monkeypatch.setattr(core, "DEMO", demo)
    options = {}
    monkeypatch.setattr(
        startup.uvicorn, "run", lambda app, **kwargs: options.update(kwargs)
    )
    startup.main()
    assert options["host"] == host and options["port"] == port and options["workers"] == 1


def test_driver_and_render_config():
    # No network connection or credentials. Compile the deployment model graph.
    code = """
from app import core
from app.database import engine, SCHEMA
from app.models import Base
from sqlalchemy.schema import CreateTable
assert engine.dialect.driver=="psycopg"
assert core.DEMO and "example.onrender.com" in core.HOSTS
assert SCHEMA=="devguard_demo"
for table in Base.metadata.sorted_tables:
    assert "devguard_demo." in str(CreateTable(table).compile(engine))
"""
    subprocess.run(
        [sys.executable, "-c", code],
        cwd=Path(__file__).resolve().parents[1],
        env={
            **os.environ,
            "RENDER": "true",
            "RENDER_EXTERNAL_HOSTNAME": "example.onrender.com",
            "DEVGUARD_MODE": "demo",
            "DATABASE_URL": "postgresql://db.example.org/postgres",
        },
        check=True,
        timeout=20,
    )


def test_restricted_process(tmp_path):
    # Import-time mode selection is deliberate. Test in a fresh interpreter and storage.
    subprocess.run(
        [sys.executable, "-m", "tests_demo"],
        cwd=Path(__file__).resolve().parents[1],
        env={
            **os.environ,
            "DEVGUARD_DATA": str(tmp_path),
            "DEVGUARD_MODE": "demo",
            "DEVGUARD_MODEL": "configured",
            "DEVGUARD_API_KEY": "test-only",
        },
        check=True,
        timeout=95,
    )
