# Master Prompt 05 · Production acceptance

20 and 23 December 2026. [Implementation session](../../sessions/DGX-20261220-05.md) · [Continuation](../../sessions/DGX-20261223-05A.md) · [Authorization](../../prompts/DGX-20261220-05-steering.md). All screenshots in this directory come from the deployed public demo. Private account screens are excluded.

## Release chronology

- [d9b815a](https://github.com/Vineet375/DevGuard-X/commit/d9b815a4fe920f94ed63b968b038e4e97d36abea) introduced requests, immutable revisions and event records. The [first run](https://github.com/Vineet375/DevGuard-X/actions/runs/50633932470) exposed a 422 for an empty fixture request. Vercel automatically served the frontend. Render stayed on the earlier revision.
- [cf2eea1](https://github.com/Vineet375/DevGuard-X/commit/cf2eea1843a562f8119b99fea9988026b55e647c) restored compatibility and passed [four required jobs](https://github.com/Vineet375/DevGuard-X/actions/runs/50634272349). Verified private table permissions and scans 17–19. GitHub quota exhaustion blocked the DevGuard X import twice.
- [1a4dbbb](https://github.com/Vineet375/DevGuard-X/commit/1a4dbbb0f4e5d2fbf5647629986983130af8c702) added administrator quota checks, optional server-only authentication and explicit saved snapshots. [All four required jobs](https://github.com/Vineet375/DevGuard-X/actions/runs/50635428365) passed including Docker with PostgreSQL and isolated Ruff. The owner saved the public-read configuration privately. The administrator quota check then showed 4,998 of 5,000 core requests available. Permissions were owner-reported. No credential was inspected. The draft at this revision reproduced byte for byte at 2,715,160 bytes with all 93 previous entries. SHA-256 1f8224ef0921ba8509074b6d0b665ba32b9320c6746a728f67d9284f5894724e.

## Acceptance matrix

| Check | Observed result |
| --- | --- |
| 1. Public demo | HTTP 200. [Public Playwright report](online.json), 20 December 14:12:09–14:14:43 UTC. |
| 2. Seeded | 74 BLOCKED. Security 71, quality 96, dependencies 60. |
| 3. Improved | 100 PASSED, all three categories scored. |
| 4. Comparison | [Repeat screenshot](Comparison.png). Scans 20 and 21 matched on three tools. Eight persistent, zero new, zero resolved, zero unknown. |
| 5. Administrator | Existing owner-authenticated Chrome session showed Administrator and Access management. No password or login flow automated. |
| 6. Workspace | Both approved imports persisted across sessions. One read failed during the service rollout and succeeded on retry. |
| 7. Manual URL | Imported https://github.com/Vineet375/DevGuard-X on 20 December. Public Python repository, GitHub ID 1499458117, description, update time and main at 1a4dbbb confirmed. |
| 8. Branch | Explicitly entered main on the existing pallets/markupsafe import. Full profile selected. |
| 9. Immutable commit | The UI and PostgreSQL matched [4e111271b1494995708a9e878a10829b5e10c7ba](https://github.com/pallets/markupsafe/commit/4e111271b1494995708a9e878a10829b5e10c7ba). Older ancestor selection used test responses locally. |
| 10. Ruff | One production scan on 23 December. Ruff 0.17.7 completed in 0.02 seconds, 12 of 12 files, no findings. |
| 11. Requests | Submission, approval, rejection, audit and replay checks used disposable accounts. No production policy changes. |
| 12. Coverage | [Selected persisted fields](MarkupSafe.json). 47 files discovered, 35 outside Python analysis, zero Python exclusions. Three manifests, two unsupported and one without static project dependencies. Zero parsed declarations does not establish an absence of dependencies. |
| 13. Release | Scan 23 showed quality 100 and INCOMPLETE. Security, dependencies and overall remained null. The release view explained each unavailable check. |
| 14. Lifecycle | Queued, Preparing, Downloading, Analyzing, Assessing, Partially completed. Recorded 15:22:46.519463–15:22:55.636760 UTC on 23 December. |
| 15. Invalid host | The live dialog rejected a reserved invalid host. Server validation and redirect tests ran locally. |
| 16. Unauthorized | Guest account, administration and import requests returned 403. A separate browser could not read another session's scan. |
| 17. Persistence | Verified repository history and read-only Supabase results. PostgreSQL restart was exercised in CI. |
| 18. Responsive UI | Desktop and [390 px mobile](Mobile.png) navigation passed, zero reported page errors. |
| 19. Independent production execution | Disabled. Application worker on Render with Linux and Python 3.13.18. The offline container is for trusted CI only. |
| 20. Revision | On 23 December production alias dpl_DawnWQjKHVT1rPPtQxVSScXqMcVh, Render dep-dcju3vqvcj2c73f65eog, API health and main matched 1a4dbbb before the evidence-only update. |

## Deployment limits

Render reported free plan, main, automatic deployment enabled after CI, empty root and no reported build filter. No new build or ignored commit was observed during the post-CI check. The [documented native integration](https://render.com/docs/deploys) requires a connected Git provider. Provider delivery could not be confirmed. The optional hook remained disabled to avoid duplicate deployments. After checking required jobs and main, used the existing Render service connector. No extra service, paid resource or new workflow credential was created.
