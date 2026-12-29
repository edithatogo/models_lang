# Deployment and evaluation matrix (candidate configurations)

**Status: planning matrix, not hardware qualification.** Device capacity, supported backends, licences and context length must be measured on the exact model revision, engine revision and quantisation. Weight memory alone omits KV cache, runtime overhead, other processes and concurrency. MLX is a framework; Apple Metal and NVIDIA CUDA are accelerator stacks.

| Host | Architecture | Device/backend | Candidates for initial smoke tests | Hard gate |
| --- | --- | --- | --- | --- |
| Windows | x86_64 | RTX 4060 8 GB / CUDA; Ollama, llama.cpp, WSL2 | LFM3-1.7B, d1-2B, Qwen3.5-4B; 9B quantised only if fully resident at test context | Verify VRAM and context; fail rather than silently CPU-offload for a GPU-only profile |
| Windows | x86_64 | RTX 4060 Ti 16 GB / CUDA | MiMo-V2.6-Distill-Qwen-9B, LFM2.5-8B-A1B; LFM2.5-24B-A2B candidate | Residency, quantisation and actual supported kernels |
| Windows | arm64 | Snapdragon CPU, Vulkan/NPU when supported | Small models and backend capability probes | Do not assume GPU/NPU model support from generic ARM64 compatibility |
| Linux | x86_64 | NVIDIA CUDA 24–32 GB | Qwen3.8-27B Q4, LFM2.5-24B-A2B Q4 where compatible | Prefill throughput and actual context memory; compare retrieval |
| Linux | x86_64 | NVIDIA CUDA 48–96 GB | Qwen3-Coder-Next, 27B/31B general reasoning and several smaller specialists | Total MoE weights, multi-GPU/serving constraints |
| Linux | arm64 | CPU; NVIDIA CUDA on supported devices | Small models plus target-specific model/backend tests | Record exact SoC, driver and accelerator variant |
| macOS | arm64 | Apple Silicon Metal/MLX; 16 GB unified | LFM3-1.7B, d1-2B, Qwen3.5-4B; 9B optional | OS memory headroom, swap and native decision-type support |
| macOS | arm64 | Apple Silicon Metal/MLX; 32–64 GB unified | 9B, LFM2.5-24B-A2B, Qwen3.8-27B with appropriate quantisation | Unified memory budget and supported model implementation |
| macOS | arm64 | Apple Silicon Metal/MLX; 96–128 GB+ unified | 27B/31B models; Qwen3-Coder-Next if full model fits | Sustained bandwidth, long-context cache and concurrency |
| Any | x86_64/arm64 | CPU-only, llama.cpp/OpenVINO as supported | Baseline 1B–9B quantised | Throughput and latency; do not claim interactive feasibility by fit alone |

## Required comparisons

- Separate **prefill**, **generation**, **decision scoring** and **end-to-end task** latency. d1 decision classification may not be equivalent to generative JSON classification; benchmark both.
- Compare native Transformers, GGUF/llama.cpp, MLX and quantised variants without assuming feature parity (particularly d1's answer types).
- Compare long-context full-record processing against retrieval + reranking at the same budget; include distant-evidence and contradictory-context tasks.
- Record no-egress execution, third-party inference fallbacks, model and runtime licences, exact commit IDs, weight checksums and a downgrade/rollback method.
- Disallow a 'supported' status until actual execution demonstrates the required modality, tool schema, context and accuracy on an accessible device. Mark absent hardware `unverified`, not `passed`.

The benchmark engine should use reusable existing frameworks where fit for purpose (e.g. llama.cpp or vLLM serving, pytest for task cases, standard metrics libraries and established LM evaluation harnesses); do not write a new inference backend.

## LFM3 target/drafter profile discovery — 23 December 2026

All profiles remain **unverified locally; execution disabled**. The [pinned catalogue](../../../catalog/candidates.json) distinguishes four target representations from eight speculative drafters. A representation or publisher lineage is not an exact runtime admission.

| Candidate runtime profile | Publisher evidence / limitation | Local qualification prerequisite |
| --- | --- | --- |
| GGUF target-only | Publisher target cards; exact files and projection where applicable in catalogue | Actual runtime build, platform, quantisation, context and source-verified assets |
| DFlash2 native Metal tree | [lfm3-metal pinned README](https://github.com/Liquid4All/lfm3-metal/blob/18ba8fc8eec73050854254702af37084de235d28/README.md), Metal 4 neural accelerators, Apple GPU family 10 or newer; Mac M5/M6, iPhone A19/A20 with iOS 27+ | Exact accessible device and toolchain; engine and preparation dependency audit, no automatic downloads; separate plain/accelerated conditions |
| DFlash2 GGUF single-path | [Pinned text drafter card](https://huggingface.co/LiquidAI/LFM3-1.7B-DFlash2-GGUF/blob/d061c25fbbc1c516a1e0ff077e0195bf860d2277/README.md) and [vision card](https://huggingface.co/LiquidAI/LFM3-VL-2B-DFlash2-GGUF/blob/029d22bdaef815fd6ec44e9a6b01521b947a1729/README.md); publisher test with llama.cpp 1.2.0, [observed test/conversion revision](https://github.com/ggml-org/llama.cpp/commit/08c00f2becc85024ef5cb4d705e402bf9a65b0a0) | Build and accelerator-specific smoke evidence; matched QAD target/quantisation, vision projector, asset checks; no native tree throughput extrapolation |
| DSpark GGUF | [Pinned text card](https://huggingface.co/LiquidAI/LFM3-1.7B-DSpark-GGUF/blob/b97c93b75ee67b3dc0d59aa81f30026581e99475/README.md) and [vision card](https://huggingface.co/LiquidAI/LFM3-VL-2B-DSpark-GGUF/blob/72de8b7c68c5d25a7e08ec09ffaf38033d5f8575/README.md), publisher-tested llama.cpp 1.2.0; alternative for lower-compute hardware | Separate drafter and target pins, runtime-specific support, exact device test; do not infer M4 native Metal-engine support |
| Snapdragon NPU | [Publisher reference device](https://www.liquid.ai/blog/lfm3-dflash2), Snapdragon 8 Elite Gen 5 / Galaxy S26 Ultra | Actual compatible vendor runtime and accessible device; Android/Pixel compatibility and export remain unknown |

For the candidate host estate, distinguish Mac M5+ from M4/earlier; Windows CPU/CUDA and Debian NAS CPU from each other; Pixel/Android from the publisher's Snapdragon NPU. No actual host, accelerator, memory, driver, battery or throughput inventory has been collected. The native Metal reference is not a generic MLX implementation. Preserve target-only comparisons; the existing GitHub public runner policy supports bounded offline contract validation, not inference or paid fallback.

The current v1 qualification-result contract already allows additive runtime/provenance fields but its OS enumeration does not represent Android/iOS. Do not label mobile runs as Linux/macOS to fit it. Review a backward-compatible, separately versioned mobile/paired-decoder receipt before admitting any such observation; do not change existing results or the current native decision contract here.

## Current reconciliation — 29 December 2026

The preceding sections retain the historical candidate matrix and discovery
state. Use the [QS-04 current plan and evidence matrix](../qualification-system_20261229/qs04-devices-runtimes.md)
for implementation status. The separate paired-decoder receipt now represents
Android/iOS explicitly; this schema support does not establish device access or
native compatibility.

Actual historical public CPU capacity, Liquid's bounded functional pass,
Nemotron's incomplete CPU/offload experiment and the earlier synthetic OpenVINO
timings are recorded separately from candidate hardware profiles. Existing
public-runner native conditions have their own limits; the earlier LFM3 planning
statement is not a blanket prohibition on those received conditions. LFM3 asset
bytes and software preflight were observed, while paired native results remain
absent from the current record.

The current session has no configured connection to the user's personal
Windows, Mac, NAS or mobile devices. The inventory collector and six-label
standard hosted workflow were received in [PR #69](https://github.com/edithatogo/models_lang/pull/69),
with all six hosted collections passing. Personal-device measurements require an
accessible connection or a receipt collected on that device; neither a hosted
runner result nor the local executor substitutes for that evidence.

**Ownership update — 29 December 2026:** the user subsequently confirmed,
"I'll test my own devices locally." Personal-device inventory and runtime
testing are now the user's local follow-up using the collection instructions.
No connection provisioning is requested. Hosted runtime work continues
separately, and returned local receipts will require validation before any
device or model support claim.

## Native evidence update after #80 — 29 December 2026

The earlier reconciliation above is retained as a historical checkpoint.
The [current QS-04 evidence matrix](../qualification-system_20261229/qs04-devices-runtimes.md)
now includes corrected text load readiness for all three profiles in run
`52479507213` and two preserved native greedy failures. The later greedy run
`52484516541` completed five arms, failed one and left 58 unattempted; two of
16 DFlash2 pairs matched tokens and stop types with positive draft activity.
DSpark was not reached. These observations do not establish complete decoder
fidelity, task quality or support on any personal device.

Lifecycle and terminal-accounting corrections and the held sampled source
contract were received in #80. The exact checksum producer review is received
in Repository Standards #772; consumer pin receiving and a fresh full-history
audit remain required before another manual native observation. Personal-device testing remains the
user's local follow-up. Sampled and vision native results remain absent.

## Receiving and audit update after #81 — 29 December 2026

The preceding entries remain historical checkpoints. [PR #81](https://github.com/edithatogo/models_lang/pull/81)
received the exact Repository Standards #772 pin and offline sampled replay at
`0c6921281761e7c4829e18a3548d3aaa5ddd3b8c`. Its eight applicable PR checks
and all six receiving push workflows passed; two automatic native jobs were
skipped. The [fresh manual full-history audit](https://github.com/edithatogo/models_lang/actions/runs/52501907316/job/162425681522)
on that source, attempt 1, succeeded with 18 detected / 18 reviewed / zero
blocking Gitleaks findings. Presidio covered 497/501 files, with 208 advisories
and zero blocking findings. Four historical binary gaps remain, as listed in
the [current QS-04 audit note](../qualification-system_20261229/qs04-devices-runtimes.md#consumer-81-received-full-history-audit-completed).
The original failed audit and both native failures remain unchanged.

The [third native greedy job](https://github.com/edithatogo/models_lang/actions/runs/52502286928/job/162427170265)
is in progress on that exact source, manual attempt 1; no result is known.
Received source and an active hosted job establish no additional device
support or decoder-fidelity result. Personal-device testing remains the user's
local follow-up, with no connection provisioning requested. Sampled and vision
native results remain absent.

## Third greedy run independently verified — 29 December 2026

The preceding in-progress entry is retained as a historical checkpoint.
[Run 52502286928](https://github.com/edithatogo/models_lang/actions/runs/52502286928/job/162427170265)
completed on received source `0c6921281761e7c4829e18a3548d3aaa5ddd3b8c`,
manual attempt 1. Independent verification confirmed 64/64 arms complete,
16/16 pairs matching returned tokens and stop types per method, positive draft
activity in every accelerated arm, and all cleanup/rest proofs. Archive and
registry receiving remain pending. The original receipt retains
`native_qualification: false` and `admission: none`.

This is one complete hosted greedy observation; C4 run-twice reproducibility
remains open. Both earlier failed native runs remain unchanged. The result
does not establish personal-device support, sampled/vision behavior or
independent task quality. Personal-device testing remains the user's local
follow-up. Detailed counts and remaining receiving work are in the
[current QS-04 note](../qualification-system_20261229/qs04-devices-runtimes.md#third-native-greedy-observation-independently-verified).

## Fourth greedy repeat and two actual hosts — 29 December 2026

The preceding checkpoints remain unchanged. The
[fourth-run record](../qualification-system_20261229/evidence/native-greedy-20261229/run-52505309411/README.md)
on source `a821010dd77dd107ccb457929ac8157a6c85b5dc` preserves a failed
result: 38 completed, one failed and 25 unattempted arms. DFlash2 completed
16/16 matching pairs; DSpark completed 3/16 before a missing live cleanup RSS
observation. All attempted cleanup/rest and zero-exit proofs remain valid;
they do not repair that failure. The underlying reader exception is unknown.

| Actual run | Observed CPU | Selected CPU library |
| --- | --- | --- |
| `52502286928` | Xeon Platinum 8573C | `libggml-cpu-sapphirerapids.so` |
| `52505309411` | Xeon Platinum 8370C | `libggml-cpu-icelake.so` |

Both hosts were standard public Ubuntu 24.04 x86_64 allocations with four
CPUs. The independent comparison matches all 32 corresponding DFlash2 output
token arrays, contents, stops, prompt identities and scoring records. This
supports repeated output under the declared public host class, not identical
device/backend replication. DSpark and the full condition have only one
complete run. No personal-device support or general performance claim follows.

The evidence and thirteen-record functional registry are prepared for receiving.
Diagnostic-only and disabled sampled source are not yet received; sampled
activation, vision and task qualification remain open. Personal-device inventory
and runtime testing remain the user's local follow-up, with no connection
provisioning requested.

## Native evidence receiving — 29 December 2026

[PR #83](https://github.com/edithatogo/models_lang/pull/83) subsequently received
the third and fourth compact bundles, their complete-archive references and
thirteen functional records at `e999a63112bcd97352d3da0a175bf075d310fc2c`, tree
`de1001a1d8d1e8a8032bd83b0e66699af5649fd4`. All six PR checks and all eight
receiving checks passed. The historical outcomes and
two distinct observed CPU/backend profiles above are unchanged.

Diagnostic-only and disabled sampled collector/strict-receiver/manual-workflow
source are prepared for receiving. Both sampled switches remain false and the
activation reference is null; real activation remains separate. Vision,
full-condition repetition and independent task qualification remain open.
Personal-device testing remains the user's local follow-up.

## Sampled source and separate activation — 29 December 2026

[PR #84](https://github.com/edithatogo/models_lang/pull/84) subsequently received
the diagnostic correction, disabled sampled collector, full ledger, exact
export and strict receiver/workflow at `26c4a6df3feaadc7ccd5bdd2e6b7445e8feb875e`.
Nine applicable PR checks and eleven receiving checks passed; three native
jobs were skipped on each event. The
[separate activation](../qualification-system_20261229/evidence/native-sampled-activation-20261229/activation.json)
binds that source for one bounded manual diagnostic after its own receiving.
No native sampled result is asserted. The denominator and failed greedy result
remain intact; personal-device testing remains the user's local follow-up.

## Sampled dispatch and vision load source — 29 December 2026

[PR #85](https://github.com/edithatogo/models_lang/pull/85) received the sampled
activation at `a519efb1c4577c150fe97a4e292cdf81faae2f89`. All nine applicable PR
checks and eleven receiving checks passed, with three automatic native skips
on each event. One manual first-attempt
[sampled observation](https://github.com/edithatogo/models_lang/actions/runs/52515117129/job/162470708808)
was dispatched on that exact source; its final evidence requires separate
receiving. The original complete and failed greedy results remain unchanged.

The [vision load source](../../../docs/paired-decoder-vision-load-only.md) now
implements four-asset preparation, three-profile readiness, exact source
receiving and a manual workflow, with both switches false and activation null.
It makes no image-encoding or completion request. The source increment retires
the current sampled gate because shared helpers change, retaining the original
activation and dispatched source. Personal-device tests remain user-owned.

## Sampled failure and vision load activation — 29 December 2026

The [sampled receiving bundle](../qualification-system_20261229/evidence/native-sampled-20261229/run-52515117129/README.md)
preserves failed run `52515117129`: 70 completed, one failed, 121 unattempted and
64 unsupported slots; 35 DFlash2 pairs and 71 retained responses. Arm `070`'s
required cleanup RSS observation was unavailable. The exact reader guard and
process/thread transition remain unknown; its later cleanup and zero exits do
not repair the failure. The bundle is prepared for receiving.

Vision load source was received in #86 at
`8d3661f98bd821644538a2691ce97b222ee51e01`. Its separate activation candidate
binds that source/tree for three-profile load readiness only; native vision
load evidence is still absent. Image preprocessing and native image inference/
replay remain held. These hosted changes add no personal-device observation;
local inventory and runtime tests remain user-owned follow-up.
