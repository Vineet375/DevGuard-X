# Production acceptance · DGX-20261217-03

17 December 2026, 15:32:57–15:35:07 UTC. Ran `node frontend/online-check.mjs --production-demo` with Chrome against [production](https://devguard-x.vercel.app). Exit 0, zero page errors. See [selected responses and timestamps](online.json). The run used fresh browser contexts and three synthetic scans. No production key, deletion or configuration change.

Vercel reported READY for [3023779](https://github.com/Vineet375/DevGuard-X/commit/302377907885cd3007c7d7c1117fa9e349364e68). The [Render health endpoint](https://devguard-x-api.onrender.com/api/health) returned HTTP 200 at [d4f7f77](https://github.com/Vineet375/DevGuard-X/commit/d4f7f774e62215e57abaf4efc920ecd3fe1486d1), also confirmed with curl.exe at 21:04:45 IST. It did not advertise profiles. This verifies backward compatibility of the public demo. The new backend rollout remains blocked. No authenticated Render deployment control was available.

| Prompt check | Result | Observation |
| --- | --- | --- |
| 1 Health and revision | PASS health, FAIL revision match | Demo mode, AI off, previous API revision |
| 2 Public demo | PASS | HTTP 200, API connected |
| 3 Seeded | PASS | [Scan 8](Seeded.png) completed, release BLOCKED at 74 |
| 4 Improved | PASS | [Scan 10](Improved.png) completed, release PASSED at 100 |
| 5 Owner | PASS entry, BLOCKED workspace | Enabled and sign-in dialog opened. No private sign-in attempted |
| 6 Approved import | BLOCKED | Private verification needed. Earlier owner results in [session](../../sessions/DGX-20261217-03.md) |
| 7 Expanded import | BLOCKED | Needs current API, reviewed extra slug and private sign-in |
| 8 Ruff | PASS fixtures | Both files checked, one seeded finding and zero improved |
| 9 Bandit | PASS fixtures | Two seeded findings and zero improved. Imported scans restricted |
| 10 Advisory checks | PASS fixtures, BLOCKED self-check | pip-audit reported five unknown-severity advisories then zero. New first-party adapter tested locally only |
| 11 Coverage | PASS fixtures | All three scanner records Complete for both examples |
| 12 Release | PASS | Security and dependency blockers shown for seeded scan |
| 13 Details | PASS | B101 search, finding and local guidance opened |
| 14 History | PASS | Both slugs found, scan details survived reload |
| 15 Comparison | PASS | [Scan 9](Comparison.png) against 8, eight persistent, zero new, resolved or unknown |
| 16 Session isolation | PASS | Second context received Record not found |
| 17 Unsupported input | PASS anonymous, NOT RUN signed in | No URL field, server rejected anonymous import with 403. Owner validation covered locally |
| 18 Responsive layout | PASS | Desktop 1440 × 980, [mobile](mobile.png) 390 × 844. Document width 390, table scrolls separately, mobile menu reached Release readiness |

Deploy current main containing 3023779 on the existing Render service. Follow [deployment instructions](../../../docs/deployment.md) to confirm the revision and profiles flag. Verify a full and application scan privately, check counts and incomplete assessment, then test a reviewed additional slug and rejection outside the list within owner quotas. Keep secrets out of all evidence.
