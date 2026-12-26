# GitHub publication · 16 December 2026

The first build ran locally. Docker was unavailable. The owner subsequently authorized publication to [Vineet375/DevGuard-X](https://github.com/Vineet375/DevGuard-X).

### History and synchronization

- The workspace began on a clean `main` with [the 77-file baseline](https://github.com/Vineet375/DevGuard-X/commit/add1a7f3f404f372f14ae51d3deefa133a7277b6) and no remotes.
- Ran `git remote add origin https://github.com/Vineet375/DevGuard-X.git`, `git ls-remote --symref origin` and `git fetch --no-tags origin main`. GitHub already had [an independent README commit](https://github.com/Vineet375/DevGuard-X/commit/7a2c5b2b415cd6fc569e286b666cb99be6c4bbd1) on main. Anonymous GitHub API access reported public visibility.
- Ran `git merge --no-commit --no-ff --allow-unrelated-histories origin/main`. Both histories added README.md. Resolved that single conflict by retaining the owner's description, local setup and explicit coverage limits. [Merge 2db3963](https://github.com/Vineet375/DevGuard-X/commit/2db396301e18ee7c6b0f5da321f3a9776cdf3d9e) retains both parents.
- Git Credential Manager was available. The normal push succeeded without a manual sign-in or changes to repository visibility.

### Verification before baseline publication

The project virtual environment passed `python -m pip check`, `ruff check backend scripts` and `python -m pytest -q --tb=short` with REQUIRE_AUDIT=1. All 28 tests passed with one Starlette test-client deprecation warning. `npm.cmd --prefix frontend test` passed three tests. `npm.cmd --prefix frontend run build` passed TypeScript and Vite checks. See [local browser evidence](../04-test/README.md) for the unchanged app.

Reviewed the staged README against both histories, all 77 indexed files, credential-pattern matches, dependency lockfile URLs and ignore behavior. No embedded credentials were found. Demo files, screenshots and raw test output matched their original bytes.

### First publication

```text
git push -u origin main
To https://github.com/Vineet375/DevGuard-X.git
   7a2c5b2..2db3963  main -> main
branch 'main' set up to track 'origin/main'.

git ls-remote origin refs/heads/main
2db396301e18ee7c6b0f5da321f3a9776cdf3d9e  refs/heads/main

git status -sb
## main...origin/main
```

The remote SHA matched the local merge at this checkpoint. Later milestones advance main.

[Prompt 09 rollout](../deployment/DGX-20261226-09/README.md) covers both live application revisions, the guest walkthrough and controlled production acceptance.
