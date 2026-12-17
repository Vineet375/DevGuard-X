# DEVGUARD X — GITHUB INTEGRATION AND PERMANENT GIT WORKFLOW

Continue working within the existing DevGuard X workspace:

E:\Codex project\GFG 1 Month Project

This is a direct execution task, not a planning task.

## 1. Official GitHub repository

The project owner has created the following official GitHub repository:

https://github.com/Vineet375/DevGuard-X

You are explicitly authorised to connect the existing local repository to this GitHub repository, create meaningful commits and push verified development changes.

## 2. Current verified baseline

- Branch: main
- Initial commit: add1a7f3f404f372f14ae51d3deefa133a7277b6
- Committed files: 77
- Working tree: Clean
- Remote repositories: None

Preserve the existing commit history.

## 3. Immediate execution

Perform the following actions:

1. Read AGENTS.md.
2. Verify the current Git branch, status and commit history.
3. Inspect existing remote configuration.
4. Configure origin to point to the official repository.
5. Inspect the remote repository for existing commits and branches.
6. If the remote is empty, push the existing main branch and establish upstream tracking.
7. If the remote contains existing files or commits, inspect and safely reconcile the histories without overwriting existing work.
8. Verify that the local and remote commit hashes match after pushing.
9. Confirm that the repository is publicly accessible, as required by the competition.

Use the following commands where appropriate:

```powershell
git status
git log --oneline
git remote -v
git remote add origin https://github.com/Vineet375/DevGuard-X.git
git ls-remote origin
git push -u origin main
```

Adapt the commands to the actual repository state.

If GitHub authentication is required, use the existing Git Credential Manager or GitHub CLI authentication. Ask me to authenticate if necessary.

Never request that I paste access tokens or passwords into the conversation.

## 4. Permanent Git workflow

Update AGENTS.md with a mandatory section titled "GitHub Version Control and Continuous Delivery".

The following rules apply to every future DevGuard X development session:

- Always inspect Git status before modifying files.
- Preserve existing working changes.
- Check whether the remote contains newer changes.
- Resolve synchronization issues safely.
- Implement the requested task.
- Execute relevant tests and verification commands.
- Update technical documentation when necessary.
- Update the Codex Evidence Pack with actual results.
- Review the complete Git diff.
- Inspect changed files for credentials and sensitive information.
- Create meaningful commits for verified development milestones.
- Push verified commits to the official GitHub repository.
- Verify the push succeeded.
- Report the commit hash and GitHub commit URL.

Do not wait until the end of the entire project to commit changes.

Create commits after meaningful, independently verifiable implementation milestones.

## 5. Commit message conventions

Follow Conventional Commits where appropriate.

Examples:

- feat(scanner): enable safe public repository security analysis
- feat(dependencies): implement pinned dependency vulnerability auditing
- fix(scoring): correct incomplete coverage calculations
- feat(ui): improve release intelligence dashboard
- test(security): add repository ingestion regression tests
- docs: update architecture and scanner limitations
- ci: configure automated verification workflow
- chore: update project configuration

Use commit messages that accurately describe actual changes.

Never fabricate development history or create artificial commits merely to increase commit counts.

## 6. Mandatory pre-push checks

Before every push:

- Inspect Git status.
- Inspect the staged diff.
- Verify relevant tests.
- Check for accidental secrets.
- Ensure local databases are excluded.
- Ensure environment files are excluded.
- Ensure virtual environments are excluded.
- Ensure node_modules is excluded.
- Ensure temporary repository archives are excluded.
- Ensure generated build artifacts are excluded.
- Preserve relevant and authentic competition evidence.
- Verify that the README and documentation reflect actual functionality.

Do not push known broken functionality as a completed milestone.

If verification fails, correct the issue first or report the blocker honestly.

## 7. Git safety rules

Never execute destructive Git operations without explicit approval.

Prohibited without approval:

- Force pushing.
- Resetting committed history destructively.
- Deleting remote branches.
- Rewriting published commit history.
- Overwriting unrelated remote changes.
- Publishing credentials.
- Changing repository visibility.
- Transferring repository ownership.

Routine verified commits and normal pushes to the official repository are explicitly authorised.

## 8. Competition evidence

Update the Evidence Pack to include:

- Official repository URL.
- Initial commit hash.
- Remote connection verification.
- Actual push results.
- Git workflow decision.
- Relevant command outputs.
- GitHub commit URLs.
- Any authentication or synchronization issues encountered.

Never fabricate evidence.

Record the actual model and reasoning effort if available. Otherwise, mark them as pending human confirmation.

## 9. Final verification

After configuring the repository and updating AGENTS.md:

1. Review the changes.
2. Create a meaningful commit for the permanent Git workflow.
3. Push the commit to GitHub.
4. Verify the remote branch.
5. Confirm that the working tree is clean.

Suggested commit message:

chore(git): establish GitHub integration and continuous delivery workflow

## 10. Final execution report

Report:

- Official GitHub repository URL.
- Remote configuration.
- Initial commit publication status.
- Latest commit hash.
- Latest commit URL.
- Branch name.
- Push status.
- Local and remote synchronization status.
- AGENTS.md changes.
- Security inspection results.
- Evidence Pack updates.
- Any unresolved blockers.

Execute immediately.

Do not begin Master Execution Prompt 02 during this task.

DevGuard X — Detect. Explain. Verify. Release.