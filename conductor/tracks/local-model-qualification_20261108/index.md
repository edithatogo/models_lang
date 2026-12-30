# Model, hardware and task qualification — 8 November 2026

**Status: active programme with recorded functional experiments; task qualification remains open.** Current implementation and remaining acceptance criteria are maintained in the [29 December qualification-system track](../qualification-system_20261229/index.md). This ledger preserves the original C1–C7 scope and chronological evidence. Primary ownership: `models_lang`; consumers own their decisions and deployment gates. Each dated receipt establishes only its stated result.

## Current C1–C7 receiving status

The [30 December receiving and execution record](../qualification-system_20261229/qualification-receiving-20261230.md)
supersedes the dated receiving observations below. It preserves the completed
third D03 report, the new failed greedy attempt, public reference preparation,
and the owner's Apache 2.0 and branch-protection decisions. The current candidate
has 22 functional records: nine passed, eight failed, five blocked; none is
task-qualified or deployment-authorised. Original C1–C7 criteria are unchanged.

All seven original criteria remain unchanged below. Their current owners,
dependencies, exact evidence and next acceptance are maintained together with
QS-01–QS-06 in the [programme status](../qualification-system_20261229/programme-status-20261229.json)
and [receiving record](../qualification-system_20261229/qualification-receiving-20261230.md).
C1 catalogue/source infrastructure is source-complete for the received uses.
C2–C7 retain outstanding device, independent-data, native, comparative,
adaptation or delivery criteria. The current receiving candidate preserves all
twenty received records and adds the failed greedy and blocked DSpark observations:
twenty-two total, nine passed, eight failed and five blocked; none is task-qualified.
[Actual native and consumer observations](../qualification-system_20261229/native-development-receiving-20261229.md)
remain distinct from source completion and independent task acceptance. This increment concerns benign maintenance and
its reusable evidence interfaces; historical consequential-use aspirations do
not confer deployment approval.

## Intended result

A reproducible *task × model × exact revision × quantisation × runtime × OS/architecture × accelerator* qualification matrix, reusable by coding agents, medicolegal analysis, clinical extraction, health-policy research and clinical safety work. Model selection must be evidence-led; fine-tuning is an experimental option, never the default.

[Hardware and runtime profile matrix](hardware-profiles.md) specifies Windows/Linux/macOS, x64/ARM64, NVIDIA/CUDA and Apple Metal/MLX candidates; every entry remains unverified until physically tested.

## Existing starting points

- `training/fine-tuning`: Intel/OpenVINO/ONNX LoRA smoke pipeline and experimental Liquid checkpoints.
- `training/mem0`: LFM2-ColBERT retrieval sidecar and triplet experiments.
- HF models: `edithatogo/qwen3-4b-hermes-lora`, `edithatogo/qwen3-4b-hermes-lora-peft-converted`, `edithatogo/lfm2.5-1.2b-intel-lora`, `edithatogo/ollama-colbert-local-artifacts`.
- HF synthetic training dataset: `edithatogo/qwen3-hermes-strict-toolcall-synthetic-v4`; HF dataset registry: `edithatogo/dataset-estate-registry` (remains canonical).
- Maintain exact model/checkpoint metadata from model cards; `catalog/candidates.json` records discovery, not qualification.

## Phases and coding-agent acceptance

1. **C1: Reconcile.** Inspect existing training scripts, benchmark assets, upstream evaluation libraries and licences; preserve historical checkpoint IDs and avoid refactoring working paths. Create/update a lockable HF model catalogue: model ID, source revision SHA, architecture, modality, licence/usage restrictions, expected weight residency, quantisation and eligible tasks. Mark all unverified properties `unknown`.
   - Accept: automated catalogue schema validation, upstream URL/revision proof, no default model without matching evidence, licence gate for Liquid and gated MedGemma.
2. **C2: Hardware discovery.** Detect Windows x64 and ARM64, Linux x64 and ARM64, macOS ARM64; NVIDIA CUDA (RTX 4060/4060 Ti variants recorded by exact GPU and VRAM), Apple Metal/MLX, Intel OpenVINO and CPU. Separate OS/ISA, physical memory, GPU memory, unified-memory budget, bandwidth and driver/kernel versions. Use maintained runtime capabilities from llama.cpp/Ollama/MLX/Transformers/vLLM where available. Do not conflate MLX with a device.
   - Accept: full hardware inventory, explicit unsupported/untested states, device-specific smoke tests, no inferred CUDA/Metal kernel support from a Hugging Face model listing.
3. **C3: Evaluation fixtures.** Implement frozen synthetic/public-rights-cleared tasks: exact tool calls and sandbox coding tests; clinical terminology/phenotype extraction; fact/observation/event timeline; source-grounded legal-policy extraction; conflicting evidence; incident contributors; long-context retrieval vs hybrid retrieval and cross-encoders. Add `unknown`/abstain cases and adversarial prompt injection. Divide development and locked holdout by source/case to prevent leakage.
   - Accept: fixture licences/provenance, stable scoring rubric, independent human annotation protocol for consequential judgements.
4. **C4: Reproducible runs.** Implement adapters for native GGUF/llama.cpp/Ollama, CUDA-backed inference, Metal/MLX and OpenVINO only where supported. Exact checkpoint commit and weights hash, runtime/kernel commit, chat template, quantisation, max real context, KV-cache settings, prompt tokens, energy when measurable, memory peak, prefill/output throughput, latency, tool JSON validity, structured score calibration, errors and timeouts must be logged.
   - Accept: emit a `contracts/qualification-result.schema.json`-valid result, run twice with documented nondeterminism and record failures as failures, not skipped successes. No remote inference in local-only tests.
5. **C5: Comparative gates.** Compare Liquid LFM3 and MoE models, Liquid d1 decision models, small Qwen/MiMo coding, Qwen3.8-27B/Gemma 4, coding MoE and gated clinical models only after access/licence review. Measure component-level sensitivity, specificity, recall, F1, calibration/ECE/Brier, source citation accuracy, missed critical facts, chronological/counterfactual errors, abstention and expert agreement. Compare full context, retrieval and hybrid approaches at equal budgets.
   - Accept: independent task metrics with uncertainty intervals, practical Pareto frontier on relevant hardware. No aggregate single-number 'best model' or unsupported clinical suitability claim.
6. **C6: Adapt only if useful.** Compare base model, prompt/structured-output changes, retrieval and LoRA fine-tuning on identical holdout cases. Include training compute/data rights, cross-platform export fidelity, regression and catastrophic-forgetting checks.
   - Accept: promote an adapter only on a prespecified meaningful improvement without breaching safety, licence, latency or cost thresholds. Preserve negative results.
7. **C7: Portable qualification exports.** Publish a versioned non-sensitive manifest with replay commands, dependency/SBOM references, hashes, failure cases and run provenance. Consumer products import a pinned result, not mutable model IDs. Never publish private prompts, patient/practitioner data, confidential incidents or derived sensitive aggregates.
   - Accept: exports validate offline, hash verification, revocation/invalidation policy, and product-specific human approval before clinical use.

## Initial model candidate groups

- Small and decision: `LiquidAI/LFM3-1.7B`, `LiquidAI/d1-2B`, `LiquidAI/d1-Omni-2B`, `LiquidAI/LFM2.5-8B-A1B`, `LiquidAI/LFM2.5-24B-A2B`.
- Baseline/coding: `Qwen/Qwen3.5-4B`, `XiaomiMiMo/MiMo-V2.6-Distill-Qwen-9B`, `Qwen/Qwen3.8-27B`, `Qwen/Qwen3-Coder-Next`.
- General/specialist: `google/gemma-4-31B-it`, `google/medgemma-1.5-4b-it`, `google/medgemma-27b-text-it` (gated medical checkpoints; permission and intended-use assessment mandatory).
- Watch only: SubQ Snap / other API-only models; not eligible for a no-cloud-sensitive-data workload.

## Portfolio ownership (do not duplicate implementation)

`hermes-ollama-pack` owns Hermes endpoint/adapter qualification and coding-agent deployability; `rcagent` owns cognitive-autopsy task constructs and expert judgements; `careops` owns optional operational integration and privacy gates; `atlas-health-policy-anz` owns policy comparison truth; `searchright` owns search/screening validity; `authentext` owns meaning/length/voice preservation; `learningfromharm` owns permitted NZ HDC corpus study design. Consumers return task-level evaluation records without sensitive inputs. Coordinate schema changes by semver; prefer existing dependencies.

## Delivery estimates (agent engineering only)

C1–C2 first reviewable PR 1–2 agent-days; C3–C4 first bounded benchmark in 3–5 agent-days once hardware exists; initial C5 2–4 agent-days plus substantial model download/inference; C6–C7 as justified. Specialist annotations, institutional approvals, prospective validation and journal publication are separate human/calendar gates.

## 5 December 2026 — hosted and open specialist decision models

C1/C3–C7: compare Liquid d1.3-ultra, Bison 31B, d1.2-ultra, local d1-2B,
and conventional deterministic/encoder baselines on identical allowed inputs.
See [repository-standards #297](https://github.com/edithatogo/repository-standards/pull/297)
for maintenance task ownership and [standards_check #205](https://github.com/edithatogo/standards_check/pull/205)
for the first bounded hosted development consumer. No duplicate benchmark
runner or provider-specific consumer abstraction until fit-gap review.

- Liquid d1.3-ultra: hosted discovery, OpenRouter ID
  `liquid/d1.3-ultra`; Bison: `baseten/bison-1`; both use
  `https://openrouter.ai/api/alpha/decisions` with distinct identities.
  This alpha endpoint is discovery only, without a stability guarantee.
  A version-locked or provider-confirmed stable wire contract is the default
  execution prerequisite; otherwise hold until explicitly accepted alpha risk,
  an archived schema hash and bounded compatibility canary. Schema drift,
  unverified provider/model identity or changed terms invalidates receipts.
  Sources: https://openrouter.ai/liquid/d1.3-ultra and
  https://openrouter.ai/baseten/bison-1. Advertised prices USD 0.042
  and 0.10 per million input tokens. Unknown price/retention/identity
  or lack of explicit spend/data approval holds execution.
- Bison open weights: https://huggingface.co/baselabs/bison-1,
  31B Gemma 4 derivative, MIT modifications and Apache-2.0 base.
  Discovery-only revision `bf8350b2c59eb6c36e95d02a2af870aec18724a7`
  observed in Hub metadata; pinned LICENSE and NOTICE explicitly require
  MIT AND Apache-2.0. Preserve upstream licence_tag other separately from
  the compound licence expression. Pin complete weights/config/tokenizer/code
  manifest and review both licence terms before use. A catalogue SHA is not
  a qualified runtime; null revisions are never execution candidates. BF16 safetensors files total ~65.36 GB; neither a model card
  nor third-party quantized artifacts establish usable runtime parity or
  free-runner fit. Compare compact candidate (e.g. Joey) after exact source
  and resource qualification. Do not conflate direct Baseten latest alias,
  router identity and local checkpoint. No exact d1.3-ultra weights verified.
- Preserve local qualification result v1 and its immutable checkpoint
  and hardware requirements. Design a backwards-compatible or separately
  versioned hosted evidence variant only if needed; never fabricate hosted
  hardware or a weight SHA. Distinguish requested version, actual provider,
  returned model identity, date, capability/contract version, terms,
  verified usage/cost, error/abstention, task/fixture and evidence digests.
- Freeze family-disjoint independent reference, question/option permutations,
  grouped uncertainty, latency distribution, calibration/Brier, selective
  accuracy and coverage, critical errors and review workload. Retain
  missing/malformed/incomplete calls and negative evidence. Compare native
  decisions, generative baselines and bounded cascades at matched evidence
  and cost. No leaderboard-only qualification.
- Favour existing offline/local adapters and compact qualified models for
  free CPU runners. Hosted paid comparisons are explicit opt-in research only,
  not an ordinary CI route. Preserve clinical/privacy/security gates.
  Publish sanitized pinned qualification receipts; domain owners admit
  independently and maintain disabled/rollback state.

### Compact local decision challengers — 5 December 2026

C1 discovery update: observed exact public Hub revisions for Liquid d1-2B
(`8d1a2371d74692795ed438fef5c425f2978c80f0`, upstream licence other,
custom_code tag) and Base Labs Joey 1
(`87eb48acc94c1ed7ebc7bff6c66ca326ce578bf9`, 2,721,801,024 BF16
parameters, Qwen3.5-2B base). Joey publisher licence/notice bind MIT
modifications and Apache-2.0 base. Neither model is qualified. Liquid's
actual licence terms and code execution boundary remain to be reviewed;
do not infer permissive rights from public availability.

C3/C4: compare compact candidates on the same pinned assets and frozen
task inputs; qualify source and tokenizer/readout parity, no remote code
by default, CPU resource ceilings, memory, latency, complete candidate
distributions, and fail-closed output validation. BF16 weights alone
imply about 5.44 GB for Joey; actual memory and runtime fit are unmeasured.
Do not infer native runner capability or quantized decision-head support.
Reuse repository-standards [#299](https://github.com/edithatogo/repository-standards/pull/299)
for central discovery and [#300](https://github.com/edithatogo/repository-standards/pull/300)
for the initial synthetic decision cohort and paired calibration evaluator;
neither is an independent qualification result. Preserve local/offline
controls, zero spend default, independent labels and model admission gates.
No download, inference, operational activation or clinical decision claim.

Review correction: the pinned Liquid publisher LICENSE and README identify
LFM Open License v1.0, a custom conditional licence. Record
`LicenseRef-LFM-Open-1.0` and the exact LICENSE link, retaining upstream
licence_tag other. This is licence identification, not review or admission:
commercial/research eligibility, entity threshold, all terms and custom-code
execution risks still require an explicit use-specific disposition.

### Native decision runtime fit-gap — 5 December 2026

C1/C4: prefer the publisher's text-only [d1-2B-GGUF revision](https://huggingface.co/LiquidAI/d1-2B-GGUF/tree/4a181094d1b6addfaa3a0956f78e7ab2aa406a0c)
and llama.cpp b11960 over loading the separate custom-code Transformers
checkpoint. Its card explicitly supports CPU/GPU and native
`/v1/systemone` choice, noul and score (not extraction, estimates or
multiple-selection). Do not substitute ordinary chat completions or
assume all GGUF builds preserve decision readouts/calibration.

The existing [StandardFlow qualification record](https://github.com/edithatogo/standards_check/blob/main/conductor/tracks/01-canonical-standard-pack/semantic-reconciliation-qualification.md)
binds the same Q4_0 checkpoint and Linux x64 runtime; observed [native run
45754736904](https://github.com/edithatogo/standards_check/actions/runs/45754736904),
artifact 15087556116. Historical development 36 cases: direct 15 correct,
19 abstained; directional 11 correct, 25 abstained; both zero false
equivalences. These are task- and threshold-specific, not a maintenance
qualification. Retain the observed result and existing exact hashes:
Q4_0 weight 1,049,617,728 bytes (publisher metadata), existing
StandardFlow SHA-256 `ba3f4f437746636dfd51e3b68d5a7858b56de44b54299a189f91c246db0a08ea`;
llama-b11960-bin-ubuntu-x64.tar.gz prior SHA-256
`31cc3a6bc638ac6c48dc4b1b74888f1eaadf3d14227c1e5f67daf9a49541d97a`.
Reuse exact pin and qualified existing harness design rather than another
download/runtime service. Verify complete asset bytes and release manifest,
rights for this workload, runtime isolation and hardware before execution.
Q8_0 (1,846,240,576 bytes) is a distinct quantisation-fidelity candidate;
its SHA-256 is not established here. No images or projection weights needed
for the text-only comparison if the native route proves this at load.

Joey 1's pinned [setup](https://huggingface.co/baselabs/joey-1/blob/87eb48acc94c1ed7ebc7bff6c66ca326ce578bf9/setup.sh)
and [readout](https://huggingface.co/baselabs/joey-1/blob/87eb48acc94c1ed7ebc7bff6c66ca326ce578bf9/readout.json)
require the documented CUDA image, OneJev revision
`81ce62f1597c91e46767d4d02d6ac2e18534fe94`, publisher serve.patch,
constraints and slot_lm readout (256 head dimension and slots).
Weights 5,443,677,680 bytes; the publisher-supported runtime is GPU
rather than CPU. Do not run its installer, patch or unreviewed upstream code
on a runner; any alternative CPU port needs full independent runtime,
readout, calibration and resource parity evidence. The BF16 Liquid
Transformers model is 3,836,417,920 bytes of weights and the pinned
config uses custom AutoModel/AutoConfig; the documented CPU float32 route
implies roughly double stored weight memory before overhead. No remote
code execution by default. Prefer the official GGUF route first.

The [maintenance comparison](https://github.com/edithatogo/repository-standards/pull/303)
adds a pure native binary choice request/answer diagnostic, not an inference
client. Keep the existing #260 containment and independent rights/runtime,
cost/egress and admission holds. Exact model identifiers and source metadata
are not verified local asset receipts. No new acquisition, inference,
hardware benchmark, licence clearance or production authority in this
increment.

Review reconciliation: the Q4_0 SHA-256 above has exactly 64 lowercase
hex characters and matches the current StandardFlow `scripts/lfm_development.py`
pin verbatim; this checks recorded identity, not downloaded bytes here.
The catalogue architecture tags deliberately reflect publisher representation
metadata (lfm3 for GGUF versus lfm3_vl for Transformers); both share d1-2B
lineage but need separate runtime/readout and modality qualification.

## 16 December 2026 — requested decision trial candidates

[Trial enrollment and native invocation plan](decision-trials-20261216.md) adds pinned Mammoth 27B, Elephant 9B and Nemotron 3.5 Decision 8B to the reusable queue. Source verification and enrollment are implemented; inference, held-out comparison and consumer admission remain independent gates.

### 16 December 2026 — portable native execution boundary

Fit-gap review identifies a shared response/recording contract as missing while task fixtures and scoring already belong to consumers. The [native trial package](../../../docs/native-decision-trials.md) adds typed normalization, an ordered digest-bound bundle, explicit replay, and a bounded local native recorder. The prospective synthetic canary is frozen in training/decision_models/canary before any pinned checkpoint run. This is a separate unqualified run ledger, not a replacement benchmark or qualification-result v1. Implementation and hosted CI evidence belong to the follow-up PR; actual pinned inference and held-out acceptance remain open.

### 16 December 2026 — free public execution only

The user limited the three requested candidate trials to free public runners. The [current policy](../../../docs/free-public-decision-runners.md) sets maximum spend to US$0, retains standard public GitHub offline validation, and permits a public anonymous ZeroGPU canary only with established free quota and capacity. The paid A100 proposal is cancelled, with zero jobs launched. Preserve the original three-response Elephant ledger and all frozen consumer inputs; unavailable resources defer new inference.

### 17 December 2026 — offline readiness and separate attempt ledger

C4 preparation now exports all three frozen canaries and all 12 prospective
requests into a new never-dispatched ledger. The offline readiness report checks
source/input bindings and distinguishes historical results, unknown current
resources and absent admission. It cannot authorize execution, reuse historical
responses as new results, infer a quota reset from time, or modify the halted
experiment. See the [preparation command](../../../docs/free-public-decision-runners.md#prepare-a-separate-experiment-offline).
C4 live inference, independent comparisons and consumer promotion remain open.

### 17 December 2026 — separate CPU/offload canary preparation

C4 adds a [disabled Nemotron BF16 CPU/offload condition](../../../docs/nemotron-cpu-canary.md)
with an explicit CPU admission schema, complete asset/tensor verification,
same-runtime sharded tiny-loader proof, external RSS/deadline supervision and
a complete four-request interruption ledger. The legacy CUDA gate and frozen
historical evidence remain unchanged. Only free public standard runners are
eligible, at US$0.

This is draft software preparation. Actual successful public software and
controller-aware resource receipts, the observed full CPU wheel lock and
independent review are prerequisites to enabling the condition. Trained-weight
downloads and inference remain held. A future canary does not close independent
task comparison or consumer qualification. The [draft PR #27](https://github.com/edithatogo/models_lang/pull/27)
is the review and hosted-test record; no local execution result is claimed.

The corrected resource receipt from [public run 49922492259](https://github.com/edithatogo/models_lang/actions/runs/49922492259)
is now frozen unchanged in this condition. Its 17 probe tests passed and cgroup
accounting is complete. Tiny software execution and its full observed wheel
lock remain pending; the full-checkpoint switch remains disabled.

### 20 December 2026 — actual software proof and bounded CPU execution readiness

The [PR26 software run 49922400245](https://github.com/edithatogo/models_lang/actions/runs/49922400245)
passed on 17 December: eight ordered responses, 24/24 random-weight forwards,
twelve offload entries and exits, and zero trained-checkpoint calls. PR26
merged on 19 December. The [frozen evidence](evidence/nemotron-cpu-preparation-20261217/README.md)
now binds its exact CI JSON receipt, the complete observed 42-wheel CPU lock
and the unchanged corrected resource receipt. Independent review and the
unchanged pure validators checked all request, source, runtime and raw-byte
bindings.

The [separate CPU condition](../../../docs/nemotron-cpu-canary.md) is enabled
for one explicit reviewed four-request experiment after fresh hosted checks.
Ordinary CI revalidates the frozen proofs without inference; source pushes and
merges cannot launch the trained-model job. Fresh capacity, same-runtime
sharded tiny loading, complete trained-asset/tensor verification, resource
supervision and the full interruption ledger remain mandatory. A completed
tiny proof is not evidence of full-model feasibility or decision accuracy.
C4 native outcome, independent task comparisons and consumer qualification
remain open until their own evidence is recorded. All legacy consumer pins,
historical results and US$0/free-public restrictions remain in place.

#### First bounded CPU experiment and serialization correction

[Run 50565325850](https://github.com/edithatogo/models_lang/actions/runs/50565325850)
at source `da3d111e902042330c4a5a77a70222a52847751e` stopped in the random
sharded-loader proof. Four resident responses and twelve software forwards
completed, but constructing the verified tensor-payload receipt passed a list
to a mapping-only digest function. Trained asset acquisition, loading and all
four native requests remained unattempted. The supervisor recorded an
application exception, with no memory or deadline stop.

The [failed experiment's five durable receipts and manifest](evidence/nemotron-cpu-50565325850/README.md)
are preserved with their original byte hashes. The repair wraps the ordered
payload records in a mapping, retaining every tensor name, hash and device.
A focused regression exercises the actual verified-load receipt path with
synthetic tensor bytes and runtime stubs. Fresh source review and hosted checks
precede any new explicitly triggered experiment; neither the failed run nor
its incomplete software proof is promoted or overwritten.

#### Trained CPU result and execution hold

The corrected [run 50566021716](https://github.com/edithatogo/models_lang/actions/runs/50566021716)
at source `2a888dd378d02831dd3c0be27b7a35f9ddfef245` passed the same-runtime
sharded proof (24/24 random forwards), verified all seventeen source/weight
assets and 309 BF16 tensors, and returned three complete native responses.
Its fourth frozen request was interrupted at the unchanged 300-second native
deadline. All four rows remain in the denominator. Eleven forward attempts
and ten completions are durable observations, with the last active primitive's
terminal outcome unknown. The raw `transport_unavailable` label is retained;
the supervisor establishes `native_deadline_exhausted`, not a network fault.

The [complete partial experiment](evidence/nemotron-cpu-50566021716/README.md)
binds its five durable receipts to the original manifest. Loading peak RSS was
5,763,162,112 bytes and native peak RSS 3,150,880,768 bytes, within the declared
bounds. The worker took 533.149500294 seconds overall. The complete four-request
canary failed its time bound; these three responses do not qualify the model.

Implementation and evidence reconciliation are complete for this bounded
condition. The full-checkpoint execution switch is disabled again, with an
explicit workflow output gate so held conditions allocate no native job.
Future execution requires a separate review; no automatic retry, changed time
budget, paid fallback or consumer promotion is introduced. C4's complete
three-candidate prospective comparison, independent task validation and
consumer qualification remain open. Elephant retains its three historical
ZeroGPU responses; Mammoth retains zero trained-model responses.

## 23 December 2026 — LFM3 speculative-decoding qualification extension

**Proposed; no model or consumer admission.** The 21 December [publisher release](https://www.liquid.ai/blog/lfm3-dflash2) and [benchmark description](https://huggingface.co/blog/LiquidAI/lfm3-dflash2) identify separate text and vision drafters, not standalone target models. The vendor reports 3.0–4.5x decode throughput under its particular 4-bit, batch-one conditions; this is discovery evidence, not measured task speed, energy or local compatibility. Extend C1–C7 under the incumbent `models_lang` owner; no new shared framework, worker or execution authority.

### Unchecked acceptance increments (within existing C1–C7)

- [ ] **C1 — Candidate and rights intake.** Reconcile the existing catalogue and record exact upstream revisions, target/drafter pairing, representation, licence/terms edition, asset hashes and runtime provenance for [LFM3-1.7B](https://huggingface.co/LiquidAI/LFM3-1.7B), [LFM3-VL-2B](https://huggingface.co/LiquidAI/LFM3-VL-2B), [text DFlash2](https://huggingface.co/LiquidAI/LFM3-1.7B-DFlash2), [vision DFlash2](https://huggingface.co/LiquidAI/LFM3-VL-2B-DFlash2), [text DSpark](https://huggingface.co/LiquidAI/LFM3-1.7B-DSpark), [vision DSpark](https://huggingface.co/LiquidAI/LFM3-VL-2B-DSpark) and separately versioned GGUF representations where published. Use the existing schema or reviewed additive extension; do not encode a drafter as an independent model. No unverified revision, licence, compatibility or approval claims; weights remain optional, not bundled or redistributed by default.
- [ ] **C2 — Runtime fit.** Distinguish target-only decoding, DFlash2 tree verification (publisher [Metal reference](https://github.com/Liquid4All/lfm3-metal)), GGUF single-path or other explicitly supported verification, and DSpark. Inventory actual device/OS/driver/memory/accelerator availability: Apple Silicon (including M4 and M5 separately), Windows, Debian 13 NAS and Android/Pixel candidates. Published M5/Snapdragon results do not establish Intel, CUDA, CPU, Pixel or generic Android compatibility. Unsupported or untested combinations stay explicit. Do not introduce downloads, new services or paid infrastructure through catalogue discovery.
- [ ] **C3 — Frozen task fixtures.** Reuse the existing consumer-owned contracts: documentary correspondence, scholarly layout and source-span extraction, abstract screening, benign visual description/judging, synthetic chronological evidence, and public research metadata. Separate target-model capability from decoder fidelity, freeze case/source-disjoint holdouts, permitted inputs, independent references, scoring and abstention. Preserve deterministic and small-model baseline arms.
- [ ] **C4 — Paired reproducible runtime comparison.** Identical target revision/quantisation, tokenizer, template, prompt, sampling and context; compare plain, supported DFlash2 and DSpark. Record greedy agreement, paired non-greedy distribution checks with predeclared tolerances/uncertainty (not identical seed outputs as a universal requirement), schema compliance, failure/timeout denominator, accept length, load/prefill/decode/whole-task latency, peak RAM/VRAM, thermal/energy observations and exact software/device identities. Keep unavailable metrics unknown, not estimated as measured. Actual device measurements require separate authorised runs; existing US$0/free-public policy, held trained experiments and disabled-by-default execution remain unchanged. No automatic dispatch or paid fallback.
- [ ] **C5 — Consumer utility.** Compare qualified target-only and accelerated profiles with deterministic/encoder, comparable small-model and stronger-model reference arms. Assess task-specific correctness, source grounding, recall/precision, critical omissions, abstention, calibration, human/agent-review time and cost per correct completed task. Predeclare minimum acceptable performance and uncertainty; acceleration must not trade away validity. Prefer simplest passing baseline, including no model. Retain adverse or null results.
- [ ] **C6 — Adapt only for a measured gap.** Prompt/structured-output or retrieval improvements before fine-tuning; do not assume a drafter transfers to a modified target, quantisation, modality or runtime. Any adaptation requires separate rights, fidelity and regression evidence.
- [ ] **C7 — Export and receiving gate.** Extend the existing versioned qualification receipt only if required; bind target/drafter/runtime/configuration/fixture/review identities, failures, expiry/invalidation and rollback. Share non-sensitive manifests and permitted aggregates; independent agent-panel review and existing expert/scientific or institutional review where required are distinct from source/receiving CI. No consumer default, endpoint, deployment or release is approved here.

### Consumer ownership and ordered handoffs

| Consumer / existing lane | Bounded proposed evaluation | Acceptance remains with |
|---|---|---|
| CiteWeft; neutral extraction and tabular/span grounding | Optional VLM for page/layout, table/footnote or entity proposals; verify coordinates and values against source | CiteWeft backend contract and independent reference evaluation |
| PelicanBench T07/T21 | Candidate visual semantic judge for composition, spatial relationships and readability, not image generation; compare human annotations and deterministic/stronger judge baselines | Existing judge calibration and modality owners |
| LearningFromHarm local-model protocol; rcagent T12/T13/T19 | Rights-cleared/synthetic event, evidence span and timeline extraction; not causation, preventability, negligence or autonomous investigation | Corpus owner and rcagent scientific/clinical gates |
| Align A10 | Optional selective proposal generation for standards/terminology; preserve exact evidence checks, deterministic veto and reviewed correspondences | A10 task owner and domain fixture owners |
| SearchRight frontier / screening / corpus handoff | Candidate PICO/study design, metadata and prioritisation; no unvalidated exclusion or search translation authority | Existing screening and corpus owners |
| Sourceright | Candidate citation/entity extraction via CiteWeft; verification remains provider-backed, no canonical CSL overwrite | Existing bibliographic verification owner |
| Rare Venomics | Public/rights-cleared source metadata, phenotype and evidence extraction proposals; not molecular analysis, linkage or diagnosis | Existing source/extraction and scientific gates |
| Digital Equity | Optional source ingestion; separately study offline edge inference, connectivity, hardware accessibility, energy, latency, task quality and distributional cost-effectiveness | Existing medallion/research owners; actual analyses in GitHub Actions, device measurements as versioned inputs |
| Toxsim / VENOM | Optional simulated dialogue over authored synthetic state; preserve deterministic clinical simulation and registry preparation boundaries; actual clinical record processing deferred to institutional approvals | Existing simulation/registry clinical review owners |
| Authentext / Scimapping | Meaning-preserving local editorial suggestions or topic/entity labels, only if current baseline gaps justify evaluation | Existing consumer owners |
| Dapane; Populate; SysPop | Use measured resource quantities and device-access distributions in independently reproducible cost and population models; never replace numerical engines with model output | Existing costing and population model owners |
| Hermes endpoint pack | Optional bounded auxiliary text tasks only; no principal coding agent or privileged action authority | Existing endpoint owner |
| Repository Standards F06/F04/F07 | Advisory ordinary document classification/structured evidence extraction; versioned runtime qualification and portable receipts, deterministic validation and measured cost/utility | Existing F06 role admission, F04 verification and F07 outcome owners |

This is an ordered programme dependency proposal, not new track numbering or acceptance. The first work is rights/revision intake and fit-gap review, then baseline/native qualification, then separately accepted consumers. Reuse the existing review, budget, source, privacy and publication gates. Consumers should not implement their own hardware harness or import model weights into their default dependency graph.

### 23 December intake and runtime-fit implementation receipt (candidate)

C1 has a bounded metadata increment: [catalogue](../../../catalog/candidates.json) now pins four target representations and eight separate speculative drafters; the prior unresolved text target is refreshed, and the other 17 historical model rows are unchanged. Exact model-card and licence references, Hub object IDs and sizes for selected assets, the intended target revision/representation and explicit unqualified status are recorded. These are publisher metadata, not downloaded asset SHA-256 hashes, an exact trained pairing proof, licence approval or runtime acceptance. The candidate preserves the two observed licence blob identities; both identify LFM Open License v1.0. Institutional and intended-use rights review remains open.

The existing offline decision-plan test module now includes catalogue invariants for separation of targets and drafters, immutable joins, all held states, and the vision GGUF projector. The pre-change catalogue had four unresolved target pins and no drafter collection; connector-side source validation checked the new counts, uniqueness, target joins and historical row preservation. This is not a claim that native Python tests or protected receiving CI passed. See [hardware profiles](hardware-profiles.md) for C2's pinned publisher/runtime fit evidence and the separate native tree/single-path/DSpark candidates. Actual device inventory, reviewed asset verification, toolchain/dependency acceptance, mobile receipt compatibility, agent-panel review and ordinary receiving checks remain open. No weights, inference, execution authorization, spending or downstream admission were introduced.

Next eligible increment: review the metadata/test candidate, obtain native offline CI evidence at the exact head, and reconcile the existing qualification-result contract with paired-decoder and mobile evidence requirements. Preserve existing v1 results and all held execution gates. Do not initiate native runs on the strength of discovery metadata.

### 23 December — portable paired-decoder receipt v1 candidate

C4/C7 contract implementation (source only): the [portable receipt schema](../../../contracts/paired-decoder-qualification.schema.json), [usage and evidence semantics](../../../docs/paired-decoder-qualification.md), [offline reference validator](../../../training/decision_models/paired_decoder_receipt.py) and [fictional contract tests](../../../training/tests/test_paired_decoder_receipt.py) are additive. Historical qualification-result v1 remains byte-for-byte unchanged. The profile identifies mobile OSes explicitly, binds the common target/device/runtime/conditions and separate drafter, retains every planned pair and both terminal/unknown outcomes, and reports greedy exact-token agreement separately from sampled-distribution analysis. A summary is not approval. Actual trace identities, execution order and rights require separate verification. The existing offline decision-trial workflow runs the new test module before the held historical preparation step; no new runner, inference, credentials, permission or dispatch is introduced.

Prior exact-head [run 51333937475](https://github.com/edithatogo/models_lang/actions/runs/51333937475) passed the catalogue/decision-plan and recorder steps but failed the subsequent historical Elephant preparation digest check (requirements.txt; 6 failures and 6 errors in its 14-test module). This historical failure is not repaired, rehashed or waived by the paired-decoder addition. The new candidate requires exact-head offline checks, independent agent-panel review, contract/schema fit-gap review by Repository Standards, resolution of the separate receiving blocker under its existing owner and ordinary protected receiving. No real measurements or model admission. C4/C7 remain unchecked.

### 23 December — historical source reconciliation and held text canary

**Historical receiving blocker.** The exact-head [paired-decoder run 51335439453](https://github.com/edithatogo/models_lang/actions/runs/51335439453) passed all eleven new receipt tests and the preceding catalogue and native-recorder steps. The subsequent historical preparation remained failed. Read-only Git path history identifies [original evidence import #18](https://github.com/edithatogo/models_lang/commit/a32ea500e09d9f0b5a5b8235c91f85d5ecd61e20) and [merged dependency update #29](https://github.com/edithatogo/models_lang/commit/85abd07eca4428fb80069650e3d12ec8ce23300e) as the two changes to Elephant requirements.txt. Decoding the exact Git contents and recomputing both Git blob identity and SHA-256 reproduced:

| Observation | Original archive | Current archive path |
| --- | --- | --- |
| Git blob | 7b63a44238277876d1f630436f2d1f3dfe2a9ef4 | 3e40cb8d2b690344f5b750acaca8ad9b6ae792e2 |
| SHA-256 | 7f5e12a2fa4d2031db6c336bb90cf17b0286b075c5e5a93ad3345bd67bca28d3 | 5977107be8c1472bfd0595b8c4cc51244dc1017c0a33ecc69ad63d6b84501973 |
| Bytes | 174 | 175 |

The historical source lock and original preflight status agree with the original bytes, not the current bytes. This identifies the recoverable original source but does not approve a replacement verification design. [Overlapping dependency PR #32 handoff](https://github.com/edithatogo/models_lang/pull/32#issuecomment-7994161304) records the evidence. The incumbent maintenance/receiving owner must separate immutable source-evidence recovery from maintained dependency updates, retaining checks against the original lock, an explicit disposition for the altered archive and all current supply-chain/security checks. No dependency rollback, scanner exclusion, installation of historical packages, historical rehash, historical-result substitution or failed-gate waiver is included here.

**C3/C4 prospective text preparation.** The [protocol](../../../training/decision_models/paired_decoder_canary/protocol.json), [fictional text inputs](../../../training/decision_models/paired_decoder_canary/fixtures.json), [separate reference answers](../../../training/decision_models/paired_decoder_canary/references.json) and [offline preparation script](../../../training/decision_models/freeze_paired_decoder_canary.py) freeze a bounded development canary. The eight fixtures cover literal fields, negation, chronology, missingness, numeric table values, versioned metadata, conflict and classification. The QAD-Q4_0 text target is compared separately with each Q4_0 DFlash2/DSpark drafter under greedy, batch-one conditions. Each condition has 16 planned pairs with reversed second-repetition case order and both first-arm orders per fixture (32 pairs/64 planned arm slots total). Neither condition is executable or qualified; no native observations exist. The plan builder binds canonical compact UTF-8 JSON input identities, validates target/drafter catalogue and asset pins, and emits no prompts or reference labels in the plan and no fabricated receipts. The existing offline workflow runs the six preparation tests and writes the held schedule before the unchanged historical check. This is an initial functional canary, not a held-out task-validity study, sampled-equivalence study or vision benchmark.

Before any real canary, review the frozen protocol and source bytes, device/build and tokenizer/template/asset/rights identities, exact runtime-specific decoder settings, token serialization and stopping convention, thermal/reset and clock method, resource bounds and independent review. The publisher reference revision is not a verified local build. Actual observations require separate authorisation; sampled equivalence and vision are deferred to separately reviewed protocols. C3/C4/C7 remain open and the native execution hold is unchanged.

### 23 December — held sampled and vision-language extension

Additive C3/C4/C5/C7 candidate stacked on the exact parent `bf9f649ce34d74dbeec702169acefc237d4dbf3e`; retain #33 and its independent-review packet without modification. The [extension protocol](../../../training/decision_models/paired_decoder_extensions/protocol.json), [vision fixture bytes](../../../training/decision_models/paired_decoder_extensions/vision-fixtures.json), [separate references](../../../training/decision_models/paired_decoder_extensions/vision-references.json), [offline plan/scoring reference](../../../training/decision_models/freeze_paired_decoder_extensions.py) and [statistical and modality semantics](../../../docs/paired-decoder-qualification.md) add 128 sampled text pairs, 32 greedy image-text pairs and 128 sampled image-text pairs (288 pairs/576 prospective arm slots). The original 32 greedy text pairs remain unchanged. No new benchmark observations or automatic dispatch. The separate sampled confirmatory precision calculation is not a scheduled experiment; its 5,176 pairs per condition is a conservative, provisional bounded-feature design requiring independent statistical and feasibility review, not a full output-distribution claim. The initial sampled canaries are descriptive only.

Vision uses exact LFM3-VL-2B GGUF target, matching vision drafters, the pinned F16 projector and eight authored synthetic still-image contrasts. Preserve raw image-byte digests, preprocessing, independent reference answers and per-fixture/contrast-group grounding; no text-only substitution. Actual LFM3 DSpark probabilistic verification and multimodal accelerated support remain unverified. Require native configuration evidence or retain unsupported status. Independent reviewers must inspect the images, answer labels, sampling design and actual runtime support, and confirm the parent/extension protected receiving and all existing native admission gates before any run. No consumer promotion, weight download, spending or new authority is introduced. Original C3/C4/C5/C7 acceptance remains open.

### 28 December — Liquid issue-triage producer preparation

Continue the existing C4 native recording boundary for Repository Standards
F03/F06 after received [consumer PR #736](https://github.com/edithatogo/repository-standards/pull/736),
commit `3f7abd1236011d8e7ee66c5be79cb77c525055f9`. The pinned Liquid LFM3
runtime reports a median ordinal score, while the shared contract previously
accepted only its probability-weighted expectation. It also serves the explicit
alias `liquid-d1-q4-research`, distinct from the model repository identity.

Package 0.2.0 adds an explicit median profile that retains the emitted score,
distribution and confidence, recording a separately named derived expectation.
Extended request bundles, run ledgers and reservations use version 2 and bind
the alias and score semantics. Existing version-1 records and expectation output
shapes remain unchanged. The version boundary prevents older readers from
silently ignoring the interpretation. Existing CUDA and Nemotron admission
remain separate: new profiles are refused by generic live admission before any
callback or transport is invoked.

The [held Liquid issue canary](../../../docs/liquid-issue-triage-canary.md)
reuses the received consumer's actual question catalogue and request ordering.
Four benign authored synthetic documentation cases cover zero through three
candidates, with 11 through 14 questions. Two ordered repetitions freeze eight
prospective requests and 100 answers, without oracle labels or model responses.
The fixtures preserve original snapshots, policy/request hashes, selected
consumer source hashes and expected asset/runtime references. The same shared
recorder handles offline preflight and explicit saved-response replay; it
retains all planned rows and keeps replay separate from inference evidence.

The protocol fixes prospective time, token, memory and input-size ceilings.
Actual expanded tokenization, context fit, runtime and weight-byte verification,
current capacity/isolation and native resource fit remain unknown. No model is
downloaded or executed by the wrapper or its CI step. The expected runtime
description is not an actual runtime receipt, and no existing binary-question
probe is promoted into mixed-workload qualification.

Source acceptance requires focused and compatibility tests, installed-package
typing, independent agent-panel review and the existing hosted checks. The
historical evidence-recovery chain, maintained dependency identities and other
consumer pins remain unchanged. The next runtime increment needs an explicit
Liquid workload admission, actual mounted identities, complete token counts,
external supervision and cleanup receipts; downstream use also needs a reviewed
immutable package pin and explicit response-profile support. Independent issue
labels, grouped holdout/calibration, reranker benefit, routine inference and F03
writer authority remain open. C4/C5/C7 are not completed by source reception.

### 29 December — Liquid CPU execution controls and natural cadence receipt

Continue the existing C4 producer boundary after received [producer #54](https://github.com/edithatogo/models_lang/pull/54)
at `195c374eb6cdc585dcfae538a4bd41f3bc308fe8` and [consumer #740](https://github.com/edithatogo/repository-standards/pull/740).
The [separate Liquid execution condition](../../../docs/liquid-cpu-canary.md)
adds a schema-3 admission for the exact eight-request, 100-answer frozen bundle,
preserving historical protocols, package profiles and Nemotron conditions.
Package 0.3.0 retains native median, full distributions, raw usage and alias
bindings; no consumer pin is silently moved.

Implementation covers pinned asset/archive verification, actual executable and
process identity, a source-bound named decision-template renderer, actual
pre-inference tokenizer counts and an isolated standard public CPU service.
Kernel cgroup memory limits and zero swap accompany separately labelled sampled
RSS. Absolute preparation/request/aggregate deadlines and a 640-second active
limit reserve 20 seconds inside the unchanged 660-second total. Durable
reservations, complete interrupted ledgers, final receipt binding, no-overwrite
publication, partial evidence and owned-service cleanup retain failed attempts.

The workflow defaults to offline checks. Its native job needs a first-attempt
manual dispatch from received public `main`, an explicit input and the enabled
condition. **The condition remains disabled:** use-specific eligibility under
the pinned LFM Open License v1.0 is unresolved. Personal-only use, employer
eligibility, actual token counts, runtime fit and native answers are not assumed.
Source tests and receiving checks do not close that factual gate. Rights can be
recorded while execution stays held; the next admitted measurement is one bounded
canary under the original limits. C4/C5/C7 and consumer task-quality and writer
authority remain open.

The consumer's existing Local agent maintenance workflow separately has a
successful natural [`schedule` receipt, run 52404089585](https://github.com/edithatogo/repository-standards/actions/runs/52404089585)
on `aad7b397f8d818305917c0655f37400a0b8b79ac`, created
`2026-12-28T22:59:54Z` (29 December 08:59:54 Brisbane). Its deterministic checks
passed and model startup/agent loop were skipped. Active cron remains
`43 0,12 * * *`, configured for 10:43 am and 10:43 pm Brisbane. One receipt does
not establish sustained twice-daily execution, which slot produced it or a
provider cause. Cadence receiving remains with Repository Standards F03/F06;
this record adds no scheduler and dispatches no replacement run.

### 29 December, 11:44 Brisbane — owner-confirmed Liquid canary enablement

The owner instructed continuation and confirmed, "I can use liquid in this
context." Record that confirmation as the use-specific eligibility basis for
the exact authored synthetic issue-triage functional canary. This supersedes the
unresolved rights status recorded when [#55](https://github.com/edithatogo/models_lang/pull/55)
was received at `6dccc405b652828030e6ac7521ec62c0da967985`; it does not change
the historical receipt or infer personal, commercial, entity or revenue facts.

The separate execution condition is enabled with
`rights.disposition=synthetic_research_permitted` and the owner's stated basis.
The original protocol and fixtures, eight requests/100 answers, model/runtime
pins, score semantics, time/memory/token ceilings and US$0 policy are unchanged.
The workflow input remains false by default; only a first-attempt explicit
manual dispatch on received public `main` can enter the native job, and the
worker must still verify every actual asset, tokenizer, controller and process
prerequisite before inference. Offline plan/test behavior remains non-executing.

The next action after independent review and receiving checks is one bounded
native canary, preserving full and partial evidence and owned-service cleanup.
No runtime fit, native response, task accuracy, calibration or reranker benefit
is claimed by owner confirmation or source enablement. C4/C5/C7 and consumer
qualification and writer authority remain open pending their actual evidence.

### 29 December — first Liquid execution receipt and diagnostic correction

Owner-confirmed enablement [#56](https://github.com/edithatogo/models_lang/pull/56)
was received at `03e24ebfa47ded786a1fa8dfe860045ebe72a397` after 79 hosted
offline tests and independent review. Reviewed, published, hosted and received
trees matched `c5e4ade56635009ff2761f7fbdf5a53133ce9672`.

The authorized [manual run 52428451765](https://github.com/edithatogo/models_lang/actions/runs/52428451765),
created at 11:51:35 am Brisbane, verified the frozen model/runtime bytes and
actual service controls but stopped in GGUF metadata validation before server
startup. It attempted zero of eight requests and received zero of 100 planned
answers. Cleanup was confirmed; qualification remains unqualified. The
[original eight-file evidence](evidence/liquid-cpu-52428451765/README.md) is
preserved unchanged, with every manifest entry verified against the original
artifact. The receipt's generic `PromptError` does not identify the failed
metadata check; no cause is invented and no model fit is claimed.

The next ordinary correction preserves the fixed rejection code, failure
phase and bounded metadata observations. It changes no admission check,
template identity, asset, frozen workload, budget or workflow default. Offline
tests require rejection before any version command, server process or request.
After independent review and receiving, a distinct manual run can expose the
actual metadata discrepancy under the same condition. There is no automatic
retry, replacement of this failed evidence or consumer promotion.

### 29 December — identified merge-table reader limit

Diagnostics [#57](https://github.com/edithatogo/models_lang/pull/57) were received
at `f45c108f4d11b75daabd244ed5cca2e10c70c6f9`, matching independently reviewed
tree `922eefc87eea9290d46bc641e5f41375955de956`, with 82 hosted tests passing.
The subsequent [manual run 52429364527](https://github.com/edithatogo/models_lang/actions/runs/52429364527)
identified `gguf_array_limit` while reading `tokenizer.ggml.merges`. Captured
profile values match expectations and vocabulary arrays have 128,000 entries;
the named template was not yet reached. No model server or native request
started. All eight request rows/100 planned answers remain, with cleanup
confirmed and qualification unqualified. [All nine original artifact files](evidence/liquid-cpu-52429364527/README.md)
are preserved with verified manifest and ZIP identities.

The ordinary reader correction consumes only the non-retained, named merge
string array within the original 32 MiB metadata limit, using a count bound
derived from remaining bytes and checking each string's length/truncation.
Vocabulary/other array limits, exact metadata/template validation, model and
runtime pins, frozen workload, controller and native budgets are unchanged.
The next distinct manual run follows independent review and source receiving;
it retains its own result and does not replace either failed preparation run.

### 29 December — complete metadata admission and runtime argument correction

The merge-table reader [#58](https://github.com/edithatogo/models_lang/pull/58)
was received at `b353f2e5dd4a550b6fa5641f49e242a0804da3ec`, matching reviewed
tree `63e5a4c299607944db4748c0fd48e2a63f37512e`, with 84 hosted tests passing.
[Manual run 52430215977](https://github.com/edithatogo/models_lang/actions/runs/52430215977)
then admitted all metadata and the exact named template, consuming the actual
293,320-entry merge table within the unchanged byte bound. The verified runtime
rejected the unsupported `--no-mmap` argument during server startup. Zero of
eight requests/100 answers were attempted; cleanup was confirmed and no OOM
occurred. [All ten original artifact files](evidence/liquid-cpu-52430215977/README.md)
are preserved with independently verified ZIP and manifest identities.

The exact pinned parser and loader support `--load-mode none` for the intended
ordinary allocated loading. The shared worker/admission argument tuple adopts
that spelling and its derived digest; regression coverage rejects historical
argv and auto/mmap substitutions even with a recomputed digest. All model,
runtime, condition, workload, time/memory/token, isolation and spending bounds
remain unchanged. A distinct manual run follows independent review and source
receiving. Metadata admission is observed; model loading, tokenization, runtime
fit, native answers, task quality and consumer promotion remain open.

### 29 December — all native answers observed; final supervision failed

The runtime argument repair [#59](https://github.com/edithatogo/models_lang/pull/59)
was received at `2948ed0e419630b1cd05543ea04f6069af948fe3`, matching reviewed
tree `d6922fe9134623930466ea56bca781920515ebd8`, with all 85 hosted Liquid
tests and seven applicable checks passing. The separate consumer
[benchmark #744](https://github.com/edithatogo/repository-standards/pull/744)
was received at `d351a76c1964af2f12f6fb899951c5ebd890611e`, after protected
receiving and 4,452 passing hosted tests with 125 explicit skips. It uses the
unchanged D03 authored cohort and native 0.2.0 dependency; it supplies no model
observations or ranking-quality qualification itself.

[Manual run 52434072150](https://github.com/edithatogo/models_lang/actions/runs/52434072150)
then loaded the model, measured actual complete prompt tokens, entered native
admission and returned all eight valid responses/100 answers. Native work took
270.751 seconds; every request was below 60 seconds and every complete input
below 8,192 tokens, with exact native usage agreement. The
[eleven original artifact members](evidence/liquid-cpu-52434072150/README.md)
are preserved with independently verified ZIP and manifest identities. The
original raw candidate remains identifiable at [unreceived #60 source
05e4f93](https://github.com/edithatogo/models_lang/tree/05e4f9382c290cd8c6fe8132c99f0dae8bdbe03b/conductor/tracks/local-model-qualification_20261108/evidence/liquid-cpu-52434072150);
the later compacted receipt does not replace the original failed run.

The overall result remains failed and unqualified: a supervision `ValueError`
occurred during cleanup, after the last verified resource observation and
before final worker cleanup/terminal-memory proof. External cleanup succeeded.
The highest retained cgroup peak is 1,202,147,328 bytes, higher than the report's
top-level peak; no complete terminal peak is inferred. Successful native
responses are retained without changing the failed supervision status.

The next source increment addresses ordinary exited-descendant RSS sampling
while preserving strict live/unknown-process observations and every controller,
deadline and terminal-evidence requirement. It requires independent review,
receiving and a distinct bounded manual run. Actual task accuracy, calibration,
grouped holdout, multi-candidate reranker benefit and operational admission
remain open. The owner-confirmed use basis and all frozen limits are unchanged.

### 29 December — runtime repair separated from evidence receiving

The independently reviewed runtime repair passes all 92 offline and hosted
Liquid tests. The original combined [#60](https://github.com/edithatogo/models_lang/pull/60)
remains unreceived because its shared privacy job reports 304
`generic-api-key` findings in the newly preserved evidence. The log is truncated;
not all matches have been classified. The original bytes and failed check are
retained. They are not copied into this runtime-only source increment.

The unchanged two-file runtime repair and its documentation proceed through
ordinary receiving independently. No scanner rules, pins, admission registry,
workflow, model condition or workload budget change. A passing fresh canary
will establish functional execution only; evidence receiving and task-quality
qualification remain separate recorded work.

### 29 December — bounded Liquid execution and exact consumer replay passed

[Repair #61](https://github.com/edithatogo/models_lang/pull/61) was received at
`960c5b3d8d21398532200169c6c5bc6f0944687e`, matching independently reviewed
and hosted test-merge tree `9dac947dc014662563e94ed53e61848535c94cce`.
All 92 hosted Liquid tests, six applicable PR checks and four post-merge push
workflows passed. The separate raw-evidence #60 remains unreceived.

[Manual run 52437603316](https://github.com/edithatogo/models_lang/actions/runs/52437603316)
then passed all eight native requests and 100 answers, including successful
worker exit, verified terminal-memory proof and confirmed owned cleanup. Native
work took 156.946 seconds, with the longest request 27.875 seconds and verified
kernel memory peak 1,202,970,624 bytes. Every frozen limit remains unchanged.
The original artifact ZIP and all ten manifest entries were verified and the
unchanged archive was checkpointed in the owner's saved files.

The exact consumer 0.2.0 replay also passed for all eight rows and 100 answers.
All actual advice was maintainer review; no row was eligible for reranking and
no reranker observation was created. The native canary remains unqualified for
task accuracy, calibration, ranking benefit and routine service admission.
The [complete functional receipt and remaining work](liquid-cpu-functional-receipt-20261229.md)
records the artifact identity, actual measurements, source/consumer bindings,
unchanged earlier failures and separate evidence-receiving boundary.
