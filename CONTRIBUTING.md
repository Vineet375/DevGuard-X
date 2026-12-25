# Contributing to DevGuard X

Read [project instructions](AGENTS.md), the [architecture](docs/architecture.md) and [security boundaries](SECURITY.md). Use a separate branch and a clean local checkout. Follow the [Windows quick start](README.md#windows-quick-start) and run the [verification commands](README.md#verification) in a shell without production settings. Never point tests at a real database.

1. Describe the user problem, current behavior and expected outcome. Discuss changes to trust boundaries before implementation.
2. Add a small regression using synthetic fixtures or a disposable database. Keep routes thin, validate inputs on the server and keep TypeScript strict. Preserve missing coverage and distinguish it from zero findings.
3. Run Ruff, tests, build and relevant browser checks. Explain any network dependency, failed check or omitted path. For deployment or scanner changes review the Docker jobs in Verify.
4. Inspect the full diff and any dependency changes. Include updated documentation, test results and a clean pull request. Keep credentials, real session data, databases, caches, raw exports and downloaded archives private. Only maintainers can configure delivery and approve independent jobs.

Security concerns belong in the [private reporting process](SECURITY.md#reporting-an-issue). The existing [MIT license](LICENSE) applies.
