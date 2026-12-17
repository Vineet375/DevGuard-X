# DevGuard X
Read this before editing. Maintain the local Python reliability dashboard and its restricted cloud demo. Follow docs/architecture.md and docs/deployment.md.
Keep FastAPI routes thin, SQLAlchemy transactions short and React TypeScript strict. Format Python with Ruff. Use npm ci and the locked Python requirements. Review dependency changes and regenerate locks deliberately.
Never run imported code, trust project settings, accept arbitrary destinations or install target dependencies. Public snapshots are quality only. Keep security exercises confined to the bundled synthetic examples. No credentials in logs, commits or client code. Keep loopback binding.
Run pytest, frontend checks, production build and relevant Playwright workflows before marking features done. Verify real integration and error paths, update docs and evidence with commands, failures and gaps. Never invent results, model metadata, hashes or screenshots. Keep changes focused and preserve user work. No auto-patching or unrestricted hosted service.

## Deployment boundaries

Keep desktop mode on loopback and use SQLite by default. Render must fail closed to demo mode. Only bundled fixtures may run there. Preserve session-scoped reads, quotas and server-side prohibitions on arbitrary imports, deletion and external AI. Never point destructive tests at a configured database. Only expose VITE_API_BASE_URL in Vercel. DATABASE_URL belongs to the API. Keep PostgreSQL schemas outside the Supabase Data API. Test local and restricted flows independently, including the Docker and PostgreSQL CI job. Distinguish CI results from live platform verification.

## GitHub Version Control and Continuous Delivery

These rules apply to every DevGuard X development session. The owner authorizes routine milestone commits and normal pushes to [Vineet375/DevGuard-X](https://github.com/Vineet375/DevGuard-X). The official origin is `https://github.com/Vineet375/DevGuard-X.git` and the default branch is `main`.

1. Before editing, run `git status -sb`, inspect the branch, history, working changes and staged diff, and check both origin URLs. Preserve existing work, including untracked files. Fetch the official origin and compare the current branch with its upstream. Reconcile newer work safely and reverify the integrated result. If the destination or conflict resolution is unclear, report the issue.
2. Implement the requested change. Run relevant checks from the README and verify the actual behavior. Keep the README and technical documentation accurate. Update the Codex Evidence Pack with real commands, outcomes, failures and remaining limitations.
3. At each independently verified milestone, review the complete diff, including new files. Stage only the intended paths. Inspect `git diff --cached` and `git diff --cached --check`. Use an accurate Conventional Commit such as `fix(scoring): preserve incomplete assessments`. Commit each meaningful milestone when ready and avoid artificial commits.
4. Before **every push**, check status, the staged diff and all outgoing commits, including earlier versions of files. Confirm relevant tests passed on the intended code. Inspect for credentials and sensitive information. Exclude real environment files, local databases, virtual environments, node_modules, temporary repository archives, build outputs and generated logs. Preserve reviewed competition evidence and blank configuration templates. Confirm documentation matches the verified scope. Correct failures before publication or report the blocker.
5. Recheck the push URL and live remote tip. Push verified commits normally to the official repository without waiting for another routine approval. If the remote advanced, reconcile, repeat verification and repeat the pre-push checks. Use Git Credential Manager or GitHub CLI for authentication. Never request tokens in chat.
6. Verify the pushed SHA against `git ls-remote origin refs/heads/main` for main or the corresponding ref for the working branch. Check upstream status and GitHub Actions. Report each actual commit hash, its `https://github.com/Vineet375/DevGuard-X/commit/<full-sha>` URL, synchronization state and any unresolved issues.

Never publish credentials. Explicit separate approval is required for destructive operations, force pushes, destructive resets, remote branch deletion, rewriting published history, overwriting unrelated work, visibility changes or ownership transfers.

## Codex Evidence Collection Protocol

Every development session must have a unique project session ID and an entry in `evidence/sessions/`. Record the session date, actual start and end with time zone when available, measured duration when established, and lifecycle stages addressed. Mark missing values unavailable or pending human confirmation.

- Preserve full user prompts, attachments and steering in `evidence/prompts/` after secret review. Record actual user-visible Codex responses or authorized transcript references in `evidence/responses/`. Keep source records separate from session summaries. Never read unrelated chats, private instructions or credentials. Keep raw exports outside the public repository. Preserve authentic fixtures, screenshots, outputs and history.
- Record the exact model identifier, actual reasoning effort, reason for the selection and actual token usage when the client exposes them. Keep measurements and their source in `evidence/metrics/` or link to a reviewed record. Never infer counts from context size or report defaults as measured settings.
- Record capabilities actually used, commands executed, files created or changed, errors and corrections, engineering decisions and alternatives considered, human approvals, automated and manual checks, and remaining limitations. Label owner-observed results separately from independently verified results.
- Record commit hashes and GitHub URLs, CI/CD results and deployment outcomes. Record post-push results in the next appropriate evidence update or final session response so the record does not claim a future SHA or CI outcome.
- Maintain the [evidence index](evidence/evidence-index.md) across all eight lifecycle stages. Follow the [pack generation and review process](evidence/README.md) and keep the single submission file below 10 MB. Mark review copies as drafts while development continues.
