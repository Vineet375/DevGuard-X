# Release notes

## v1.0.2 · Public repository imports

- Verified developers with active access can save eligible public GitHub projects by URL, .git URL or owner/repository. The details page distinguishes metadata from completed analysis.
- Unreviewed projects show their pinned revision and available GitHub file counts. Source analysis still requires review. Choose a reviewed shortcut for Ruff, inventory and release reports.
- Administrators can pause public imports or block individual projects. Existing workspaces, quotas and worker permissions remain in force.

See [production results](evidence/deployment/DGX-20261227-10/README.md) and [rollback instructions](docs/deployment.md#public-import-controls-and-rollback).

## v1.0.1 · Verified developer workspaces

- Follow the email confirmation link to a personal dashboard. First-time verified developers receive audited ordinary scan access. Existing restrictions and administrator roles stay in place.
- Import a reviewed project directly and scan its saved revision. The server checks permissions again during execution. New projects still need review because the shared worker cannot isolate arbitrary snapshots.
- See the distinction between execution, coverage and release readiness. Reports keep findings visible, label missing scores, explain the next step and include selection and syntax details.
- Use the public walkthrough without an account. Seeded blocked at 74, Improved passed at 100, and MarkupSafe scored 100 for quality while the overall decision stayed INCOMPLETE.

Imported projects receive Ruff and static inventory. Bandit remains limited to bundled examples. External dependency advisory coverage has not expanded. Independent GitHub Actions dispatch stays manual. Email delivery depends on the configured sender and its quotas. No new service, database migration or secret is required.

[Production results and initial callback failure](evidence/deployment/DGX-20261226-09/README.md) · [Verification](docs/verification.md) · [Setup](README.md#windows-quick-start)

## v1.0.0 · Competition edition

[Live demo](https://devguard-x.vercel.app) · [Local setup](README.md#windows-quick-start) · [Guide](START-HERE.md)

- Generate a versioned report from a visible scan, with coverage, evidence, policy checks, comparison, review state and a canonical digest. Save JSON or text and print to PDF.
- Evaluate Standard quality, Strict security and Quality only. The fixture CLI returns distinct codes for pass, block, incomplete and operational errors. Verify runs one pass and one block.
- Start a guest example directly. Review a finding, repeat the scan and compare compatible results. Use the keyboard, mobile menu and paginated findings.
- Fetch dashboard summaries in batches. Restrict frontend scripts and connections. Exercise a database restart in CI.
- Retain verified accounts, explicit repository approval, pinned imports, the manual independent worker, checklist and synthetic administrator pilot from the [previous build](https://github.com/Vineet375/DevGuard-X/commit/a2ef446fac56c9ae215e639d8c08fa1f724678c2).

This edition requires no new secret, database migration or service. Public email delivery needs a verified SMTP setup. Imported releases remain INCOMPLETE. Free services can pause or hit external quotas. See [production evidence](evidence/deployment/DGX-20261225-08/README.md) and [residual risks](docs/security-review.md).

## Early local build

- Local Python quality snapshots, bundled synthetic scanner walkthroughs, release rules and history.
- Optional backend explanations and local guidance.
- Windows development setup, CI definition and container recipes.
