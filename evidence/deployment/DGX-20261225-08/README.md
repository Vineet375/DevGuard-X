# Competition release · Production acceptance

25 December 2026. GitHub reports the repository public and main the default branch. [Application revision 255fcbabd7b5a4161de9857f17ac489b0e6ad03d](https://github.com/Vineet375/DevGuard-X/commit/255fcbabd7b5a4161de9857f17ac489b0e6ad03d) matched origin/main after the push. [Verify 51756843076](https://github.com/Vineet375/DevGuard-X/actions/runs/51756843076) passed all five jobs. Vercel reported production deployment dpl_4zrdsE7qoEJ5FZYWbpqaCPrKW9mB READY at devguard-x.vercel.app. Render deployment dep-dcn2ov5ckfvc73cjj9eg went live via deploy_hook. Health matched the full Git SHA.

## Public results

`node frontend/online-check.mjs --production-demo` used a fresh logged-out Chrome context. [Browser record](online.json) spans 08:44:30.680–08:48:00.334 UTC, 209.654 seconds including authentication checks, three scans, a second context, exports and layout checks. The measured interval from queuing Seeded to generating the Improved report was about 153 seconds. Neither interval is a hosting guarantee.

| Example | Evidence | Decision | Downloads |
| --- | --- | --- | --- |
| Seeded #31 → repeat #32 | Eight persistent findings, six blockers. All categories measured. | BLOCKED · 74 | [JSON](SeededReport.json) · [Text](SeededReport.txt) |
| Improved #33 | Zero findings, three categories measured. Separate fixture. | PASSED · 100 | [JSON](ImprovedReport.json) · [Text](ImprovedReport.txt) |

The reports have different snapshot digests. The public browser check matched each JSON download to its authorized response and checked text identifiers, repository, decision and task references. A separate Python check recomputed both canonical SHA-256 digests. Chromium print-to-PDF rendered two and one A4 pages respectively. pypdf found the snapshot hash, gate result and report digest in both. Rendered pages were reviewed visually with pdftoppm. Local PDFs accompany the submission materials outside Git.

## Acceptance matrix

PASS refers to the named behavior within the stated scope. Rows marked historical rely on approved prior production work. No fresh administrator login, approval change, imported scan, live independent dispatch or external model request. [05 imports](../DGX-20261220-05/README.md), [06 independent job](../DGX-20261224-06/README.md) and [07 signed-in controls](../DGX-20261225-07/README.md) are the sources below.

| # | Check | Status | Observation |
| --- | --- | --- | --- |
| 1 | Homepage and navigation | PASS | 200, API connected, guide, account routes and history |
| 2 | Guest access | PASS | No account required. [Desktop guide](Guide-1440.png) |
| 3 | Seeded | PASS | Three completed executions, eight verified finding references |
| 4 | Block | PASS | 74, one Bandit and five pip-audit blockers |
| 5 | Improved | PASS | Three completed categories, no findings |
| 6 | Pass | PASS | 100 for all categories and overall |
| 7 | Comparison | PASS | Same SHA, three comparable tools, zero new or absent and eight persistent |
| 8 | Findings | PASS | B101 search, inline steps and detail guidance |
| 9 | Remediation | PASS | [Deterministic task and verification](Intelligence.png) |
| 10 | Checklist | PASS | One review of eight retained after reload on #31 |
| 11 | Report | PASS | Authorized snapshots #32 and #33, decisions and digests |
| 12 | Print | PASS | Three rendered pages across two downloads, page numbering and readable digest |
| 13 | JSON and TXT | PASS | Cross-checked against API evidence as above |
| 14 | Gate | PASS | Standard blocked #32 and passed #33. CI exercised exit 1 and 0. Local CLI also verified 2 and 3 |
| 15 | Authentication entry | PASS | Registration, five/six boundary, invalid login 400, recovery form, simulated expired link scrubbed, resend action. Email confirmation required. No message sent |
| 16 | Administrator | PASS | Historical 07 signed-in Access management. Current guest denied |
| 17 | Repository approval UI | PASS | Historical 07 repository request controls visible. Mutations on disposable accounts only |
| 18 | Existing imports | PASS | Historical 05 and 06 approved MarkupSafe and DevGuard X persisted |
| 19 | Branch and revision | PASS | Historical 05 explicit main, stored MarkupSafe SHA matched UI. Older ancestor selection tested locally |
| 20 | Real results | PASS | Historical 07 signed-in scan #27, Ruff 12/12, no findings |
| 21 | Independent queue | PASS | Historical 06 manual dispatch and terminal result, 07 admin controls. Current CI checked unauthorized worker access |
| 22 | Incomplete coverage | PASS | Historical 05 and 07 MarkupSafe remained INCOMPLETE despite complete quality. Current regression tests cover non-overriding gates |
| 23 | Isolation | PASS | Second fresh browser could not read #31 |
| 24 | Unauthorized access | PASS | Guest account, admin and import 403. Legacy route 404 and invalid bearer 401. Empty report session rejected in CI |
| 25 | AI boundary | PASS | Workspace AI false. Guest guidance deterministic. Historical 07 administrator F401 Low only, Groq openai/gpt-oss-20b, 150 ms, 256 provider tokens, one success, no retries |
| 26 | Persistence | PASS | Public history and review reloaded on production. PostgreSQL and API restart tested on disposable CI services only |
| 27 | Mobile | PASS | [390 px](Guide-390.png) menu reached Release readiness. [768 px](Guide-768.png) guide fit |
| 28 | Desktop | PASS | 1440 px walkthrough, zero page errors. Keyboard regression ran locally |
| 29 | Health | PASS | API status ok, demo, accounts, profiles, independent and intelligence enabled. Vercel returned CSP, Permissions-Policy, Referrer-Policy, X-Content-Type-Options and X-Frame-Options |
| 30 | Revision | PASS | GitHub, Vercel and Render matched the tested application SHA above. The subsequent documentation revision is verified separately in the closing response |

## Boundaries and remaining gaps

- **BLOCKED** for unrestricted public email delivery pending verified SMTP and sender. The no-login path works. [Authentication details](../../../docs/authentication.md).
- **NOT RUN** for new privileged or quota-consuming operations. Historical results cover the review. Provider billing and ZDR remain owner-attested.
- **FAIL** on two later optional live MarkupSafe import attempts in a disposable local workspace after an earlier successful run. GitHub exceeded a byte or time limit. The standard eight restricted tests passed. No production import was retried. [Session record](../../sessions/DGX-20261225-08.md).
- No claims about all devices, accessibility conformance, external availability or the absence of security defects. See [security review](../../../docs/security-review.md).
