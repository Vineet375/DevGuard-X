# Release reports and CI gates

From any finished assessment open **Report & gate**, choose a template, review its thresholds and select **Generate report**. Every generation goes through the same server-side session and repository visibility checks as the scan. The snapshot is stable until you change the form, regenerate or leave the route. Rebuild after recording new reviews. Download JSON or text, or use Chromium **Print / Save PDF**, A4, browser headers off. The standalone remediation plan on scan details remains available. Protect downloaded files, including project and file names.

## Gate v1.0

| Template | Required coverage | Minimum quality | Maximum severity | Additional checks |
| --- | --- | ---: | --- | --- |
| Standard quality | All three categories | 85 | Medium | Stored release PASSED |
| Strict security | All three categories | 95 | Low | Stored PASSED, reviews complete, no new findings |
| Quality only | Ruff | 85 | Medium | No release authorization |

Full gates can tighten the release conditions. A lower threshold cannot waive the stored assessment. Each coverage record must be Complete with at least one eligible input, all analysed and none skipped. Unsupported dependencies or an incomplete required tool leave the gate INCOMPLETE. Severity order is Informational, Low, Medium, High and Critical. Unknown blocks a measured category. Quality-only filters findings and coverage to Ruff. It can pass on a blocked or incomplete release. The report always displays the original decision separately.

New-finding checks require a compatible preceding scan for every required tool. Missing comparison evidence yields INCOMPLETE. Review checks use the current scan's review state only. Marking reviewed cannot resolve a finding. INCOMPLETE wins over BLOCKED, then PASSED. Each check explains its result. Settings apply to a single evaluation. No shared project policy is changed.

## Command line

In the backend directory with the locked environment active, use these commands.

```sh
python -m app.gate improved > improved.json
python -m app.gate seeded > seeded.json
python -m app.gate improved --template strict > missing-baseline.json
python -m app.gate seeded --template quality --minimum 98 --maximum Low
```

The first two exercise the same API through a disposable local app and SQLite database. They need network access to PyPI for the bundled pins. Expected results with complete coverage are 0 for Improved and 1 for Seeded. The strict example has no prior scan in fresh storage and returns 2. Use --block-new or --no-block-new and --require-review or --no-require-review to override template checks. Exit 3 signals operational or argument errors. Treat any nonzero code as a stop. The CLI accepts only bundled examples. The read-only Verify workflow tests both real outcomes and exit status on a clean runner. This is a fixture integration example. It gives no assurance about unrelated code in a pull request.

## API and file format

POST /api/scans/{id}/report with Content-Type application/json and the same authenticated session or guest header used to read the scan. Pass {} for defaults. A custom example follows.

```json
{"template":"strict","minimum":97,"maximum":"Low","block_new":true,"require_review":true}
```

Supported templates are standard, strict and quality. Minimum is an integer from 0 to 100. Optional thresholds and booleans default to template settings. Unexpected fields fail validation. An inaccessible scan returns 404, a missing public session 401, a pending assessment 409 and invalid parameters 422. The POST computes a snapshot without changing the database. No automatic retry.

The v1.1 envelope contains report and sha256. The report records repository, branch, immutable SHA or bundled snapshot digest, UTC timestamps, environment, profile, scanner execution and coverage counts, release scores and severity counts, gate and reasons, comparison, limitations and deterministic tasks. P0 identifies release blockers. Gap links missing categories to available execution evidence. A finding includes its ID, rule label, location, priority, review state and verification step. Unusual or credential-like paths are masked. Free text, snippets from the repository, credentials, worker grants and user records are excluded. Review exports before sharing. Compare only matched fingerprints. Absent means no longer observed, with no inference about a fix.

Verify the JSON digest locally with Python. The digest detects accidental changes to the canonical payload. It cannot authenticate the author.

```python
import hashlib, json, pathlib, sys
value = json.loads(pathlib.Path(sys.argv[1]).read_bytes())
canonical = json.dumps(value["report"], sort_keys=True, separators=(",", ":"), allow_nan=False)
assert hashlib.sha256(canonical.encode()).hexdigest() == value["sha256"]
```

Report schema 1.1 adds execution state, selection counts when measured, distinct syntax-affected files, inventory summary, gate-required scanner flags, plain-language titles and next step. Gate policy stays at 1.0. P0 denotes confirmed policy blockers, P1 urgent work including syntax errors, P2 important improvements and P3 routine cleanup. Gaps are separate evidence requests. A null score is displayed as **Not scored**. The remaining findings still carry their file and line references. Inventory counts declarations and distinct pins. Version constraints and unpinned packages are unresolved. Lock formats without a supported parser remain inventory only. No transitive resolution.
