# Evidence index

[Reviewer guide](../START-HERE.md) · [Judging criteria](judging.md) · [Competition acceptance](deployment/DGX-20261227-10/README.md) · [Form notes](../docs/submission.md)

| Lifecycle | Source |
| --- | --- |
| Understand | [Initial scope](01-understand/README.md) |
| Plan | [Implementation sequence](02-plan/README.md) |
| Build | [Development commands](03-build/README.md) |
| Test | [Verification report](04-test/README.md), [original pytest output](04-test/pytest.txt) and [screenshots](screenshots/README.md) |
| Review | [Security and implementation review](05-review/README.md) |
| Document | [Documentation work](06-document/README.md) |
| Ship | [GitHub publication](07-ship/README.md), [cloud preparation](07-ship/cloud-preparation.md) and [live demo](deployment/cloud-demo.md) |
| Automate | [GitHub Actions results](08-automate/README.md) |

## Timeline

- 16 December 2026. Built, tested and committed the local application. Published both Git histories and established the GitHub workflow. Prepared the restricted cloud demo and verified Docker and PostgreSQL in CI. See the Build, Ship and Automate entries above.
- 17 December 2026. Confirmed public API health and frontend connectivity. Added ongoing evidence collection and a draft pack generator. See [session DGX-20261217-01](sessions/DGX-20261217-01.md).

[Prompts](prompts/README.md) · [Response references](responses/README.md) · [Metrics](metrics/README.md) · [Model usage](model-usage-log.md) · [Capabilities](capabilities-log.md) · [Decisions](decision-log.md) · [Progress](progress-tracker.md)

- 17 December 2026. [DGX-20261217-02](sessions/DGX-20261217-02.md) covers all eight stages for restricted owner access, Ruff coverage and conservative comparisons. [Project prompts](prompts/README.md) include the recovered attachments.

- [Production acceptance DGX-20261217-02](deployment/DGX-20261217-02/README.md) includes screenshots, selected API responses and deployment limitations.

- 17 December 2026. [DGX-20261217-03](sessions/DGX-20261217-03.md) covers all eight stages for approved repository access, analysis profiles and first-party dependency coverage. [Full prompt](prompts/DGX-20261217-03.md).

- [Online verification DGX-20261217-03](deployment/DGX-20261217-03/README.md) records all 18 acceptance checks and the API revision mismatch.

- [DGX-20261218-04](sessions/DGX-20261218-04.md) covers all eight stages for account cutover, private backup, offline quality CI and deployment checks. [Master prompt](prompts/DGX-20261218-04.md) and [steering](prompts/DGX-20261218-04-steering.md).

- [Recovery verification](sessions/DGX-20261218-04.md#pre-release-verification-and-correction) includes the CI failure, local reproduction and corrected browser assertions.

- [Account rollout](deployment/DGX-20261218-04/README.md) includes AUTH, SCAN and CLOUD acceptance results. [Continuation](sessions/DGX-20261219-04A.md) records publication review.

- [DGX-20261219-04B](sessions/DGX-20261219-04B.md) spans all eight stages from the failed owner workflow to the verified administrator import and CI gate. Includes the [corrective prompt](prompts/DGX-20261219-04B.md), [approvals](prompts/DGX-20261219-04B-steering.md), [responses](responses/DGX-20261219-04B.md) and [measurements](metrics/DGX-20261219-04B.md).

- [DGX-20261220-04B](sessions/DGX-20261220-04B.md) resumes production testing and delivery. The [acceptance record](deployment/DGX-20261220-04B/README.md) separates live account evidence, public browser checks and simulated identity tests.

- [DGX-20261220-05](sessions/DGX-20261220-05.md) covers repository requests, revision selection, scan history and release evidence across all eight stages. [Prompt](prompts/DGX-20261220-05.md), [permission](prompts/DGX-20261220-05-steering.md), [response extracts](responses/DGX-20261220-05.md), [measurements](metrics/DGX-20261220-05.md).

- [CI compatibility correction](sessions/DGX-20261220-05.md#ci-compatibility-correction) records the disposable PostgreSQL failure and regression test.

- [Verified production API, initial acceptance and metadata quota](sessions/DGX-20261220-05.md#production-quota-diagnosis-and-resilience).

- [DGX-20261223-05A](sessions/DGX-20261223-05A.md) completes the Master Prompt 05 production review across the eight stages. [Acceptance matrix and public screenshots](deployment/DGX-20261220-05/README.md).

- [DGX-20261224-06](sessions/DGX-20261224-06.md) tracks all eight stages for independent quality jobs. [Request](prompts/DGX-20261224-06.md), [authorization](prompts/DGX-20261224-06-steering.md), [responses](responses/DGX-20261224-06.md), [metrics](metrics/DGX-20261224-06.md).

- [Independent workflow verification and delivery](sessions/DGX-20261224-06.md#release-checks).

- [DGX-20261225-06A](sessions/DGX-20261225-06A.md) continues all eight stages with [production acceptance](deployment/DGX-20261224-06/README.md), [owner steering](prompts/DGX-20261225-06A.md), [responses](responses/DGX-20261225-06A.md) and [measurements](metrics/DGX-20261225-06A.md).

- [First verified hook delivery](deployment/DGX-20261224-06/README.md#verified-ci-gated-automatic-deployment) records the passing main check, Render trigger, health, worker rejection and production alias.

- [Cold-start read recovery and eighth browser regression](sessions/DGX-20261225-06A.md#read-recovery-after-cold-start).

- [DGX-20261225-07](sessions/DGX-20261225-07.md) covers all eight stages for release intelligence. [Prompt](prompts/DGX-20261225-07.md), [approvals](prompts/DGX-20261225-07-steering.md), [responses](responses/DGX-20261225-07.md) and [fixture evaluation](metrics/DGX-20261225-07.md).

- [DGX-20261225-07A](sessions/DGX-20261225-07A.md) completes [production acceptance](deployment/DGX-20261225-07/README.md) with public screenshots, signed-in coverage checks, [application token and latency measurements](metrics/DGX-20261225-07A.md) and delivery automation.

- [DGX-20261225-08](sessions/DGX-20261225-08.md) covers public release reports, CLI gates and the guided demo. [Request](prompts/DGX-20261225-08.md), [form and tag approval](prompts/DGX-20261225-08-steering.md), [responses](responses/DGX-20261225-08.md) and [measurements](metrics/DGX-20261225-08.md).

- [DGX-20261226-09](sessions/DGX-20261226-09.md) covers the eight lifecycle stages for verified onboarding, reviewed imports and partial evidence. [Owner feedback](prompts/DGX-20261226-09.md) and [verification](metrics/DGX-20261226-09.md).

- [Live confirmation diagnosis](sessions/DGX-20261226-09.md#production-feedback) links the first rollout, [owner observations](prompts/DGX-20261226-09-steering.md) and [recovery guidance](../docs/authentication.md#when-the-email-was-confirmed-but-the-dashboard-did-not-open).

- [Prompt 09 final checks](deployment/DGX-20261226-09/README.md) include two deployment revisions, a live developer scan and the [verification report](../docs/verification.md).

- [DGX-20261227-10](sessions/DGX-20261227-10.md) · Public metadata imports. [Prompt](prompts/DGX-20261227-10.md), [production authorization](prompts/DGX-20261227-10-steering.md), [responses](responses/DGX-20261227-10.md) and [measurements](metrics/DGX-20261227-10.md). [Live verification](deployment/DGX-20261227-10/README.md) covers four public projects and both guest examples.
