from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.schema import CreateSchema

from . import core


def postgres_url(raw):
    try:
        url = make_url(raw)
        if (
            url.drivername not in {"postgres", "postgresql", "postgresql+psycopg"}
            or not url.host
            or not url.database
        ):
            raise ValueError
        if set(url.query) - {"sslmode"}:
            raise ValueError
        local = url.host in {"localhost", "127.0.0.1", "::1"}
        ssl = url.query.get("sslmode", "prefer" if local and not core.RENDER else "require")
        if ssl not in {
            "require",
            "verify-ca",
            "verify-full",
        } and not (local and not core.RENDER and ssl == "prefer"):
            raise ValueError
        return url.set(drivername="postgresql+psycopg", query={"sslmode": ssl})
    except Exception:
        raise RuntimeError(
            "Invalid DATABASE_URL. Use a PostgreSQL session URI with TLS."
        ) from None


def make_engine():
    if core.DATABASE_URL:
        return create_engine(
            postgres_url(core.DATABASE_URL),
            pool_pre_ping=True,
            pool_size=3,
            max_overflow=1,
            pool_timeout=5,
            pool_recycle=300,
            connect_args={"connect_timeout": 5, "prepare_threshold": None},
            hide_parameters=True,
        )
    core.DATA.mkdir(exist_ok=True, parents=True)
    name = "devguard-demo.db" if core.DEMO else "devguard.db"
    db = create_engine(
        URL.create("sqlite", database=str(core.DATA / name)),
        connect_args={"check_same_thread": False, "timeout": 10},
    )

    @event.listens_for(db, "connect")
    def foreign_keys(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")

    return db


engine = make_engine()
SCHEMA = ("devguard_demo" if core.DEMO else "devguard_local") if core.DATABASE_URL else None


def initialize(metadata):
    # Do not modify the existing local schema, or create tables in Supabase's public schema.
    with engine.begin() as conn:
        if SCHEMA and not inspect(conn).has_schema(SCHEMA):
            conn.execute(CreateSchema(SCHEMA, if_not_exists=True))
        additions = {
            "accounts",
            "repository_policy",
            "admin_audit",
            "account_restrictions",
            "repository_info",
            "run_trace",
            "remote_jobs",
            "task_reviews",
            "repository_requests",
        }
        metadata.create_all(
            conn, tables=[t for t in metadata.sorted_tables if t.name not in additions]
        )
        migrate_accounts_v1(conn, metadata, additions)
        inspector = inspect(conn)
        for table in metadata.sorted_tables:
            names = {
                column["name"]
                for column in inspector.get_columns(table.name, schema=SCHEMA)
            }
            if set(table.columns.keys()) - names:
                raise RuntimeError(
                    "Database schema is incompatible. Review migration requirements."
                )


def migrate_accounts_v1(conn, metadata, additions):
    """Additive, repeatable v1. Leave legacy visitor and scan rows untouched."""
    for table in metadata.sorted_tables:
        if table.name in additions:
            table.create(conn, checkfirst=True)
            if SCHEMA and core.RENDER:
                conn.execute(
                    text(
                        f"REVOKE ALL ON TABLE {SCHEMA}.{table.name} FROM PUBLIC, anon, authenticated"
                    )
                )
                conn.execute(
                    text(f"ALTER TABLE {SCHEMA}.{table.name} ENABLE ROW LEVEL SECURITY")
                )
