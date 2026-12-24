from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

from . import core
from .database import SCHEMA, engine


def now():
    return datetime.now(UTC).isoformat()


Session = sessionmaker(engine, expire_on_commit=False)
Base = declarative_base(metadata=MetaData(schema=SCHEMA))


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
    slug = Column(
        String().with_variant(String(collation="NOCASE"), "sqlite"), nullable=False
    )
    if core.DEMO:
        visitor = Column(String(64), nullable=False, index=True)
        __table_args__ = (UniqueConstraint("visitor", "slug"),)
    else:
        __table_args__ = (
            UniqueConstraint("slug"),
            Index("uq_repo_slug_lower", func.lower(slug), unique=True).ddl_if(
                dialect="postgresql"
            ),
        )
    owner = Column(String)
    name = Column(String)
    url = Column(String)
    demo = Column(String)
    branch = Column(String)
    sha = Column(String)
    created = Column(String, default=now)
    info = relationship(
        "RepositoryInfo", uselist=False, passive_deletes="all", lazy="joined"
    )
    scans = relationship("Scan", passive_deletes="all", order_by="Scan.id.desc()")


class Scan(Base):
    __tablename__ = "scans"
    id = Column(Integer, primary_key=True)
    repo_id = fk("repositories")
    slug = Column(String)
    sha = Column(String)
    branch = Column(String)
    status = Column(String, index=True, default="Queued")
    started = Column(String, default=now)
    finished = Column(String)
    error = Column(String)
    files = Column(Integer, default=0)
    remote = relationship("RemoteJob", uselist=False, passive_deletes="all")
    trace = relationship("RunTrace", uselist=False, passive_deletes="all", lazy="joined")
    selection = relationship(
        "Selection", uselist=False, passive_deletes="all", lazy="joined"
    )
    executions = relationship("ScannerExecution", passive_deletes="all")
    findings = relationship("Finding", passive_deletes="all")
    release = relationship("ReleaseAssessment", uselist=False, passive_deletes="all")


class Selection(Base):
    __tablename__ = "scan_selection"
    id = Column(Integer, primary_key=True)
    scan_id = fk("scans")
    __table_args__ = (UniqueConstraint("scan_id"),)
    profile = Column(String, nullable=False)
    config = Column(String, nullable=False)
    excluded = Column(Integer)
    inventory = Column(JSON)


class ScannerExecution(Base):
    __tablename__ = "executions"
    id = Column(Integer, primary_key=True)
    scan_id = fk("scans")
    scanner = Column(String)
    status = Column(String)
    detail = Column(String)
    seconds = Column(JSON)
    version = Column(String)
    coverage = relationship("Coverage", uselist=False, passive_deletes="all")


class Coverage(Base):
    # Additive table. Historical executions have no coverage measurements.
    __tablename__ = "execution_coverage"
    id = Column(Integer, primary_key=True)
    execution_id = fk("executions")
    __table_args__ = (UniqueConstraint("execution_id"),)
    state = Column(String, nullable=False)
    units = Column(String, nullable=False)
    eligible = Column(Integer, nullable=False)
    analysed = Column(Integer, nullable=False)
    skipped = Column(Integer, nullable=False)
    findings = Column(Integer, nullable=False)
    scope = Column(String, nullable=False)
    source = Column(String)
    checked = Column(String)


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


class Account(Base):
    __tablename__ = "accounts"
    uid = Column(String(36), primary_key=True)
    name = Column(String(60), nullable=False, default="")
    admin = Column(Boolean, nullable=False, default=False)
    approved = Column(Boolean, nullable=False, default=False)
    restriction = relationship("Restriction", uselist=False, lazy="joined")
    created = Column(String, nullable=False, default=now)


class Restriction(Base):
    __tablename__ = "account_restrictions"
    uid = Column(ForeignKey("accounts.uid"), primary_key=True)
    status = Column(String(12), nullable=False)


class Policy(Base):
    __tablename__ = "repository_policy"
    slug = Column(String(140), primary_key=True)
    enabled = Column(Boolean, nullable=False)


class Audit(Base):
    __tablename__ = "admin_audit"
    id = Column(Integer, primary_key=True)
    actor = Column(String(36), nullable=False)
    target = Column(String(140), nullable=False)
    action = Column(String, nullable=False)
    created = Column(String, nullable=False, default=now)


class RepositoryInfo(Base):
    __tablename__ = "repository_info"
    repo_id = Column(ForeignKey("repositories.id", ondelete="CASCADE"), primary_key=True)
    details = Column(JSON, nullable=False)


class RunTrace(Base):
    __tablename__ = "run_trace"
    scan_id = Column(ForeignKey("scans.id", ondelete="CASCADE"), primary_key=True)
    github_id = Column(String)
    environment = Column(String, nullable=False)
    events = Column(JSON, nullable=False)
    discovery = Column(JSON)


class RepositoryRequest(Base):
    __tablename__ = "repository_requests"
    id = Column(Integer, primary_key=True)
    uid = Column(ForeignKey("accounts.uid"), index=True, nullable=False)
    slug = Column(String(140), nullable=False)
    status = Column(String(12), default="Pending", nullable=False)
    created = Column(String, default=now, nullable=False)
    decided = Column(String)


class RemoteJob(Base):
    __tablename__ = "remote_jobs"
    scan_id = Column(ForeignKey("scans.id", ondelete="CASCADE"), primary_key=True)
    job = Column(String(32), unique=True, nullable=False)
    workspace = Column(String(64), nullable=False)
    binding = Column(JSON, nullable=False)
    revision = Column(String(40), nullable=False)
    run = Column(String(32), unique=True)
    grant_hash = Column(String(64))
    claimed = Column(String)
    expires = Column(String, nullable=False)
    attempt = Column(Integer, nullable=False)
    scanner_version = Column(String, nullable=False)
    manifest = Column(JSON)
    digest = Column(String(64))
    failure = Column(String)
    completed = Column(String)


class TaskReview(Base):
    __tablename__ = "task_reviews"
    scan_id = Column(ForeignKey("scans.id", ondelete="CASCADE"), primary_key=True)
    reference = Column(String(32), primary_key=True)
    done = Column(Boolean, nullable=False)
    updated = Column(String, nullable=False, default=now, onupdate=now)
