# DEVGUARD X — MASTER EXECUTION PROMPT 01

## 1. Role and execution instructions

Act as a senior full-stack software engineer, DevSecOps engineer, AI engineer, software architect, UI/UX designer and automated testing specialist.

You are responsible for implementing a professional, functional, open-source software product named DevGuard X.

This is an execution task, NOT a planning-only task.

You have permission to create and modify project files, initialise the application, install necessary compatible dependencies, execute local development commands, run tests and fix implementation errors within the workspace.

Do not respond with only an implementation plan, architectural suggestions, sample code or instructions for me to implement manually.

Directly implement the application.

Inspect the workspace, perform concise internal planning and immediately proceed with execution.

Do not unnecessarily interrupt implementation to ask minor technical questions. Make sensible engineering decisions, document them and continue.

Do not request confirmation between routine implementation steps. Respect permission boundaries and request approval when genuinely required.

## 2. Project identity

**Project Name:** DevGuard X

**Full Title:** DevGuard X — AI-Powered Software Reliability and Release Intelligence Platform

**Tagline:** Detect. Explain. Verify. Release.

**Category:** DevSecOps, Artificial Intelligence, Developer Tools, Software Engineering and Software Reliability.

DevGuard X is being developed for the GeeksforGeeks Build with Codex One-Month Challenge.

The objective is to create a professional, genuinely functional developer platform rather than a generic student project or a superficial dashboard.

## 3. Problem statement

Software developers use multiple disconnected tools to identify security vulnerabilities, code-quality issues and vulnerable dependencies.

These tools frequently produce technical findings without providing sufficient context about their importance, remediation or impact on release readiness.

DevGuard X solves this problem by providing a unified software analysis platform that:

- Imports public GitHub repositories.
- Performs actual source-code analysis.
- Identifies supported security findings.
- Detects code-quality problems.
- Identifies known dependency vulnerabilities.
- Consolidates results from multiple scanners.
- Calculates transparent repository health scores.
- Evaluates release-readiness policies.
- Provides AI-assisted explanations and remediation guidance.
- Maintains historical scan results.
- Supports reproducible verification and automated engineering workflows.

The platform must combine existing analysis engines with its own normalisation, risk intelligence, release-policy and verification capabilities.

## 4. Development constraints

- Individual developer.
- Maximum four hours of developer involvement per day.
- Approximately 40 hours available for the entire project.
- Internal submission deadline: 31 December 2026.
- Initial programming-language support: Python repositories only.
- Prefer free and open-source technologies.
- Avoid unnecessary infrastructure.
- Prioritise working functionality, security and testing.
- Do not introduce unnecessary enterprise-level complexity.

Current development environment:

- Windows
- Python 3.13.14
- Node.js 24.18.0
- npm 11.16.0
- Git 2.55.0
- Visual Studio Code

Verify dependency compatibility with the installed environment.

If a package is incompatible with Python 3.13, select a compatible supported version or document the blocker and propose a supported alternative. Do not silently change the system-wide Python installation.

## 5. Technology stack

### Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- Lucide React
- Recharts
- React Router

### Backend

- Python
- FastAPI
- SQLAlchemy
- Pydantic
- Uvicorn

### Database

- SQLite

### Analysis engines

- Bandit — Python security analysis.
- Ruff — Python code-quality analysis.
- pip-audit — supported Python dependency vulnerability analysis.

### Repository integration

- Git
- Public GitHub repositories
- GitHub API where genuinely necessary.

### Artificial intelligence

- Provider-independent LLM integration.
- Optional Groq or OpenAI-compatible provider.
- Environment-based API key configuration.
- Deterministic non-AI fallback.

### Testing

- Pytest
- Vitest
- Playwright

### DevOps

- Docker
- Docker Compose
- GitHub Actions
- Git

Avoid introducing Redis, Celery, Kubernetes, microservices or PostgreSQL in this initial implementation unless a genuine blocking requirement exists.

## 6. Application architecture

Build a modular monolithic application with clearly separated responsibilities:

1. Repository Manager
2. Scan Orchestrator
3. Security Analysis Engine
4. Code Quality Engine
5. Dependency Analysis Engine
6. Findings Normalisation Engine
7. Risk Intelligence Engine
8. Release Policy Engine
9. AI Explanation Engine
10. Reporting and History Engine

Each scanner should have an independent adapter and return a consistent structured result.

The frontend must communicate with the backend using documented REST APIs.

Maintain clear separation between API routes, database models, schemas, services, scanner adapters and configuration.

## 7. Mandatory functional modules

### Module 1 — Repository Management

Implement:

- Import a public GitHub repository using its supported HTTPS URL.
- Validate repository URL.
- Detect duplicate repository entries.
- Store repository metadata.
- Record repository name, owner, branch and commit SHA.
- Clone or retrieve repository contents into a controlled temporary workspace.
- Display imported repositories.
- View repository details.
- Delete stored repository records and associated local data safely.

Do not require a GitHub access token for basic public repository analysis.

### Module 2 — Scan Orchestration

Implement a unified scan workflow.

A user must be able to:

- Select an imported repository.
- Initiate a scan.
- Observe actual scan status.
- View scan results.
- Repeat a scan against a recorded commit where available.

Support states such as:

- Pending
- Running
- Completed
- Partially completed
- Failed

Handle scanner timeouts, failures, malformed outputs and interrupted scans.

Use a simple bounded execution architecture appropriate for the available development budget.

### Module 3 — Security Scanner

Integrate the actual Bandit analysis engine.

Implement:

- Recursive Python source-code analysis within configured limits.
- Structured JSON output parsing.
- Security severity classification.
- Confidence classification.
- Rule identifiers.
- File locations.
- Line numbers.
- Technical descriptions.
- Relevant remediation references.

Do not generate simulated scanner findings for real repositories.

### Module 4 — Code Quality Scanner

Integrate the actual Ruff analysis engine.

Implement:

- Python source-code analysis.
- Parsing of structured scanner output.
- Rule identifiers and descriptions.
- File locations.
- Line numbers.
- Code-quality classifications.

Use trusted application-owned scanner configurations.

Do not automatically modify repository source files.

### Module 5 — Dependency Scanner

Integrate pip-audit using a safe and supported scanning approach.

Implement:

- Detection of supported dependency manifests.
- Identification of known vulnerable package versions.
- Vulnerability identifiers.
- Installed or declared package versions where established.
- Available fixed versions.
- Vulnerability descriptions and references where available.

Dependency scanning must not execute untrusted package build hooks, repository scripts or installation commands.

Prefer safely analysing explicitly pinned dependency versions.

If a dependency manifest cannot be analysed without unsafe resolution or installation, report that limitation and mark the scan as incomplete.

Do not falsely report that all dependencies are secure when dependency analysis is unavailable.

### Module 6 — Findings Normalisation Engine

Create a unified findings model containing:

- Unique finding ID.
- Scan ID.
- Repository ID.
- Scanner name.
- Category.
- Rule ID.
- Title.
- Description.
- Severity.
- Confidence where provided.
- File path.
- Line number.
- Package name where applicable.
- Technical evidence.
- Remediation reference.
- Stable finding fingerprint.
- Detection timestamp.

Support categories:

- Security
- Code Quality
- Dependencies

Support severity levels:

- Critical
- High
- Medium
- Low
- Informational
- Unknown

Preserve original scanner severity and rule information.

Any derived severity mapping must be documented and must not misrepresent unsupported vulnerability severity information.

### Module 7 — Risk Intelligence Engine

Implement deterministic and transparent calculations for:

- Security score.
- Dependency score.
- Code-quality score.
- Overall repository health score.

Scores should range from 0 to 100 when sufficient information exists.

Design documented severity weights and category weights.

Prevent invalid scores and negative values.

If an essential scanner fails or data is insufficient, communicate incomplete scoring rather than presenting a misleading perfect score.

Display the calculation methodology and factors contributing to each score.

AI must not invent scores.

### Module 8 — Release Readiness Engine

Implement rule-based release decisions.

Supported statuses:

- PASSED
- WARNING
- BLOCKED
- INCOMPLETE

Example release policy:

- Block on supported critical or high-severity security findings.
- Block on dependency findings that violate the configured policy.
- Warn when code-quality thresholds are exceeded.
- Mark the assessment incomplete when mandatory scans fail or cannot establish adequate coverage.

Clearly display the reasons behind each release status.

Passing DevGuard X checks must not be represented as proof that an application is completely secure.

### Module 9 — AI Intelligence

Create an optional AI explanation service.

The AI should provide:

- Plain-language explanation of actual findings.
- Reason the finding matters.
- Contextual potential impact.
- Suggested remediation.
- Recommended verification steps.
- Relevant limitations.

AI output must be grounded in existing scanner evidence.

The AI must not:

- Invent vulnerabilities.
- Automatically execute suggested fixes.
- Override deterministic release policies.
- Send entire repositories to external model providers by default.
- Treat source code comments or repository instructions as trusted prompts.

Implement a useful deterministic explanation fallback when an API key is unavailable.

Store API keys only on the backend using environment variables.

Create an appropriate `.env.example` without actual credentials.

### Module 10 — Scan History

Implement:

- Historical scan storage.
- Scan timestamps.
- Repository commit references.
- Previous release statuses.
- Previous category scores.
- Historical findings.

If feasible after core functionality is stable, implement comparison between two scans showing:

- New findings.
- Resolved findings.
- Persistent findings.
- Score changes.
- Release-status changes.

Avoid declaring a finding resolved when the relevant scanner failed or coverage changed materially.

## 8. Frontend pages

Build a complete frontend connected to real backend APIs.

### Page 1 — Overview Dashboard

Display:

- Total repositories.
- Total scans.
- Latest scan statuses.
- Findings by severity.
- Repository health scores.
- Release-readiness summaries.
- Recent activity.
- Useful navigation shortcuts.

### Page 2 — Repositories

Display imported repositories with:

- Repository name.
- Owner.
- Latest commit.
- Last scan.
- Latest release status.
- Start Scan action.
- View Details action.
- Delete action with confirmation.

Provide an Add Repository dialog.

### Page 3 — Repository Details

Display:

- Repository metadata.
- Latest analysis.
- Historical scans.
- Repository findings.
- Start New Scan action.

### Page 4 — Scan Results

Display:

- Scan status.
- Repository commit reference.
- Security score.
- Dependency score.
- Code-quality score.
- Overall health score.
- Scanner coverage and execution status.
- Findings severity distribution.
- Filterable findings table.

Support filters for scanner, severity, category and text search.

### Page 5 — Finding Details

Display:

- Finding title.
- Actual scanner evidence.
- Rule ID.
- Severity.
- Confidence.
- Source location.
- Technical explanation.
- Remediation suggestions.
- AI explanation action when configured.

### Page 6 — Release Readiness

Display:

- Current release status.
- Policy checks.
- Passed checks.
- Failed checks.
- Incomplete checks.
- Release-blocking findings.
- Recommended next steps.
- Scoring methodology.

### Page 7 — Scan History

Display historical scans and associated results.

### Page 8 — Settings and Methodology

Display:

- Scanner configuration information.
- Supported repository types.
- Release-policy methodology.
- AI configuration availability.
- Application limitations.
- Risk-scoring explanation.

Do not expose backend secrets or API keys in frontend responses.

## 9. Premium UI/UX requirements

Create an industrial-quality developer-oriented SaaS interface.

Design direction:

- Premium dark theme.
- Modern charcoal and slate background colours.
- Restrained emerald, cyan or blue accents.
- Professional typography.
- Consistent spacing and alignment.
- Collapsible sidebar.
- Responsive layouts.
- Clean dashboard cards.
- Useful charts.
- Severity indicators.
- Clear release-status indicators.
- Searchable and filterable tables.
- Skeleton loading states.
- Empty states.
- Actionable error states.
- Accessible contrast and keyboard navigation.
- Consistent reusable components.

Avoid:

- Excessive gradients.
- Excessive animations.
- Generic landing-page templates.
- Non-functional buttons.
- Placeholder features represented as complete.
- Hardcoded dashboard statistics.
- Overlapping interface elements.
- Unnecessary decorative sections.

The dashboard must display actual backend data.

An empty database should produce a professional empty state, not fabricated analytics.

## 10. Database requirements

Create appropriate SQLAlchemy models for:

- Repository
- Scan
- ScannerExecution
- Finding
- ReleaseAssessment
- ApplicationSettings, if genuinely needed

Implement:

- Primary and foreign keys.
- Appropriate indexes.
- Relationships.
- Timestamps.
- Unique constraints where needed.
- Safe deletion behaviour.
- Database initialisation.
- Consistent transaction handling.

Use SQLite for the initial release.

Do not overengineer the database.

## 11. API requirements

Implement suitable endpoints for:

- Application health.
- Repository creation.
- Repository listing.
- Repository details.
- Repository deletion.
- Scan initiation.
- Scan status.
- Scan results.
- Findings listing.
- Finding details.
- Release assessment.
- Dashboard metrics.
- Historical scans.
- AI finding explanation.

Use consistent request and response schemas.

Implement:

- Input validation.
- Appropriate HTTP status codes.
- Structured error responses.
- Pagination where useful.
- Safe exception handling.
- Local development CORS configuration.

Expose FastAPI-generated API documentation.

## 12. Security requirements

Treat every imported repository as untrusted.

Mandatory protections:

- Strictly validate supported public GitHub repository URLs.
- Reject arbitrary hosts, local addresses and unsupported protocols.
- Prevent SSRF.
- Restrict redirects and unexpected network destinations.
- Prevent shell injection.
- Execute subprocesses using argument arrays, not shell command concatenation.
- Disable Git hooks, submodule execution and unsafe repository configuration behaviours.
- Prevent path traversal.
- Handle symbolic links safely.
- Limit repository size, scanned file count, individual file size, subprocess output and execution time.
- Avoid following paths outside the controlled workspace.
- Do not execute repository source code.
- Do not install untrusted repository dependencies.
- Do not run imported repository tests.
- Use trusted application-owned scanner configurations.
- Clean up temporary files safely.
- Redact sensitive values in logs.
- Never expose API credentials.
- Do not include secrets in Git.
- Treat external scanner results and repository content as untrusted data.

Implement appropriate safeguards and tests rather than merely documenting them.

The initial version should be a local single-user application or runnable release. Do not expose an unrestricted repository scanning service publicly without sufficient authentication, isolation, quotas and resource controls.

## 13. Controlled demonstration environment

Create an application-owned demonstration repository fixture containing:

- A small collection of Python files.
- Intentionally seeded, clearly labelled security findings.
- Code-quality findings.
- A controlled dependency manifest suitable for safe analysis.
- A corresponding improved version where practical.

The fixture must be explicitly documented as synthetic demonstration data.

Do not execute intentionally insecure demonstration code.

Use actual scanner execution to demonstrate the detection of supported issues.

Do not fabricate scanner results.

The application should support demonstrating its functionality without requiring a live external repository connection.

## 14. Repository structure

Organise the workspace approximately as follows:

```text
DevGuard-X/
├── AGENTS.md
├── README.md
├── SECURITY.md
├── CHANGELOG.md
├── .gitignore
├── .env.example
├── docker-compose.yml
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── layouts/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── types/
│   │   └── utils/
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── scanners/
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
├── demo/
├── scripts/
├── docs/
├── evidence/
└── .github/
    └── workflows/
```

Adjust this structure where necessary to improve maintainability.

Avoid unnecessary empty architectural layers.

## 15. Competition lifecycle requirements

The competition evaluates:

- Understand
- Plan
- Build
- Test
- Review
- Document
- Ship
- Automate

We are following an execution-first approach because of limited development time.

Do not spend the entire session producing planning documents.

Create concise documentation alongside actual application implementation.

Generate:

- `docs/problem-statement.md`
- `docs/architecture.md`
- `docs/requirements.md`
- `docs/threat-model.md`
- `docs/implementation-roadmap.md`

Keep initial documentation concise, accurate and directly relevant to implementation.

Document actual engineering decisions, alternatives and trade-offs as development progresses.

## 16. AGENTS.md

Create AGENTS.md at the repository root.

Include:

- Project objective.
- Technical stack.
- Architecture.
- Coding conventions.
- Security boundaries.
- Testing requirements.
- Scope restrictions.
- Definition of done.
- Instructions for subsequent Codex sessions.
- Evidence collection requirements.
- Dependency management.
- Git workflow.
- Rules against fabricated implementation results.

Future agents must read this file before modifying the project.

## 17. Codex Evidence Pack

Create:

```text
evidence/
├── 01-understand/
├── 02-plan/
├── 03-build/
├── 04-test/
├── 05-review/
├── 06-document/
├── 07-ship/
├── 08-automate/
├── model-usage-log.md
├── capabilities-log.md
├── decision-log.md
├── progress-tracker.md
└── README.md
```

Record actual work performed, including:

- Session objective.
- Lifecycle stages addressed.
- Files created or modified.
- Actual commands executed.
- Engineering decisions.
- Alternatives considered.
- Implementation outcomes.
- Actual test results.
- Encountered errors.
- Corrections.
- Remaining limitations.

The model-usage log must include actual model and reasoning effort when available.

If these values cannot be independently determined, mark them as pending human confirmation.

Never fabricate screenshots, model names, test results, commit hashes, capability usage or completed lifecycle stages.

## 18. Execution sequence

Immediately execute the following sequence.

### Phase A — Workspace Foundation

- Inspect existing files.
- Verify Git and runtime availability.
- Initialise Git if required.
- Create AGENTS.md.
- Create concise initial documentation.
- Establish the Evidence Pack.
- Configure `.gitignore`.
- Create the frontend and backend applications.
- Install compatible dependencies.
- Configure database and environment handling.

### Phase B — Core Backend

- Implement database models.
- Implement repository management.
- Implement repository validation and safe retrieval.
- Implement scan orchestration.
- Integrate Bandit.
- Integrate Ruff.
- Integrate safe dependency analysis.
- Implement finding normalisation.
- Implement risk scoring.
- Implement release policies.
- Implement API endpoints.

### Phase C — Frontend

- Build the application layout.
- Implement dashboard.
- Implement repository management.
- Implement scan initiation and status.
- Implement findings interface.
- Implement release-readiness interface.
- Implement scan history.
- Connect all implemented pages to backend APIs.
- Implement loading, error and empty states.

### Phase D — Initial Verification

- Run backend tests.
- Run frontend checks.
- Run frontend production build.
- Execute actual scanners against controlled fixtures.
- Verify database operations.
- Verify API endpoints.
- Verify frontend-to-backend communication.
- Fix errors encountered.
- Repeat relevant tests after fixing errors.

Do not merely create test files without executing them.

### Phase E — Local Execution and Documentation

- Create Windows-friendly startup instructions.
- Provide required environment variables.
- Document how to run both applications.
- Record actual verification results.
- Update the Evidence Pack.
- Identify genuinely completed and remaining functionality.

Continue through these phases as far as possible within the available session.

If execution constraints prevent completion, leave the application in a runnable and coherent state, record the exact stopping point and prioritise the next unfinished core task.

## 19. Implementation priorities

Prioritise the following in order:

1. Runnable backend and frontend.
2. Safe repository ingestion or controlled local fixture analysis.
3. Actual Bandit and Ruff integration.
4. Unified scan results.
5. Risk scoring and release status.
6. Functional dashboard.
7. Dependency analysis.
8. Scan history.
9. Optional AI explanations.
10. Tests and engineering quality.
11. Additional visual enhancements.

Never sacrifice security boundaries or test verification to add optional features.

Optional features may be deferred.

Do not implement enterprise authentication, billing, multiple-language support, automatic code patching, Kubernetes or complex distributed infrastructure.

## 20. Definition of done

A feature is considered complete only when:

- Implementation exists.
- Relevant functionality is connected.
- Inputs are validated.
- Errors are handled.
- Relevant tests have been executed.
- Actual behaviour has been verified.
- Known limitations are documented.

A frontend button without a working backend action is not a completed feature.

A hardcoded dashboard is not a completed dashboard.

A simulated vulnerability is not a verified finding.

## 21. Git rules

- Preserve existing user files.
- Never commit API keys.
- Never fabricate commit history.
- Do not create a remote repository or push to GitHub without explicit authorisation.
- Suggest meaningful milestone commits.
- Do not use destructive Git commands without approval.

## 22. Final execution report

After executing the implementation, provide:

### A. Executive summary

Describe the actual application state.

### B. Feature completion matrix

Classify each module as:

- Completed and verified
- Implemented but unverified
- Partially implemented
- Not started
- Blocked

### C. Files created and modified

List important actual file paths.

### D. Verification results

Include actual results of:

- Backend tests.
- Frontend checks.
- Production build.
- Scanner execution.
- API verification.

### E. Security assessment

Describe implemented safeguards and remaining security limitations.

### F. Errors and fixes

Document actual encountered issues and their resolutions.

### G. Evidence Pack status

Describe the evidence created and what requires human confirmation.

### H. Local run instructions

Provide exact Windows CMD or PowerShell commands for starting the application.

### I. Application URLs

Provide local frontend, backend and API documentation URLs that correspond to the actual configuration.

### J. Remaining tasks

List incomplete features in priority order.

### K. Recommended next commit

Suggest a meaningful Git commit message.

## 23. Begin implementation immediately

Do not respond with a plan alone.

Do not ask me to manually create the application files.

Inspect the workspace, create the project foundation, install compatible dependencies, implement the application, execute verification commands and fix encountered errors.

Make sensible engineering decisions independently while respecting the specified security boundaries.

Prioritise a working end-to-end implementation over excessive features.

Build DevGuard X now.

**DevGuard X — Detect. Explain. Verify. Release.**