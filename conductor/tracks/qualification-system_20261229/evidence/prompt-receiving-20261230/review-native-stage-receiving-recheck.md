# Independent Liquid prompt-stage receiving recheck

## Disposition and relationship to the original review

**The narrow receiving-completeness finding is closed. No open blocking software finding remains within this recheck scope.** The final new-stage source is `ac099ad772f848c87381b487bd7e26da676c40efa704ce3203acb5c9bdc947a9`; execution remains false. This recheck grants no execution, model-quality or operational authority.

This is an additive review record. It preserves and qualifies the earlier `/workspace/scratch/68392748755f/review-native-stage-software.md`, SHA-256 `d9a2f619a77f2fc717b35a45f4d5046e6c37ccf5c23e7c8ee469c01a7e3649bc`, which covered the Liquid new-stage source `77e1e805b592aa8340c4257cd744aee48a8b6163ba6e6419946fe08edaa9a17e`. That earlier report and any retained copy were not edited by this reviewer. Its HTTP-byte preservation and portable-import findings remain closed. The present report records the additional receiving issue discovered while reviewing the separate Qwen stage.

## Finding L-R2 — P2: incomplete retained evidence could pass receiving — closed

The original new-stage `verify_manifest` validated the files listed by a supplied manifest and exact directory membership, but did not require the preparation receipts. A complete native collection always creates `assets.json`, `metadata.json` and `server.log`; their omission did not itself prevent receiver acceptance. Receipt, plan, supervision, tokenization and raw response files were otherwise read by receiving.

The token check required case/request identity, ordered question names and an overall count. It did not require the frozen producer's per-question `prompt_sha256`, `token_vector_sha256` or `token_count`, or its tokenization envelope identity fields. The response normalizer checks complete raw input usage and zero output usage, but does not validate these missing declarations. Thus it did not close the omitted token-binding checks.

This was established by inspection of the exact new receiver, its authored positive fixture and the unchanged `liquid_cpu_canary.count_prompt_tokens` / `normalize_native_response` functions. No actual native response or benchmark label was evaluated. The positive receiver fixture isolates response normalization with a mock; the source comparison establishes that the real normalizer does not check the omitted token metadata either.

The repaired receiver:

- Requires the original `receipt.json`, `plan.json`, `supervision.json`, `tokenization.json`, `assets.json`, `metadata.json` and `server.log` in the hashed manifest. Optional hashed diagnostics remain allowed. Existing raw-response filename, length, hash, HTTP status and completeness requirements remain unchanged.
- Reuses the unchanged historical `models_lang_decisions.liquid_admission._tokenization` with the exact planned request and answer counts and pinned template identity. It then requires the exact renderer-source digest.
- Applies the established runtime/model/template identity, typed tokenizer flags and label IDs, question order, prompt/vector digest shape, positive integer counts, complete-input sum and repeated-request consistency requirements before a response is accepted.
- Refuses omitted or inconsistent declarations without rewriting the token receipt or raw response. Missing token-vector preimages are not reconstructed or re-tokenized. These are recorded evidence checks, not a new assertion of independently authenticated native execution.

## Exact scope and preservation proof

The reviewer independently reversed only the added `liquid_admission` import and the two new receiving blocks **in memory**. The resulting complete source reproduced the prior whole-file SHA `77e1e805b592aa8340c4257cd744aee48a8b6163ba6e6419946fe08edaa9a17e`. No source file was written during this comparison.

This confirms that the change leaves metric functions, evaluation estimands, raw HTTP handling, server collection, input selection, source pins, all four frozen plan hashes and `EXECUTION_ENABLED = False` byte-identical. Exact Git comparisons also confirm that `d03_wave.py`, `liquid_cpu_canary.py`, `liquid_issue_canary.py`, `liquid_prompt_tokens.py` and `models_lang_decisions/liquid_admission.py` remain unchanged from Models HEAD `a26e1ec6d61d8f49b2dc889fc5777edf56ee8cc8`.

The shared supervisor has separately reviewed new-stage dispatch additions, but this receiving repair changes neither its command bytes nor its resource or cleanup contract. The fixed historical-command regression and the supervisor suite passed.

## Independent validation

The final combined inert run passed **85 tests: 82 passes and three explicit exact-consumer skips**, in 0.605 seconds:

```text
PYTHONPATH=src .venv/bin/python -B -m unittest \
  training.tests.test_prompt_ranking_stage \
  training.tests.test_prompt_qualification_stage \
  training.tests.test_liquid_cpu_isolation \
  training.tests.test_d03_wave \
  tests.test_liquid_admission -v
```

The Liquid and Qwen exact-consumer construction tests were then run separately against a temporary archive of consumer commit `61739374c9e1ff8c5493fb5f4c3e940d99a755e8`: **both passed**, 0.298 seconds. These construct and validate frozen plans without executing a model or scoring cohort values. The remaining skipped historical-wave integration was previously reviewed and is not counted as a new pass here.

The new Liquid refusal fixtures cover missing envelope fields, incorrect identity/digests, boolean substitutes for flags and counts, invalid question counts, count sums, reversed question order and inconsistent repeated requests. They preserve original token and raw-response bytes on refusal. The manifest fixture removes every required file, verifies rejection, restores the original bytes and confirms optional diagnostics remain permitted. Existing failed-headroom, HTTP error/partial-read preservation, raw-byte/content drift, source/resource mismatch and portable-import fixtures remain green.

Both repaired modules also imported with Unix `resource` deliberately unavailable. No worker, systemd service, native runtime, model acquisition or inference was invoked. `git diff --check` passed.

The independent test log is `/workspace/scratch/68392748755f/review-native-ranking-inert-tests.log`, SHA-256 `a19a2b6428539a983de8712f2d1b50e55250585afba06e3619c3b0618be8cefe`.

## Reviewed identities

| Models Lang path | SHA-256 |
| --- | --- |
| `training/prompt_qualification_stage.py` | `ac099ad772f848c87381b487bd7e26da676c40efa704ce3203acb5c9bdc947a9` |
| `training/tests/test_prompt_qualification_stage.py` | `18445a05dcc8e14cdea712e727ee7351961c2cfa60eafa7dfe525836cd3c5017` |
| `docs/prompt-qualification-stage.md` | `aff2b672be303574f03c8cfcc35d19c2e776b5996887aecc4fa1f4ffada08a9c` |
| `.github/workflows/prompt-qualification-stage.yml` — unchanged by this repair | `9c6a91f3d701a88a2acf2fb0f11a63f624103df73da71d1b17f4ae67b2215aff` |
| `src/models_lang_decisions/liquid_admission.py` — unchanged historical helper | `29122199f0d175bad1309762a808aa76e79db9e84975210331d7795a3b0bd641` |

## Remaining integration limits

This source supersedes the previous new-stage receiving implementation, so the integration record must bind this new source and retain the earlier receipt rather than relabeling its old test result. Exact protected consumer receiving, final source pins, affected/full producer validation, protected producer receiving and hosted execution evidence remain separate gates. Any later source change requires its relevant recheck.

This review does not establish actual memory fit, latency, CPU consumption, billing, native probabilities or classification quality. It makes no calibration, held-out evaluation, promotion, policy or operational-admission claim. All existing model permissions, zero-spend conditions and authority holds remain in force.
