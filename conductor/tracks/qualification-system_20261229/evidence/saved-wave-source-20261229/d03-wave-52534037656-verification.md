# Fresh D03 wave native evidence verification

## Outcome

Run [52534037656](https://github.com/edithatogo/models_lang/actions/runs/52534037656), first attempt, completed with **failure** on exact received source `13bf4bf3c01f5048d6af091e31e5ce62c699196a`. Inventory succeeded. The base job passed; the rubric and combined pairs/rank jobs failed. Within the combined job, the Liquid pairs worker passed and Qwen rank supervision failed.

All three original archives and all 28 original members are preserved byte-for-byte beneath `evidence/d03-wave-52534037656`. GitHub API artifact IDs, lengths, digests, run/repository/source bindings, ZIP inventories and every extracted member were checked. No native rerun, guard edit, model download, retokenization or task scoring was performed here. Earlier Liquid/Qwen canaries and the distinct original D03 evaluation are unchanged.

| Archive | Artifact ID | Bytes | Members | Original ZIP SHA256 |
|---|---:|---:|---:|---|
| base | 18151687470 | 40513 | 8 | `c3ad920e81d0dcf21583db224f07fe571f2252e82c06e1140979ea3e79c720a5` |
| rubric | 18151587972 | 44878 | 7 | `dba8635840ebd5439c5bdb04ac581b0b1cefd103a77f506f76e72474c3f86033` |
| pairs | 18152132270 | 85982 | 13 | `5a1a72e8a161050dffc247edc3b2610da2a2e86983a9a14436d82f6005fa36c5` |

The proposed additive profile is `agent-reports/d03-wave-52534037656-profile.json`, SHA256 `f651eacf1aa278e4f9a1f8da0b20c2582fa92a0fa71306df859948c9bb4c6457`. It has not been inserted into the frozen bridge. Its exact member lists preserve the absence of final manifests in both failed parts. Original profile/run 52524294766 remains separate.

## Observed execution accounting and resources

| Part | Planned / raw validated slots | Original worker / supervisor | Inference seconds | Sampled peak process-tree RSS bytes | Observed cgroup peak bytes | Terminal evidence |
|---|---:|---|---:|---:|---:|---|
| base | 20 / 20 | completed / passed | 211.179905501 | 1,454,108,672 | 1,425,854,464 | Verified |
| rubric | 20 / 20 | reserved, phase native / failed | 127.045935448 | 1,249,931,264 | 1,218,150,400 | Missing; failure retained |
| pairs | 64 / 64 | completed / passed | 76.893548183 | 1,225,592,832 | 1,193,644,032 | Verified |
| rank | 256 / 256 | completed / failed | 220.871485387 | 3,795,943,424 | 2,774,728,704 | Required transition failed |

All **360 planned slots** and all original row statuses are retained. Only the 84 base/pairs slots belong to parts with verified successful terminal evidence; the rubric/rank raw outputs are diagnostic. These are execution-accounting counts, not task accuracy, independent sample sizes or a ranking-benefit estimate. Cleanup was confirmed for all four parts. Process-tree RSS remains a sampled measure that may double-count shared pages and miss between-sample peaks; no per-case peak is inferred.

The evidence binds LiquidAI/d1-2B-GGUF revision `4a181094d1b6addfaa3a0956f78e7ab2aa406a0c`, original weight SHA256 `ba3f4f437746636dfd51e3b68d5a7858b56de44b54299a189f91c246db0a08ea`, to the pinned llama.cpp b11960 runtime/source/archive/executable observations. Qwen/Qwen3-Reranker-0.6B remains revision `e61197ed45024b0ed8a2d74b80b4d909f1255473`, model.safetensors 1,191,588,280 bytes / SHA256 `27cd75a405b9c1b46b59abfd88aaa209e6fed2a1972cde9b70e7659537c5e65b`, with Python 3.12.16, torch 2.13.0+cpu, transformers 5.25.0, float32/sdpa, three threads and the original package lock. These are original native byte/runtime observations crosschecked against the frozen earlier condition, not a new local asset verification.

All row request/pair identities and tokenization records match the original frozen plan at consumer `6df7e32428b66b90773524cce719e18b259fc566`. The Liquid tokenization timing observations differ between executions and are preserved as measurements, not treated as identity fields. The new Qwen decision-receipt digest matches the new Liquid pairs receipt. Full verification and raw hardware/runtime/resource fields are in `receipt-verification.json`, SHA256 `ac8e7c0f3642afc2f495fa8efed78933806fb2204d5d2d031bd6b00af8017d36`; the source-only verifier is `agent-reports/verify-fresh-d03-receipts.py`.

## Failure evidence and limits of diagnosis

### Rubric

Original supervision records `supervision_observation_failed:ValueError`, observation stage `rss`, failure monotonic time 314.474235781. Its transition is ineligible with `terminal_memory_missing`; no transition polls were performed. The latest receipt has all 20 raw rows, but remains `reserved` / `native` and lacks `server_cleanup`, `worker_terminal_memory` and a final manifest. The server log ends with a cleanup-before-exit message; the original worker log is empty. Cleanup was later confirmed in 0.269348325 seconds, without forced kill.

Source-bound call tracing identifies `_process_tree_rss` in `liquid_cpu_isolation.py` as the reader: the monitor records only the exception type at its RSS-read catch before invoking the terminal-transition guard. The precise internal guard/message, affected proc entry and process/thread state were not retained. No exact inner guard or Linux process-state cause can therefore be established from these logs. The source writes the final inference clock before server cleanup, then writes worker completion only with the terminal-memory witness. Complete row output alone does not establish that finalization completed.

### Qwen rank

The worker saved 256 raw rows and a completed worker receipt. Resource readback then became incomplete while PID 2858 was still present. The terminal-transition receipt records `terminal_transition_worker_still_present`, ineligible, with zero transition polls. This identifies the explicit `_require_vanished_pid` guard called before transition eligibility in the received source; the failed readback also retained `cgroup_events.populated=1`. No successful terminal manager exit was admitted. Later cleanup was confirmed in 0.268072215 seconds and does not repair the original failure.

The received isolation source SHA256 is `256fafcbf7b5023da877f6b89f6b93e6a69825540a017c92aaaa82f3c35fb59f`; it was checked against the actual Git object at 13bf4bf…. Source/log analysis is separate from the other agent's independent diagnosis. No guard change or extra execution was attempted.

## Receiving and scientific boundaries

The proposed profile preserves both failed parts and the complete denominator. The frozen bridge's current Liquid identity routine requires `server_cleanup` before its execution-failure branch. By source inspection, this rubric receipt would therefore be classified as structurally invalid by that bridge, while its original supervision failure remains in the preserved resources and files. This is a receiving-classification detail to review; this report continues to state the actual native failure and does not upgrade it. Qwen's complete worker identity reaches the original failed-execution branch.

No quality metrics, Brier values, prompt comparisons, conditional-reranking effects or confidence intervals were computed locally. Hosted consumer analysis must use its actually received evaluator pin and preserve the original wrapper/imports. Failed rank observations cannot establish ranking benefit. All examples remain authored development evidence; independent labels, frozen independent holdout, task qualification and deployment approval remain separate acceptance requirements.


## Subsequent source-only classification correction

The receiving-classification detail identified above was corrected after this original evidence verification. The bridge now checks Liquid server cleanup only for successful-execution admission, while keeping all model/runtime/asset/source/request/token checks before classifying a failed part. Authored 20-row interrupted and claimed-success regressions passed; no actual saved-wave preparation was executed locally. See `d03-wave-failure-classification-handoff.md` for the exact source/test patch and hashes. Original native outcomes and evidence remain unchanged; independent delta review and hosted receiving remain required.
