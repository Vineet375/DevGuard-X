# Security boundaries

Local mode is for one trusted operator. Keep loopback binding, use one worker, and never proxy, tunnel or publicly expose local mode. Never install demo pins or execute fixture code. Send sanitized concerns privately to the maintainer. Do not submit credentials, session headers, source contents or raw debug logs.

Only the restricted demo is intended for public demonstration. Render must use DEVGUARD_MODE=demo and an isolated PostgreSQL schema. Keep the database URI solely on the backend. Restrict origins to the intended frontend. CORS alone cannot authenticate a visitor. The anonymous demo accepts only bundled examples and uses opaque browser sessions. Anyone who obtains a session value can access its example history. Avoid storing any sensitive data. Keep the Supabase Data API disabled for the app schemas.

See [deployment](docs/deployment.md) for configuration, limits and outstanding requirements, and [threat model](docs/threat-model.md) for the scanner boundary. Unrestricted public repository scanning remains out of scope.

See [account security](docs/authentication.md). Keep auth sessions, reset messages and deployment secrets out of chat and evidence. Verified developers need server approval and a reviewed repository. Never grant roles from browser metadata. The scanner process shares the application host. Imported repositories cannot use Bandit or pip-audit. Only DevGuard X itself can trigger release metadata checks for its own trusted lock pins.

## Reporting an issue

Use the private reporting option in the repository Security tab if available. Otherwise request a private contact channel from the maintainer without technical details. Include the affected revision, expected behavior, observed impact and a minimal reproduction using a disposable local fixture. Avoid testing live accounts or production infrastructure. If a credential may have leaked, revoke it privately with its provider before sharing a sanitized report. See the [release review](docs/security-review.md) for current limitations.
