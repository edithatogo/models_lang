# Original greedy run 52737469376: verified failure diagnosis

## Result

The original run remains **failed**. Its seventh attempted arm, ordinal `006`, returned a completion response but failed the required cleanup resource observation. The reader found the server descendant in zombie state with **two task entries** and no process-level `VmRSS`. The original code deliberately rejects that combination as ambiguous. The saved diagnostic does not contain the individual task identities, states, RSS fields or child lists, so this review cannot determine whether both tasks were retired or whether a live task still required memory accounting.

The original receipts retain **6 completed arms, 1 failed arm and 57 unattempted arms** out of 64 scheduled arms. Seven original completion responses were received. The failed arm is not promoted to completed. No native model, benchmark, receipt scorer, receipt finalizer or source-modified replay was executed during this review. No repository files were edited.

## Run and source binding

| Item | Verified or retained identity |
|---|---|
| Run | [52737469376](https://github.com/edithatogo/models_lang/actions/runs/52737469376) |
| Job | `163222395001` |
| Source | `8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2` |
| Runtime revision recorded by the original receipt | `08c00f2becc85024ef5cb4d705e402bf9a65b0a0` |
| Runtime release recorded by the original receipt | `b13358` |
| Native condition SHA-256 | `25cedcee77c622b842b7fa0d0cedef446d21615944f48d668323b50921762dd1` |
| Frozen plan canonical SHA-256 | `8b4fa57ba915c33a38573e24de362a4e5304b37c0fce9d8a2f5ae6f49be71409` |
| Original evidence-manifest SHA-256 | `cc247fe2533fb1df22dba5b41ba1c77c625a7c5ad41e58423a8d056c07d83216` |
| Original failure | `ValueError: native resource observation unavailable` |
| Original admission / native qualification | `none` / `false` |

The eight collector source hashes in the original evidence manifest match the exact Git objects at the source revision above. The condition bytes and five canonically serialized frozen inputs also match that revision. Verification reads Git objects with `git show`; it does not depend on the current working tree or import current collector code. Runtime archive and executable verification statements are retained original observations; this review did not reacquire or execute those binary assets.

Sources: `originals/receipt.json`, `originals/runtime.json`, `originals/evidence-manifest.json`, `originals/plan.json`, `native-evidence-verification.json`.

## Original transport and file verification

The UTF-8 encoding of the connector response JSON's `content` field is byte-for-byte identical to the retained original job log.

| Input | Bytes | SHA-256 |
|---|---:|---|
| `greedy-52737469376-original-job-log.txt` | 678,980 | `1a70690e5f11bf6a7b6d9bb5ff9888a87bb1e1b0a2a1d0f493d5d656dd21e03f` |
| `greedy-job-log-response.json` | 682,924 | `bd80537211cd897885a0f89e8343fc38f6f7871b77823aea628539f7d64fa80f` |

Extraction follows the original `paired_decoder_load_condition.emit_evidence` format: strict base64 decoding, complete unique chunk indices, consistent per-file metadata, a 24,576-byte maximum chunk and verification of declared byte count and SHA-256 after concatenation. A UTF-8 diagnostic excerpt is accepted as a complete original file only when its declared non-truncated status, full byte count and SHA-256 all agree.

The exporter declared 140 paths. This review recovered and verified:

- All **115 JSON files**, totaling **447,555 bytes**, matching the exporter summary.
- **24 complete diagnostic logs**, whose UTF-8 excerpt bytes exactly match their full-file size and hash.
- One explicitly partial diagnostic: `runtime-help.log`, whose full original size is **64,511 bytes** and declared SHA-256 is `a04e5e2da8e076512aa4ee57783906721d977527a80fce8388cb4915f13a53ac`. Only its exported excerpt is available, in `excerpts/runtime-help.log.excerpt.txt`. No full replacement was constructed.

All 135 entries in the original native evidence manifest agree with the exporter identities; **134** of those entries have complete original bytes available. The five remaining exported files are the final evidence manifest, root receipt, summary and two portable receipts. Both portable receipt byte identities verify, as do **56 stored response-body encodings**, including repeated representations of the same original responses in journals, worker observations and ledger records. This count does not represent 56 completion requests.

For each of the seven attempted arms, the retained completion response matches across its transcript, worker observation and terminal ledger record. Task-finished record hashes and resource-acknowledgment hashes verify. The failed seventh arm's worker record says completed, while its terminal ledger record correctly preserves the parent's failed status and reason; its response bytes remain identical.

Sources: `export-verification-manifest.json`, `native-evidence-verification.json`, `verify_log_exports.py`, `verify_native_evidence.py`; original exporter at [paired_decoder_load_condition.py](https://github.com/edithatogo/models_lang/blob/8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2/training/decision_models/paired_decoder_load_condition.py).

## Failure sequence supported by original evidence

The failed slot is `dflash2:missing_value:0`, accelerated, ordinal `006`. The original worker completed its single `/completion` transaction and published `task-finished.json`. The supervisor then measured the still-existing worker/server process tree, verified the terminal resource limits and published `resource-ack.json`.

That terminal sample recorded **2,537,996,288 bytes RSS** and **14,563,840,000 bytes available memory**, both within the frozen 8-GiB maximum sampled RSS and 2-GiB minimum available-memory bounds. The original supervision contains 20 successful resource samples. These are sampled observations, not a continuous trace or a measured true memory peak.

During the subsequent cleanup sample, the resource reader retained available memory of **15,552,749,568 bytes**, but could not return RSS. Its bounded diagnostic records:

```json
{
  "phase": "cleanup",
  "kind": "invalid_resource_tuple",
  "rss_bytes": null,
  "available_bytes": 15552749568,
  "pid": 2728,
  "pid_role": "descendant",
  "state": "Z",
  "state_fields": 1,
  "rss_fields": 0,
  "task_count": 2,
  "child_count": null,
  "reader_stage": "retired_tasks_validation",
  "reason": "retired_tasks_ambiguous"
}
```

This is a sanitized projection of `originals/arms/006/supervision.json`, not an additional observation. PID 2728 matches the server PID in the original worker observation.

The exact source establishes the rejection path:

1. `liquid_cpu_isolation._process_tree_rss` permits a zombie/dead descendant without `VmRSS` only when its task list is exactly the singleton leader path and that task's child list is empty. The observed list length of two fails before any child-list check. `child_count: null` therefore means **unobserved**, not zero.
2. `paired_decoder_native_condition.sample_cleanup_resources` retains observed headroom but converts that reader exception into unavailable RSS, preserving the reader diagnostic.
3. `supervise_native_arm` receives `(None, 15552749568)`. The ordinary resource-bound branch is not triggered; RSS is missing. Its cleanup-exit exception requires a positively observed worker exit at that point. The recorded failure and null `cleanup_exit_observation`, together with this exact branch, establish that the exception was not available.
4. The supervisor preserves `ValueError: native resource observation unavailable` as `parent_failure`. The worker subsequently exits with code 0; server cleanup, owned-process cleanup and the required rest all confirm. Those later observations do not erase the earlier mandatory observation failure. The terminal ledger and root receipt therefore remain failed.

Sources: `originals/arms/006/supervision.json`, `resource-ack.json`, `task-finished.json`, `worker-result.json` and `originals/ledger/006.result.json`; exact source functions in [liquid_cpu_isolation.py](https://github.com/edithatogo/models_lang/blob/8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2/training/decision_models/liquid_cpu_isolation.py) and [paired_decoder_native_condition.py](https://github.com/edithatogo/models_lang/blob/8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2/training/decision_models/paired_decoder_native_condition.py). The intentional singleton requirement is already covered by `test_retired_child_requires_a_singleton_task_without_children` in the original [reader tests](https://github.com/edithatogo/models_lang/blob/8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2/training/tests/test_liquid_cpu_isolation.py).

## Minimal supported next correction

The smallest change justified directly by this run is to improve the **bounded diagnostic witness for the rejected retired descendant**. On this precise multi-task branch, retain sanitized task identities, each task's observed state and RSS-field validity, task child counts and whether the bounded task enumeration remained stable. Preserve read errors and bound overruns explicitly. Keep the original rejection and all current resource/cleanup gates.

A subsequent behavior-changing correction could validate retirement using all remaining tasks, but it would need a separately reviewed acceptance rule and tests. Any such rule must establish that every relevant task is retired, lacks an address space under the verified process semantics, has no remaining children and belongs to the observed process. A live task would require valid RSS accounting; a missing, unreadable, malformed, changing or ambiguous observation must remain a failure unless the existing positive worker-exit proof applies. A task-count bound must fail closed. Worker liveness, headroom, terminal acknowledgment, cleanup and rest must remain independently required.

The original evidence cannot establish that this future rule would have accepted ordinal 006, because the required per-task observations were not exported. Do not replace the ambiguity with zero RSS, discard it because a response was received, skip cleanup samples or infer a hardware capacity failure. The observed stop is an unavailable resource observation, with no recorded memory-bound breach.

## Scope of the original partial results

The original hosted summary reports three completed DFlash2 pairs with matching output-token and stop-type evidence. One completed pair, `chronology`, is marked incorrect in both arms by the original synthetic canary scorer. These are retained original summary fields; no local rescoring was performed. Every DSpark arm is unattempted. The greedy fidelity canary is incomplete, and neither native qualification nor independent task qualification is established.

This review supplies exact-byte recovery, declared-identity verification and a source-supported failure diagnosis. It cannot supply the absent full runtime-help log, the unrecorded per-task cleanup state or new native outcomes.

## Reproduce the verification

Run from any working directory while the two original input files remain in the parent evidence directory and the source Git objects remain available:

```sh
python -B /workspace/scratch/b7eff86470da/evidence/greedy-52737469376-review/verify_log_exports.py
python -B /workspace/scratch/b7eff86470da/evidence/greedy-52737469376-review/verify_native_evidence.py
```

Both commands verify and retain evidence only. Existing retained files must be byte-identical; neither command overwrites a differing evidence file. They do not invoke a native runtime, benchmark, scorer or collector finalizer.
