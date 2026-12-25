# Evidence pack · DevGuard X

Open [START-HERE](../START-HERE.md) for the competition edition. The [form](../docs/submission.md) allows one file up to 10 MB. Confirm supported extensions privately before upload.
The eight numbered folders record understanding, design, implementation, testing, review, documentation, delivery and automation. See [test results](04-test/README.md), [progress](progress-tracker.md), [decisions](decision-log.md), [capabilities](capabilities-log.md) and [model metadata](model-usage-log.md).

The initial local build and [GitHub publication](07-ship/README.md) are separate milestones. The [official repository](https://github.com/Vineet375/DevGuard-X) is public. No competition submission is recorded.

## Capture and review

Start with the [evidence index](evidence-index.md) and the mandatory [AGENTS.md protocol](../AGENTS.md#codex-evidence-collection-protocol). Use the desktop project's visible conversation for transcripts. Save the user-visible exchange using a supported export when available, or copy the relevant prompt and response text separately. Review the copy before saving it in the repository. Remove secrets, identifying information unrelated to the project, session values and private instructions. Keep raw exports outside this repository.

For CLI sessions, OpenAI documents [session and context indicators in /status](https://developers.openai.com/blog/mastering-codex-remote-for-engineering) and [JSON event capture for codex exec](https://developers.openai.com/blog/eval-skills). Use actual counters emitted by the client for the relevant session. This desktop session did not expose a transcript export or token telemetry through the available tools. An account usage allowance is not a per-session count.

## Generate a draft review copy

1. Review and commit the evidence that is ready to share. Include all eight stages, source conversations or references, timeline, model and reasoning records, verification, screenshots, deployment and Git links. Keep unsanitized exports, keys and database connection details outside the repository.
2. From the repository root run `python scripts/build_evidence.py`. Git and Python are sufficient. The script reads committed HEAD, adds the documentation, Git timeline and a SHA-256 inventory, and writes one ZIP under ignored `dist/evidence/`. The script checks file types and rejects archives at or above 10,000,000 bytes. It does not redact the source files.
3. Open the ZIP before upload and inspect the content, manifest and sensitive information. Verify the challenge portal's accepted file type. If the pack exceeds the limit, reduce duplication or use reviewed transcript references. Preserve original evidence separately. A generated ZIP is a draft until the project is ready and the final submission is approved.

The generator verifies ZIP CRCs, committed tree membership, local inline Markdown links and heading references, and the SHA-256 inventory including the Git timeline. It includes only the reviewed document paths plus the existing license and Verify workflow needed by historical links. External URL availability is outside this check. Use a full Git checkout. Under Actions, select a successful Verify run and download **DevGuard-X-draft** within seven days. Extract GitHub's wrapper once to obtain the single draft ZIP. Regenerate after each verified milestone and again after live verification. No ZIP is tracked.
