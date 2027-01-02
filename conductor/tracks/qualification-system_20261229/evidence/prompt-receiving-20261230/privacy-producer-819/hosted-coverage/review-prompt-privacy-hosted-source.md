# Independent review — hosted prompt-source privacy coverage

## Disposition

**Accepted within the two-file review scope; no blocking finding was identified.** The change supplies the immutable public evidence required by five previously skipped source/scanner cases, then refuses skips or an incomplete result. It does not alter a scanner, reviewed registry, source classification, model permission or prior evidence record.

Reviewed worktree: `/workspace/scratch/68392748755f/rs-prompt-privacy`.
Published base: `bece7ad6715e221c784009b771fda8700c464b7e`.

| Reviewed changed path | Accepted SHA-256 |
| --- | --- |
| `.github/workflows/privacy-guard-tests.yml` | `4ee1115ce65d08bca3377499e3a610d8e7e85717ab43cf01a455b07245231627` |
| `tests/test_privacy_prompt_source_workflow.py` | `1a2c19a04692c74d3264a5497a152ff485fd7bcc8ba3a71f6ad9021f330d3174` |

The reviewer made no source edits, network fetch, remote write, registry change or model execution. Only the new nine-test inert workflow suite and read-only source/Git/hash inspections were performed for this follow-up. Actual hosted execution of the existing source/scanner tests remains the receiving gate.

## Scope and preserved baseline

The working-tree status showed only the existing workflow modified and the new test file added. The reviewer independently compared all 18 paths from the retained `privacy-investigation/prompt-privacy-source-manifest.json` with both their recorded byte lengths/SHA-256 identities and the published base's Git blobs. **All 18 matched exactly.** This includes the scanner, both reviewed registries, source-review proof and documentation, prior transition checks and existing source/native-scanner tests.

The workflow keeps the existing two jobs, `contents: read`, standard `ubuntu-24.04` runner, Python 3.15.1, locked installation command, immutable action pins and 20-minute behavioral-job timeout. Checkout credentials remain non-persisted. Generic privacy and secrets discovery still runs first, with its original environment. No new dependency, job, workflow, paid runner, model download or inference path is introduced. PyYAML used by the new test is already present in the existing privacy requirements.

This review follows the worktree's `AGENTS.md`: the reviewer remains read-only, source receiving does not grant other authority, and hosted evidence must correspond to the changed exact source.

## Immutable evidence acquisition

The added acquisition step creates a new directory under `RUNNER_TEMP` and refuses an existing path. It fetches only the fixed public repository URL with the two explicit commit IDs:

- Original prompt source: `8a66f716147604cb2480d91886b415f8c298e343`.
- Actual reviewed PR test merge: `2b69ac7f8336a6fdbb1a9fa78b25329c2bd85b2e`.

The fetch omits shallow-history options, tags and submodule recursion. The subsequent checkout is detached at the exact original source. Git system/global configuration is disabled for these steps, terminal prompts are disabled, and hooks are disabled for fetch/checkout. The URL has no credentials and does not use the producer checkout's persisted authentication.

The evidence repository is not added to `PYTHONPATH` and no fetched script is executed. The unchanged producer-side tests inspect its immutable objects, archives and source ASTs and invoke the already verified scanner. The existing source tests additionally verify exact source and merge parentage, tree identity, full ancestry, unchanged regular-file blobs and original archive-member equality. Missing objects, a wrong tree, a shallow repository or incorrect merge ancestry therefore cannot silently pass.

The reviewer independently checked that the two historical writer commits required by the source-role tests, `35af8227bc62824fd2170e3965dbfaaa98e7fe7c` and `5283a57a15b4ccd49cf71257a57f9d15f67b8011`, are in the complete ancestry of a fetched pin. No extra mutable branch or fallback source is needed to supply those objects.

## Failure and result handling

The fetch and verification shell blocks use `set -euo pipefail`, including across the `tee` pipelines. The focused tests execute the actual shell block with an inert Git substitute. They confirm that a failed fetch returns its nonzero exit status, performs no checkout and uses no alternate source. An existing source directory refuses before any Git command. The default workflow step conditions then prevent verification after a failed fetch; the job remains failed while the artifact step may retain its diagnostic log.

The verification step requires the already installed scanner executable and checks the producer's tracked working files against HEAD. Its inline Python then requires `git rev-parse HEAD` to equal `GITHUB_SHA` before loading either test module. This is a tracked-file/source-commit check; it is not described here as a separate assertion about every ignored or untracked file.

Only the existing modules `test_secrets_models_lang_prompt_source_review` and `test_secrets_merge_copies` are loaded. A successful result must satisfy all three conditions:

1. `result.wasSuccessful()` is true.
2. The skip collection is empty.
3. Exactly 23 tests ran.

The focused tests execute that actual inline result gate with authored outcomes. They demonstrate refusal for 22 or 24 tests, any skip, an error, a failure and a producer-commit mismatch. A mismatch stops before module loading and does not emit a success summary. Missing imports or other test-loading errors cannot be converted into success by the exact-count check. No `continue-on-error`, catch-and-pass fallback or optional coverage mode is added.

The selected source tests verify the installed Gitleaks binary's exact SHA-256. Their existing native-scanner checks retain both positive source/copy acceptance and negative controls: missing exact reviews, removed copy bindings, staged occurrences, ordinary unobserved commits and neighboring values remain blocking. Those test bodies and the scanner behavior are unchanged by this patch.

## Artifact and log assessment

The new upload is pinned to the existing immutable `upload-artifact` action. Its target is exactly two `RUNNER_TEMP` paths: the source-canary log and a JSON summary. The artifact name binds the run ID and attempt, retention is seven days, and missing all targeted files is an error. It does not upload the fetched Git repository, source archives, model files or scanner reports. The job's existing 20-minute limit remains unchanged. The patch does not add a separate byte-size limiter to the unittest log.

The summary contains only schema/evidence kind, status, producer and evidence commit IDs, run identity, result counts, and explicit false model-execution/qualification flags. It does not serialize failure/error/skip detail strings, matched values or raw scanner output. The inert result tests verify that authored private sentinel strings do not enter the summary.

The retained log is the fixed fetch diagnostics plus normal output from the two already reviewed test modules. The reviewer inspected their logging/assertion paths: original source comparisons use counts, fixed messages, paths and digest identities; the live scanner streams and raw reports are captured privately by `secrets_scan`, not printed. The scanner report stays in a private temporary directory. Synthetic merge/refusal cases use invented checksums, not production matches. Standard unittest failure tracebacks remain possible, so this acceptance is specific to the selected unchanged modules; the workflow is not a general-purpose redactor for arbitrary future test output.

If preparation fails before a summary exists, that failure is not represented as a successful zero-test result. The job remains failed, and the log may be the only retained diagnostic. Hosted receiving must distinguish that case from a completed 23-test success.

## Independent validation

Executed from the reviewed worktree:

```text
env PYTHONPATH=scripts:tests \
  /workspace/scratch/68392748755f/repository-standards/.venv/bin/python -B \
  -m unittest test_privacy_prompt_source_workflow -v
```

Result: **nine tests passed in 0.541 seconds, without skips**. They include actual shell syntax checks, quoted paths containing spaces, refusal of an existing source directory, fetch failure with no fallback, exact source/runtime/module bindings, execution of the inline summary gate with inert outcomes, and the fixed artifact selection.

`git diff --check` passed. Both changed-file SHA-256 identities are recorded above. All 18 previously reviewed paths remain exact. The prior independently reviewed 23-test actual-source/scanner replay remains historical evidence for those unchanged tests and controls; this follow-up did not relabel that earlier local replay as a new hosted result.

## Remaining receiving gate

Run the changed workflow on the final exact published producer source and retain its original log and summary before expiry. The resulting receipt must show the correct producer/run/evidence pins, 23 tests, zero failures/errors/skips and a successful job. If either immutable public commit is no longer fetchable, the intended outcome is a blocking failure; this review does not authorize another source or a skip.

The two-file review does not confer merge authority, weaken any protection or establish model/task quality. Parent/consumer protected receiving and any required full producer checks remain the integrator's existing gates.
