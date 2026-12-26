# Prompt 10 · Public imports

[Acceptance matrix](../evidence/deployment/DGX-20261227-10/README.md) · [Security review](security-review.md#prompt-10-scope-decision) · [Rollback](deployment.md#public-import-controls-and-rollback)

Verified self-service metadata and reviewed analysis on the implementation revision. The local run passed 193 Python tests, 20 frontend tests and ten browser workflows. [CI](https://github.com/Vineet375/DevGuard-X/actions/runs/52000436981) passed all five jobs including the PostgreSQL container check. An ordinary developer saved Startup_Sphere and Click without approval. The GitHub trees contained Python paths. Source analysis remained unavailable for both. MarkupSafe and DevGuard X produced accurate partial reports. Both public fixture decisions and downloads passed on retry.

## Prior milestone · Prompt 09

[Production acceptance matrix](../evidence/deployment/DGX-20261226-09/README.md) · [Release notes](../CHANGELOG.md) · [Test commands](../README.md#verification) · [Rollback](deployment.md#prompt-09-rollout-and-rollback)

**READY WITH DOCUMENTED LIMITATIONS** · A second fresh registration completed directly. The owner confirmed the redirect. Aggregate provider logs showed one registration, confirmation and successful PKCE login in the retest window. The count of audited named developers rose from one to two. This resolves the onboarding acceptance gate. The original failure remains documented and its cause is uncertain.

## What changed after user testing

| Earlier experience | Current behavior | How it was checked |
| --- | --- | --- |
| Signup asked for a code although email contained a link | Browser-specific link instructions and a sign-in option after an incomplete exchange | Live mail observation, production mobile check and local SDK fixtures |
| Confirmation stopped at profile editing | Profile completion takes approved users to the dashboard | Disposable profile workflow and live recovery |
| Each new account needed operator action | Verified first insert grants ordinary access and records an audit event | Database aggregate and a real developer workspace |
| Reviewed imports were hard to discover | Direct import buttons and policy checks for approved projects | MarkupSafe import and saved main revision |
| A partial scan could look empty | Findings remain visible. Missing checks have explanations and no score | Partial evidence tests and live INCOMPLETE gate |
| Reports left scope unclear | Schema 1.1 includes selection, syntax errors, score availability and next action | Public JSON, text and PDF plus private developer exports |

## Regression record

- 188 Python tests passed with advisory checks required. Ruff format, lint and dependency checks passed.
- 20 frontend tests, TypeScript, Vite and ten local Playwright workflows passed on the callback change. The tenth test exercises a second tab and a separate browser context. Local email responses were simulated.
- [Workspace change](https://github.com/Vineet375/DevGuard-X/actions/runs/51937981396) and [callback change](https://github.com/Vineet375/DevGuard-X/actions/runs/51939591664) passed the five GitHub jobs. These include PostgreSQL restart tests and isolated quality checks. The Render hook delivered each tested revision. Vercel and the API health revision matched.
- No new production migration. Used existing accounts, policies and audit tables. Catalog inspection found 16 private tables, nine with row-level security and zero direct browser-role SELECT grants. No role or schema backfill.
- No imported Bandit, wider advisory access or automatic GitHub dispatch. The shared host cannot isolate arbitrary projects. Administrative quotas and privileged configuration remain server-managed. Recent audit and queue visibility do not constitute a complete history of every rejected input.
- Downloaded private reports remain in the developer browser. Only public fixture outputs and clean guest screenshots are included. The [session record](../evidence/sessions/DGX-20261226-09.md) separates owner observations, live checks and limits.

## Reproduction

Run the documented suites in a clean checkout. The opt-in production demo uses three public scans. Preserve quota and avoid running it routinely. For a live onboarding retest use a previously unused eligible inbox and open the first email once in the same browser profile. Check the dashboard without a second login and confirm exactly one audited ordinary grant. Never share the link or turn off confirmation. Review the [submission fields](submission.md) and upload only one accepted format when ready.
