# QS-04: devices and runtimes

**Status: implementation in progress; device, decoder and task qualification remain open.**
This is the current C2/C4/C5 work plan within the
[qualification-system track](index.md#qs-04--device-runtime-and-optimisation).
Initial source reconciliation used `9a44504074cf29beeb7e979b310648ec3e623882`.
Preserve the earlier [hardware planning matrix](../local-model-qualification_20261108/hardware-profiles.md)
and all original observations. This document separates current status from that
historical record.

## Scope and access

The user requested completion of QS-04. Progress the existing inventory and
runtime lanes, collect evidence where an actual execution route is available,
and identify the remaining condition-specific requirements. No new inference
backend, parallel evaluator or speculative lifecycle framework is required.

The current-session access check found no Tailscale CLI/socket, SSH configuration
or agent, or installed remote executor for personal devices. An SSH executable
is present but supplies no configured target or connection. Windows, Mac, NAS
and mobile measurements cannot be collected from those machines through this
session. A connection or a receipt collected on the relevant machine would
resolve that access limitation; it is not an additional approval requirement.
GitHub source and CI access is available, and the current local executor is a
separate inventory target. Its observations must not be attributed to the
user's devices or to a fresh GitHub runner.

## Current evidence matrix

| Profile or lane | Evidence-supported state | Remaining requirement |
| --- | --- | --- |
| Current local executor | Available for read-only inventory; collection in progress | Actual bounded receipt, including unknown capacity where host/controller accounting is incomplete; no model support inferred |
| Personal Windows x64/ARM64, Linux/NAS, Mac and mobile devices | No connection available in the current session | Actual device access or a locally collected inventory and exact runtime receipt |
| Historical public CPU resource probe | Run `49922492259` records AMD EPYC 9V74, four logical CPUs, memory/disk and complete cgroup accounting | Fresh capacity and exact device/software observations for each new run |
| Liquid d1 public CPU condition | Run `52437603316` passed the bounded eight-request/100-answer functional canary with terminal-memory and cleanup proof | Task quality, other devices and routine service admission remain unqualified |
| Nemotron public CPU/offload condition | Run `50566021716` completed three of four responses; the fourth reached the native deadline; further trained execution disabled | A complete condition is absent; retain the original incomplete result and separate execution state |
| Windows OpenVINO experiment | Actual tiny synthetic-network conversion, quantisation and timing observations; INT8 mean latency exceeded floating-point mean latency | Exact CPU/device identity and real-checkpoint quality/fidelity are absent from that result |
| LFM3 text/vision assets | Seven of seven historical file-byte checks matched; temporary weights were deleted | Verify current local assets before a run; metadata and earlier checks do not establish current possession |
| LFM3 runtime/reader preflight | b13358 executable invocation, text GGUF metadata and software-library observations received | Actual model-load libraries, native tokenizer/template behavior and decoder operation |
| Paired runtime implementation | Inert integration #45, fixed session #46 and held load-only controller #50 received | Load-only enablement and actual condition-bound evidence; paired inference is a separate path |
| Paired greedy, sampled and vision results | Frozen schedules and offline validation exist; no native paired results recorded here | Complete observed condition-specific outcomes, including failures and unsupported behavior |

Sources: [public CPU resource receipt](../local-model-qualification_20261108/evidence/nemotron-cpu-preparation-20261217/public-cpu-resource-preflight.json),
[Liquid functional receipt](../local-model-qualification_20261108/liquid-cpu-functional-receipt-20261229.md),
[Nemotron result](../../../docs/nemotron-cpu-canary.md),
[OpenVINO latency record](../../../training/fine-tuning/cpu-latency-verification.md),
[LFM3 asset/software record](../local-model-qualification_20261108/evidence/lfm3-gguf-preflight-20261224/README.md)
and [reader/library record](../local-model-qualification_20261108/evidence/lfm3-gguf-preflight-20261224/reader-library-summary.md).
These historical records are not fresh measurements. A declared runtime,
installed package or available executable does not establish exact-model support.

## Phased acceptance

| Phase | Concrete work and acceptance | What remains separate |
| --- | --- | --- |
| 1. Actual inventory | Collect and validate OS/ISA, explicit device identity, physical RAM, host-available memory, controller-effective capacity, accelerator/unified memory, driver/kernel/runtime observations and methods. Unknown or unavailable fields remain explicit. Bind the receipt to the exact host and time. | Inventory does not authorise inference or qualify a model. Personal-device collection awaits the observed missing connection. |
| 2. Native load readiness | Continue the received bounded load-only controller with exact verified assets, runtime, CPU affinity and template/tokenizer witnesses. Retain standard, DFlash2 and DSpark readiness, libraries, resource observations and cleanup separately. | Readiness and CLI option presence do not prove draft use, inference fidelity or task quality. |
| 3. Greedy text | Reuse the frozen 32-pair/64-arm schedule. Each method needs all 16 planned pairs complete with exact returned-token agreement for its functional fidelity endpoint; record actual positive draft activity, shared configuration, correctness, latency and every failed/unattempted slot. | Eight authored cases and repetitions are not independent task qualification; timing is descriptive for this condition. |
| 4. Sampled and vision | Reuse the existing 288-pair/576-arm extensions only for exact supported native paths. Bind the sampler, image/projector, preprocessing, raw observations and full planned denominators. Preserve unsupported conditions explicitly. | The initial sampled canaries are descriptive. Seed equality, small repeated fixtures and aggregate correctness do not establish distributional equivalence. |
| 5. Useful task comparison | Receive independent labels, grouped splits, prespecified criteria, task metrics/uncertainty and resource/review-burden evidence through QS-03 and the existing consumer evaluator. | A load or decoder-fidelity pass cannot close C5 or produce a task-qualified registry entry. |

Phase 1 reuses the existing capacity readers where applicable. A separate
inventory receipt can be bound through the paired contract's existing
`hardware.device_observation_sha256`; historical result schemas need no rewrite.
Keep physical, available and effective memory distinct. Unified memory is a
shared pool, not additional RAM to sum with a GPU figure. Installed framework
versions are metadata observations, not proof of CPU/CUDA/Metal/NPU kernels.

For phases 2–4, reconcile received source and current execution conditions once.
The existing limited personal noncommercial synthetic research approval is not
reopened merely by this documentation. Historical receiving holds are checked
against current source rather than copied forward as unresolved blockers.
Use the exact resource limits and US$0 public-runner conditions of the relevant
lane; no paid fallback or automatic retry is introduced. The current load-only
source retains `NATIVE_LOAD_ONLY_ENABLED = False` until its existing condition
is resolved. Missing runtime support stays untested or unsupported according to
actual evidence; do not silently substitute a sampler, backend or device.

The [paired receipt](../../../docs/paired-decoder-qualification.md) and
[frozen native specification](../local-model-qualification_20261108/evidence/lfm3-gguf-preflight-20261224/greedy-native-execution-spec.md)
remain the source for token serialization, schedule, reset, clock and outcome
semantics. Preserve their original bytes. C4 also requires repeated execution
with nondeterminism documented. Energy, bandwidth, temperatures and peaks are
reported only where measured; capacity arithmetic is not observed runtime fit.

## Lifecycle fit-gap

The shared capacity code is already reused: Liquid and Nemotron call
`probe_public_cpu` memory/cgroup readers, and the paired fixture supervisor uses
Nemotron's resource functions. Keep that reuse. Source tracing identifies
different terminal contracts:

| Lane | Existing behavior to preserve | Consequence for reuse |
| --- | --- | --- |
| Liquid | Owned systemd service, cgroup memory limits, pre-exit terminal-memory witness, process/listener cleanup, explicit retired-descendant RSS handling | Kernel peak and terminal proof cannot be replaced by sampled RSS or a child exit code |
| Nemotron | Multiprocessing worker, phase-specific RSS/deadlines, durable forward counters and interrupted rows, exclusive final ledger publication | Interrupted lower bounds and original response/status semantics must survive any change |
| Paired fixture path | Fresh owned process group, durable start/terminal records, bounded readiness/task/cleanup, shared capacity observations | Inert fixture success is source verification, not native model evidence |

No broad extraction is justified by this comparison. Continue the current
helpers and separate supervisors; extract a further helper only for a concrete
need with matching behavior and focused regression evidence. This fit-gap
decision does not block inventory or native-readiness work.

## Receiving and completion record

Record the implemented interface, actual new receipts and exact source/test
receiving here as they become available. Keep engineering checks, actual-device
observations, hosted functional results and independently assessed task utility
separate. Do not mark all QS-04 complete while an acceptance item remains open;
report the completed slice and the precise remaining observation or access need.
