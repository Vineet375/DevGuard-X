# Local milestone
Verified public GitHub import, quality-only scan, SQLite persistence, repeat and comparison, release coverage rules, local guidance, synthetic three-tool examples and browser workflow. The bundled security and dependency checks do not apply to public repositories. Remote AI requests are implemented but only simulated provider failure and metadata minimization were tested. Docker was unavailable. See [04-test](04-test/README.md) for commands and outcomes.

## GitHub milestone

Published the baseline on public main, retained both original commits, configured upstream tracking and verified the [hosted checks](08-automate/README.md). The [publication record](07-ship/README.md) includes the exact hashes and first push result. The [permanent workflow](../AGENTS.md#github-version-control-and-continuous-delivery) governs future milestones. Model metadata remains pending human confirmation.

## Cloud preparation · 16 December 2026

The Vercel baseline served the frontend with a loopback API target. Added explicit deployment configuration, restricted browser sessions, PostgreSQL support and hosted container verification. See [cloud preparation](07-ship/cloud-preparation.md). Render and Supabase connection details still need to be configured to verify the public dashboard.

The updated Vercel build now serves nested routes and reports missing configuration without contacting loopback. [Docker and PostgreSQL checks](https://github.com/Vineet375/DevGuard-X/actions/runs/49846343182) passed on the hosted runner. Live API connectivity remains the next deployment milestone.

## Live demo and ongoing collection · 17 December 2026

Confirmed public health and dashboard connectivity. Recorded owner-observed counts and assessments separately in [deployment evidence](deployment/cloud-demo.md). The [evidence index](evidence-index.md) and generator are in place. Historical metadata gaps and final submission review remain open.

## Owner workspace and production verification, 17 December 2026

[Local and CI verification](sessions/DGX-20261217-02.md) passed. [Online demo](deployment/DGX-20261217-02/README.md) completed seeded and improved scans at 74 and 100. Render workspace rollout and private owner setup remain unverified.

## Profiles and dependency coverage, 17 December 2026

[Implementation and CI](sessions/DGX-20261217-03.md) passed. Owner enablement was confirmed on the prior API. [Live public acceptance](deployment/DGX-20261217-03/README.md) passed with that API and the new frontend. Render rollout and private owner checks for the new features remain open.

## 18-19 December 2026

[Account cutover](deployment/DGX-20261218-04/README.md) reached production. Auth email delivery, private acceptance, automatic Render deployment and user job isolation remain open.

DGX-20261220-05 · Added public repository review, branch and ancestor selection, worker event history and coverage-based release checks. Private production dispatch remains deferred.

DGX-20261223-05A · Live DevGuard X URL import and MarkupSafe scan verified. Private remote execution and automatic Render delivery remain open.

- DGX-20261224-06 · Queue, worker, UI, validations and local regressions complete. Live dispatch and deployment pending.

- DGX-20261225-06A · Manual independent production execution verified on b22f6b7. First private-hook deployment pending verification.

- DGX-20261225-06A · CI-gated hook delivery verified at 3d83f22. Read recovery and eight Playwright checks passed locally.

- DGX-20261226-09 · Initial implementation and local verification complete. Production acceptance follows separately.

- DGX-20261226-09 · [Production acceptance](deployment/DGX-20261226-09/README.md) complete with limitations. Initial confirmation failed to open a session. Fresh registration completed automatically on the retest. Developer import, scan, history, report downloads and role checks passed.

- DGX-20261227-10 · Implemented scoped metadata admission, tree counts, block enforcement and audited operator switch. Live verification recorded separately.

- DGX-20261227-10 · [Live acceptance](deployment/DGX-20261227-10/README.md) passed for self-service metadata and two reviewed scans. Unreviewed source stays outside the shared worker.
