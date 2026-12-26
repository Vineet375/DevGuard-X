# Competition release security review

25 December 2026 · Defensive review of DevGuard X. Production checks use ordinary public demo inputs, public headers and read-only aggregate database permissions. Adversarial cases use disposable tests. No new repository security scanning or provider request. This is a scoped engineering assessment with residual risks.

## Findings and disposition

| Priority | Observation | Action or residual exposure |
| --- | --- | --- |
| Medium | Previous Vercel configuration had frame denial and MIME controls but no explicit script or connection policy. | Added a restrictive [Content Security Policy](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy) and disabled unused device features. Inline styles remain necessary for charts. API middleware adds frame denial, MIME and referrer protections on normal demo responses. |
| Medium | Downloads can propagate sensitive repository metadata. | Allowlisted export fields, masked unusual paths, no raw descriptions, source, audit identity or worker credentials. Access is checked on generation. Downloaded files can outlive a session. Masking cannot recognize every possible secret. Share only reviewed artifacts. |
| Medium | Seven of 16 private application tables lacked RLS in the scoped catalog check. | Neither API role had schema usage or table SELECT, INSERT, UPDATE or DELETE. Nine tables had RLS. Keep the schema private. If roles change, test any RLS rollout with the real service role on staging first. No live privilege edits. |
| Low | The dashboard made 28 SQL statements for 12 repositories. Large result tables rendered every row. | Reduced the query count to six on the same fixture and render findings 50 at a time. The API still sends the full bounded result. |
| Operational | Per-process quotas reset on restart. The application worker shares the container. Third-party availability affects completeness. | Keep a single API process and resource limits. Retain INCOMPLETE on missing evidence. No automatic mutation retry. |

No confirmed high or critical issue remained in the reviewed changes. A clean test run cannot rule out defects.

## Review checklist and reproduction

- **Identity.** Reviewed identity.py, accounts, access, demo visibility and account forms. Supabase validates the exact compact token. Server checks session, confirmed identity, expiry, issuer and audience. Privileges come from server records and the configured administrator UUID. Scoped queries and strict body validation address cross-account reads, changes and unknown parameters. Suspension and approval tests use disposable accounts. A revoked scan approval blocks new scans and review writes. Existing visible history is readable. See [authentication limits](authentication.md).
- **API.** Reviewed origin checks, body bounds, credential-free browser fetches, explicit headers, handler errors and SQLAlchemy parameter binding. A browser does not automatically attach the required bearer or visitor header. CORS alone provides no identity. Session theft through script compromise or a shared browser remains possible. Dashboard batching retains the visibility filter before selecting latest IDs. No changes to schema, credentials or retention.
- **Imports.** Reviewed the fixed GitHub origins, URL and branch restrictions, time and byte caps, archive checks and generated filenames. No project configuration, target installs or execution. The [threat model](threat-model.md) details limits. The existing application-owned lock check alone may consult fixed PyPI metadata for matching project pins. Imported Bandit and expanded advisory analysis remain outside scope. Additional scanner support would require independent sandbox and network review, validated provenance and a separate owner decision.
- **Independent jobs.** Reviewed OIDC validation, action and body binding, workflow identity, claim transactions, cancellation, elapsed leases, grant hashes and result normalization. Offline CI and manual application workflow are separate. Keep manual dispatch. The read-only repository token is unsuitable for authorizing workflow runs. A least-privilege dispatcher and duplicate suppression would require separate authorization. See [worker protocol](scanner-execution.md).
- **AI.** No change to the provider boundary. Fixed F401 Low only, no user-controlled model message, explicit approval and server-side configuration. Invalid or unsupported output falls back locally. Existing transport, quota, injection and schema tests run with doubles. See [pilot evidence](../evidence/deployment/DGX-20261225-07/README.md).
- **Frontend.** Reviewed React text rendering, links, export blobs, retry logic and Vite inputs. No raw HTML sink identified in src. The only Vite application setting is the public API URL. The production bundle check inspected emitted JS, HTML and CSS and looked for maps. CSP, React escaping and short-lived blob URLs reduce exposure. The gate UI discards a snapshot on option changes. A SHA-256 digest is a consistency check, never a signed attestation.
- **Delivery.** Reviewed restricted workflow permissions, pinned actions, CI-only secrets and deployment after main-tip checks. The deployment job does not check out code. Audit every outgoing Git diff. Historical signature checks cover common credential formats and embedded credentials. They cannot cover every token format or certify private working copies.

Use the commands in the [README](../README.md). Regression sources include backend/tests/test_reports.py, backend/tests_demo.py, backend/tests_queue.py, backend/tests/test_release_intelligence.py and frontend/demo-e2e/demo.spec.ts. Results, dependency lookup limitations and production observations are in the [session record](../evidence/sessions/DGX-20261225-08.md).

## Prompt 09 review

Production catalog inspection found 16 private tables, nine with RLS and zero direct browser-role SELECT grants. No DDL or privilege change. Account approval is limited to a new row following identity and live session validation. Editable metadata supplies display text only. Policy checks do not fetch user destinations. Per-account and global quotas still limit work. Shared-host resource contention, email delivery and stale external dependencies remain operational risks.

The [workflow dispatch endpoint](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event) requires repository Actions write for fine-grained tokens. A repository-wide credential is broader than the intended worker. No credential requested or added. Automatic dispatch and unreviewed project execution remain disabled.

## Prompt 10 scope decision

The API worker shares process resources with the application. Its archive and tool safeguards do not establish independent isolation. The offline Actions worker has manual, administrator-only dispatch and an existing project-specific contract. Neither path satisfies automatic analysis for unreviewed projects. Use the authorized metadata-only fallback. No wider credentials, AI input, advisory access, registry requests or scanner permissions. The GitHub tree is discovery evidence only. Even a positive Python count conveys no score or finding.

The new query admits a marked metadata record only to the importing workspace. A disabled policy hides it. Other models retain the scanner allowlist. Test with synthetic trees, an archive containing hostile inputs, an in-flight policy change and disposable accounts. No security tests against imported code.
