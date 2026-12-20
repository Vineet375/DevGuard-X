# Master Prompt 04B · Deployed acceptance

[Implementation 5609771](https://github.com/Vineet375/DevGuard-X/commit/560977156d14f2ab6d7021d7e47a0cec9a131e9e) synchronized with main. [Verify 50505535801](https://github.com/Vineet375/DevGuard-X/actions/runs/50505535801) passed local, demo-container with PostgreSQL restart, isolated-quality and evidence. The opt-in Render hook was skipped. The new native CI gate was saved, but no automatic deployment appeared after the checks. Verified the branch tip and used the Render integration. Vercel dpl_EiCb8GEqEuvTvDsYj4MMjbgXH5xd and Render dep-dcja8vjncjis73fu8g8g both served this revision on 19 December and remained current at resumption on 20 December. API health reported demo, accounts and profiles enabled, AI off. The Render error-level query following deployment returned zero records.

Only the existing free Render service was used. Names-only readback showed CORS_ORIGINS, DATABASE_URL, DEVGUARD_ADMIN_UUID, DEVGUARD_MODE and SUPABASE_PUBLISHABLE_KEY. The new fourth account policy table joined the other three with RLS and zero direct browser grants. All seven archive tables and the legacy repository remained. One approved profile and zero delegated administrators. A guest received 404 for the imported repository and 403 on the administrator and account endpoints.

## Acceptance scope

| Check | Observation and limits |
| --- | --- |
| Registration and confirmation | Auth records show the original signup, confirmed address and login. No additional production account created. Public settings showed email enabled, signup open and auto-confirm off. |
| Delivery and resend | Original confirmation send logged. Inbox receipt cannot be established from this event. The deployed verification page accepted a simulated expiry URL, removed its query and fragment and offered resend. Resend submission, cooldown, PKCE exchange and provider throttling verified with simulated Auth. |
| Login, logout and password | The owner signed in privately on 19 December. Production rejected an invalid test login. Registration rejected five characters and accepted six locally in the browser. No real password changed. Sign-out and reset tested with the local Auth fixture. |
| Owner and workspace | After the configuration deployment on 19 December, the live signed-in panel, administrator permissions, repository list and approved MarkupSafe import were verified. The personal repository persisted. See [original session](../../sessions/DGX-20261219-04B.md). No private session or screenshots saved. |
| Developer lifecycle | Local approved developer import used real public metadata and Ruff. Approval, suspension, revocation, refreshed access, cross-user restrictions and role denials used disposable identities. No second authorized production user available. |
| Anonymous and legacy | Public import forbidden. Legacy-shaped credential rejected with 401, retired route returned 404. |

## Production browser output

[Registration](Register.png), [mobile login](Login.png), [recovery](Recovery.png) and [expired-link handling](Verify.png) show blank fields. The owner mailbox and session are outside the recording.

The [selected browser report](online.json) ran from 12:57:32 to 13:00:16 UTC on 20 December 2026. Public demo home returned 200, password boundary checked, invalid login 400, both protected endpoints and anonymous import 403. A fresh browser could not read another session’s results. Local guidance, scan history, repeat comparison and [mobile navigation at 390 px](Mobile.png) passed with zero page errors. Supabase independently confirmed completed scans 14 and 15 (seeded) and 16 (improved). The seeded score was 74 and BLOCKED with eight persistent findings on repeat. Improved scored 100 and PASSED. No scans were triggered by retries of the read-only requests.

The owner offered to check the recovery email. At the 18:30 IST database check there was no recovery send timestamp. No successful recovery delivery, production password update, or new signup resend is claimed. Public mail still requires an approved SMTP sender. The dedicated administrative and identity checks are described in the table above.
