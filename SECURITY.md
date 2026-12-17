# Security boundaries

Local mode is for one trusted operator. Keep loopback binding, use one worker, and never proxy, tunnel or publicly expose local mode. Never install demo pins or execute fixture code. Send sanitized concerns privately to the maintainer. Do not submit credentials, session headers, source contents or raw debug logs.

Only the restricted demo is intended for public demonstration. Render must use DEVGUARD_MODE=demo and an isolated PostgreSQL schema. Keep the database URI solely on the backend. Restrict origins to the intended frontend. CORS alone cannot authenticate a visitor. The demo accepts only bundled examples and uses opaque browser sessions. Anyone who obtains a session value can access its example history. Avoid storing any sensitive data. Keep the Supabase Data API disabled for the app schemas.

See [deployment](docs/deployment.md) for configuration, limits and outstanding requirements, and [threat model](docs/threat-model.md) for the scanner boundary. Public multi-user repository scanning remains out of scope.

The optional single-owner capability in [deployment](docs/deployment.md#optional-owner-workspace) permits Ruff for reviewed repositories, with a bounded server-configured list. Keep owner credentials outside chat, screenshots, logs and source control. Use a private password manager and disable access immediately if exposed. The scanner process shares the application host. Imported repositories cannot use Bandit or pip-audit. Only DevGuard X itself can trigger release metadata checks for its own trusted lock pins.
