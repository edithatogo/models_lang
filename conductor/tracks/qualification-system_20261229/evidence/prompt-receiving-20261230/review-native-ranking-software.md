# Independent software review — Qwen prompt ranking stage

## Disposition

**Final bounded review: R1 and R2 are closed; no open blocking software finding remains within this scope.** This report covers functional source contracts and inert verification. It does not authorize execution or establish model quality, relevance calibration, operational eligibility or production admission.

The initial ranking candidate was `e45563fb471002ea76d1a58b6ee84d1fafa0c2ea90c726b6be61ecb424554877`. R1 was repaired at `eb3dd91dab989952704cd5a31e4d043948a3f48c38ad526af471d17e93ee0f99`; the final reviewed ranking source is `c6450cd2f47f9f4dbc7b9683408b6a5b235a8322be8468844ae5a2949be1a34d`. The corresponding narrow Liquid receiving repair is `ac099ad772f848c87381b487bd7e26da676c40efa704ce3203acb5c9bdc947a9`. Both keep execution disabled.

## Scope and methods

Read-only review of these Models Lang paths, based on the working candidate over HEAD `a26e1ec6d61d8f49b2dc889fc5777edf56ee8cc8`:

- `training/prompt_ranking_stage.py`
- `training/tests/test_prompt_ranking_stage.py`
- `.github/workflows/prompt-ranking-stage.yml`
- `docs/prompt-ranking-stage.md`
- The ranking additions to `training/decision_models/liquid_cpu_isolation.py` and its tests.

The review also inspected the reused `d03_wave.rankings` path, its collector and native-logit verifier, and the immutable consumer canary, asset and native-runtime implementation. A narrowly requested comparison subsequently examined the same token/artifact completeness boundary in the new Liquid prompt stage. It did not reopen historical D03 execution or change its contract.

No source, registry, benchmark or original evidence was edited by the reviewer. No model weights were acquired, loaded or executed. No actual saved native responses, real lexical baseline, annotations or benchmark labels were scored or aggregated. Tests used authored toy rows, temporary dummy artifacts and exact input-plan construction. The exact consumer construction imported only the existing non-inference compiler and validation paths.

## Findings

### R1 — P2: accepted score text could invent an ordering absent from native float32 output — closed

**Paths:** `training/prompt_ranking_stage.py`, especially receiving before `Decimal` conversion; the historical `training/decision_models/d03_wave.py::verify_logits` was inspected but not modified.

The old receiving path accepted the two authored examples `yes_logit="2.0", no_logit="1.0", score="1.0"` and the same logits with `score="1.00000000000000000001"`. The frozen verifier converted the strings to Python floats, so both passed its native difference check. The new evaluator then converted the original strings to `Decimal`, which made the second score strictly larger. That was inconsistent with the declared native float32 tie semantics. The actual frozen producer emits canonical `repr(float32.item())` strings, so the defect concerned the receiving contract rather than the owned producer's ordinary emission.

The statistical reviewer reported this issue first. This review independently confirmed it with authored numeric strings. The new-stage-only `verify_native_logits` retains the historical verifier, then round-trips each of the three fields through float32 and requires its original string to equal the canonical `repr` result. Overflow is converted into the intended `ValueError` contract. Receiving invokes this before any decimal ranking.

Independent recheck passed all eight noncanonical receiver cases, including overprecision in each field, non-float32 values, cancelling oversized logits and alternate decimal spellings. The tests also confirm that fractional, subnormal, maximum finite and signed-zero native spellings remain accepted without mutation. Equal canonical scores preserve frozen order, expose a tie and have no unique-winner claim. The historical verifier, producer and Liquid stage were unchanged by R1.

### R2 — P2: an incomplete native evidence bundle could still be accepted — closed in both new stages

**Ranking paths:** `training/prompt_ranking_stage.py::received`, `verify_manifest`, and the positive receiving fixture in `training/tests/test_prompt_ranking_stage.py`.

The frozen native tokenizer emits seven retained fields per pair: `number`, `input_tokens`, `prefix_tokens`, `body_tokens`, `suffix_tokens`, `encoding_digest` and `prompt_digest`. The original positive receiver fixture contained only `number`, `input_tokens` and `prompt_digest` and was accepted. Thus the receiver did not require the token-vector digest or the segment counts whose sum should equal the complete-token observation.

The original manifest verifier checked every supplied file and required exact agreement between that supplied inventory and the directory. It did not require the retained preparation artifacts. An authored positive fixture containing only `receipt.json`, `plan.json`, `supervision.json` and `tokenization.json` was accepted by receiving and by a complete hash manifest, despite lacking `install-report.json` and `assets.json`.

The reviewer reproduced this by wrapping the existing one-pair inert fixture; no real cohort values or runtime were used. The normal producer already writes all the omitted fields and files. The defect allowed a truncated evidence package to be reported as validated rather than retained as invalid.

**Implemented ranking repair:** receiving now requires the exact seven-field token record, exact integer counts excluding booleans, positive segment counts with a consistent total no greater than 2,048, the original prompt digest and a lowercase 64-hex recorded token-vector digest. The manifest requires all six original artifacts. Optional hashed diagnostics remain permitted. Independent inert regressions remove every token field and every required file; they also check booleans, floats, zero/negative counts, wrong indices, inconsistent sums, oversized totals, unexpected retained token arrays and malformed digests. They all refuse without changing the original fixture bytes. This does not re-tokenize, reconstruct missing token vectors, change historical emission or alter plan hashes.

**Liquid comparison requested by the parent:** the new Liquid stage at source `77e1e805b592aa8340c4257cd744aee48a8b6163ba6e6419946fe08edaa9a17e` had the same supplied-inventory weakness. Successful production always creates `assets.json`, `metadata.json` and `server.log`, but receiving did not require them. Its token check accepted per-question names without the emitted `prompt_sha256`, `token_vector_sha256` and `token_count`, and did not validate the tokenization envelope's fixed identity fields. The subsequent native response normalizer checks the complete raw usage count but does not validate those omitted bindings.

**Implemented Liquid repair:** the manifest requires those three originals plus receipt, plan, supervision and tokenization. Existing per-response original-byte binding remains in place. Receiving directly reuses the unchanged historical `models_lang_decisions.liquid_admission._tokenization` with explicit planned request/answer counts and the pinned template, then requires the exact renderer-source digest. This applies the established envelope identity, typed flags and label IDs, ordered prompt/vector digests, positive question counts, complete-token sums and repeated-request consistency rules. Independent tests reject missing/inconsistent fields and required-file omissions without rewriting token or raw-response bytes. The existing admission suite passed along with both new stages.

**Independent scope proof:** reversing only Liquid's added import and the two receiving changes in memory reproduced the exact prior whole-file SHA `77e1e805...`. Reversing only Qwen's two R2 receiving changes reproduced exact R1 SHA `eb3dd91d...`. No source file was written by these comparisons. This verifies that R2 left HTTP handling, metric code, input selection, worker execution, source pins, plan hashes and execution flags byte-identical. Historical runtime, renderer and admission-helper files also remain byte-identical to HEAD. The earlier Liquid review is preserved, with a separate `review-native-stage-receiving-recheck.md` recording this superseding narrow source review.

## Source, input and native-result contracts checked

The controller requires clean producer and consumer checkouts, including untracked files. It pins the consumer commit `61739374c9e1ff8c5493fb5f4c3e940d99a755e8` and tree `9ac7e1a36d879abbcfadfaf0abfc1ad584210d43`. Imported consumer modules must resolve to that checkout's scripts directory. The worker rechecks source identity and reconstructs the frozen plan before touching inference. It compares that plan and the initial record inventory with its durable reservation; it does not rebind a plan hash to whatever it receives at runtime.

The source input file is bound at `b8706e06d9f573cf60af30e1c20428888cc63440993e72ca051467dc22a4b9e9`. The exact input compiler produced 32 pairs across eight development families for each arm, with matching query/candidate pair hashes. Only the registered R00/R02 instruction changes. The two static plan identities are:

| Arm | Plan SHA-256 |
| --- | --- |
| R00 | `d34f9a5a807d5e47217cbcad3bfeea61403a64e852590b5776fecac782f81636` |
| R02 | `6a994c9ebba5a94305034e9799e76a690f6d67b620fe3f7a026c76cc66ac5796` |

The receiving path checks source, context, arm, condition, plan, original row identities, model revision, runtime package/lock identities, expected verified asset inventory, complete native records, prompt digests and timing before contributing scores. R1 adds the canonical native numeric-text boundary. R2 requires the complete recorded token declarations and mandatory original files described above. The recorded token-vector digest is checked for presence and format; this is not an independent rehash of an unavailable vector or a new claim to authenticate the native execution.

The native implementation remains the existing Qwen3 reranker path. Its model and tokenizer loads are local-only with remote code disabled; model weights are safetensors on CPU float32. It validates the selected model interface, installed packages, three model threads and the fixed scoring tokens. Tokenization separately encodes prefix, body and suffix without truncation and refuses a complete sequence over 2,048 tokens. The actual producer serializes the final-position yes logit, no logit and their float32 difference without probability conversion.

The consumer `issue_reranker_canary.py`, `issue_reranker_native.py` and `issue_reranker_assets.py` files are byte-identical between the historical consumer `6df7e32428b66b90773524cce719e18b259fc566` and the candidate pin. This was checked with an exact Git diff. No new model, provider, model permission or dependency is introduced by the stage.

## Ownership, resource bounds and workflow behavior

The supervisor recognizes only `ranking-stage-r00-<positive run id>` and `ranking-stage-r02-<positive run id>` for the new worker module. Invalid reserved names fail closed. The new branch receives the same fixed private-network, empty-environment, read-only-assets and process-containment treatment as the existing bounded wave worker. It does not accept a caller-supplied arbitrary module.

The reviewed service contract retains a 6 GiB memory ceiling, zero swap, three-CPU quota, three model threads, 128-task cap and the existing absolute worker/cleanup allowance. The controller's native load, per-forward and aggregate scoring limits are 120, 60 and 480 seconds. Kernel readback, contained-process observations, terminal memory evidence and owned cleanup remain conditions of a passed supervision receipt. Creation failure, timeout, diagnostic failure and disappearance paths are covered by the existing inert supervisor suite. This review did not run systemd services or demonstrate actual model fit or timing on a hosted runner.

Independent pure-command comparisons confirmed exact equality of all six historical dispatch command lists against the historical source. The four Liquid-stage command lists were compared against the previously reviewed Liquid-only supervisor source. The fixed hash regression covers all ten forms. Historical wave/canary/renderer source bytes and historical plan hashes remain unchanged.

The workflow uses read-only repository permission and immutable action pins. Inventory performs input construction and inert tests; it does not run inference or cohort scoring. `EXECUTION_ENABLED` remains false, so its native and evaluation jobs remain held. If a future reviewed source enables the condition, both native collection and evaluation also require explicit manual input, the exact public repository and ID, `refs/heads/main`, a standard hosted Linux x64 runner and attempt one. There is no scheduled execution, paid fallback, automatic retry or authority to mutate issues.

The two ranking arms have `max-parallel: 2` and a 22-minute job ceiling. The separate preparation bounds are 240 seconds for the existing hash-locked runtime installation and 180 seconds for fixed asset acquisition; these do not extend the native worker's limits. The original installation report is copied as bytes before verification, and failed installation reports have a separate artifact upload when they exist. Per-arm artifacts and the evaluation report have seven-day retention. Receiving must preserve originals before expiry.

## Label, partition and missing-result behavior

The compiler selects development families before reading their query/candidate content and does not load reference labels. Calibration and holdout content is not used to select pairs. Evaluation separately binds the adjudicated manifest digest `ddeb1a47b85a35b6286c264976bbb89294b4205c6f10c4630affeb3774d0f813`, selects only the expected development ranking cases and checks source-family identity, exact query/candidate text and order, complete candidate coverage and binary integer references excluding booleans.

A missing arm retains 32 missing planned candidates. A present but unverified or terminally failed arm contributes 32 invalid candidates and no accepted scores. Partial original artifacts remain available; they do not become complete observations. Toy tests preserve unavailable pool metrics where a candidate is missing, separate no-match controls, disclose ties and distinguish observed-only summaries from the explicitly named all-planned failure-as-zero estimand and unknown-quality bounds.

Statistical design review is separate. This software review does not infer ranking quality from implementation correctness, treat AI adjudication as human-validated truth, or claim that fixed candidate pools measure retrieval recall. All operational, task-admission, write, merge, policy, promotion, paid-fallback, calibrated-relevance and duplicate-suggestion authority remains false.

## Independent final checks

1. Final combined inert suites: **85 tests, 82 passed, three explicitly skipped exact-consumer integrations**, in 0.605 seconds:

   `PYTHONPATH=src .venv/bin/python -B -m unittest training.tests.test_prompt_ranking_stage training.tests.test_prompt_qualification_stage training.tests.test_liquid_cpu_isolation training.tests.test_d03_wave tests.test_liquid_admission -v`

   Full independent output: `/workspace/scratch/68392748755f/review-native-ranking-inert-tests.log`, SHA-256 `a19a2b6428539a983de8712f2d1b50e55250585afba06e3619c3b0618be8cefe`. The earlier 67-test R1 run also passed; the final total additionally covers the new manifest regression and the existing Liquid admission helper suite.

2. Both new-stage exact-consumer construction tests were run separately against a temporary archive of the exact pinned consumer, with no source edits: **two tests passed**, 0.298 seconds. The two Qwen and four Liquid static plan hashes, complete input inventories and paired-body/single-factor invariants reproduced. The third skipped integration is the separately reviewed historical wave condition; it is not represented as a new test pass here.

3. Authored manifest probes and the final tests reject malformed/list/empty inventories, malformed digests, unsafe names, changed bytes, unlisted files, missing files, symbolic links and omission of each mandatory original. Complete required inventories with additional hashed diagnostics are accepted unchanged.

4. Exact historical worker command comparisons, the fixed command-hash tests and consumer runtime-source comparison passed. The receiving-only whole-source comparisons described above passed. `git diff --check` passed on the final inspected working tree.

5. Both repaired stage modules imported with Unix `resource` deliberately unavailable; only the admitted Linux worker needs that module. The ranking workflow parsed with the installed YAML parser, with the fixed two-arm matrix, parallelism and timeout confirmed. No service, native runtime or model was invoked by these checks.

## Final reviewed file identities

| Models Lang path | SHA-256 |
| --- | --- |
| `training/prompt_ranking_stage.py` | `c6450cd2f47f9f4dbc7b9683408b6a5b235a8322be8468844ae5a2949be1a34d` |
| `training/tests/test_prompt_ranking_stage.py` | `dfc4f83cce832b712f22a01b1835841c8dff5b50d14ef8d11fa761f266e77fa2` |
| `.github/workflows/prompt-ranking-stage.yml` | `9c6b53688408452fec262b3cef72013f033b0f970a42af2c2cb04e41c4092dce` |
| `docs/prompt-ranking-stage.md` | `45faeb3f5d1efc2524525c8087669c1043bccfdb4cfa438c61678da62a019d85` |
| `training/decision_models/liquid_cpu_isolation.py` | `30581116249c02f8cb160cbb3e568e7569df097611abdd0878c271b1092566e1` |
| `training/tests/test_liquid_cpu_isolation.py` | `0204fbe6426795934d4450d0b4d075214bffee8caf70b7c90294c442e66bee3a` |
| `training/prompt_qualification_stage.py` | `ac099ad772f848c87381b487bd7e26da676c40efa704ce3203acb5c9bdc947a9` |
| `src/models_lang_decisions/liquid_admission.py` — unchanged historical helper | `29122199f0d175bad1309762a808aa76e79db9e84975210331d7795a3b0bd641` |

## Remaining gates and limits

Both identified findings are closed for the exact file identities above. Preserve the earlier Liquid review and the separate superseding receiving-boundary record; do not silently replace the earlier retained source identity with the new one.

The candidate consumer pin is not a protected receiving receipt. Exact protected consumer revision/tree binding, plan reproduction on that received source, final affected/full producer checks, protected producer receiving and hosted validation remain integration gates. Any source change after this review requires the relevant bounded recheck. Execution remains false until the authorized integration workflow deliberately changes that state.

No real runtime observation or model-quality result is implied by the inert tests. The review verifies source contracts and refusal behavior within the stated scope; it does not validate elapsed-time, memory, token or cost observations from an actual new ranking run.
