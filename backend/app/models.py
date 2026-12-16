from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    Column,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    create_engine,
    event,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

from .core import DATA


def now():
    return datetime.now(UTC).isoformat()


engine = create_engine(
    f"sqlite:///{DATA / 'devguard.db'}",
    connect_args={"check_same_thread": False, "timeout": 10},
)


@event.listens_for(engine, "connect")
def foreign_keys(conn, _):
    conn.execute("PRAGMA foreign_keys=ON")


Session = sessionmaker(engine, expire_on_commit=False)
Base = declarative_base()


def fk(table):
    return Column(
        Integer,
        ForeignKey(table + ".id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )


class Repository(Base):
    __tablename__ = "repositories"
    id = Column(Integer, primary_key=True)
    slug = Column(String(collation="NOCASE"), unique=True, nullable=False)
    owner = Column(String)
    name = Column(String)
    url = Column(String)
    demo = Column(String)
    branch = Column(String)
    sha = Column(String)
    created = Column(String, default=now)
    scans = relationship("Scan", passive_deletes="all", order_by="Scan.id.desc()")


class Scan(Base):
    __tablename__ = "scans"
    id = Column(Integer, primary_key=True)
    repo_id = fk("repositories")
    slug = Column(String)
    sha = Column(String)
    branch = Column(String)
    status = Column(String, index=True, default="Pending")
    started = Column(String, default=now)
    finished = Column(String)
    error = Column(String)
    files = Column(Integer, default=0)
    executions = relationship("ScannerExecution", passive_deletes="all")
    findings = relationship("Finding", passive_deletes="all")
    release = relationship("ReleaseAssessment", uselist=False, passive_deletes="all")


class ScannerExecution(Base):
    __tablename__ = "executions"
    id = Column(Integer, primary_key=True)
    scan_id = fk("scans")
    scanner = Column(String)
    status = Column(String)
    detail = Column(String)
    seconds = Column(JSON)
    version = Column(String)


class Finding(Base):
    __tablename__ = "findings"
    id = Column(Integer, primary_key=True)
    scan_id = fk("scans")
    repo_id = fk("repositories")
    scanner = Column(String)
    category = Column(String)
    rule = Column(String)
    title = Column(String)
    description = Column(String)
    severity = Column(String, index=True)
    original = Column(String)
    confidence = Column(String)
    path = Column(String)
    line = Column(Integer)
    package = Column(String)
    version = Column(String)
    fixes = Column(JSON)
    evidence = Column(String)
    reference = Column(String)
    fingerprint = Column(String, index=True)
    detected = Column(String, default=now)


class ReleaseAssessment(Base):
    __tablename__ = "assessments"
    id = Column(Integer, primary_key=True)
    scan_id = fk("scans")
    status = Column(String)
    scores = Column(JSON)
    checks = Column(JSON)
    counts = Column(JSON)
    __table_args__ = (UniqueConstraint("scan_id"),)
