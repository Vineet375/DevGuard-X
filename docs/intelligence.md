# Release intelligence

## Read and verify a plan

Run a bundled scan and expand **Release intelligence** tasks on the results page. Review the explanation against the category checks. Follow the finding link for the stored location. The summary also appears on the dashboard for the most recent assessed scan in its recent list. Refresh reads the same snapshot. Copy and TXT download use the full plan regardless of filters. Treat downloaded plans as workspace data.

A report reads the finished scan, assessment, revision, profile, executions, measured coverage, available inventory and findings. It cannot dispatch a job, change a score or patch a repository. A pending assessment returns HTTP 409. Reports use reviewed guidance, fixed documentation links and illustrative examples. Imported file names outside a small allowlist are replaced by the category and line. Only known rule formats appear in the plan. Finding links preserve access to the scoped evidence.

| Order | Evidence and next action |
| --- | --- |
| P0 | High or critical security findings and every reported dependency advisory. Check applicability and repeat the relevant checks. |
| Gap | Missing mandatory coverage. Inspect the execution or the assessment when an execution is absent. Inventory alone cannot verify dependencies. |
| P1 | Remaining medium or higher diagnostics and syntax errors. Check behavior and run the same profile. |
| P2 | Other corrections such as replacing an assertion used for required validation. |
| P3 | Informational findings and ordinary F401 cleanup. Check side effects before removing imports. |

The stored decision always wins. INCOMPLETE takes precedence even with blockers. A manual review changes only a boolean and timestamp keyed by scan and task. The API validates the exact reference against current findings or missing coverage. Session isolation applies to reads and writes. Account writes require active scan approval. Demo writes are capped at 90 per minute per process and 30 per account per minute in addition to normal limits.

The preceding scan of that repository must match branch, project identity, profile and configuration. Only complete, matching tool versions and coverage scopes can contribute new, persistent or absent fingerprints. Others remain outside comparison. A moved line can change a fingerprint. Absence alone cannot establish runtime correctness. Review state never carries over to a later scan.

## Administrator pilot

Legacy desktop free-form provider settings are ignored. The health flag `ai: false` refers to workspace generation. `intelligence: true` indicates report support. The only external suggestion is separate from workspace reports. Go to **Access management → Administrator AI pilot** only for an authorized test.

Groq documents a [free plan with per-model limits](https://console.groq.com/docs/rate-limits), [strict JSON Schema support](https://console.groq.com/docs/structured-outputs) and [organization data controls](https://console.groq.com/docs/your-data). Reliability and abuse logs may otherwise retain data for up to 30 days. Confirm Zero Data Retention and no billing privately before enabling the pilot. These are operator attestations. The API cannot verify the provider account settings. Subscription credits elsewhere are irrelevant.

Only on the existing Render demo service with a recognized revision, set DEVGUARD_GROQ_PILOT_KEY privately and DEVGUARD_GROQ_ZDR_CONFIRMED to true. Remove the attestation and redeploy to disable. Never add these values to Vercel, worker jobs, evidence or logs. No configuration is required for reports.

POST /api/admin/synthetic-review accepts no arguments. The API verifies the approved administrator, charges the attempt, runs Ruff on the bundled seeded labels.py in temporary storage and requires F401 Low. It checks the role again before contacting the fixed [chat completions endpoint](https://console.groq.com/docs/api-reference). The only example metadata in the fixed request is F401 and Low. No scan identifier, repository, workspace text, authentication session or database content enters the prompt.

- Two attempts per minute per process and five per rolling day using private audit records. No automatic retries.
- Fixed openai/gpt-oss-20b, low reasoning effort, 512 completion tokens. Five-second HTTP operation timeout, eight-second elapsed check on response chunks, no redirects or environment proxies.
- Accept one completed choice for that model. Reject compressed or oversized responses, duplicate keys, tool calls, unknown fields, wrong references and any focus outside usage or side_effects. Maximum envelope 16 KiB and answer 256 bytes.
- The model chooses a focus. The server supplies the wording. AI-selected indicates an accepted choice. Provider failures return Deterministic with the usage review step and a bounded diagnostic. Missing authorization, missing fixture evidence or local quota denial stops the test. No response is stored. Provider tokens, when supplied, include the whole request. Elapsed time covers the provider stage only.

## Reproduction

Run `python -m pytest backend/tests/test_release_intelligence.py -qs` with the locked environment. Each fixture emits a single report latency sample, reference and action checks and decision. The relevance check uses expected action phrases for bundled rules. This regression test has no human relevance ratings. Provider replies are test doubles. Run the full backend suite for isolated visitor, account, quota and worker flows. The CI container job additionally checks review persistence on disposable PostgreSQL. Live provider evidence requires a separate approved administrator action.
