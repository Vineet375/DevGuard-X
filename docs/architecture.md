# Architecture and decisions
Local Vite and Compose use loopback. The public frontend points to an explicitly configured API origin. It checks /api/health before rendering data routes and uses the returned mode to show local controls or the public example selector. Browser session identifiers are generated locally. The server enforces demo restrictions independently of the frontend.

The deployment path is Vercel → Render → PostgreSQL. One API process owns the queue, quotas and scan worker. The Docker image defaults to demo mode and Compose selects local mode explicitly. SQLite uses separate filenames. PostgreSQL uses separate schemas, a small pre-ping pool and Psycopg 3. Startup includes the additive accounts v1 migration and initializes missing tables and checks for missing columns. No local database is uploaded. See [deployment details](deployment.md).

React Router and Vite on port 5173 use FastAPI on port 8000. The generated OpenAPI schema at /openapi.json covers the API. Core resources are /api/repositories, /api/scans, /api/findings, /api/dashboard and /api/health. POST /api/repositories/{id}/scans returns 202. Supply repeat with a recorded scan ID to reuse its SHA. Poll GET /api/scans/{id} until finished. GET subresources findings, comparison and release return the associated evidence. POST /api/findings/{id}/explanation defaults to local guidance. Set generate=true to request configured AI.

SQLAlchemy and SQLite persist repositories, scans, executions, findings and assessments. Foreign keys cascade deletes. One in-process worker accepts four outstanding jobs, one per repository. Startup marks unfinished records Interrupted. A job downloads a commit ZIP through GitHub HTTPS into bounded memory, selects Python files, runs adapters in a temporary folder and commits the outcome atomically. Synthetic snapshot IDs are SHA-256 digests of file contents. No Redis, Git checkout or target installation is needed.

## Scoring
Covered category = max(0, 100 minus penalties). Critical costs 40, High 25, Medium 10, Low 4, Informational 1, Unknown 8. Bandit supplies severity and confidence. Ruff F821 and syntax errors map to Medium, other included rules to Low. pip-audit advisory severity stays Unknown. These are policy choices, not empirical probabilities. Overall is the rounded sum using Security 45%, Dependencies 30%, Code Quality 25%. Missing mandatory coverage yields a null overall score and INCOMPLETE. Otherwise high or critical security issues or any direct advisory produce BLOCKED. Quality under 85 yields WARNING, otherwise PASSED.

Fingerprints hash tool, original path, rule, line and package. Comparison requires the same repository, completed checks, tool version and a hash of configuration revision and sorted paths. Bump the revision in scanners.execute when adapter settings change. Incomparable fingerprints count as unknown, including pre-upgrade executions. Resolved means a fingerprint disappeared under equivalent coverage. A moved line can change its fingerprint. This cannot establish a fix. Score differences also require matching file counts. Ownership remains attached to the repository.
For a single direct pin, repeated pip-audit IDs contribute only one finding and one penalty. Their reported aliases and fixed versions are merged.

Account scope comes from the verified UUID. All downstream reads use that repository scope. Legacy owner scopes are quarantined. See [authentication and migration](authentication.md) and [job execution](scanner-execution.md).

The execution_coverage table stores measured counts, scope digest, status and advisory check completion time. A successful fixture check may use pip-audit's cache, so the timestamp describes the check and cannot prove upstream freshness. Historical rows have no fabricated measurements. Syntax errors retain Ruff diagnostics with partial coverage. An empty or unusable archive fails before scanner execution. Incomplete assessments retain separate blocking checks. Duplicate fingerprints are counted once.

## Profiles and dependency coverage

The demo resolves GitHub metadata live. An explicit REST quota exhaustion (403 or 429 with zero remaining) stops the operation with a retry message. A generic denial does not establish quota exhaustion. A repeat scan uses its recorded commit.

Use the repository page to choose a profile, or send `profile` on POST /api/repositories/{id}/scans. Full is the default, including for list shortcuts. Bundled examples always use full. Repeat accepts no profile override and reuses the original SHA and profile with the current engine configuration. Older scans default to full on repeat but have no recorded profile to compare. The additive scan_selection table records profile, configuration revision (python-v2), excluded Python count and inventory totals. The history and results views expose the selection. A new profile or configuration makes the entire comparison unknown. Matching profiles still require matching completed tool versions and scope digests.

| Profile | Paths |
| --- | --- |
| full | Every eligible Python file and recognised manifest |
| application | All except tests and fixtures |
| tests | test or tests directories, test_ and tests_ prefixes, _test.py suffix, test.py, tests.py, conftest.py |
| fixtures | Top-level demo directory, including any nested tests |

Paths are classified case-insensitively. Profile labels are path heuristics, never trust decisions. All archive limits and validation precede materialisation. A missing selection cannot earn a passing score. The original seeded F401 remains in full and fixture scans.

Inventory accepts simple numeric pins of two to four version components in requirements*.txt, requirements*.in and requirements*.lock at any depth, and these file extensions inside requirements directories. It also accepts exact entries from static pyproject.toml project.dependencies arrays. Names are normalized for unique name/version counts. Unsupported lock formats, build and optional groups, non-exact versions, markers, indexes, recursive includes, VCS and local dependencies do not trigger resolution. Coverage includes skipped or malformed declaration counts. Limits are 24 recognised files, 32 KiB each, 128 KiB combined and 512 unique pins. No transitive graph is inferred.

Third-party imports receive inventory only. For full and application scans of Vineet375/DevGuard-X, the PyPI adapter intersects backend/requirements.txt with the lock shipped in the running image. Only matching pins qualify. The [PyPI version JSON API](https://docs.pypi.org/api/json/) supplies advisory IDs, aliases and fixed versions. The adapter merges overlapping IDs for each version, keeps severity Unknown, and stores the completion time of successful lookups. It follows no redirects or repository-supplied endpoints. At most 64 requests, 750,000 bytes per response, 8 MB total, 256 findings, 3-second socket timeout and 25-second elapsed checks. Time or size limits, malformed replies and rate limiting stop further work. Earlier successful results remain visible. A partial set never earns a dependency score. Complete means every eligible pin in a single supported lock was checked with no skipped declarations. The remaining policy thresholds are unchanged.

The synthetic examples still use pip-audit with a single bundled pin. A new fixture result may also come from its local cache. Findings retain rule, path, line, evidence and reference. Local guidance separates impact, remediation, verification and limitations.
