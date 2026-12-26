# Automated verification

The [Verify workflow](../../.github/workflows/verify.yml) runs on pushes and pull requests. [GitHub Actions run 49839101467](https://github.com/Vineet375/DevGuard-X/actions/runs/49839101467) completed successfully on 16 December 2026 for [the baseline merge](https://github.com/Vineet375/DevGuard-X/commit/2db396301e18ee7c6b0f5da321f3a9776cdf3d9e).

The GitHub run and job endpoints confirmed successful dependency installation, pytest, Vitest, the TypeScript and Vite build, Chromium installation and Playwright on Ubuntu. Local evidence is recorded in [04-test](../04-test/README.md). Docker and live AI provider access were outside this run.

The [cloud preparation workflow](https://github.com/Vineet375/DevGuard-X/actions/runs/49846343182) added Ruff, an isolated production-build Playwright test and a Docker job backed by temporary PostgreSQL. Both jobs passed. See the [hosted verification record](../07-ship/cloud-preparation.md#publication-and-hosted-verification).

[Prompt 09](https://github.com/Vineet375/DevGuard-X/actions/runs/51937981396) and the [callback update](https://github.com/Vineet375/DevGuard-X/actions/runs/51939591664) passed all five jobs including Docker with disposable PostgreSQL and the Render deploy hook. The independent analysis workflow still requires manual dispatch.
