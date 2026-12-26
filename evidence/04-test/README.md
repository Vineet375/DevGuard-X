# Verification · 16 December 2026
Windows, Python 3.13.14, Node 24.18.0, npm 11.16.0, Git 2.55.0.windows.3. See pytest.txt for final raw results and the three PNGs for actual Playwright captures.

| Executed command from workspace | Outcome |
| --- | --- |
| .venv/Scripts/python -m pip check | No broken requirements |
| .venv/Scripts/ruff.exe check backend scripts | All checks passed after import sorting and exception chaining fixes |
| $env:REQUIRE_AUDIT='1' followed by .venv/Scripts/python -m pytest -q -s --tb=short | 28 passed in 9.73 s. One Starlette TestClient warning about future httpx compatibility |
| .venv/Scripts/python scripts/smoke.py | HTTP 201 for pallets/markupsafe, main, 4e111271b1494995708a9e878a10829b5e10c7ba. Ruff checked 12 Python files. Quality 100, overall unavailable, INCOMPLETE |
| npm.cmd test in frontend | 3 passed |
| npm.cmd run build in frontend | tsc --noEmit and production Vite build passed. 2330 modules transformed. App and chart chunks 279.67 and 345.73 kB |
| npm.cmd --prefix frontend run e2e | 1 Chrome workflow passed in 15.7 s including startup and teardown. Covers UI, API, real scan, search, guidance, policy, mobile viewport and deletion |
| Local startup with python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 and node node_modules/vite/bin/vite.js in frontend | Invoke-RestMethod /api/health returned ok with AI false. Invoke-WebRequest returned HTTP 200 for dashboard and /docs |

Seeded demo returned two Bandit, one Ruff and five distinct pip-audit findings. Scores 71 security, 96 quality, 60 dependency and 74 overall. Release BLOCKED. Improved demo returned zero findings and PASSED with all scores 100. Advisory data can change.

## Errors and corrections
- Sandbox blocked Git initialization and PyPI DNS. Retried with appropriate permissions. Slow wheel transfers caused a short-timeout retry to report a Pydantic core conflict. Used an isolated verification environment and cached wheels while the original install completed. First partial demo failed due to missing Ruff and a missing platformdirs import. Final environment installed all dependencies from requirements.in and passed pip check.
- First focused pytest run failed two tests. Corrected ZIP original-name handling and fixture construction, and moved tool version lookup inside adapter failure handling. Focused rerun passed 21 tests before adding further coverage.
- Initial improved example used a different pin with two advisories. Changed it to a newer version of the seeded package. Browser review then revealed 10 raw advisory rows for five IDs. Replaced duplicate penalties with one per ID, merged aliases and fixes and added a regression test. Superseded score 62 is excluded from the final evidence.
- First Vite build warned about a large chunk. Separated chart code. First sandbox browser teardown retained the test ports. Stopped only the identified test servers and reran outside the sandbox. Final browser test exited cleanly.

[DGX-20261220-05](../sessions/DGX-20261220-05.md) · 107 Python, 16 frontend, 1 local and 6 restricted Playwright checks passed. Includes live GitHub reads through the local restricted application and disposable role tests.

[Quota and snapshot follow-up](../sessions/DGX-20261220-05.md#production-quota-diagnosis-and-resilience) · 110 Python tests, 16 frontend tests and seven local browser workflows.

[Online verification](../deployment/DGX-20261220-05/README.md) · Public 74 BLOCKED and 100 PASSED. MarkupSafe quality 100, release INCOMPLETE.

- DGX-20261224-06 · 152 pytest, 18 frontend and seven browser tests passed locally. See the session for the corrected ZIP case and remaining hosted checks.

- DGX-20261225-06A · Live independent Ruff completed 12/12. Overall remained INCOMPLETE. Production demo blocked seeded at 74 and passed improved at 100.

- [Prompt 09](../deployment/DGX-20261226-09/README.md) · 188 Python tests, 20 frontend tests and ten browser workflows passed. Production exposed an incomplete confirmation exchange. Password recovery allowed the remaining developer checks.
