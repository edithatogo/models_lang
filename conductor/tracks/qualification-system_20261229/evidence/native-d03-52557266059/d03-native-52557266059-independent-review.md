# Independent D03 native collection and profile review

## Outcome and scope

No unresolved substantive finding in the original evidence or the four frozen profile files reviewed. Native run **52557266059, attempt 1**, completed on received producer **`35af8227bc62824fd2170e3965dbfaaa98e7fe7c`**. All **360 planned collection slots** are present with valid terminal execution and cleanup evidence: base 20, rubric 20, paired Liquid 64, and Qwen shadow reranking 256.

This establishes a complete bounded native **development collection** for this run. It does not establish comparative category or ranking benefit, calibrated task qualification, independent holdout performance, or deployment approval. Every original worker receipt still says `qualification_status: unqualified` and `write_authorized: false`. The earlier failed profiles and their missing/failed slots remain unchanged.

The review read original files and independently retrieved GitHub run/job/artifact identities. It performed byte, source, request, token-count, resource and cleanup checks. It did not invoke the bridge's actual `prepare` path, a model, a native scoring entry point, response normalisation, or the consumer evaluator. No accuracy, Brier score, rank metric, paired benefit or uncertainty interval was calculated locally.

## Original hosted identity and byte integrity

The independently observed GitHub run is a successful manual main-branch execution of `.github/workflows/d03-paired-development.yml`, attempt 1. Its inventory, base, rubric and pairs jobs all succeeded; the pairs job includes the successful shadow-rank step. The source is 35af, tree `fcacd23ef826515fd994f9ad6a1e571b9b0a322f`. Original run creation and completion timestamps are retained in the API record.

| Original archive | Artifact ID | Exact bytes | SHA-256 |
|---|---:|---:|---|
| base | 18161565296 | 40,550 | `19d82ded86301f09c009179b9200cd3839dcb5589ee18ed18c609e6987c50996` |
| rubric | 18158479251 | 45,998 | `58f1a3e7ec396c1c10a08eafac5e450a7200b189283a3640ec336fe91f648d6d` |
| pairs and rank | 18159423644 | 86,338 | `bdd83b8b66384fa73f969e6c320accefbe4b458e25dcf3b08d47525d3abd7201` |

All three original ZIP sizes and hashes equal the independently read API metadata. Their source/run bindings match. Each of the **30 original members** equals its extracted file byte for byte. The three retained ZIP copies and `artifact-receiving.json` in the candidate Conductor evidence directory equal the external originals. All four original producer manifests are present and every listed file hash matches. The pairs ZIP contains the original rank manifest; it was not reconstructed.

Original paths: `evidence/d03-native-52557266059/`. Candidate archive copies: `conductor/tracks/qualification-system_20261229/evidence/native-d03-52557266059/`.

## Request, dataset and denominator bindings

The producer retains the exact Repository Standards compiler revision `6df7e32428b66b90773524cce719e18b259fc566`, tree `9bf588fd22b11fb0c480c93a3a52dee3ea57f8b4`. The four ordered plan hashes equal the received producer constants. For independent per-row checking, the review read only original plan fields from the earlier hosted export in `52557143264`; it excluded all response and score fields. The complete ordered plan hashes matched before any comparison to the new receipts. This is identity verification of immutable plans, not a new compiler or evaluator.

Each new record matches its planned panel/case or candidate/pair identity. Liquid request hashes, question order, tokenisation request bindings and complete token counts match all 104 Liquid slots. All 256 rank prompt digests match the frozen prefix/body/suffix and every complete input remains within 2,048 tokens. The correctly preserved pilot input is 16,873 bytes with SHA-256 `a19ea31ecf8e5569cefbe341c5fc819030db4e23f75cc6b26c0db24c8b0d4eb2`: 16 authored families, four candidates each, 64 identical candidate-pair identities across R00–R03. Liquid complete inputs remain within 8,192 tokens.

| Part | Planned slots | Original validated rows | Failed or missing slots in this run | Distinct scope |
|---|---:|---:|---:|---|
| base | 20 | 20 | 0 | P00 and P01 on ten native development requests |
| rubric | 20 | 20 | 0 | P02 and P03 on the same ten requests |
| pairs | 64 | 64 | 0 | Two-question Liquid observations on 16 × 4 authored candidate pairs |
| rank | 256 | 256 | 0 | Four shadow instructions on the same 64 candidate pairs |

These are collection slots, not an independent sample of 360 source families. The original 14-case D03 programme, its four deterministic controls and 111 planned answers remain a distinct cohort/accounting unit. The earlier Liquid eight-request/100-answer canary and Qwen three-candidate canary are also distinct. No final holdout was used or created by this collection. Full earlier failure denominators remain available in their own profiles.

## Exact models, runtimes and rights records

The Liquid parts bind `LiquidAI/d1-2B-GGUF`, checkpoint `4a181094d1b6addfaa3a0956f78e7ab2aa406a0c`, alias `liquid-d1-q4-research`, and `liquid_lfm3_median` semantics. The Q4_0 GGUF is **1,049,617,728 bytes**, SHA-256 `ba3f4f437746636dfd51e3b68d5a7858b56de44b54299a189f91c246db0a08ea`. Runtime archive `llama-b11960-bin-ubuntu-x64.tar.gz` is **22,686,210 bytes**, SHA-256 `31cc3a6bc638ac6c48dc4b1b74888f1eaadf3d14227c1e5f67daf9a49541d97a`, source `8642541b255bfb5dc39cd351a178be09013a55d6`. The observed executable is 17,864 bytes, SHA-256 `005c789a278eff50500a864ee4736e7f4a7edf657acfba13e7a5cf19992927fa`. Original mapped library byte hashes, process-executable checks and archive-member bindings are retained and consistent.

Liquid rights records exactly match the received D03 condition: LicenseRef-LFM-Open-1.0, checkpoint licence bytes/hash, and the existing use-specific synthetic issue-triage research approval. That scope is preserved; this review does not grant general-purpose use rights.

Rank binds `Qwen/Qwen3-Reranker-0.6B`, checkpoint `e61197ed45024b0ed8a2d74b80b4d909f1255473`. Its `model.safetensors` is **1,191,588,280 bytes**, SHA-256 `27cd75a405b9c1b46b59abfd88aaa209e6fed2a1972cde9b70e7659537c5e65b`. All six required asset names, exact bytes and digests match the frozen consumer manifest. Acquisition succeeded with six verified files and zero retries. The manifest declares Apache-2.0; its metadata-verification object still retains the original non-admission and authority limitations.

The Qwen runtime is CPU float32/SDPA with three threads, Python 3.12.16, PyTorch 2.13.0+cpu and Transformers 5.25.0. Its complete observed package map matches the frozen runtime condition and wheel lock; lock SHA-256 is `1af6b68c25efb3e4919a4bc73b01523ca9cd11a415045166de1780884fd3c9d2`. The install receipt separately verifies the lock, while the runtime validator's original `lock_bytes_verified_here: false` is preserved. The rank receipt also binds the exact original paired-Liquid receipt SHA-256.

The frozen consumer condition, asset manifest, wheel lock and two source files were independently fetched as base64 at the exact compiler revision. Their raw bytes were checked against returned Git blob identities and retained under `agent-reports/d03-native-52557266059-consumer-source/`. Model weights were not downloaded again or executed during this review; the evidence chain is the original hosted byte observations bound to the authenticated run and archive metadata.

## Terminal and resource evidence

All four worker receipts finish `completed / worker_complete`. Every supervisor reports `passed`, no stop reason and confirmed cleanup. Each immutable worker terminal memory snapshot equals its supervisor's retained snapshot. Worker PID, invocation ID, service start and final manager exit bind the same execution. The manager records actual exit code 0, no remaining main/control PID, and timestamps enclosing the retained terminal snapshot after inference completion. Each final memory record explicitly uses `worker_pre_exit_snapshot` after `kernel_cgroup_pruned: true`; it is not presented as a later live cgroup measurement.

Read-back memory limit is 6 GiB with zero swap. Initial, pre-inference and terminal observations retain verified cgroup accounting, process containment, private network, OOM-group setting, and zero OOM/OOM-kill/OOM-group-kill counts. All calls and aggregate inference durations remain within the unchanged 60-second and 480-second limits. Every Liquid server has confirmed owned-group/listener cleanup and exit 0. Unit cleanup is confirmed, cgroup-empty, without forced kill or cleanup errors.

| Part | Supervisor elapsed, s | Inference interval, s | Max call, s | Peak sampled RSS, bytes | Observed cgroup peak, bytes |
|---|---:|---:|---:|---:|---:|
| base | 193.128 | 185.823 | 14.328 | 1,455,083,520 | 1,427,025,920 |
| rubric | 195.965 | 188.567 | 14.823 | 1,461,874,688 | 1,434,259,456 |
| pairs | 257.509 | 249.447 | 4.435 | 1,226,186,752 | 1,194,668,032 |
| rank | 257.347 | 250.218 | 1.443 | 2,982,776,832 | 2,774,614,016 |

These are the original receipt measurements, rounded only for this table; exact values remain in the verification JSON. Sampled RSS can double-count shared pages and miss between-sample peaks; cgroup peak includes cache. The sampler interval is 0.25 seconds. Hosted Linux x86-64/Ubuntu-24.04 runner scope and memory/disk observations are retained, but the evidence does not establish identical physical CPU models across jobs. The selected Liquid backend differs across parts, so this table is not a controlled speed comparison between prompts or models.

## New profile and source review

The frozen source hashes are:

| Path | SHA-256 |
|---|---|
| `training/decision_models/d03_wave_replay.py` | `801e4660b86de6265fa8fb8160bf0609157cc75d9f8bb5de66b971e902897d0c` |
| `training/tests/test_d03_wave_replay.py` | `b4e46335b635dca933be1caf5bd772492d19751380b62b7b41df94743c39fcfd` |
| `.github/workflows/d03-wave-replay.yml` | `33ee63c6ee426540de719e7173ca8675dac45c717dbb050caf65e403cc6b6658` |
| `docs/d03-wave-replay.md` | `49e5d445d27adf1b93164ca3c9109a5c0dedf45fee8c4190ced386e790b7c68a` |

After removing only the new `d03-wave-52557266059-v1` profile entry, the bridge AST is identical to received 35af. Historical profiles, all admission/failure checks, ordered wrapper preservation, and the received evaluator pin remain unchanged. The new profile binds the exact three archives above and their observed member inventories.

The workflow changes only its fixture-step description to acknowledge original receipt identity checks. That description is accurate: the added test checks archive bytes, manifests, denominators and terminal resource evidence; it does not run task scoring. Documentation correctly reserves comparative interpretation for a subsequent hosted consumer evaluation. The new profile is complete among the three reviewed wave profiles; this review makes no broader assertion about unexamined workflow history.

I independently reproduced **24 bridge tests, all passed**, including the retained original archive test. The author reports the profile test failed with the absent-profile KeyError before implementation; that original RED log is retained. Full integrated offline/hosted checks and protected receiving remain with the parent integrator.

## Evidence and next acceptance step

Primary independent records:

- `agent-reports/d03-native-52557266059-independent-api.json`, SHA-256 `c5b617701b04b58891be7b30ff8b73a343a9a94973496c4e5b04e8526872d52e`.
- `agent-reports/d03-native-52557266059-independent-verification.json`, SHA-256 `d052111dd0fe8ee060dd39df418cedaab0d33e5b52ae8b75a16f43c4a543e697`.
- `agent-reports/d03-native-52557266059-independent-verify.py` and its successful log; the script performs no response normalisation or scoring.
- `agent-reports/d03-native-52557266059-consumer-source-identities.json` and the original base64 fetch responses.
- `agent-reports/d03-525572-profile-independent-tests.log`.

After ordinary receiving of this exact profile, the next evidence step is the existing hosted replay using the exact received Repository Standards evaluator `a9eed3f1590bfe5a2cfa764921a13e310c1ba869`, tree `1ad40762b231f25a52ed107e6358770a4d950918`, script SHA-256 `7d3846430ab3050c64ce6bce7e937b8a94d6f5d4932714ef601eb5a44deca040`. Retain the original collector wrapper, import receipt, raw evaluation and intake receipt. The unchanged consumer owns scoring, including its 0–2 Brier definition and all planned denominators. Independent labels, frozen holdout acceptance and consumer deployment decisions remain separate gates.
