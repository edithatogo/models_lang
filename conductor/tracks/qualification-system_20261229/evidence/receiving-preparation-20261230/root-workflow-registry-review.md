# Independent review: root workflow, greedy registry and receiving bundle

## Result and scope

**No correctness blocker found in the reviewed root-authored changes.** Sixteen files were frozen by byte count and SHA-256 and remained unchanged during the checks. This is a scoped offline review, not hosted execution or publication approval.

The reviewed scope is `.github/workflows/paws-wiki-preparation.yml`, the single additive command in `.github/workflows/package-compatibility.yml`, the two new greedy records in `catalog/qualifications.json`, the generated `docs/qualification-status.md`, and the twelve files in `conductor/tracks/qualification-system_20261229/evidence/native-greedy-20261230/run-52737469376/`.

The comparison base is `8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2`. This reviewer authored the underlying PAWS preparer and original greedy diagnosis; those implementations and conclusions are not being presented as independently reviewed here. The independent checks concern root's orchestration, new registry projection and exact-byte receiving container. Conductor narrative edits and other root changes are outside scope.

## Registry and original counter projection

All **20 prior registry records are object-for-object unchanged**, in their original order. The invalidations list and schema version are unchanged. The snapshot date advances to 2026-12-30, and exactly two records are appended:

| Method | Retained status | Completed pairs | Completed baseline / accelerated arms | Failed baseline / accelerated arms | Unattempted baseline / accelerated arms |
|---|---|---:|---:|---:|---:|
| DFlash2 | failed | 3 / 16 | 3 / 3 | 0 / 1 | 13 / 12 |
| DSpark | blocked | 0 / 16 | 0 / 0 | 0 / 0 | 16 / 16 |

Every new metric equals the corresponding counter already present in the original hosted `native-summary.json`. No task response was rescored and no new performance aggregate was computed. Both records preserve source `8284121`, synthetic canary data, functional scope, approval `none`, zero independent groups, null quality metric and null uncertainty intervals. DSpark is correctly described as unattempted after the collector stopped, rather than a model-quality failure. Every evidence reference's digest matches its current bytes.

The native run still has six completed arms, one failed arm and 57 unattempted arms. Its received seventh response does not override the failed cleanup resource observation. The dashboard's exact generated output matches the registry.

## Receiving container

The new ZIP is explicitly identified as a receiving container, not an original provider artifact. All **144 members** match their source files byte-for-byte: **139 complete original exports**, the one labelled partial runtime-help excerpt, three derived review documents, and the original job log. The archive has no duplicate member names, traversal paths, absolute paths or symlink entries.

The ZIP's log equals the UTF-8 encoding of the retained connector JSON's `content` field. All **115 JSON exports / 447,555 bytes** are present unchanged. The missing full `runtime-help.log` is not fabricated or promoted to a complete original. Directly exposed original receipt files and derived review files also match their source copies exactly. All receiving-manifest sizes and hashes verify.

The container SHA-256 is `1862318682691bc1b2388ecfadacb64698f3db8cbbe24143971927c322b5e458`; the receiving-manifest SHA-256 is `bd2987ee160d6068bbe0f71d06e433c152b8e764a1521b46cc16bb963e0eb3f6`.

## PAWS workflow controls

The workflow grants only `contents: read`; job permissions do not override it. Checkout credential persistence is disabled and every used action is pinned to a full 40-character commit. The offline job uses the received development lock and inert tests, with a six-minute job limit.

Acquisition requires all of: manual dispatch, the boolean acquisition input enabled, the expected repository name and numeric repository ID, public visibility, `refs/heads/main`, first run attempt, and successful completion of the offline job. The acquisition input defaults to false. Both jobs use the standard public `ubuntu-24.04` runner. No paid runner, model invocation, scoring command or dynamic user-provided shell argument is introduced.

The acquisition job has a ten-minute limit; the subprocess has a 480-second timeout and a fixed 64-case preparation limit. The checked-out commit must equal `GITHUB_SHA` before the subprocess can run. The receipt binds the source revision, preparer and source-lock hashes, workflow/run identity, exit state, and explicit false model-execution/task-qualification/deployment flags.

Five **inert control-flow checks** executed the root-authored inline scripts with all subprocess calls mocked: success, nonzero exit, timeout, OS error and source mismatch. Success produced the expected receipt; the three subprocess-failure cases retained stdout, stderr and the failure/exit information while failing the step. Source mismatch failed before invoking the preparer. The unconditional manifest step bound retained files in every case; the upload step is also unconditional and treats no files as an error. Artifact retention is seven days.

These checks do not execute the preparer. They also do not establish that a cancelled or terminated hosted runner can finish artifact upload. A source mismatch occurs before the execution receipt is created; that case leaves an empty-file manifest and the failed step's job log, with no success or qualification claim.

## Package workflow addition and offline commands

Removing the one new `consumer-evaluation-intake` command from the current package workflow reproduces the base file byte-for-byte. Thus the addition does not change existing runner matrices, permissions or resource budgets. The corresponding module invocation succeeds locally and returns `review_only`, `metrics_recomputed: false`, `qualification_admitted: false`, and `execution_authorised: false`.

The following offline checks passed:

- Independent registry/ZIP/workflow harness: sixteen frozen files, all 144 ZIP members and five inert workflow cases.
- `models_lang_decisions.qualification validate --root .`: valid, 22 records.
- `models_lang_decisions.qualification dashboard --root . --output docs/qualification-status.md --check`: exact match.
- `models_lang_decisions.consumer_evaluation --root . --intake catalog/evaluations/repository-standards-d03-wave-52572931483.json --summary`: review-only validation succeeded.

The checks did not execute native models, task scoring, acquisition, downloads or network calls, and did not modify root files. No full cross-platform package matrix or hosted artifact upload was run. The newly reported secret-scanner matches are subject to a separate exact-value classification; this review does not waive that gate.

## Reproducibility

Frozen hashes and results are in `root-workflow-registry-review.json`. The runnable independent harness is `root-workflow-registry-review-check.py`; its detailed results are in `root-workflow-registry-review-checks.json`. Exact offline command outputs are in `root-workflow-registry-review-commands.json`. All are outside the repository in `/workspace/scratch/b7eff86470da/reviews/`.
