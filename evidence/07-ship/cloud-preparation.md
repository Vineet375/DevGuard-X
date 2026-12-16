# Cloud deployment preparation · 16 December 2026

## Baseline

After git fetch --no-tags origin main, main and origin/main matched 07b059f with zero ahead and behind. A GET to https://devguard-x.vercel.app returned HTTP 200. Its /assets/index-CrIUsy8s.js bundle contained the literal http://127.0.0.1:8000. This pointed each visitor at their own machine. Vite had no API proxy. Local FastAPI also restricted origins to localhost and 127.0.0.1. The owner reported the offline dashboard. The deployment of the frontend alone did not deploy FastAPI.

Pre-change checks passed with 28 backend tests, three Vitest tests, TypeScript, Vite, Ruff and pip check. The Starlette test-client deprecation warning was present at baseline.

## Implementation and checks

- Frontend configuration, API requests, docs URL, mode label and SPA fallback are in frontend/src and frontend/vercel.json. Vite now requires an explicit API origin away from loopback.
- Backend settings, entry point, CORS, database setup, session scoping, limits and snapshot checks are in backend/app. The demo refuses URLs, deletion and external AI even when called directly. Automatic cleanup is limited to stale demo records and existing temporary scanner directories.
- Render uses render.yaml and backend/Dockerfile. The Docker image checks the scanner commands during build. The local Compose file explicitly selects local mode. See [deployment instructions](../../docs/deployment.md).
- Ran python -m pip install --disable-pip-version-check "psycopg[binary]>=3.2,<4" --timeout 90 in the project environment. The wheel transfer retried after a timeout. Psycopg and its binary package installed at 3.3.10 with tzdata 2026.6. No system Python changes.

| Executed check | Observed result |
| --- | --- |
| python -m pip check and ruff check backend scripts | No broken dependencies or lint failures |
| REQUIRE_AUDIT=1 with python -m pytest -q --tb=short | 40 passed, one existing Starlette deprecation warning. Includes SQLite restart preservation, restricted API tests in a separate process, port selection, driver setup and PostgreSQL DDL compilation |
| npm.cmd --prefix frontend test | 14 passed |
| npm.cmd --prefix frontend run build | TypeScript and Vite passed. Built JavaScript had no hardcoded loopback API URL or backend credential variable names |
| npm.cmd --prefix frontend run e2e | One local workflow passed. Refreshed the original idle local servers and checked API health with mode local and UI HTTP 200 |
| npm.cmd --prefix frontend run e2e -- --config playwright.demo.config.ts | One production-build workflow passed in Chrome against isolated demo SQLite. Verified nested route refresh, session separation, docs URL and restricted controls |
| Parsed YAML for Render, Compose and CI plus frontend/vercel.json | Parsed successfully. This does not verify a provider deployment |

No local Docker executable or live PostgreSQL test service was available. The GitHub workflow includes a disposable PostgreSQL container and the actual backend image for integration testing. Supabase access, Render provisioning and production end-to-end connectivity have not been verified. No provider credentials were supplied or committed.

## Publication and hosted verification

Published [31bbd69](https://github.com/Vineet375/DevGuard-X/commit/31bbd69be6813b72a4b1333e7a075e6df3e14ec5) on main with a normal push. Local and remote SHA matched. A staged review covered 92 files, including the credential-free templates, test-only values, runtime-generated CI database password, ignore probes and original fixture hashes.

- [Verify run 49846343182](https://github.com/Vineet375/DevGuard-X/actions/runs/49846343182) completed successfully. Both browser workflows passed on Ubuntu.
- The [container job](https://github.com/Vineet375/DevGuard-X/actions/runs/49846343182/job/153593266707) built the backend Dockerfile, ran all three scanner version commands and launched the API on port 18000 against disposable PostgreSQL 17. It checked fixture scanning, separate session counts, restart persistence and absence of tables in the public schema. This runner used loopback PostgreSQL. Supabase pooling, TLS and credentials still need a live check.
- The Vercel commit status reported deployment success. During rollout the previous bundle still served the root and returned 404 for nested pages. After rollout a fresh Chrome session visited [the root](https://devguard-x.vercel.app), [repositories](https://devguard-x.vercel.app/repositories) and [settings](https://devguard-x.vercel.app/settings). Each returned 200 with /assets/index-B4jQUvqX.js, no page exceptions and no requests to localhost or 127.0.0.1.
- The live UI displayed “API not configured” with instructions to set VITE_API_BASE_URL. The dashboard awaits the Render HTTPS origin and a new Vercel Production build. Follow the [connection guide](../../docs/deployment.md).
