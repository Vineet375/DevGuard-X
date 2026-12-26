# Production acceptance · Public imports

27 December 2026 IST · [Implementation](https://github.com/Vineet375/DevGuard-X/commit/19341a5e0884763f3e76eb1f0a3b8322d13300c6) · [Five CI jobs](https://github.com/Vineet375/DevGuard-X/actions/runs/52000436981) · [Live site](https://devguard-x.vercel.app)

**Verified scope.** A developer imported four public projects without changing administrator policy. Two were outside the review list and received metadata only. The other two already qualified for source analysis. All four appeared in the workspace afterward. The existing project was left untouched.

| Check | Observed evidence | Result |
| --- | --- | --- |
| Vineet375/Startup_Sphere | The .git URL normalized to the canonical project. On main at c22dbe103f41, GitHub listed 157 regular files including 68 Python files. | Metadata only |
| pallets/click | Shorthand import pinned main at fb0a8e1a6283. GitHub listed 234 regular files including 145 Python files. | Metadata only |
| pallets/markupsafe | Saved main at 4e111271b149. Ruff checked 12/12, zero findings, quality 100. Three manifests, zero numeric pins. | INCOMPLETE |
| Vineet375/DevGuard-X | Saved main at 19341a5e0884. Ruff checked 54/54. Low E402 and F401, quality 92. Four manifests, 73 declarations, 12 unresolved. PyPI covered 59/60 pins. | INCOMPLETE |
| Developer role | Direct /admin showed the Administration title but only My account and personal controls. No management actions. | Restricted |
| Guest boundaries | Anonymous import, account and admin API calls returned 403. A separate guest could not read the scan. | Restricted |
| Seeded | Eight findings, six blockers, 74/100. The repeat retained all eight with zero new findings. | BLOCKED |
| Improved | Zero findings and 100/100. This is a separate example. | PASSED |

### How to interpret the results

Neither unreviewed import exposed a source scan, findings, scores or a report. Tree counts measure paths only. Both reviewed scans produced Standard quality v1.0 reports matching the UI. Neither had Bandit coverage. Only the application’s matching backend pins qualified for advisory checks. Security, dependency and overall scores remained unavailable. The release of the application does not override these project assessments.

### Deployment and public artifacts

Vercel production and the Render hook deployment both matched the implementation commit. Health reported demo mode. The [browser run](online.json) includes mobile navigation at 390 pixels, zero page errors and persisted review state. The [session](../../sessions/DGX-20261227-10.md) explains an earlier timeout. No private screenshots or reports are included.

[Desktop](Guide-1440.png) · [Mobile](Guide-390.png) · [Seeded review](Intelligence.png) · [Seeded text](SeededReport.txt) · [Seeded JSON](SeededReport.json) · [Improved text](ImprovedReport.txt) · [Improved JSON](ImprovedReport.json)
