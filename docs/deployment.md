# Restricted cloud demo

The Vercel frontend and Render API are separate deployments. A browser on the public site must reach a public HTTPS API. A loopback address targets the visitor's machine. Vite has no API proxy. The frontend reads a public origin at build time, adds /api for requests and uses /docs for the API reference.

The following steps prepare one public, anonymous demonstration instance. They do not grant access to local repository history. Never expose the local API through a tunnel.

## 1. Supabase

1. Create a dedicated PostgreSQL project. Keep the Data API disabled if unused. Keep the `devguard_demo` and `devguard_local` schemas out of the exposed schemas list. Do not grant API roles access. See [Supabase Data API security](https://supabase.com/docs/guides/api/securing-your-api).
2. For least privilege, create a dedicated login with a generated password using a secure administration tool. As database owner, precreate the schema owned by that role using `CREATE SCHEMA devguard_demo AUTHORIZATION devguard_app;` if the role is named devguard_app. It needs database CONNECT and schema ownership for initialization, with no access to unrelated tables. Do not use a frontend key, service-role API key or project HTTP URL as a database password.
3. Choose **Connect → Session pooler**. Copy the PostgreSQL URI for port 5432, preserving the pooler hostname, database and project suffix in the username. For a dedicated login replace the username portion before the project suffix with the login role. Supply its URL-encoded password privately. Include `?sslmode=require` or use stronger certificate verification with a configured trust root. The application accepts only sslmode as a URL option. The [session pooler](https://supabase.com/docs/guides/database/connecting-to-postgres) supports IPv4. Avoid the transaction pooler for this configuration.
4. Put the URI only in Render's secret DATABASE_URL field. Never paste credentials into an issue, repository, Vercel frontend variable or build output.

## 2. Render

1. In Render choose **New → Blueprint**. Connect [Vineet375/DevGuard-X](https://github.com/Vineet375/DevGuard-X), branch main, using [render.yaml](../render.yaml) at the repository root. Confirm the free web service plan is available. For a manual service use Docker, root context `.`, Dockerfile `backend/Dockerfile`, no command override and health path `/api/health`. The image installs backend/requirements.txt, checks the three executable entry points and runs `python -m app` from the backend directory as a non-root user.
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

One worker accepts four outstanding jobs. In demo mode each minute allows 300 application requests, 120 health probes, 20 fixture imports and 8 scan starts per process. Request bodies are limited to 2 KiB and handlers have a 15-second response timeout. Up to five scans per example and 200 stored example repositories are allowed. A new import cleans up repositories older than 24 hours without active jobs. Scanner timeouts and output limits remain in force. PyPI lookup failures result in incomplete coverage. Limits reset on restart. No external AI, arbitrary imports or deletion are available in the demo. The 24-hour cleanup applies only to synthetic records.

A full multi-user service needs authenticated ownership and authorization, worker isolation, network restrictions, durable per-user quotas and jobs, schema migrations, backups, retention and monitoring. Review the [threat model](threat-model.md) before expanding scope.

## Optional owner workspace

Leave both settings absent for the normal demo. This limited fallback supports one operator. We considered [Supabase Auth](https://supabase.com/docs/reference/javascript/auth-getuser). Its account provisioning, login, token validation and session lifecycle would require separate setup. No Supabase Auth users or keys are configured by this change.

1. In a private password manager generate and retain 32 random bytes as exactly 64 lowercase hexadecimal characters. Never use a human password. On a trusted machine run the following Python command in an interactive terminal. Enter the key only at the hidden prompt. It prints the SHA-256 of the ASCII string and a Unix expiry one day ahead. Keep the outputs private too.

   ```powershell
   python -c "import getpass,hashlib,re,time; k=getpass.getpass(); assert re.fullmatch('[a-f0-9]{64}',k); print(hashlib.sha256(k.encode('ascii')).hexdigest(),int(time.time())+86400)"
   ```

2. In the existing Render service **Environment** set `DEVGUARD_OWNER_SHA256` to the digest and `DEVGUARD_OWNER_EXPIRES` to the ten-digit timestamp in seconds. Save and deploy. Keep demo mode, the existing database secret and CORS. Never store the original key in Render. No Vercel or Supabase changes are required. The database role needs CREATE within the existing private schema for the additive execution_coverage and scan_selection tables.
3. Confirm /api/health returns demo, ai false, owner_enabled true and the expected [Render revision](https://render.com/docs/environment-variables). On the trusted production site select **Owner sign in**, enter the original key and select **Add repository**. Use https://github.com/pallets/markupsafe or https://github.com/Vineet375/DevGuard-X. Inspect the imported SHA and start a scan. Repeat scan reuses the commit. Start scan refreshes the default branch. No branch override is supported.
4. Return to demo or reload to clear the in-memory key. Sign in again to read the same history. The server checks the opaque bearer on every scoped request. It has no JWT claims, issuer or audience. Scope is derived from the key separately from its verifier. Remove the settings and redeploy to revoke. Rotating to a new key isolates prior history. Extending expiry with the same key preserves access. Existing jobs can finish. Anyone with a copy can reuse the key before expiry. No per-device revocation.
5. Owner attempts are capped at three imports and two scan starts per minute. The shared eight starts per minute and four outstanding jobs still apply. Ten starts in a rolling day and fifty stored scans per owner are enforced from storage. Minute budgets reset on restart. There is no owner auto-deletion or quota reset button. Review retention before long-term use. The single worker can lose active work on restart. Database failures can leave a pending job until startup recovery.

### Acceptance

Use `DGX_LIVE_QUALITY=1` for the optional MarkupSafe extension of the local restricted Playwright workflow. It uses disposable test storage and credentials. After production deploy, `node frontend/online-check.mjs --production-demo` explicitly starts two synthetic scans and a seeded repeat on the official site with fresh browser sessions. Review selected JSON and screenshots under ignored frontend/test-results before preserving evidence. Never automate it on a timer.

## Additional owner repositories

On the existing Render service, optionally set `DEVGUARD_APPROVED_REPOS` to up to ten comma-separated, reviewed public owner/repository slugs without protocol, .git suffix, paths or wildcards. Preserve exact casing. The original two defaults always remain. Invalid lists fall back to those defaults. The API and worker both enforce approval. Remove a slug and redeploy to hide its records and reject new work. Historical owner usage still counts against quotas.

Keep existing owner settings, demo mode and database configuration. No frontend secret or new service is required. The API needs permission to create its additive scan_selection table in its private schema. Verify health revision and profiles=true. Until then the new frontend keeps profile controls hidden. If the service still serves an older revision, check Events and choose Manual Deploy then Deploy latest commit on the existing main-linked service. Do not select a historical SHA or change plans.
