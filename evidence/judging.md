# Competition evidence map

The [owner’s acceptance findings](prompts/DGX-20261226-09.md) led to [verified developer provisioning and readable partial results](https://github.com/Vineet375/DevGuard-X/commit/9564c0c97245164168c579591365a079801568e3). See [regressions and corrections](sessions/DGX-20261226-09.md), [measurement limits](metrics/DGX-20261226-09.md) and [production scope](deployment/DGX-20261226-09/README.md). Automation covers role provisioning, curated eligibility checks and CI deployment. Independent dispatch and review of new projects stay manual.

Weights come from the owner brief. They describe the criteria only. Follow the [index](evidence-index.md) for the timeline and [v1.0.0 acceptance record](deployment/DGX-20261225-08/README.md) for release verification.

| Criterion | Capability | Implementation | Verification and source | Remaining weakness |
| --- | --- | --- | --- | --- |
| Lifecycle depth · 30 | Repository reading, planning and documentation | Took a local dashboard through restricted deployment, operational testing and automation | [Eight stages](evidence-index.md), [early plan](02-plan/README.md) and [release session](sessions/DGX-20261225-08.md) | Early planning and dialogue records are partial |
| Codex use and fit · 25 | Multi-file changes, terminal, tests and service connectors | Scoped FastAPI reports, React UI, policy CLI, GitHub workflow and real browser acceptance | [Feature diff](https://github.com/Vineet375/DevGuard-X/commit/255fcbabd7b5a4161de9857f17ac489b0e6ad03d), [production](deployment/DGX-20261225-08/README.md) and [failure diagnosis](deployment/DGX-20261220-05/README.md) | Owner actions were necessary for private settings and dispatch |
| Model and reasoning discipline · 20 | Source attribution and constrained AI integration | Recorded runtime facts when exposed. Kept application reasoning deterministic with a single narrow pilot | [Model record](model-usage-log.md), [early runtime](sessions/DGX-20261217-01.md), [release metrics](metrics/DGX-20261225-08.md), [provider measurement](metrics/DGX-20261225-07A.md) | No complete per-session Codex token or effort telemetry. One provider sample cannot establish general quality |
| Working result and engineering craft · 15 | Browser automation, debugging, security review and CI/CD | Session boundaries, immutable revisions, coverage checks, reports, independent queue and controlled deploys | [Public outcomes](deployment/DGX-20261225-08/README.md), [security](../docs/security-review.md) and [independent run](deployment/DGX-20261224-06/README.md) | Manual dispatch, free-host delays and limited email delivery |
| Problem worth solving and originality · 10 | Problem analysis and user workflow design | Make missing evidence visible even at a perfect quality score and connect a finding to a verification step | [Problem](../docs/problem-statement.md), [real result](deployment/DGX-20261220-05/MarkupSafe.json) and [walkthrough](../START-HERE.md) | No independent user study or measured reduction in release incidents |

## Lifecycle and capabilities

1. **Understand.** [Initial scope](01-understand/README.md) and [requirements](../docs/requirements.md) describe the developer workflow, constraints and success criteria.
2. **Plan.** [Roadmap](../docs/implementation-roadmap.md), [decisions](decision-log.md) and the [final request](prompts/DGX-20261225-08.md) show how scope evolved. Manual dispatch and restricted import coverage were deliberate trade-offs.
3. **Build.** [Development work](03-build/README.md), [source history](https://github.com/Vineet375/DevGuard-X/commits/main/) and [report implementation](https://github.com/Vineet375/DevGuard-X/blob/255fcbabd7b5a4161de9857f17ac489b0e6ad03d/backend/app/services/reports.py) connect instructions to code and CLI output.
4. **Test.** [Early logs](04-test/README.md), [compatibility correction](sessions/DGX-20261220-05.md#ci-compatibility-correction) and [browser results](deployment/DGX-20261225-08/online.json) preserve failures, corrections and measured behavior.
5. **Review.** [Threat model](../docs/threat-model.md), [security findings](../docs/security-review.md) and [database and dependency checks](metrics/DGX-20261225-08.md) identify remaining risks.
6. **Document.** [Project instructions](../AGENTS.md), [local setup](../README.md), [report specification](../docs/reports.md), [API](../docs/api.md) and [review procedure](README.md) make the work repeatable.
7. **Ship.** GitHub, Vercel, Render and Supabase connectors supported [deployment verification](deployment/DGX-20261225-08/README.md). [Authentication](deployment/DGX-20261220-04B/README.md) and [restricted workflow records](deployment/DGX-20261225-07/README.md) separate private checks from public examples.
8. **Automate.** [Verify](../.github/workflows/verify.yml), the [worker](../docs/scanner-execution.md), [passing and blocking CLI examples](../docs/reports.md) and the [pack generator](https://github.com/Vineet375/DevGuard-X/blob/main/scripts/build_evidence.py) cover verification and delivery. The owner still initiates independent quality runs.

## Limits on reconstruction

Prompts, approval records and available response extracts are separate from summaries. The ZIP contains a Git timeline. Its timestamps are commit times, not a measure of effort. Never use provider usage as development cost or derive token counts from message length. Full raw chat exports, personal form images and private workspace screenshots are excluded.
