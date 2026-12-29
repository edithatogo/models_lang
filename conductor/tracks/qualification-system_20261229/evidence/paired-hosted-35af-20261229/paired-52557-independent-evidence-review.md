# Independent review: paired hosted receipts and registry append

## Disposition

**No unresolved substantive finding in the reviewed receiving scope.** The two original hosted runs, log exports, reconstructed files, derived byte-verification receipts, root's transport packages, five functional-only registry additions and generated dashboard are consistent with the retained evidence. The candidate is suitable for ordinary source/evidence receiving with the limitations below. This is not an approval of task qualification, routine model use, another execution attempt or deployment.

Reviewer: `/root/consumer_d03`, independently reviewing the original evidence and the additions authored by `/root/runtime_reconciliation` and `/root`. The review did not modify their files. The fixed, independently reviewed byte-transport decoder was reused after verifying its exact source hash; it was not replaced by another exporter. Prior involvement in consumer evaluation and Liquid supervision does not make this an independent review of those earlier algorithms. This disposition covers these paired receipts, their byte bindings and the new registry projection.

No model, native finalizer, native report generator, saved-response scorer, performance aggregation or bootstrap routine ran locally. Local operations were byte decoding, hashing, original field comparisons, status/slot accounting, registry validation and deterministic selection checks.

## Actual hosted identities

Both runs used source `35af8227bc62824fd2170e3965dbfaaa98e7fe7c`, tree `fcacd23ef826515fd994f9ad6a1e571b9b0a322f`, `workflow_dispatch`, attempt 1 and actor `edithatogo`. Independent connector reads confirmed the run identities, latest job outcomes and empty artifact inventories. These workflows exported through their job logs; the local ZIP files described below are receiving transport bundles, not original GitHub Actions artifact ZIPs.

| Run | Native job | Hosted outcome | Original offline guard |
| --- | --- | --- | --- |
| [Vision load readiness 52557389537](https://github.com/edithatogo/models_lang/actions/runs/52557389537) | `162615511288` | success | 35 tests, `OK` |
| [Greedy paired decoding 52557531045](https://github.com/edithatogo/models_lang/actions/runs/52557531045) | `162616049314` | failure | 27 tests, `OK` |

The independently fetched connector log contents exactly match the preserved original UTF-8 bytes, including their BOM and timestamps. These are decoded connector responses; no claim is made to retain the original compressed HTTP response bodies.

| Log | Original bytes | SHA-256 |
| --- | ---: | --- |
| Vision native job | 346,208 | `5d7e32a5ed7064693ddf43baa581d2810b348e23457d30000cf8c77282ffe9be` |
| Greedy native job | 1,713,028 | `3d2aec117664a5dfbcf7fa6501499f88e1b60c657cf71389847d010eadea76e3` |

Source evidence: `paired-independent-run-metadata.json`, the two `paired-independent-job-…-connector.json` files, `paired-52557-independent-jobs-artifacts.json` and both original receiving directories under `evidence/`.

## Transport, manifest and original-byte verification

The reviewed helper `paired_job_log_receive.py` remains SHA-256 `99eaacc42266ac961fd64d9fbe9cf36333f28d6e3bea3e0c87a1f48b04dcebd6`. The handoff remains `4137e925fbb74b87b42b7c5221b6bb589bf652975ddc4c09e923a92006b1fd30`. The independent verifier imports only that standard-library transport helper; it does not import execution or scoring code.

| Check | Vision | Greedy |
| --- | ---: | ---: |
| Complete exporter files compared byte-for-byte | 45 | 339 |
| Original exporter declarations retained | 45 | 396 |
| Native manifest entries checked | 43 | 391 |
| Declared collector files checked against exact received Git blobs and SHA-256 | 22 | 8 |
| Original HTTP response byte witnesses rehashed | 6 | 184 |
| Resource observations checked as unchanged field copies | 3 | 23 |
| Full diagnostic files available | 14 | 0 |
| Diagnostic declarations with excerpts only | 0 | 57 |

Every complete exporter file matches the reconstruction on disk and its original manifest, including the separately exported top-level receipt/manifest files. Every declared collector source matches the original Git object in the received tree and the remote tree inventory. The response witnesses bind the original base64-decoded response bytes, their lengths and the appropriate original response/health digest. Original metadata, hardware, capacity, runtime, licence and resource projections match their input files. The two portable greedy receipts retain their original bytes.

For greedy diagnostics, full-file sizes and digests are retained as producer declarations, alongside their actual bounded excerpts. No complete diagnostic file was synthesized. That missing original diagnostic content remains a material diagnostic limitation.

Root's packages retain every file in their respective receiving directories without altering member bytes:

| Receiving transport | Members | ZIP bytes | SHA-256 |
| --- | ---: | ---: | --- |
| `paired-vision-52557389537-original-receiving.zip` | 55 | 327,520 | `f5cfc9154269d9ac95983987cc946c1254e0d9746275b7db73cc8b642fa5e1cb` |
| `paired-greedy-52557531045-original-receiving.zip` | 349 | 1,728,812 | `3bcc6b7154fedf343872d07c6ae77845732774c5d587642926b403768f05bd28` |

Their complete member sets, byte counts and SHA-256 identities match `transport-manifest.json` (`bd11773b1021e15a9b01e01860a4e454899532820fbadef20760ce251d5cadb6`). The separate receipt, rights and verification copies, helper and prior review also exactly match their originals. The transport manifest explicitly disclaims new execution, scoring and qualification admission.

The two original derived verification receipts are unchanged:

- Vision: `8909a48a2ed804ecc1344774c316c780320f45eba4b26d606810d3980dda4196`.
- Greedy: `f710cb919b654c6af6cc52a7bc89a855cc6ccb40c075d72ac524b59bd16e341d`.

## Scientific and operational interpretation

### Vision: three load-readiness observations

All three configured profiles—standard, DFlash2 and DSpark—completed readiness and cleanup. Their six retained HTTP steps comprise three `/health` and three `/props` requests. The original receipts record **zero image encoding and zero inference attempts**. Neither configured draft mode, successful model loading nor runtime properties establish draft activity, vision preprocessing correctness, decoding compatibility, sampled fidelity or downstream benefit.

The original target/projector revision is `LiquidAI/LFM3-VL-2B-GGUF@1add221a5ea6c047fcf1eaaf2d247939d7cf8849`; the DFlash2 revision is `029d22bdaef815fd6ec44e9a6b01521b947a1729`, and DSpark is `72de8b7c68c5d25a7e08ec09ffaf38033d5f8575`. Their exact asset, licence and metadata identities remain in the untouched originals. The rights scope remains `personal_noncommercial_synthetic_load_readiness`.

The following values are direct copies of the original hosted observations:

| Configured mode | Sampled process-tree RSS bytes | Minimum observed available bytes | Startup seconds | Elapsed seconds |
| --- | ---: | ---: | ---: | ---: |
| Standard | 2,593,685,504 | 13,862,801,408 | 0.770586403999971 | 2.9237296609999817 |
| DFlash2 | 3,068,932,096 | 13,690,740,736 | 1.0217256239999983 | 3.2690772830000014 |
| DSpark | 3,033,305,088 | 13,680,898,048 | 1.1132482219999815 | 3.482069175999982 |

These are single readiness observations with sampled memory, not measured true peaks or comparative inference benchmarks. Energy and temperature are unmeasured.

### Greedy: original failure and full denominator retained

All **64 frozen arm slots across 32 pairs** remain represented exactly once: 22 completed, one failed and 41 not attempted. DFlash2 has 11 complete pairs of 16; DSpark has zero of 16 because collection stopped before its scheduled arms. DSpark's lack of observations is recorded as blocked, not as measured model failure or zero-quality performance.

The hosted summary reports 11 matching token and stop-type pairs among the 11 complete DFlash2 pairs. These already-computed values were checked only as unchanged copies. This incomplete run does not meet the full repetition condition, establish statistical equivalence or support a general speedup or task-benefit claim. The 23rd returned completion is retained but excluded from admitted scores. Every failed and unattempted row retains null score/fidelity fields.

The failed accelerated slot is `dflash2:numeric_table:1`, ordinal 22. Its original supervision says `ValueError: native resource observation unavailable`, with phase `cleanup`, `invalid_resource_tuple`, `rss_bytes: null` and `available_bytes: 15056138240`. The reader diagnostic identifies `process_tree_rss`, `ValueError` and `proc_entry: unknown`. A prior valid terminal observation, child exit 0, cleanup and rest completion do not override this missing required later resource observation. The evidence does **not** identify the responsible PID, field, errno or a more precise root cause. The unchanged failure must remain failed while any separately reviewed diagnostic-only source work proceeds.

The text target remains `LiquidAI/LFM3-1.7B-GGUF@cd0c74c575b5c416f3011b5b4c298077f26ca8c2`, with DFlash2 `d061c25fbbc1c516a1e0ff077e0195bf860d2277` and DSpark `b97c93b75ee67b3dc0d59aa81f30026581e99475` as recorded by the original metadata. Rights remain `personal_noncommercial_synthetic_development_canary`. The portable fixture-manifest digest binds the frozen fixture and reference digests; it is distinct from the raw fixture-file digest and was verified using the received producer's documented identity construction.

### Hardware and runtime limits

Both runs observed Ubuntu 24.04, x86_64, Intel Xeon 6975P-C, four permitted CPUs, kernel `7.0.0-1018-aws` and CPython 3.12.3. Distinct hosted runner identities and a shared CPU model do not establish the same physical device. These observations do not qualify an owner device.

Both original runtime receipts bind llama.cpp `b13358`, source `08c00f2becc85024ef5cb4d705e402bf9a65b0a0`, observed version `1.1.1-dev`, archive SHA-256 `ac97406113e0873a4d74eca2281ec3915c3055c3de03502e292db72653173821` and server SHA-256 `742960b859e995b141a47d3f6e41112aaad3077f3ed9f7708a99741e16e56f0f`. Model weights and temporary assets were removed by the producer. This review binds their original observed identities; it does not claim an independent local rehash of absent weight bytes.

## Registry and dashboard review

The five appended records preserve the original outcomes and exact task scope:

| New record | Scope/outcome | Observed / planned | Authority |
| --- | --- | ---: | --- |
| `lfm3-vl-standard-load-cpu-52557389537` | functional, passed load readiness | 1 / 1 | none |
| `lfm3-vl-dflash2-load-cpu-52557389537` | functional, passed load readiness | 1 / 1 | none |
| `lfm3-vl-dspark-load-cpu-52557389537` | functional, passed load readiness | 1 / 1 | none |
| `lfm3-dflash2-greedy-cpu-52557531045` | functional, failed | 11 / 16 | none |
| `lfm3-dspark-greedy-cpu-52557531045` | functional, blocked/unattempted | 0 / 16 | none |

All five have zero independently adjudicated groups, a canary split, null `quality_metric`, null uncertainty intervals and `approval: none`. Every new metric value is a direct original-field copy; all record evidence digests resolve. The three readiness observations are not combined into an inference result. The failed and unattempted greedy denominators remain explicit. All prior 15 record objects and registry metadata/invalidations are unchanged.

The resulting 20 records comprise nine passed, seven failed and four blocked, with **zero task-qualified records**. The complete generated dashboard exactly matches all registry rows and retains the warning that functional execution does not establish task accuracy, ranking benefit or service permission.

The unchanged shared registry validator accepted all 20 records. The dashboard `--check` succeeded. Five exact task/runtime/hardware/data/rights selection queries, one for each new record, all returned `no_match`, no eligible configurations and `execution_authorised: false`, including the explicit `no_passing_task_qualification` reason. These are deterministic contract checks, not native evaluation.

Frozen candidate identities:

- `catalog/qualifications.json`: `fd08defe1c33864ba1942425552fae8a2951601f77b4b7a46819e3951b985773`.
- `docs/qualification-status.md`: `fc0a53074a546015eb3dcad0002b4b33a47c18c973b70edfc4120fc259c163ac`.

## Reproducible review evidence and remaining gates

The byte/field verifier is `agent-reports/verify_paired_52557_receiving_bytes.py` (SHA-256 `669f86210a82d9319217779c13422cf716f09d4e93902267d12a69fa2944c9d2`). Its completed proof is `paired-52557-independent-byte-verification.json` (SHA-256 `3cea960eb1870b4fdc78879ec8b99bf80a293c5d3d2826dce736ac7f2c927ef4`). The separate registry selection proof is `paired-52557-registry-selector-validation.json` (SHA-256 `a31eb680c859bbd2f7628ce98eba6b7aff11fa40008d43995cd568e46ffb70da`). The companion freeze file binds these proofs and the exact reviewed files.

The new evidence and registry append have not yet been received into main by this review. Root remains responsible for the complete applicable offline/hosted gates, exact candidate and received-tree checks, ordinary PR integration and post-merge verification. The known absence of administrative protection on models_lang main is not changed or waived by this disposition.

Further vision inference, sampled decoding, a complete greedy repeat, owner-device execution, independently labelled holdout evidence, task qualification and downstream approval each retain their separate prerequisites. The diagnostic-only paired RSS patch is outside this review and receives its own independent source review. Neither this review nor the preserved failed run authorizes another attempt.
