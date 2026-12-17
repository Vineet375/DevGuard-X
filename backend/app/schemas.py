from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Import(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str | None = Field(None, max_length=200)
    demo: Literal["seeded", "improved"] | None = None


class Record(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int


class Assessment(Record):
    scores: dict[str, int | None]
    checks: list[dict[str, str]]
    counts: dict[str, int]
    status: str


class Coverage(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    state: Literal["Complete", "Partial", "Failed", "Unsupported", "Not applicable"]
    units: str
    eligible: int
    analysed: int
    skipped: int
    findings: int
    source: str | None
    checked: str | None


class Execution(Record):
    coverage: Coverage | None
    scanner: str
    version: str
    status: str
    detail: str
    seconds: float


class Selection(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    profile: str
    config: str
    excluded: int | None
    inventory: dict | None


class Summary(Record):
    selection: Selection | None
    repo_id: int
    slug: str
    sha: str
    branch: str
    started: str
    finished: str | None
    status: str
    files: int
    error: str | None
    release: Assessment | None


class Result(Summary):
    executions: list[Execution]


class Repo(Record):
    slug: str
    owner: str
    name: str
    url: str | None
    demo: str | None
    branch: str
    sha: str
    created: str
    latest: Summary | None = None


class Issue(Record):
    scan_id: int
    repo_id: int
    scanner: str
    category: str
    rule: str
    title: str
    description: str
    severity: str
    original: str | None
    confidence: str | None
    path: str
    line: int
    package: str | None
    version: str | None
    fixes: list[str] | None
    evidence: str
    reference: str | None
    fingerprint: str
    detected: str
