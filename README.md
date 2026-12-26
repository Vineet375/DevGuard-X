# DevGuard X

**Detect. Explain. Verify. Release.**

New developers choose a display name and follow the confirmation link in the same browser. Verified new accounts receive a personal workspace automatically. Choose **Add repository**, enter `owner/repository` or a public GitHub HTTPS URL with or without `.git`, then select **Import repository**. A public metadata import needs no operator approval. It shows the branch, commit, primary language and available file counts. Only reviewed projects offer source scans and reports. Use the one-click shortcuts to try them. Missing coverage keeps the affected scores unavailable while preserving findings.

[Try the public demo](https://devguard-x.vercel.app) · [Two-minute walkthrough](START-HERE.md) · [Production checks](evidence/deployment/DGX-20261226-09/README.md) · [Evidence index](evidence/evidence-index.md)

A Python developer preparing a release has to reconcile lint warnings, security checks, dependency advisories and tools that never ran. A clean lint result can hide missing coverage. DevGuard X records the exact revision and tool results together, explains what blocks a release and turns each finding into a review task.

![The DevGuard X guest overview and its two bundled examples](evidence/deployment/DGX-20261226-09/Guide-1440.png)

## Try it without signing in

1. Select **Try the demo · Run seeded**. Review the **BLOCKED** assessment and filter findings by `B101`. Expand its verification steps and mark one task reviewed.
2. **Repeat scan** on the same example to see which findings persist. A review mark records work while a new scan provides fresh evidence.
3. Return to Overview, open **Choose example** and run **Improved scan**. With all three checks complete this separate fixture passes. It cannot establish that Seeded was fixed.
4. Open **Report & gate** and generate a report. Save JSON or TXT or print to PDF. Use the [policy reference](docs/reports.md) to try stricter conditions.

The free API may need time to wake. Advisory service interruptions can produce **INCOMPLETE**. [Recorded examples](evidence/deployment/DGX-20261226-09/README.md) are available if a live check cannot finish.

![Persisted findings, review state and verification steps for the public Seeded example](evidence/deployment/DGX-20261226-09/Intelligence.png)

## How it works

React and TypeScript on Vite call FastAPI. SQLAlchemy stores scans and comparisons in SQLite on loopback. In the cloud Vercel serves the frontend, Render runs the API and Supabase provides Auth and private PostgreSQL storage. Ruff, Bandit and pip-audit contribute bounded evidence. A deterministic service computes readiness. GitHub Actions verifies the app, exercises both gate outcomes and deploys the verified main revision to Render. The independent Docker quality job uses OIDC and manual dispatch.

## Current coverage

Import a small public GitHub repository for Ruff quality analysis or use the two synthetic examples to exercise the full three-tool pipeline. Full, application, test and fixture profiles report scope and exclusions. Imported repositories remain INCOMPLETE because Bandit is restricted. DevGuard X can also check matching backend lock pins against PyPI. Other imports receive manifest inventory only.

## Understand a release

Open a finished scan or select **Review plan** on the dashboard. The report explains the stored decision, links findings to review steps and shows which mandatory checks lack coverage. Expand a task for impact, examples where available and verification instructions. Marking a review records progress for that scan only. Copy or download the plan, then compare a subsequent scan before drawing conclusions about a fix.

Workspace intelligence is deterministic. [How reports work](docs/intelligence.md) also describes the separate administrator-only experiment in selecting one verification step for a bundled sample.

## Cloud demonstration

The [Vercel frontend](https://devguard-x.vercel.app) requires a separately deployed API. See [connecting Vercel, Render and Supabase](docs/deployment.md) for the Blueprint, secret configuration, limits and verification steps. Set only `VITE_API_BASE_URL` on Vercel and redeploy. A missing public API address produces a configuration message. No browser outside loopback defaults to a local backend.

Render runs a restricted demo. Visitors can scan the bundled examples and view their own session history. Anonymous URL imports, deletion and external AI are disabled. [Supabase accounts](docs/authentication.md) provide personal history. Confirm your email, sign in and use **My profile → Check access** to refresh approval. The default mail service is limited to project team addresses. To request source analysis for an unreviewed project, expand **Request a review for source analysis** in Add repository. Review the decision under Repositories. Administrators use **Access management → Repository requests** to accept a public project for all approved developers or reject a request. Approval and import are separate. [Revision and coverage details](docs/architecture.md#repository-admission-and-revisions). [Scanner execution](docs/scanner-execution.md) covers the separate offline CI quality check, the application worker and a restricted [independent MarkupSafe pilot](docs/scanner-execution.md#independent-production-pilot). Approved administrators can queue a single quality job. The owner manually dispatches the GitHub workflow. A complete Ruff run alone still leaves release readiness INCOMPLETE. See [profiles and dependency coverage](docs/architecture.md#profiles-and-dependency-coverage). Release scores stay unavailable when mandatory checks are missing. Local development retains GitHub quality analysis and SQLite.

## Windows quick start

Use Git, Python 3.13 and Node.js 24 in PowerShell. Clone the [repository](https://github.com/Vineet375/DevGuard-X). For a published release select its tag with `git switch --detach v1.0.1`. The original edition remains available at v1.0.0. For main check the [current acceptance record](evidence/deployment/DGX-20261226-09/README.md). From the checkout root install the locked dependencies. No credentials or .env file are needed for the local demonstration. Use a clean shell without cloud settings.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
npm.cmd --prefix frontend ci
```

In the first terminal run the backend.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

In a second terminal in the same folder run Vite.

```powershell
npm.cmd --prefix frontend run dev
```

Open [the dashboard](http://127.0.0.1:5173), [health](http://127.0.0.1:8000/api/health) or [the interactive API reference](http://127.0.0.1:8000/docs). Stop each server with Ctrl+C. Keep one API worker. Run the two commands above for visible diagnostic output. The optional scripts/start.ps1 wraps them.

### First walkthrough
1. Choose **Run demo scan**. Inspect scanner coverage, filter findings by rule, and select a finding for evidence and local guidance.
2. Follow **Release readiness** to review checks and blockers. **Repeat scan** reuses the recorded snapshot and displays changes relative to the preceding scan of that repository.
3. Use **Add repository → Improved scan** to run the second synthetic repository. These are separate examples. Never execute or install their contents. Advisory lookup contacts PyPI. Offline failures leave scores unavailable.
4. For public Python quality checks enter `pallets/markupsafe` or https://github.com/pallets/markupsafe. From the repository page, leave the revision blank for the default branch or enter a branch and optionally its tip or an earlier full commit SHA. The list shortcut refreshes the displayed branch. Repeat preserves the recorded revision and profile. GitHub API limits and snapshot availability apply. Deleting an entry removes its local history.

No AI key is required. Desktop explanations and exports stay local. Legacy free-form generation settings are ignored. Use DEVGUARD_DATA to override the default .data storage directory.

## Verification

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check backend scripts
.\.venv\Scripts\ruff.exe format --check backend scripts
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run e2e
npm.cmd --prefix frontend run e2e -- --config playwright.demo.config.ts
```

Playwright needs local Chrome and free ports 5173 and 8000 for the original workflow, or 15173 and 18000 for the restricted production-build test. It starts disposable test servers. To require advisory coverage set `$env:REQUIRE_AUDIT='1'` before pytest. For the opt-in live quality smoke test run `.\.venv\Scripts\python.exe scripts\smoke.py`. The local container alternative `docker compose up --build` maps the same loopback ports and uses a separate volume.

[GitHub Actions](https://github.com/Vineet375/DevGuard-X/actions/workflows/verify.yml) runs backend and frontend checks, Docker and PostgreSQL persistence, a separate offline quality check, evidence validation and browser workflows on pushes and pull requests. Vercel builds separately. The Render hook runs only after successful checks on the current main tip. See [publication evidence](evidence/07-ship/README.md) and the [Git workflow](AGENTS.md#github-version-control-and-continuous-delivery).

See [architecture](docs/architecture.md), [threat model](docs/threat-model.md), [roadmap](docs/implementation-roadmap.md) and [evidence](evidence/README.md). No passing assessment guarantees safety.

**GitHub rate limits** · Administrators can check the current allowance from Add repository. Use Scan saved on a previous import to analyze the displayed snapshot without a new branch lookup. It will not refresh the branch. See [deployment guidance](docs/deployment.md#shared-github-quota).

## Release gates and evidence exports

On a finished scan open **Report & gate**. Choose Standard quality, Strict security or Quality only. Generate the snapshot, then download JSON or text or print to PDF. A quality-only result cannot approve a release. See [gate options, exit codes and JSON verification](docs/reports.md). In the backend directory, run `python -m app.gate improved` or `python -m app.gate seeded` with the virtual environment active.

## Developer and competition references

[Release notes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [API guide](docs/api.md) · [Security reporting](SECURITY.md) · [Security review](docs/security-review.md) · [Competition mapping](evidence/judging.md) · [MIT license](LICENSE)

Built for the GeeksforGeeks × OpenAI Build with Codex One-Month Challenge. The [session record](evidence/sessions/DGX-20261226-09.md) covers verification, limitations and the working context for this version.
