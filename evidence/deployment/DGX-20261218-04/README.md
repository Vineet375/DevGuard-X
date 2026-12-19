# Account cutover · Production verification

On 18 December 2026, 12:59:31–13:01:56 UTC, Chrome ran `node frontend/online-check.mjs --production-demo` on [DevGuard X](https://devguard-x.vercel.app) after [main CI](https://github.com/Vineet375/DevGuard-X/actions/runs/50299789788) and a connector-triggered Render deployment. Exit 0. Zero page errors. See [selected responses](online.json) and [session](../../sessions/DGX-20261218-04.md). All screenshots use blank forms or public synthetic data. A random reserved invalid address was used once for negative login. No emails requested.

| Check | Online status | Observation |
| --- | --- | --- |
| AUTH-01 | PASS | Public demo without registration, anonymous URL import HTTP 403 |
| AUTH-02 | PASS page | [Registration](Register.png) rendered. Email provider and signup enabled. No account created by this test |
| AUTH-03 | BLOCKED | Auto-confirm off. No authorized inbox for delivery verification |
| AUTH-04, 06 | BLOCKED | [Sign-in page](Login.png) works. No verified test account for successful login or logout |
| AUTH-05 | PASS | Supabase rejected invalid login with HTTP 400, visible alert |
| AUTH-07 | PASS form, BLOCKED delivery | Recovery form opened. Reset tested with simulated provider locally |
| AUTH-08 to 11 | BLOCKED | Private role, approval and cross-user tests need confirmed accounts. Separate guest context could not read a scan |
| AUTH-12 | PASS | Owner button absent, /api/workspace HTTP 404, random legacy-format bearer HTTP 401 |
| SCAN-01 | BLOCKED | Approved import requires a verified approved developer. MarkupSafe tested locally |
| SCAN-02, 03 | PASS | Fixture starts HTTP 202, Queued to Completed |
| SCAN-04 to 06 | PASS fixtures | Ruff one, Bandit two and pip-audit five seeded findings. No live self-lock test in this run |
| SCAN-07, 08 | PASS | Three complete coverage records per example. [Seeded 11](Seeded.png) BLOCKED 74, [improved 13](Improved.png) PASSED 100 |
| SCAN-09 | PASS | History, reload, B101 guidance and [repeat 12](Comparison.png). Eight persistent, no added or resolved findings |
| SCAN-10 | NOT RUN | No forced production failures. Tested incomplete and interrupted states on disposable storage |
| CLOUD-01, 02 | PASS | Vercel and Render matched [de98cf7](https://github.com/Vineet375/DevGuard-X/commit/de98cf749464080cd94797ba0d4d60f2be965b39). Health HTTP 200, accounts and profiles enabled, demo mode, AI off |
| CLOUD-03 | PASS | Independent Supabase SQL confirmed scans 11–13, three executions per scan, scores 74, 74 and 100. Old owner history still separate |
| CLOUD-04 | FAIL native trigger | Vercel automatic. Render required authorized API deployment after CI. Hook fallback inactive |
| CLOUD-05 | PASS | Desktop 1440 × 980 and [mobile](Mobile.png) 390 × 844. No page overflow, mobile navigation reached release readiness |

Use [private account setup](../../../docs/authentication.md) and [delivery instructions](../../../docs/deployment.md#continuous-delivery) for remaining configuration. No production credentials or raw exports in this record.
