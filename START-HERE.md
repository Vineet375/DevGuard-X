# DevGuard X · Reviewer guide

**Detect. Explain. Verify. Release.**

Can a project with a perfect quality score still be unready to ship? [A real MarkupSafe run](evidence/deployment/DGX-20261220-05/README.md) scored 100 for quality. Security and dependency checks were unavailable, so DevGuard X withheld the overall score and reported INCOMPLETE.

[Open the public demo](https://devguard-x.vercel.app) · [Source and history](https://github.com/Vineet375/DevGuard-X) · [Local setup](README.md#windows-quick-start) · [Release notes](CHANGELOG.md)

## What changed after user testing

[Prompt 09](evidence/sessions/DGX-20261226-09.md) records the move to link-based signup guidance, automatic verified workspaces and policy checks for curated imports. No account is needed for this tour. A partial scan keeps the readable findings visible. **Not scored** means the evidence is insufficient to assign a number.

[Prompt 10](evidence/deployment/DGX-20261227-10/README.md) lets verified developers save eligible public projects directly. Try a GitHub URL ending in .git or enter owner/repository. Check the pinned file counts. For an actual quality report, choose the reviewed MarkupSafe shortcut and scan its saved revision.

## Two to three minutes with the public demo

These are suggested speaking times. Allow extra time for free hosting to wake and for advisory lookups. No registration, email or key required.

| Time | What to show | What to say |
| --- | --- | --- |
| 0–25 s | Overview → Try the demo · Run seeded | “I want to decide whether to ship. Each tool has a separate scope and the dashboard tells me when a check did not finish.” |
| 25–60 s | Open the BLOCKED decision. Search B101 and open Review steps. | “Here is the scanner rule, file and line. The explanation ties this result to a concrete verification step.” |
| 60–90 s | Expand a task, mark it reviewed and reload. Repeat scan. | “My review survives a reload. Repeating the same snapshot shows which fingerprints are still present. Checking a box cannot fix the code.” |
| 90–125 s | Overview → Choose example → Improved scan | “This separate example passes with full coverage. Only a compatible repeat can support a claim about changes to Seeded.” |
| 125–160 s | Report & gate → Generate report → JSON or Print / Save PDF | “A gate can stop CI even after a passing assessment. The report preserves the original decision, coverage and a digest for consistency checks.” |

If a provider is unavailable, point out the coverage gap. Use the [production examples and 30 checks](evidence/deployment/DGX-20261225-08/README.md) to review completed assessments.

## Explore the evidence

- [Judging matrix](evidence/judging.md) and [eight stages](evidence/evidence-index.md) link to source records, tests, failure corrections and deployments.
- [Independent job](evidence/deployment/DGX-20261224-06/README.md) and [synthetic AI pilot](evidence/deployment/DGX-20261225-07/README.md) document restricted features. The public guidance is deterministic.
- [Security review](docs/security-review.md), [gate specification](docs/reports.md), [API](docs/api.md) and [architecture](docs/architecture.md) describe what runs and what is withheld.
- [Submission notes](docs/submission.md) include the form fields and limits. Review copies remain drafts until the upload format is confirmed. In the ZIP, MANIFEST.txt identifies the source revision and digests. git-history.txt records the timeline. Historical entries reflect their own dates. Missing client telemetry is marked unavailable.
