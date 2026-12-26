# Build with Codex · Submission notes

[Official form](https://docs.google.com/forms/d/e/1FAIpQLScmhNGybHj5MBDIqfYy_u_bZWBR7xec9_VbiInaSVbRYESVjg/viewform) · [Reviewed field list](../evidence/prompts/DGX-20261225-08-steering.md) · [Demonstration script](../START-HERE.md)

## Required project fields

| Field | Copy or select |
| --- | --- |
| Project Title | DevGuard X |
| GitHub Repository Link | https://github.com/Vineet375/DevGuard-X |
| Live Project URL / Runnable Release Link | https://devguard-x.vercel.app |
| Codex Evidence Pack File | Select **one** reviewed file from dist/evidence for the verified revision. The form shows a maximum of 10 MB. Use the ZIP if accepted or the corresponding PDF if required. Check the file picker before submitting. |

Confirm the recorded email, name, Codex registration email and actual workshop attendance date privately. Google says the account name, email address and photo will be recorded. The screenshots show a single page and no file extensions or fixed closing time. Build individually, start a new project within the challenge window and submit within one month of the workshop. Confirm attendance, eligibility, public accessibility and absence of credentials, confidential employer code or customer data. Do not treat the internal release target as an official deadline. No submission has been made.

## Supporting answers

The visible form has no additional project questions. Use this material for a project description or discussion if requested.

**Short description.** DevGuard X turns Python scanner results into a release decision, an evidence-linked review checklist and an exportable report. Anyone can try two bundled examples without an account.

**Problem.** Developers have to compare separate scanner outputs, revisions and skipped checks under release pressure. A clean quality result can coexist with unexamined dependencies. A reviewer needs to know exactly what was tested before making a decision.

**Solution and features.** Record the selected snapshot and profile, normalize each tool's execution, then compute a decision and name the blockers. Filter findings, review remediation steps, compare compatible scans and check a versioned policy. Download the same evidence as JSON, text or a printable report.

**Originality and use.** The product makes unavailable coverage visible. An approved imported snapshot can score 100 for quality and remain INCOMPLETE. A human review changes the checklist while the measured decision remains tied to the scan.

**User testing.** Testers received a link while the screen asked for a code. After confirmation the old dashboard flow stopped at a profile form. The revised flow uses the confirmation link, creates limited workspaces automatically and explains why some checks cannot be scored. A later tester could not import Startup_Sphere. Eligible public repositories can now be saved without waiting for an administrator. The guest tour remains independent of inbox access.

**Technology.** Python, FastAPI, SQLAlchemy, SQLite, PostgreSQL, Supabase Auth, React, TypeScript, Vite, Ruff, Bandit, pip-audit, Playwright, Docker and GitHub Actions. Vercel hosts the frontend and Render hosts the API.

**Codex and lifecycle.** I used Codex to understand the release-review problem, plan trust boundaries, build the dashboard, test both modes, review access and failure cases, document decisions, ship the services and automate verification. [Evidence by criterion](../evidence/judging.md) links implementation work and results.

**Model discipline.** The pack distinguishes client-reported development metadata from unavailable settings. The application uses deterministic guidance and has a separate administrator-only pilot selecting a verification step for a synthetic F401 Low example. Its provider measurements describe one historical request.

**Engineering challenges.** The API separates missing coverage from zero findings. Independent jobs use authenticated, expiring claims and offline analysis. A shared GitHub quota led to a saved-snapshot path. The release workflow checks main before deploying and verifies the running revision afterward.

**Verification.** 193 Python tests, 20 frontend tests and ten standard browser workflows passed locally. See [acceptance](../evidence/deployment/DGX-20261227-10/README.md) for production decisions, historical checks, transient failures and limits. [Setup](../README.md#windows-quick-start) and [evidence generation](../evidence/README.md) are reproducible from a full checkout.

**Limitations.** Free hosting can sleep. Network limits can delay imports or interrupt advisory checks. Public email delivery needs verified SMTP. Unreviewed projects support metadata only. Imported security coverage remains restricted and independent dispatch is manual. The historical conversation record is partial.
