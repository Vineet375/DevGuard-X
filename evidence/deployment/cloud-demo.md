# Live cloud demo · 17 December 2026

| Component | Deployment |
| --- | --- |
| Frontend | [Vercel](https://devguard-x.vercel.app) |
| Backend | [Render](https://devguard-x-api.onrender.com) |
| Source | [GitHub](https://github.com/Vineet375/DevGuard-X) |
| Database | Supabase PostgreSQL, reported by project owner |
| Plans | Free allocations, reported by project owner |
| Public mode | Restricted demo, independently confirmed by API health |

## Deployment history

The initial frontend bundle targeted loopback. The cloud preparation milestone added a configurable API origin and the restricted Render service. See the [deployment preparation and configuration](../07-ship/cloud-preparation.md).

The owner reported a subsequent backend database initialization failure and successful deployment after configuration corrections. The documented working configuration uses a private Render database connection, a dedicated PostgreSQL schema, the Render HTTPS API origin in Vercel and a new production build. The exact initialization error, change sequence and provider deployment timestamps were unavailable. No credentials or private logs are required for this record.

## Verification and attribution

On 17 December, a public GET to the frontend returned HTTP 200. [Render API health](https://devguard-x-api.onrender.com/api/health) returned HTTP 200 with status ok, mode demo and AI false. A fresh Chrome Playwright session navigated to Vercel and observed **API connected** and **Public demo**. This session did not use the owner's browser token or create hosted scans. The public status does not establish provider account details or database plan.

The following dashboard and release figures came from the owner's manual verification.

| Owner-observed metric | Value |
| --- | --- |
| Repositories | 2 |
| Completed scans | 3 |
| Open findings | 8 |
| Release-ready repositories | 1 |
| Seeded repository | 74/100, BLOCKED |
| Improved repository | 100/100, PASSED |

The [local test results](../04-test/README.md) separately document the two fixture scores. The [cloud preparation CI run](https://github.com/Vineet375/DevGuard-X/actions/runs/49846343182) exercised disposable PostgreSQL. It did not use the hosted Supabase project.
