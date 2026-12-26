# Production acceptance · Prompt 09

26 December 2026 · [Demo](https://devguard-x.vercel.app) · [Initial deployment](https://github.com/Vineet375/DevGuard-X/commit/9564c0c97245164168c579591365a079801568e3) · [CI](https://github.com/Vineet375/DevGuard-X/actions/runs/51937981396) · [Callback update](https://github.com/Vineet375/DevGuard-X/commit/a559c97cc08806ba82e44d345f2cbf5c385de4e8) · [CI](https://github.com/Vineet375/DevGuard-X/actions/runs/51939591664)

Both revisions passed all five jobs. Vercel reported Ready and the CI-gated Render hook delivered each revision. The production API reported healthy in restricted demo mode. No production schema or provider change. [Session](../../sessions/DGX-20261226-09.md) · [Rollback](../../../docs/deployment.md#prompt-09-rollout-and-rollback)

**READY WITH DOCUMENTED LIMITATIONS** · The first callback attempt failed. A fresh address reached the dashboard on the first click after the update. Aggregate Auth records confirmed a successful PKCE session. The separate historical case remained outside the authorized workspace.

## A · Guest in a clean browser

Playwright completed the first deployment walkthrough in 175.179 seconds with zero page errors. [Browser record](online.json) · [Desktop](Guide-1440.png) · [Mobile](Guide-390.png) · [Review steps](Intelligence.png) · [Registration](Register.png)

| Check | Observation | Result |
| --- | --- | --- |
| Discover and run | Opened the guide and queued both examples without registration | PASS |
| Seeded | 74 overall, eight findings, six blockers, BLOCKED. All eight matched stored evidence | PASS |
| Compare and review | Repeat showed eight persistent fingerprints and zero score change. Inline and local guidance opened. Checklist survived reload | PASS |
| Improved | 100 overall, zero findings, PASSED. Separate example, no claim of eight verified fixes | PASS |
| Reports | Standard quality agreed with both decisions. JSON digests recomputed. Text and PDF checked. Both PDFs retained revision, digest and gate | PASS |
| Mobile | 390 px viewport, no horizontal overflow, menu navigated to readiness | PASS |
| Isolation | Second guest could not open first scan. Account, administration and import requests denied | PASS |

[Seeded text](SeededReport.txt) · [JSON](SeededReport.json) · [Improved text](ImprovedReport.txt) · [JSON](ImprovedReport.json). The repeat produced the Seeded report. The first scan supplied the checklist screenshot. Both reports use schema 1.1.

## B · Fresh production developer

| Check | Observation | Result |
| --- | --- | --- |
| Registration | Owner received a link as instructed. Six-character UI minimum and email confirmation requirement checked | PASS |
| First callback | Provider confirmed email. Owner saw a link error and did not reach the dashboard automatically. No PKCE exchange observed in that window | FAIL |
| Resend | Two requests acknowledged after confirmation. Owner received no second email. Acknowledgment alone cannot prove delivery | BLOCKED |
| Recovery | Owner reported reaching dashboard after resetting the password. Chrome confirmed a new empty workspace | PASS |
| Automatic access | One audited grant to a named, approved ordinary developer. No administrator approval action | PASS |
| Curated import | One-click MarkupSafe import, public Python metadata and saved default branch main | PASS |
| Scan and history | One full selection ran on the application worker. The result persisted on the dashboard and after reloading history | PASS |
| Assessment | Ruff measured all 12 files. Hold release, one of three categories scored, missing checks explained | PASS |
| Exports | Standard quality INCOMPLETE. Chrome confirmed completed JSON and text downloads, 5.5 KB and 3.2 KB as displayed | PASS |
| Administrator isolation | Direct admin route showed the developer profile only. API permission regression tested on disposable data | PASS |
| Expanded eligibility and dispatch | Unreviewed projects and automated independent dispatch remain disabled by design | NOT RUN |
| Updated link guidance | [Initial UI](Verify.png) and [updated UI](Confirmation.png). Simulated expired URL stripped. Sign-in action led to the password form at 390 px | PASS |
| Fresh callback retest | Owner confirmed automatic dashboard on first click. One signup request, one confirmed redirect and one successful PKCE login. No recovery request. Audited named developers increased from one to two | PASS |

## C · Existing administrator

| Check | Observation | Result |
| --- | --- | --- |
| Access and history | Administrator role, connected workspace, two existing repositories and historical MarkupSafe results visible | PASS |
| Policy and queue | Both required curated entries, existing approvals, revoke and suspend controls, manual queue and quota disclosure visible | PASS |
| Mutating controls | Read-only permission. Revocation and suspension exercised on disposable storage. No exhaustive before-and-after comparison of production restrictions | NOT RUN |

## D · Real projects

**PASS** · MarkupSafe main at `4e111271b1494995708a9e878a10829b5e10c7ba`. Ruff 0.17.7 took 0.27 seconds, 12 selected, 12 analysed, zero excluded, zero syntax failures, zero findings, quality 100. Three manifests, two unsupported formats and one without static project dependencies. Zero inspected declarations and zero advisory checks. No Bandit analysis. Execution partially completed. Security, dependencies and overall remained unscored. Release and Standard quality gate both INCOMPLETE.

**BLOCKED** · A separate owner-requested historical scan returned “Record not found” in the authorized administrator workspace. Ownership was not inferred. No replacement scan, reassignment, private screenshot or republication of that case. Prior owner observations remain private.
