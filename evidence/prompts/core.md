# DEVGUARD X — MASTER EXECUTION PROMPT 02
## Core Functionality Completion, Scanner Coverage and Reliability

## 1. Role and execution instructions

Act as a senior DevSecOps engineer, Python security specialist, full-stack developer, software reliability engineer and automated testing specialist.

Continue developing the existing DevGuard X application.

This is an execution task. Do not respond with only a plan, recommendations or code snippets.

Inspect the existing implementation, identify root causes, modify the actual project files, execute tests, fix errors and verify functionality.

Read AGENTS.md before making any changes.

Preserve all working functionality and existing security protections.

Do not unnecessarily rebuild the application or replace its existing architecture.

## 2. Current workspace

Project directory:

E:\Codex project\GFG 1 Month Project

Existing technology stack:

- React and TypeScript
- FastAPI
- SQLAlchemy
- SQLite
- Bandit
- Ruff
- pip-audit
- Optional LLM provider integration
- Pytest
- Vitest
- Playwright
- Docker
- GitHub Actions

Development environment:

- Windows
- Python 3.13.14
- Node.js 24.18.0
- npm 11.16.0
- Git 2.55.0

Use the existing virtual environment and installed dependencies where possible.

## 3. Previous execution results

The previous execution report states:

- 28 backend tests passed.
- 3 frontend tests passed.
- 1 Playwright test passed.
- TypeScript compilation passed.
- Production build passed.
- Backend Ruff checks passed.
- Live GitHub repository import passed.
- SQLite operations passed.
- Frontend and backend communication passed.

The seeded demonstration repository produced:

- 2 Bandit findings.
- 1 Ruff finding.
- 5 distinct dependency advisories.
- Overall health score of 74.
- BLOCKED release status.

The improved demonstration repository produced:

- 0 Bandit findings.
- 0 Ruff findings.
- 0 dependency advisories.
- Overall health score of 100.
- PASSED release status.

Treat these as previously reported baseline results. Reproduce relevant results before modifying critical functionality.

Do not assume previous results remain valid after changes.

## 4. Primary issue

The current implementation restricts Bandit and pip-audit analysis to controlled synthetic repositories.

Public GitHub repositories currently receive only Ruff analysis, resulting in incomplete security coverage and unavailable overall health scores.

This limitation must be investigated and resolved where technically safe.

The objective is to provide meaningful, real-world analysis of supported public Python repositories without executing their source code or installing their dependencies.

## 5. Phase A — Inspect and establish baseline

Perform the following:

1. Read AGENTS.md.
2. Inspect Git status.
3. Inspect backend and frontend architecture.
4. Identify existing scanner adapters.
5. Inspect repository retrieval and archive extraction.
6. Inspect existing scanner configuration and security restrictions.
7. Identify why Bandit and pip-audit are restricted to demonstration repositories.
8. Inspect the findings normalisation engine.
9. Inspect release scoring and incomplete-coverage handling.
10. Inspect existing tests and Evidence Pack.
11. Execute the existing verification suite.

Document the actual baseline results.

Do not modify working components without a justified reason.

## 6. Phase B — Enable safe public-repository Bandit analysis

Investigate whether Bandit can safely perform static analysis against imported Python source files.

The implementation must:

- Analyse Python source without importing or executing repository modules.
- Use trusted application-owned configuration.
- Prevent repository-controlled scanner configurations and plugins.
- Prevent unsafe subprocess execution.
- Prevent shell injection.
- Avoid following symbolic links.
- Restrict analysed files to the validated workspace.
- Enforce file-count limits.
- Enforce individual file-size limits.
- Enforce scan duration and output limits.
- Preserve existing archive validation.
- Handle malformed Python files.
- Handle scanner timeouts and unexpected exit codes.
- Preserve scanner rule IDs, severity, confidence and source locations.
- Report exclusions and analysis coverage explicitly.

Investigate whether a sanitised scanner-input directory containing only approved regular Python source files is appropriate.

Do not execute repository code or tests.

Do not remove existing protections solely to enable scanning.

Verify the actual installed Bandit version and supported configuration options.

If safe public-repository analysis cannot be established under current execution constraints, retain the restriction and document the exact blocker.

## 7. Phase C — Safe dependency vulnerability analysis

Expand dependency analysis beyond synthetic repositories using a strictly constrained approach.

Inspect supported dependency manifests, including where appropriate:

- requirements.txt
- Supported requirements files
- pyproject.toml
- Supported lock files

For the initial implementation, prioritise explicitly pinned package names and versions that can be parsed without executing code.

Develop a safe manifest parser and vulnerability-query workflow.

Required protections:

- Never execute setup.py.
- Never execute package build hooks.
- Never install target repository dependencies.
- Never import target repository modules.
- Never execute arbitrary package-resolution instructions.
- Reject or explicitly classify unsupported URLs, VCS dependencies, editable installs, external includes and local file dependencies.
- Avoid following untrusted package-index directives.
- Validate package names and versions.
- Use trusted, application-configured advisory sources.
- Handle network failures and rate limits.
- Deduplicate equivalent vulnerability identifiers.
- Record advisory source and retrieval time.
- Preserve available fixed-version information.

Evaluate pip-audit's actual supported options for auditing already-resolved package versions without installing or resolving untrusted dependencies.

If necessary, evaluate a direct advisory lookup architecture as an alternative or complementary approach.

Verify actual tool behaviour before making security claims.

Do not fabricate vulnerability severity when the advisory source does not provide it.

Distinguish the following coverage states:

- Complete for supported declared pins
- Partial
- Unsupported
- Failed
- Not applicable

A partially analysed manifest must not result in a misleading complete dependency assessment.

Document that declared dependencies are not necessarily equivalent to a fully resolved runtime dependency tree.

## 8. Phase D — Scanner coverage intelligence

Implement or improve a unified coverage model.

Each scanner execution should expose:

- Scanner name and version.
- Execution status.
- Scan duration.
- Number of eligible files or packages.
- Number actually analysed.
- Number skipped.
- Skip reasons.
- Configuration identifier where applicable.
- Repository commit reference.
- Findings count.
- Failure reason when applicable.

Distinguish:

- Completed
- Partial
- Failed
- Unsupported
- Not applicable

Update backend schemas and frontend interfaces consistently.

Do not display incomplete scans as successful clean scans.

## 9. Phase E — Release intelligence improvements

Inspect the existing deterministic scoring methodology.

Ensure release-readiness calculations handle:

- High-severity security findings.
- Known dependency vulnerabilities.
- Missing vulnerability severity.
- Scanner failure.
- Partial dependency coverage.
- Unsupported manifests.
- Empty repositories.
- Repositories without Python files.
- Duplicate findings.
- Repeated scans of the same commit.

Implement clear explanations for release decisions.

A known release-blocking issue must remain visible even when another scanner has incomplete coverage.

A release assessment must communicate both policy status and analysis completeness.

Preserve previous scoring behaviour where justified. Document any changes to scoring rules.

Do not allow AI to independently override scores or release decisions.

## 10. Phase F — Public repository analysis verification

Use safe, small and publicly accessible Python repositories to validate the workflow.

The previous execution successfully imported pallets/markupsafe.

Use that repository again where appropriate and select additional small Python repositories that exercise supported dependency formats.

Only perform the project's authorised static analysis workflow.

Do not execute imported applications or their test suites.

For each selected repository, record:

- Repository URL.
- Commit SHA.
- Import result.
- Python file count.
- Scanner coverage.
- Bandit findings.
- Ruff findings.
- Dependency findings where supported.
- Overall health availability.
- Release decision.
- Any unsupported or incomplete checks.

Never describe scanner findings as confirmed exploitable vulnerabilities without additional evidence.

Do not require every repository to produce a complete score if the available analysis coverage does not justify it.

## 11. Phase G — Frontend integration

Update the existing frontend to reflect expanded scanner functionality.

Improve:

- Scanner execution cards.
- Scan progress indicators.
- Coverage information.
- Repository analysis summaries.
- Severity breakdowns.
- Dependency findings.
- Release-policy explanations.
- Unsupported dependency warnings.
- Scanner failure messages.
- Finding evidence display.
- Scan comparison behaviour.

Clearly distinguish a clean result from a scanner that was not executed.

Ensure all displayed metrics come from real backend responses.

Preserve the existing visual design. Do not perform a complete UI redesign during this session.

Ensure functional loading, error and empty states.

## 12. Phase H — Scan comparison and remediation verification

Review the existing scan comparison feature.

Verify that findings are correctly classified as:

- New
- Persistent
- Resolved
- Unknown due to incomplete coverage

A finding must not be classified as resolved merely because its scanner was disabled, failed or skipped relevant files.

Compare repository commit references and scanner coverage before claiming improvements.

Preserve reproducible evidence for both the seeded and improved demonstration repositories.

Add tests for incomplete-coverage comparisons.

## 13. Phase I — Security regression testing

Create meaningful automated tests covering:

- Invalid repository URLs.
- Unexpected network destinations.
- Unsafe redirects.
- Archive path traversal.
- Symbolic links.
- Malformed archive entries.
- Excessive file sizes.
- Repository size limits.
- Malformed Python source files.
- Scanner timeouts.
- Scanner output failures.
- Untrusted configuration files.
- Unsupported dependency declarations.
- Malicious or unsupported manifest directives.
- Duplicate advisory identifiers.
- Partial scanner coverage.
- Release-score consistency.
- Incorrect resolved-finding classifications.

Use controlled local fixtures for adversarial test scenarios.

Do not perform offensive security testing against unrelated live systems.

Ensure tests cannot accidentally execute untrusted fixture code.

## 14. Phase J — End-to-end verification

Execute:

- Full backend Pytest suite.
- Backend Ruff checks.
- Python dependency consistency checks.
- Frontend Vitest suite.
- TypeScript checks.
- Frontend production build.
- Playwright browser workflow.

Add relevant tests for:

1. Importing a supported public repository.
2. Running a scan.
3. Displaying actual security and quality findings.
4. Displaying dependency coverage.
5. Inspecting finding details.
6. Viewing release-policy decisions.
7. Viewing historical scans.
8. Handling incomplete coverage.
9. Comparing scans safely.

Fix regressions and rerun affected tests.

Do not suppress tests or weaken security assertions simply to achieve passing results.

## 15. Phase K — Documentation and evidence

Update existing documentation to reflect actual implementation changes.

Include:

- Supported repository types.
- Supported dependency formats.
- Scanner execution boundaries.
- Coverage methodology.
- Security limitations.
- Updated release-scoring rules.
- Public repository verification results.
- Regression testing results.

Update:

- AGENTS.md when project instructions change.
- README.md.
- SECURITY.md.
- Relevant threat-model documentation.
- Evidence Pack.
- Decision log.
- Progress tracker.
- Model usage log.

Record actual commands, actual outputs, implementation decisions and remaining limitations.

Do not invent model names, reasoning effort, screenshots or verification results.

Leave model details pending human confirmation when they cannot be reliably established.

## 16. Scope restrictions

Do not implement the following during this task:

- Enterprise authentication.
- Billing.
- Multiple programming-language support.
- Autonomous code patch execution.
- Arbitrary repository code execution.
- Complex change-impact analysis.
- Kubernetes.
- Distributed worker infrastructure.
- Public unrestricted scanning service.
- Complete frontend redesign.

The initial release remains a local single-user application or controlled runnable release.

Do not imply production-grade isolation or security unless it has actually been implemented and verified.

## 17. Git and file-management rules

- Preserve all existing working files.
- Inspect Git status before making changes.
- Ensure .gitignore excludes secrets, virtual environments, node_modules, local databases and temporary repository data as appropriate.
- Inspect potential secrets before staging files.
- Do not use destructive Git commands.
- Do not fabricate commit history.
- Do not create a remote repository or push without explicit approval.
- Recommend meaningful commits for actual completed milestones.

## 18. Definition of done

This execution session is successful when:

- Existing functionality remains operational.
- Public-repository Bandit analysis works safely where supported.
- Supported pinned dependency manifests can receive actual vulnerability analysis.
- Unsupported or incomplete analysis is accurately communicated.
- Repository coverage is visible in the frontend.
- Deterministic scoring remains correct.
- Scan comparison respects analysis coverage.
- Relevant automated tests pass.
- Public repository verification has been performed.
- Documentation accurately reflects current capabilities.
- Evidence Pack contains authentic implementation and verification records.

If any requirement remains blocked, report it accurately.

## 19. Final execution report

Provide the following sections:

### A. Executive summary

Summarise actual improvements.

### B. Baseline verification

Report the initial test results before modifications.

### C. Root-cause analysis

Explain why public repository security and dependency scanning were previously restricted.

### D. Implementation details

Describe actual changes and files modified.

### E. Scanner coverage matrix

Compare demo and public repository support before and after implementation.

### F. Public repository verification

Report actual repository URLs, commit references, scanner results and coverage.

### G. Security safeguards

Describe implemented protections and unresolved limitations.

### H. Regression and automated testing

Provide exact test counts and actual results.

### I. Feature completion matrix

Classify all major features as verified, partial, unverified, blocked or not started.

### J. Evidence Pack updates

List actual evidence generated.

### K. Remaining tasks

Prioritise unresolved functionality.

### L. Recommended Git commit

Suggest a meaningful commit message for completed work.

### M. Application status

Provide verified local URLs and startup instructions.

## 20. Execute immediately

Do not provide a planning-only response.

Read the existing workspace, investigate the limitations, implement safe scanner coverage improvements, verify the results and fix regressions.

Prioritise secure, functional public-repository analysis over unnecessary feature expansion.

DevGuard X — Detect. Explain. Verify. Release.