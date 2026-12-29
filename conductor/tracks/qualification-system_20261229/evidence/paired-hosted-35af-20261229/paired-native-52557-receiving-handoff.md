# Paired native observations at received 35af: receiving handoff

The first reviewed three-profile vision **load-only** observation completed. The additional full greedy observation failed on a required cleanup-phase RSS sample after 22 completed arms. Neither run admits task qualification or deployment. The greedy repetition criterion remains open.

## Actual execution identity

Both runs used `edithatogo/models_lang` main commit `35af8227bc62824fd2170e3965dbfaaa98e7fe7c`, tree `fcacd23ef826515fd994f9ad6a1e571b9b0a322f`, event `workflow_dispatch`, attempt 1, actor `edithatogo`. API run and job records independently confirm those identities. All times here are original API UTC.

| Observation | Workflow / native job | Actual interval and result |
|---|---|---|
| [Vision load 52557389537](https://github.com/edithatogo/models_lang/actions/runs/52557389537) | Workflow `472925911`, `.github/workflows/paired-decoder-vision-load-only.yml`; job `162615511288` | Native job 15:54:17–15:55:34Z; success. Offline guard job `162615352315` passed 35 tests. |
| [Greedy 52557531045](https://github.com/edithatogo/models_lang/actions/runs/52557531045) | Workflow `472644261`, `.github/workflows/paired-decoder-native-greedy.yml`; job `162616049314` | Native job 15:55:06–15:58:57Z; failure. Evidence export succeeded. Offline guard job `162615849330` passed 27 tests. |

Both native jobs used GitHub-hosted `ubuntu-24.04`, four allowed logical CPUs, observed Intel Xeon 6975P-C, x86_64, Ubuntu 24.04, kernel `7.0.0-1018-aws`, CPython 3.12.3. Their runner IDs differ: vision `1001269039`, greedy `1001269042`. These are observed hosted environments, not authenticated owner-device identities or evidence that the same physical hardware was used.

## Preserved originals and transport verification

Original complete connector-returned job logs, original API job responses, run metadata, empty artifact inventories and derived acquisition manifests are under:

- `evidence/paired-vision-52557389537/`
- `evidence/paired-greedy-52557531045/`

The connector supplies decoded text. All returned characters, BOMs and timestamps were preserved as UTF-8; no replacement characters were observed. Original compressed HTTP response bytes were not supplied and are not claimed. The immutable source tree response is `evidence/paired-source-35af-tree-api.json` and is explicitly not truncated.

| Original native job log | Bytes | SHA-256 |
|---|---:|---|
| Vision `original-job-162615511288.log` | 346,208 | `5d7e32a5ed7064693ddf43baa581d2810b348e23457d30000cf8c77282ffe9be` |
| Greedy `original-job-162616049314.log` | 1,713,028 | `3d2aec117664a5dfbcf7fa6501499f88e1b60c657cf71389847d010eadea76e3` |

The exact offline receiver `99eaacc42266ac961fd64d9fbe9cf36333f28d6e3bea3e0c87a1f48b04dcebd6` was used only after the science agent's independent review cleared it. That review reproduced 22 authored tests with no skips plus four independent malformed-header CLI cases. The retained review is `agent-reports/paired-job-log-independent-review.md`, SHA-256 `1b1ebeb54ae6a1339614f601a0e75f7c19ba206e93757fe749ee4d34440d72a8`.

Vision yielded 45 exact files: 31 JSON files containing 163,774 bytes and 14 full diagnostic files containing 71,960 bytes. Every original exporter completeness flag is true. Its native manifest binds 43 files, with the receipt and manifest themselves separately bound by the transport.

Greedy yielded all 339 exact JSON files, containing 1,142,559 bytes. Its 57 diagnostic records remain original full-file digest declarations and UTF-8 excerpts, including truncation flags; no full `.log` file was synthesized. The native manifest contains 391 entries: 334 byte-verified JSON files and 57 diagnostic declarations. Five top-level JSON reports are separately transport-bound. Artifact inventories are empty in both runs, as required by these reviewed workflows.

Independent byte verification compared every manifest entry with its export declaration and every available full file with its original size and digest. It verified 22 vision source/configuration bindings and eight greedy collector bindings against the exact received Git tree, using both Git blob identity and SHA-256. It also verified six vision and 184 greedy retained HTTP-response byte bindings. No native `run`, `report`, `finalize`, evaluator or scoring function was imported or invoked locally.

| Native receipt | SHA-256 | Independent verification |
|---|---|---|
| Vision `reconstructed/evidence/receipt.json` | `8398cbd36f74b29801e0aed0666b254851f23846d7c6eaf4346702330b1428cf` | `receipt-verification.json`: `8909a48a2ed804ecc1344774c316c780320f45eba4b26d606810d3980dda4196` |
| Greedy `reconstructed/evidence/receipt.json` | `bbb8477e0c35ea6d1daf511e9557cbf201894e936ddeb7ff76145da14d7be1da` | `receipt-verification.json`: `f710cb919b654c6af6cc52a7bc89a855cc6ccb40c075d72ac524b59bd16e341d` |

These verification files copy original runtime, asset, rights, capacity, denominator and per-observation resource fields. They are derived receiving records, not new execution receipts or qualification decisions.

## Vision result and limits

Condition `e1c00941e154c2f02d9a2af3df813d243b2aeba3b9525c98326dcebb53610fab` retained its exact received activation `928531f02b7c84f43eb8e750e9bd0f973ba9acc93e2a4143dcb78f43656f4b01`. All three profiles completed readiness and cleanup. Every request was a `/health` or `/props` query. There were **zero image encodings and zero inference attempts**.

The original resource values are:

| Profile | Sampled maximum RSS, bytes | Minimum observed available memory, bytes | Startup, seconds | Observation elapsed, seconds |
|---|---:|---:|---:|---:|
| Standard | 2,593,685,504 | 13,862,801,408 | 0.770586404 | 2.923729661 |
| DFlash2 configured | 3,068,932,096 | 13,690,740,736 | 1.021725624 | 3.269077283 |
| DSpark configured | 3,033,305,088 | 13,680,898,048 | 1.113248222 | 3.482069176 |

The values are sampled process-tree observations, not true peak measurements. Energy and temperature remain unmeasured. Draft activity and decoder compatibility were not demonstrated. Preprocessing remains unverified, DSpark sampled support remains unknown, and native qualification/admission fields remain false/none.

Exact vision assets, all GGUF:

| Role | Repository and revision | File / bytes | Weight SHA-256 |
|---|---|---|---|
| Target | `LiquidAI/LFM3-VL-2B-GGUF` at `1add221a5ea6c047fcf1eaaf2d247939d7cf8849` | `LFM3-VL-2B-QAD-Q4_0.gguf`; 1,049,615,648 | `621c455376cb96a20891697deb9975c6fb47dd5ea98ed3ad1f3b7e8f24f0b1e6` |
| Projector | Same target repository/revision | `mmproj-LFM3-VL-2B-F16.gguf`; 378,996,032 | `1d8e6e58eefc093e09d6332f081516e1ddbd5b35cfca7f35463fb270db230b1e` |
| DFlash2 | `LiquidAI/LFM3-VL-2B-DFlash2-GGUF` at `029d22bdaef815fd6ec44e9a6b01521b947a1729` | `LFM3-VL-2B-DFlash2-Q4_0.gguf`; 231,948,064 | `f6df837d96a28440f252450cabc8ba9555300eb86f68231c75ffeac9c596feeb` |
| DSpark | `LiquidAI/LFM3-VL-2B-DSpark-GGUF` at `72de8b7c68c5d25a7e08ec09ffaf38033d5f8575` | `LFM3-VL-2B-DSpark-Q4_0.gguf`; 192,662,336 | `191b6f39f08c90dbc8e016cbcf155c2338ba7fe6444968fb1ae7e2d024ab96fc` |

The exact target/projector licence SHA-256 is `30adf9d6478191fb87f2424f63ba0728598335aaf99cd2848ef17e8e545fe94b`; drafter licence SHA-256 is `4d28ca14dedc0b3d0fcc2b3339f0e79931faa33874f3d24f522183a8fc70068c`. The retained rights scope is personal, noncommercial, synthetic load readiness; image encoding and inference authorization are false. No new rights decision was made.

## Greedy result, complete denominator and exact failure

Condition `25cedcee77c622b842b7fa0d0cedef446d21615944f48d668323b50921762dd1` and frozen plan `8b4fa57ba915c33a38573e24de362a4e5304b37c0fce9d8a2f5ae6f49be71409` are unchanged. All **32 planned pairs / 64 arms** remain in the original reports: 22 completed, one failed and 41 not attempted. The original worker evidence contains 23 received completion responses and zero unknown dispatches; receiving a response did not make the failed arm admissible.

The existing hosted summary reports 11 complete DFlash2 pairs with matching tokens and stop types, out of 16 planned pairs. DSpark has zero completed pairs out of 16. These partial development observations do not satisfy a full-condition repetition, establish task benefit or support a general latency/throughput claim. Original hosted canary scores remain preserved; none were recalculated locally. No new uncertainty interval was manufactured.

The failed observation is ordinal 22, `dflash2:numeric_table:1`, accelerated arm. Its original supervision reports `ValueError: native resource observation unavailable`. The resource-error fields are:

```json
{
  "phase": "cleanup",
  "kind": "invalid_resource_tuple",
  "rss_bytes": null,
  "available_bytes": 15056138240,
  "reader_diagnostic": {
    "reader_stage": "process_tree_rss",
    "exception_kind": "ValueError",
    "proc_entry": "unknown",
    "errno": null
  }
}
```

The same supervision retains child exit 0, cleanup/rest completion and a prior valid terminal sample of RSS 2,756,804,608 bytes and available memory 14,058,860,544 bytes. The unavailable later cleanup sample remains a failed required observation. The record does not identify a missing PID, missing field, transient exit or other precise cause. The response remains excluded from completed outcomes. Temporary assets were removed.

The original portable receipts are retained unchanged: DFlash2 `2f48f2fbc1258ee946b8b9353300bd4328120b169b597a948e650ce8190eb698`, DSpark `d08d04b88f1144f2a5d2c4fab87c4bdf9d1e05d92477db09438e890c06ac705c`. Each retains all 16 scheduled pairs, exact ledger-reference digests and source/runtime/rights provenance.

Exact greedy assets, all GGUF:

| Role | Repository and revision | File / bytes | Weight SHA-256 |
|---|---|---|---|
| Target | `LiquidAI/LFM3-1.7B-GGUF` at `cd0c74c575b5c416f3011b5b4c298077f26ca8c2` | `LFM3-1.7B-QAD-Q4_0.gguf`; 1,049,615,680 | `43a7d09a0e9cba91b63eb7052488b9564569bddfd65754d2e426465e572a7452` |
| DFlash2 | `LiquidAI/LFM3-1.7B-DFlash2-GGUF` at `d061c25fbbc1c516a1e0ff077e0195bf860d2277` | `LFM3-1.7B-DFlash2-Q4_0.gguf`; 231,948,000 | `21f902addbb3c402f022a63fc2b06f94393eccc091de3c9da7f61451ddd63707` |
| DSpark | `LiquidAI/LFM3-1.7B-DSpark-GGUF` at `b97c93b75ee67b3dc0d59aa81f30026581e99475` | `LFM3-1.7B-DSpark-Q4_0.gguf`; 192,662,304 | `808008c748bb4f50b29c455ea4320cab1de84a5bda283e0c16d3a415161a4710` |

All three use the retained licence SHA-256 `4d28ca14dedc0b3d0fcc2b3339f0e79931faa33874f3d24f522183a8fc70068c` and the existing personal, noncommercial, synthetic development scope. No model use was broadened.

## Shared exact runtime and next action

Both observations used llama.cpp release `b13358`, source `08c00f2becc85024ef5cb4d705e402bf9a65b0a0`, observed version `1.1.1-dev`, archive `llama-b13358-bin-ubuntu-x64.tar.gz` (24,399,188 bytes; SHA-256 `ac97406113e0873a4d74eca2281ec3915c3055c3de03502e292db72653173821`), server SHA-256 `742960b859e995b141a47d3f6e41112aaad3077f3ed9f7708a99741e16e56f0f`. Original receipts report archive and attestation verification. The actual mapped CPU library is `libggml-cpu-sapphirerapids.so`, SHA-256 `999bdd0c7c51e6ed165dfeb707db8006511bc7de912be5b310493c4ece491fe1`.

The integrator can receive both complete original evidence bundles and this bounded verification through ordinary review. Vision closes this exact first load-only execution prerequisite, subject to repository receiving; image inference and paired vision comparisons remain separate outstanding work. Greedy remains a failed additional observation, with its full denominator preserved. It is not same-source/same-device replication of an earlier run and does not close C4 repetition.

The next source task authorized by the parent is a diagnostic-only improvement to the exact paired RSS reader/catch path, in an isolated checkout from 35af. It must preserve every accepted value, exception/gate outcome, deadline, sample schedule, terminal/cleanup predicate and retry policy. The current record justifies better bounded error classification; it does not justify accepting unavailable samples or another native run. Independent source review and ordinary receiving remain required.
