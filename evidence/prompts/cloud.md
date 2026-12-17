# DEVGUARD X — CLOUD DEPLOYMENT PREPARATION AND API CONNECTION FIX

Continue developing the existing DevGuard X application.

This is a direct execution task. Inspect and modify the existing implementation, run verification commands and fix errors. Do not respond with a planning-only document.

## Current deployment information

- GitHub: https://github.com/Vineet375/DevGuard-X
- Production frontend: https://devguard-x.vercel.app
- Vercel framework: Vite
- Vercel root directory: frontend
- Production branch: main
- Latest deployed baseline commit: 07b059f

The frontend has successfully deployed to Vercel, but the dashboard displays "API offline" and "Couldn't load data — Failed to fetch".

The FastAPI backend currently runs locally. The application uses SQLite and local scanner execution.

## Objective

Prepare DevGuard X for a secure cloud deployment using Vercel, Render and Supabase without breaking its existing local functionality.

## 1. Inspect existing implementation

- Read AGENTS.md.
- Synchronize the Git repository safely.
- Inspect frontend API configuration.
- Identify hardcoded localhost URLs.
- Inspect Vite proxy configuration.
- Inspect FastAPI configuration and CORS.
- Inspect database configuration.
- Inspect Docker files.
- Inspect scanner execution and background processing.
- Establish baseline test results.

## 2. Frontend cloud configuration

- Introduce or correct VITE_API_BASE_URL.
- Preserve local development compatibility.
- Remove inappropriate hardcoded localhost URLs from production builds.
- Centralize API endpoint configuration.
- Correct API documentation links.
- Ensure frontend routing works on Vercel, including direct page refreshes.
- Implement clear backend connection errors.
- Do not silently substitute fake dashboard data when the API is unavailable.
- Update frontend environment examples.

## 3. Backend cloud compatibility

- Prepare FastAPI for Render deployment.
- Respect the platform-provided PORT environment variable.
- Bind to the appropriate network interface in cloud mode.
- Preserve localhost-only binding for normal local development.
- Configure environment-based CORS with explicitly allowed origins.
- Support the official Vercel production domain.
- Ensure health endpoints work correctly.
- Prevent wildcard CORS configurations with credentials.
- Review temporary file handling and cleanup.
- Verify scanner executable availability in the container.

## 4. Database compatibility

- Retain SQLite as the default local database.
- Add PostgreSQL compatibility through DATABASE_URL.
- Prepare compatibility with Supabase PostgreSQL.
- Install a compatible PostgreSQL driver if required.
- Inspect existing models for database-specific assumptions.
- Configure database connection handling appropriately.
- Verify initialization and migration behavior.
- Never expose database credentials to the frontend.
- Do not invent database credentials or claim cloud database connectivity before testing.

## 5. Render deployment configuration

Create or correct the necessary deployment files, including:

- Backend Dockerfile.
- render.yaml, where appropriate.
- Environment variable documentation.
- Health-check configuration.
- Startup command.
- Dependency installation instructions.

Prefer free infrastructure where practical.

Verify current Render requirements using official documentation if network access is available.

## 6. Public deployment security

The existing application was designed for trusted single-user local operation.

Do not expose unrestricted repository scanning to anonymous internet users.

Implement a separate restricted cloud demonstration mode.

Requirements:

- Allow analysis of application-owned synthetic demonstration fixtures only until appropriate public scanning controls are implemented.
- Disable arbitrary repository imports server-side in restricted cloud mode.
- Restrict destructive operations and prevent shared-user data leakage.
- Use appropriate request limits, timeouts and resource bounds.
- Disable external paid AI requests for anonymous users unless appropriate protections are implemented.
- Clearly label public demonstration mode in the frontend.
- Preserve complete local functionality.
- Never weaken existing scanner security restrictions to enable cloud hosting.

Document remaining requirements for a full multi-user production deployment.

## 7. Verification

Run and verify:

- Backend Pytest suite.
- Frontend Vitest suite.
- TypeScript checks.
- Production build.
- Backend Ruff checks.
- Local API health.
- Local database functionality.
- Restricted cloud-mode security tests.
- Environment-based API configuration.
- PostgreSQL compatibility where a test database is available.
- Docker verification if Docker is installed.

Fix relevant regressions.

Do not mark unavailable infrastructure tests as passed.

## 8. Documentation and competition evidence

Update:

- README.md
- AGENTS.md
- SECURITY.md
- Deployment documentation
- Architecture documentation
- Evidence Pack
- Decision log
- Progress tracker

Record the actual Vercel deployment success and the backend connectivity limitation.

Document actual commands, results, engineering decisions and remaining blockers.

Do not fabricate cloud deployment results.

## 9. Permanent Git workflow

Follow AGENTS.md.

After verifying the changes:

- Review Git diff.
- Check for credentials and sensitive files.
- Update documentation and evidence.
- Create a meaningful commit.
- Push verified changes to https://github.com/Vineet375/DevGuard-X.
- Verify GitHub Actions and remote synchronization.
- Report commit hash and URL.

Do not force push.

## 10. Final report

Provide:

- Root cause of the frontend API connection failure.
- Actual files changed.
- Cloud deployment readiness.
- Render deployment configuration.
- Required Render environment variable names.
- Required Supabase configuration.
- Required Vercel environment variable names.
- Exact instructions for connecting all three platforms.
- Security safeguards implemented.
- Actual verification results.
- Git commit and push status.
- Remaining blockers.

Execute immediately.

Do not begin unrelated advanced features or UI redesign.

DevGuard X — Detect. Explain. Verify. Release.