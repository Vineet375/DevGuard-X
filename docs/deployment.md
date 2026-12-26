# Restricted cloud demo

The Vercel frontend and Render API are separate deployments. A browser on the public site must reach a public HTTPS API. A loopback address targets the visitor's machine. Vite has no API proxy. The frontend reads a public origin at build time, adds /api for requests and uses /docs for the API reference.

The following steps prepare one public, anonymous demonstration instance. They do not grant access to local repository history. Never expose the local API through a tunnel.

## 1. Supabase

1. Use the existing Supabase project. Keep the Data API disabled if unused. Keep the `devguard_demo` and `devguard_local` schemas out of the exposed schemas list. Do not grant API roles access. See [Supabase Data API security](https://supabase.com/docs/guides/api/securing-your-api).
2. For least privilege, create a dedicated login with a generated password using a secure administration tool. As database owner, precreate the schema owned by that role using `CREATE SCHEMA devguard_demo AUTHORIZATION devguard_app;` if the role is named devguard_app. It needs database CONNECT and schema ownership for initialization, with no access to unrelated tables. Do not use a frontend key, service-role API key or project HTTP URL as a database password.
3. Choose **Connect → Session pooler**. Copy the PostgreSQL URI for port 5432, preserving the pooler hostname, database and project suffix in the username. For a dedicated login replace the username portion before the project suffix with the login role. Supply its URL-encoded password privately. Include `?sslmode=require` or use stronger certificate verification with a configured trust root. The application accepts only sslmode as a URL option. The [session pooler](https://supabase.com/docs/guides/database/connecting-to-postgres) supports IPv4. Avoid the transaction pooler for this configuration.
4. Put the URI only in Render's secret DATABASE_URL field. Never paste credentials into an issue, repository, Vercel frontend variable or build output.

## 2. Render

1. Use the existing devguard-x-api service. For reference only, initial provisioning used **New → Blueprint**. Connect [Vineet375/DevGuard-X](https://github.com/Vineet375/DevGuard-X), branch main, using [render.yaml](https://github.com/Vineet375/DevGuard-X/blob/255fcbabd7b5a4161de9857f17ac489b0e6ad03d/render.yaml) at the repository root. Confirm the free web service plan is available. For a manual service use Docker, root context `.`, Dockerfile `backend/Dockerfile`, no command override and health path `/api/health`. The image installs backend/requirements.txt, checks the three executable entry points and runs `python -m app` from the backend directory as a non-root user.
2. Confirm these settings before deploying.

| Name | Where and value |
| --- | --- |
| DEVGUARD_MODE | Render, `demo` |
| CORS_ORIGINS | Render, `https://devguard-x.vercel.app` with no path or wildcard |
| DATABASE_URL | Render secret, the Supabase session pooler URI |
| PORT, RENDER, RENDER_EXTERNAL_HOSTNAME | Supplied by Render. Keep the assigned onrender.com hostname. |
| VITE_API_BASE_URL | Vercel Production only, the final HTTPS service origin |

3. Use one instance and one worker. Keep the default onrender.com domain. The service trusts its Render hostname, with its HTTPS origin allowed for the API docs. The [Render host for HTTP health checks](https://render.com/docs/health-checks) can change with custom domains. Those need a separate host review. Do not add API keys for AI.
4. Deploy. Copy the actual URL assigned by Render. Visit its /api/health and confirm HTTP 200, status ok, mode demo and ai false. Health runs a database query. Startup refuses Render local mode, a missing DATABASE_URL or incompatible required columns. Check the database role, session pooler and schema privileges if initialization fails. No connection string should appear in responses.
5. Free instances can sleep after inactivity. Wait for a cold start and retry before diagnosing a failed connection. The filesystem is ephemeral. Read [Render web services](https://render.com/docs/web-services), [Blueprint fields](https://render.com/docs/blueprint-spec), [provided variables](https://render.com/docs/environment-variables) and [free instance behavior](https://render.com/docs/free).

## 3. Vercel

1. Open the existing project. Keep the Vite preset, root directory `frontend`, production branch `main`, build `npm run build` and output `dist`.
2. Under **Settings → Environment Variables**, set `VITE_API_BASE_URL` for Production to the Render HTTPS origin from step 2. Omit /api and /docs. Never put credentials in a VITE variable. Save and redeploy main. [Vite exposes these variables in client code](https://vite.dev/guide/env-and-mode) and [Vercel changes take effect on a new deployment](https://vercel.com/docs/environment-variables).
3. Open [the production dashboard](https://devguard-x.vercel.app). Look for API connected and the Public demo notice. Run a seeded example, open a finding and refresh a nested page. [The Vite SPA rewrite](https://vercel.com/docs/frameworks/frontend/vite) is in frontend/vercel.json. A separate browser profile should show no previous activity. Only explicitly approved origins work. Preview deployments are excluded by default.
4. If the UI says API not configured, check the Vercel variable scope and redeploy. If the API is unreachable, visit /api/health directly, verify the hostname and check Render's CORS_ORIGINS against the exact browser origin. A failed API returns a visible error. The dashboard never substitutes sample statistics.

## Operational limits

Local startup keeps SQLite at .data/devguard.db. Desktop development accepts the two loopback hosts. Local Docker Compose exposes only loopback ports on the host. For restricted tests outside Render a missing DATABASE_URL uses a separate .data/devguard-demo.db. PostgreSQL uses the private devguard_demo or devguard_local schema. The service creates missing tables on startup and checks required column names. There is no automatic schema alteration or migration of local history to PostgreSQL. Back up existing data before schema changes.

The public frontend generates a 256-bit random per-tab bearer value and stores it in sessionStorage when available. It sends X-DevGuard-Session only to the configured demo API. The backend stores a hash and restricts reads and actions to that scope. For direct API tests, supply a fresh random 64-character lowercase hex value in this header and protect it like a credential. Losing it loses access. This is anonymous session isolation, not user authentication.

One worker accepts four outstanding jobs. In demo mode each minute allows 300 application requests, 120 health probes, 20 fixture imports and 8 scan starts per process. Request bodies are limited to 2 KiB and handlers have a 15-second response timeout. Up to five scans per example and 200 stored example repositories are allowed. A new import cleans up repositories older than 24 hours without active jobs. Scanner timeouts and output limits remain in force. PyPI lookup failures result in incomplete coverage. Limits reset on restart. Visitors cannot use external AI, arbitrary imports or deletion. Workspace generation stays disabled. See the [isolated administrator pilot](intelligence.md) for the only optional external call. The 24-hour cleanup applies only to synthetic records.

## Account deployment

Follow [authentication and database migration](authentication.md) before cutover. The guest demo remains independent. Account support needs the private schema owner and the narrow session read described there. No desktop setup is needed for visitors. See [job execution](scanner-execution.md) for limitations. Verify health revision, accounts=true and profiles=true. Keep the existing free services.

## Continuous delivery

The existing service uses CI-gated delivery. Native checksPass previously had no corresponding deployment event. Keep Render Auto-Deploy off while using the hook. Save the existing service's [deploy hook](https://render.com/docs/deploy-hooks) as the protected GitHub Actions secret RENDER_DEPLOY_HOOK in the official repository. Limit workflow modification rights to trusted maintainers. Only then set the repository Actions variable DGX_RENDER_HOOK_ENABLED to true. The render job reports native selection when the switch is absent. This step proves no deployment. Hook delivery requires all four verification jobs on a main push, checks the current tip, targets that commit and polls public health for the expected revision, restricted settings, accounts, worker and intelligence capabilities. Empty unauthenticated worker claim, finish, intelligence read, checklist write and synthetic review probes must return HTTP 401. Session checks run before any workspace lookup or provider call. A failed post-deployment check needs operator review. It does not trigger a rollback. No checkout in the deploy job. Never enable both delivery mechanisms. Disable the variable before restoring native deployment. The hook must stay outside scanner jobs, evidence and chat.

After deployment run node frontend/online-check.mjs --production-demo once. It checks signup and recovery forms, a single invalid sign-in with a reserved non-delivery address, guest isolation, three fixture scans and responsive views. Use only authorized accounts to verify email and private access separately. The local demo Playwright suite uses backend/browser_fixture.py outside the Docker image, disposable SQLite, a simulated Auth provider and optional DGX_LIVE_QUALITY=1 for a real public Ruff import.

### Diagnosing a stalled CI gate

Compare Render's service branch, root directory, build filters and autoDeployTrigger with the exact pushed SHA. Inspect commit_ignored and build_started events and the deploy trigger. A successful API-triggered build alone does not verify webhook delivery. If checksPass is set but no event arrives, verify the provider installation and event delivery before changing deployment policy. The connector can inspect service state and trigger a deploy, but cannot repair a GitHub App installation. Use the existing service only after checking all required jobs, the live main tip and absence of a pending deploy. Confirm the Render SHA via /api/health and Vercel production alias separately. Keep the hook disabled while native deployment is enabled.

### Shared GitHub quota

The API supports an optional Render secret named DEVGUARD_GITHUB_READ_TOKEN. Use an expiring fine-grained token restricted to public repositories with read-only access. Keep it out of Vercel, workflows, logs, evidence and scanner processes. A format check cannot establish granted permissions. The service sends it only to fixed GitHub REST metadata and quota routes, never to archive downloads. It still verifies visibility and admission. Missing configuration retains anonymous access. An invalid credential fails closed.

In Add repository an administrator can check GitHub's [core allowance](https://docs.github.com/en/rest/rate-limit/rate-limit) twice per minute. Observe the [provider reset time](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api) on quota errors. Snapshot scans and repeats still depend on public archive availability. The online acceptance command now writes each run under ignored frontend/test-results-local/online-* so ordinary Playwright cleanup cannot remove it.

### Independent workflow rollout

Allow owner dispatch on official main only. Keep workflow permissions scoped to contents read and OIDC issuance. Ensure Render allows the fixed GitHub signing-key endpoint. The additive migration creates remote_jobs in the private schema with RLS and revoked browser grants. Confirm the exact API revision and independent health flag before dispatch. A newer main cannot authenticate to an older API, including after documentation changes. Batch evidence with meaningful milestones and avoid automated evidence commits. Preserve existing tables during rollback. Disable the workflow to stop dispatch, cancel queued work, then deploy a verified build with independent admission disabled if needed.

## Read recovery

Scan and repository views retry connection errors, timeouts and HTTP 502, 503 or 504 at most twice after two and four seconds. A session change cancels the pending retry. Permission errors, quota responses and writes receive no automatic retry. If a start request times out, check history before starting again. The scan detail view polls every four seconds while queued and every 1.2 seconds during active processing, plus request latency.

The Verify local job also requires real passing and blocking [fixture gates](reports.md). The disposable container job restarts PostgreSQL and the API. Post-deployment session probes include the report endpoint. The production Content Security Policy restricts frontend API connections to the official API, the configured Supabase Auth origin and same-origin resources. Update the reviewed policy if those hosts change.

## Optional owner workspace

This historical name in early deployment records referred to a retired feature. Never provision legacy owner keys. Current administrator access requires a verified Supabase account and the private server UUID. See [authentication](authentication.md).

## Prompt 09 rollout and rollback

No new environment variables, account migration or worker credential. Verify all jobs, public health revision and Vercel production metadata. Browser and API should match before registering a fresh user. Public email still requires appropriate SMTP setup. If rollback is necessary, retain database records, restore the previous verified application through the reviewed delivery process and recheck the prior approved list. The v1.0.0 tag remains unchanged. A code rollback does not undo legitimately provisioned accounts or audit events. Review any affected grants separately.

## Public import controls and rollback

Open public imports start enabled for approved accounts. In Access management, disable public imports to stop new metadata-only additions. Use Block repository to hide a named project and deny import and scanning. Existing approvals, suspensions and quotas continue to apply. The switch persists in the private audit log. Preserve the log and all repository rows. No additional environment variable, migration, service or secret. For rollback restore v1.0.1 through the verified delivery workflow and check both aliases. That version filters repository reads to the reviewed list. Restore v1.0.2 to show unblocked metadata records again.
