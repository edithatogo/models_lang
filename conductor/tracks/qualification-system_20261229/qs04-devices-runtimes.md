# QS-04: devices and runtimes

**Status: six hosted inventories and the historical text-load/greedy evidence are retained. First vision load run52557389537 completed all three profiles with zero image encodings or inference attempts. Additional greedy run52557531045 failed:22 completed,1failed,41not attempted of64arms. Source preparation now includes a held Debian13/x86-64/glibc load-only adapter and a diagnostic-only RSS improvement. New source/evidence requires receiving; changed helper bindings explicitly hold vision until separately reviewed reactivation. Physical devices, image inference, full-condition repetition and task qualification remain open.**
This is the current C2/C4/C5 work plan within the
[qualification-system track](index.md#qs-04--device-runtime-and-optimisation).
Initial source reconciliation used `9a44504074cf29beeb7e979b310648ec3e623882`.
The [plan checkpoint](https://github.com/edithatogo/models_lang/commit/dcc65a929524fe362817162c743b65b780df326e)
preceded source implementation.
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

**User ownership update — 29 December 2026:** the user confirmed, "I'll test my
own devices locally." Personal-device collection and runtime testing are now
the user's local follow-up using [the collection instructions](../../../docs/device-inventory.md).
Continue the hosted implementation here; no personal-device connection or
additional access setup is requested. Future local receipts remain separate
actual-device observations and must be validated before any support claim.

### Hosted inventory matrix

The implemented inventory workflow uses these fixed standard public-runner
labels. GitHub's [runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)
lists each label below; its [billing documentation](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
states that standard runner compute for public repositories is free. These
source descriptions were checked on 29 December 2026. They are expectations for
scheduling, not observations of allocated hardware.

| Planned label | Published OS/architecture | Receipt state |
| --- | --- | --- |
| `ubuntu-24.04` | Linux x64 | Collection/validation passed in run `52463910476` |
| `ubuntu-24.04-arm` | Linux ARM64 | Collection/validation passed in run `52463910476` |
| `windows-2025` | Windows x64 | Collection/validation passed in run `52463910476` |
| `windows-11-arm` | Windows ARM64 | Collection/validation passed in run `52463910476` |
| `macos-15` | macOS ARM64 | Collection/validation passed in run `52463910476` |
| `macos-15-intel` | macOS Intel | Collection/validation passed in run `52463910476` |

Each job must retain its exact source, requested label and observed OS/ISA;
an unexpected architecture remains visible. The local Python standard-library
probe performs inventory only, without model loading, inference or network
calls. Unsupported platform probes return explicit unknown/unavailable values,
not guessed capacities. Successful CI establishes only what the actual receipt
observed. A hosted Mac, Windows or ARM runner is a separate machine from any
personal host; neither label nor shared ISA establishes equivalent devices,
accelerators or runtime support. This matrix does not change the fixed host
conditions of the separate Liquid, Nemotron or paired-decoder experiments.
See the [collection interface](../../../docs/device-inventory.md) and
[inventory workflow](../../../.github/workflows/device-inventory.yml) for the
current implementation. Source review, actual hosted receipts and receiving
remain distinct. The successful run is linked in the receiving record below;
these snapshots do not establish model runtime support.

## Current evidence matrix

See the [new original native evidence and receiving record](native-development-receiving-20261229.md)
and [local load-only guide](../../../docs/paired-decoder-local-load.md) for the
exact current scope. Older observations below retain their original meaning.

| Profile or lane | Evidence-supported state | Remaining requirement |
| --- | --- | --- |
| Portable inventory collector | Received in #69; focused independent review and all six hosted collection/validation jobs passed; ten exact historical/receiving snapshots retained | Personal-device and model/runtime evidence remain separate |
| Current local executor | Actual validated inventory retained; all three collector source hashes match #69 | Effective memory remains unknown with incomplete cgroup ancestry; no model support inferred |
| Personal Windows x64/ARM64, Linux/NAS, Mac and mobile devices | User confirmed they will test their own devices locally | User-owned local inventory and exact runtime receipts; validate returned evidence before support claims |
| Historical public CPU resource probe | Run `49922492259` records AMD EPYC 9V74, four logical CPUs, memory/disk and complete cgroup accounting | Fresh capacity and exact device/software observations for each new run |
| Liquid d1 public CPU condition | Run `52437603316` passed the bounded eight-request/100-answer functional canary with terminal-memory and cleanup proof | Task quality, other devices and routine service admission remain unqualified |
| Nemotron public CPU/offload condition | Run `50566021716` completed three of four responses; the fourth reached the native deadline; further trained execution disabled | A complete condition is absent; retain the original incomplete result and separate execution state |
| Windows OpenVINO experiment | Actual tiny synthetic-network conversion, quantisation and timing observations; INT8 mean latency exceeded floating-point mean latency | Exact CPU/device identity and real-checkpoint quality/fidelity are absent from that result |
| LFM3 text/vision assets | Seven of seven historical file-byte checks matched; temporary weights were deleted | Verify current local assets before a run; metadata and earlier checks do not establish current possession |
| LFM3 runtime/reader preflight | Corrected run `52479507213` completed exact preparation and all three load profiles; eight prompt IDs and rendered-prompt witnesses match across profiles | Load readiness establishes no decoder fidelity. The later greedy run records partial completion and draft activity separately below |
| Paired runtime implementation | Historical three text loads and one full greedy schedule completed. Latest greedy52557531045 stopped on a required cleanup RSS read after22 completed arms; terminal acknowledgement and later cleanup remain retained. | Receive bounded existing-reader diagnostic context without changing accepted values, sampling or resource/cleanup gates. Exact native missing-field cause remains unknown; no automatic retry. |
| Paired greedy results | Earlier52502286928 completed32pairs;52505309411 completed16DFlash2/3DSpark pairs on another CPU/backend. New52557531045 has11DFlash2/0DSpark complete pairs,22completed1failed41unattempted of64arms. | Preserve all schedules and failures. Full-condition and identical-device/source replication remain incomplete; no general latency/throughput or task-benefit claim. |
| Sampled text | Run52515117129 retains70completed/1failed/121unattempted/64unsupported slots,35/64DFlash2 pairs and71responses. Source is retired and original evidence received in #87. | No distributional-equivalence, direct verifier-branch or task-quality admission. New execution needs separate source review; no sampled dispatch is enabled. |
| Vision load source | Run52557389537 at35af completed3/3load profiles with exact assets/runtime/source and original full logs. Zero image/inference calls. The diagnostic helper change explicitly holds future vision execution. | Receive evidence and held source; any future activation must bind the actual new disabled commit/tree and independent review. Image preprocessing/inference/replay remain unqualified. |
| Local Debian13 load-only source | Independently reviewed source and original-byte return pathway prepared; no completion calls; existing numeric/resource/cleanup gates reused | Receive disabled source, then separately reviewed activation from its actual commit/tree. Owner supplies prerequisites and original device receipts; no device compatibility or task claim yet. |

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
| 1. Actual inventory | Collect and validate OS/ISA, explicit device identity, physical RAM, host-available memory, controller-effective capacity, accelerator/unified memory, driver/kernel/runtime observations and methods. Unknown or unavailable fields remain explicit. Bind the receipt to the exact host and time. | Inventory does not authorise inference or qualify a model. Personal-device collection and testing are the user's local follow-up. |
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
lane; no paid fallback or automatic retry is introduced. The separately reviewed
[load-only condition](../../../docs/paired-decoder-load-only.md) enables only
an explicit first-attempt manual dispatch on received public main. PR/push
checks remain offline; the original paired-inference gate stays held.
Missing runtime support stays untested or unsupported according to
actual evidence; do not silently substitute a sampler, backend or device.

The [paired receipt](../../../docs/paired-decoder-qualification.md) and
[frozen native specification](../local-model-qualification_20261108/evidence/lfm3-gguf-preflight-20261224/greedy-native-execution-spec.md)
remain the source for token serialization, schedule, reset, clock and outcome
semantics. Preserve their original bytes. C4 also requires repeated execution
with nondeterminism documented. Energy, bandwidth, temperatures and peaks are
reported only where measured; capacity arithmetic is not observed runtime fit.

## Lifecycle fit-gap

The shared capacity code is already reused: Liquid and Nemotron call
[`probe_public_cpu`](../../../training/decision_models/probe_public_cpu.py)
memory/cgroup readers, and the paired fixture supervisor uses Nemotron's
`observed_available_memory` and `process_tree_rss` functions. Keep that reuse.
Source tracing identifies
different terminal contracts:

| Lane | Existing behavior to preserve | Consequence for reuse |
| --- | --- | --- |
| [Liquid isolation](../../../training/decision_models/liquid_cpu_isolation.py) and [worker](../../../training/decision_models/liquid_cpu_canary.py) | Owned systemd service, cgroup memory limits, pre-exit terminal-memory witness, process/listener cleanup, explicit retired-descendant RSS handling | Kernel peak and terminal proof cannot be replaced by sampled RSS or a child exit code |
| [Nemotron worker/supervisor](../../../training/decision_models/nemotron_cpu_canary.py) | Multiprocessing worker, phase-specific RSS/deadlines, durable forward counters and interrupted rows, exclusive final ledger publication | Interrupted lower bounds and original response/status semantics must survive any change |
| [Paired fixture supervisor](../../../training/decision_models/paired_decoder_supervisor.py) and [ledger](../../../training/decision_models/paired_decoder_ledger.py) | Fresh owned process group, durable start/terminal records, bounded readiness/task/cleanup, shared capacity observations | Inert fixture success is source verification, not native model evidence |

Liquid's terminal proof binds the final worker snapshot to its service invocation,
PID, cgroup, network namespace and monotonic interval. It uses live terminal
kernel counters when present and the verified pre-exit snapshot only when the
cgroup was pruned and is empty or gone. Its RSS reader accepts only explicitly
retired descendants with no address space or children. Nemotron's RSS reader
requires a `VmRSS` observation for each visited process; its supervisor records
phase peaks and the interrupted experiment independently. Treating these two
readers as interchangeable would change their failure behavior.

The paired fixture supervisor requires confirmed cleanup of each prior arm
before starting the next. It writes process evidence before the final arm
record, so interruption leaves a started/unknown arm rather than a replayed
success. Its sampled RSS stop rules are not Liquid's kernel memory limit.
The separately received [load-only controller](../../../training/decision_models/paired_decoder_load_only.py)
adds native readiness/library/tokenizer observations without a completion call;
it must not be described as having exercised paired inference.

Existing regression sources cover these distinctions:
[Liquid terminal proof and cleanup](../../../training/tests/test_liquid_cpu_isolation.py),
[Nemotron interrupted publication and resource stops](../../../training/tests/test_nemotron_cpu_supervisor.py),
and [paired ledger/cleanup integration](../../../training/tests/test_paired_decoder_canary.py).
Their presence identifies the behavior that a change must preserve; current
test execution and hosted receiving are recorded separately.

No broad extraction is justified by this comparison. Continue the current
helpers and separate supervisors; extract a further helper only for a concrete
need with matching behavior and focused regression evidence. This fit-gap
decision does not block inventory or native-readiness work.

## Receiving and completion record

The [hosted inventory archive](evidence/device-inventory-20261229/README.md)
retains ten exact inventories and bindings, two original collection rejections,
and the corrected PR run's status-only summary. Receiving-main run
`52464365369` collected all six profiles at source
`93f09c241f881ee5226733136966b2cc3de833d4`; its actual observations and hashes
passed independent review. The separate
[session executor receipt](evidence/executor-inventory-20261229/README.md) also
passed independent byte/source/accounting review. Neither archive establishes
model support or personal-device equivalence.

The [collector](../../../training/decision_models/device_inventory.py),
[focused tests](../../../training/tests/test_device_inventory.py), inventory
workflow and user instructions have completed independent source review. All
23 focused inventory tests passed locally. Review identified and corrected the
Linux OS identity projection: distribution `ID` and `VERSION_ID` are now
separate from the kernel release, and missing distribution data remains unknown.
The check covered privacy projections, strict receipt validation, CLI byte
identity, architecture reporting, separate memory pools and conservative
capacity results. These mocked/software checks do not establish actual
Windows, macOS, ARM or accelerator observations by themselves.

[PR #69](https://github.com/edithatogo/models_lang/pull/69) was received at
`93f09c241f881ee5226733136966b2cc3de833d4`. All 12 reported checks passed on
candidate `187e616c33a9cbf88d07d27a3c5f360cae58aa14`, including six actual
inventory jobs in [run 52463910476](https://github.com/edithatogo/models_lang/actions/runs/52463910476).
Its checked-out test merge was `e8de1923bdc8b27f8d48652b175ebb7d3ec44af0`;
test, candidate and receiving trees match
`f41d653be0654ce88e86664aaad759d0d142f182`. The initial
[run 52463434807](https://github.com/edithatogo/models_lang/actions/runs/52463434807)
retains two Ubuntu alias-validation failures and four successful collections.
The reviewed correction normalizes dots only in the opaque device ID and keeps
the requested runner label intact. It does not weaken receipt validation.

### Separate native load condition

The [manual condition and workflow](../../../docs/paired-decoder-load-only.md)
reuse the existing controller and exact assets for standard, DFlash2 and
DSpark. Independent engineering and scope/resource reviews completed; review
corrected missing temporary-cleanup evidence so it cannot count as completion.
The thirteen reader source blobs were independently matched to the pinned
upstream tree. The final local candidate passed the complete offline gate:
566 tests, 772 subtests and strict typing of seven package files. These are
source checks; no model-load result is inferred.

The condition reserves three outcomes before acquisition, binds actual device
inventory and current verified assets/runtime, and retains partial results in
job logs with exact-file hashes. It permits no completion request, warmup or
paired inference. [PR #70](https://github.com/edithatogo/models_lang/pull/70)
was received at `8e97cce632df875a66a83bbdc16c18b534252f5f`, with seven applicable
PR checks passing and the native job correctly skipped on PR/push events.
Candidate, test-merge and receiving trees matched
`ca3d1da760181b8c89c0f3059034881e4c91ccf1`.

The [first native run](evidence/native-load-20261229/run-52465040043/README.md)
retains 16 exact reconstructed JSON files and labelled diagnostic excerpts.
Preparation passed; the standard target loaded, answered health and supplied
mapped-library and resource observations. The properties check failed before
prompt/tokenizer collection: **0/3 completed profiles**, DFlash2 and DSpark
unattempted, zero inference, process cleanup and temporary-asset removal
confirmed. Independent review verified the retained file and cross-file hashes.

The observed template is exactly the raw GGUF template minus one trailing LF,
matching the pinned runtime's documented-in-source lexer transformation. A
second unreached collector assumption expected a speculative boolean that this
runtime's properties response does not supply. The correction preserves
raw and effective template identities, reproduces only the exact pinned lexer
projection, and distinguishes default task settings from configured/active
drafting. Independent review passed; its complete offline gate passed 575
tests, 809 subtests and strict typing. After preserving the separate D03 changes
received in #71 (`5283a57a15b4ccd49cf71257a57f9d15f67b8011`), the integrated
gate passed 577 tests and 809 subtests with strict typing; five D03 tests
requiring that workstream's exact frozen export were explicitly skipped.
These software checks do not replace the
failed native observation. The failed run remains unchanged; any corrected manual observation
has a new run/source binding. Greedy, sampled, vision and task-utility acceptance
remains dependent on actual evidence.

### Exact metadata review and privacy receiving

The corrective [PR #72](https://github.com/edithatogo/models_lang/pull/72)
retains its original failed privacy job `162310741236`. It detected three
`tokenizer_witness.tokenizer_sha256` values in the native metadata receipts.
Independent reconstruction from the immutable Git blobs reproduced the
canonical metadata digests and established their noncredential role. The raw
receipts have not been redacted, renamed or changed to avoid detection.

[Repository Standards #762](https://github.com/edithatogo/repository-standards/pull/762)
received three exact original identities and three complete-blob merge-copy
bindings at `b25997a3d728f0c239ca9394573cd34502fc7046`. The seven focused
producer tests passed with the exact consumer source and verified scanner.
All required producer checks passed. A separate hosted historical fixture
failed because it combined an older finding registry with newer copy records;
that failure remains recorded and its bounded fixture repair is pending.
The producer's full local suite ran 4,621 tests with 97 capability skips and
three failures caused by unavailable Unix-socket creation in this executor;
it is not recorded as a clean local pass.

The consumer received that action pin and its isolated CPython 3.15.1 tooling
in #72 at `c58832d5e77fe39bb196272fde285c0f97eb4e6f`. All seven applicable PR
checks passed; the native job was skipped. Application runtime requirements
are unchanged. The squash preserved tree
`79b3be1b85afbff834cd63c95898a86f5a06e85f` and all original receipt bytes.
Its [push privacy job](https://github.com/edithatogo/models_lang/actions/runs/52471214147/job/162323076143)
correctly found three new single-parent commit identities. Exact replay
reproduced three detected, zero reviewed and three blocking findings.
[Producer follow-up #764](https://github.com/edithatogo/repository-standards/pull/764)
received those actual-commit reviews and the historical fixture repair at
`30e8c925627599704f5cf5e1d6d84baceb12ee4c`. The receiving tree matches
`7d45e449fbe3ddec7c3215f46018b0d886c47110`. The required policy and
Actions/Python checks, the privacy check and all six exact-source canaries
passed on head `8520db2655905cd38a706df7c48117a75999d232`, including the
repaired historical canary. Independent review and nine focused source/native
tests also passed. [PR #76](https://github.com/edithatogo/models_lang/pull/76) received that exact
action revision and the disabled greedy controller at
`6e12697f63e663822db5fb1ed1d46d2974b7966b`, preserving tree
`7076d33fab61ef687208993066d774ede6d5f1d9`. Eight applicable PR checks and all
six receiving push workflows passed; both native execution jobs were skipped.
No detector rule, review limit, exclusion or required gate has been relaxed,
and neither earlier failed privacy job is rewritten.

### Explicit full-history audit

The manual [full-history job](https://github.com/edithatogo/models_lang/actions/runs/52476581220/job/162340692390)
at received `6e12697f63e663822db5fb1ed1d46d2974b7966b`, attempt 1, failed with
six detections, three reviewed non-secrets and three blocking matches. The
remaining matches are at lines 183, 265 and 347 of the original reader metadata
receipt on retained branch commit `04cbc7b54fa040915b73a12a01d933a3662caf95`.
That commit is outside main ancestry, and the file is absent from current main.
Independent review reproduced each canonical tokenizer-manifest digest and
matched the three asset objects to their original successful reader job.

[Producer #767](https://github.com/edithatogo/repository-standards/pull/767)
received only those three exact historical identities at
`3ec16363f2d9fccf4c8ebdddb31100bb449429a7`, preserving reviewed tree
`e3ea83990a698bec5520fd334aa731e52531defc`. Required policy, Actions/Python,
privacy and all six source-replay checks passed. Twelve focused source/native
tests and independent review passed, including a two-ref full-history replay
that retains the failure without those reviews. The consumer adopts that exact
producer pin here; receiving and a new full-history scan remain required. No original receipt,
scanner rule or limit is changed, and the failed audit remains failure evidence.

The same audit's Presidio text scan reported 193 advisory matches and zero
blocking matches across 386 of 390 selected files. Four binary model artifacts
were outside its text coverage. This is not exhaustive binary-content privacy
clearance; details remain in the producer review record.

[Consumer #77](https://github.com/edithatogo/models_lang/pull/77) received the
producer pin at `b48681cc317f4ddca27d4e9f962b1ed31d82066d`, preserving reviewed
tree `84aa2e651d3fdbcf4df2b4fa6fae7e42a1ecb2ad`. All five applicable PR checks
passed. The complete local gate passed 594 tests and 819 subtests with five
explicit D03-export-dependent skips, plus strict typing of seven source files.
The [new manual full-history audit](https://github.com/edithatogo/models_lang/actions/runs/52479269380/job/162349527662)
on that exact receiving source, attempt 1, passed with six detected, six reviewed
and zero blocking secret findings. Presidio again reported 193 advisories,
zero blockers and the same four binary coverage gaps. The earlier audit is
unchanged. These checks establish their declared scan coverage, not model or
binary-content qualification.

### Corrected load readiness observed

The corrected [load-only job](https://github.com/edithatogo/models_lang/actions/runs/52479507213/job/162350421953)
succeeded on received source `b48681cc317f4ddca27d4e9f962b1ed31d82066d`,
manual attempt 1. Its offline guard passed. Preparation and **3/3 planned load
profiles** completed: standard, DFlash2 and DSpark. Each profile retained the
same eight prompt-ID and rendered-prompt witnesses; the export contains 54
HTTP responses and **zero inference attempts**. All profile cleanups were
confirmed and temporary assets were removed. The first failed run remains
unchanged.

Independent evidence review verified all 76 exported JSON files, totalling
166,541 bytes, and their exact identities. The
[readiness archive](evidence/native-load-20261229/run-52479507213/) retains
the receipt and six launch/result files bound by the received greedy activation.
The exact receipt SHA-256 is
`cc60e28d491e5664aa5d96420d703aa394c24aa9890a9061c27200c6062784c7`.

| Profile | Maximum sampled RSS (bytes) | Minimum observed available memory (bytes) | Startup to readiness (seconds) |
| --- | ---: | ---: | ---: |
| Standard | 1,985,503,232 | 14,326,239,232 | 1.141108182 |
| DFlash2 | 2,463,010,816 | 14,355,537,920 | 1.014020040 |
| DSpark | 2,433,568,768 | 14,564,245,504 | 1.014802552 |

These are single load-only observations with sampled resource measurements.
They establish neither inference performance nor kernel-measured true peaks.
Both drafter shutdown logs retain nonfatal CPU compute-buffer mismatch
warnings; confirmed cleanup does not erase those diagnostics. Runtime help is
an 8,192-byte excerpt of a 64,511-byte source log; the other 12 diagnostic
exports are complete. The evidence remains `admission: none` and does not
establish decoder compatibility, positive draft activity or task qualification.

### Frozen greedy controller and first native attempt

The [native greedy condition](../../../docs/paired-decoder-native-greedy.md)
implements the existing 32-pair/64-arm schedule using the current acquisition,
capacity, ledger, transaction and evaluator components. It preserves the
original frozen protocol and the separate Liquid/Nemotron lifecycle contracts.
The source received in #76 was disabled. The separate activation and exact
load-evidence binding were received in [#78](https://github.com/edithatogo/models_lang/pull/78)
at `b27062e4ade3345e4dae2ff3476274f6c6dbaea1`, preserving reviewed tree
`5f934bb93c5c38a296f136906d510c8efa9bf436`. Eight applicable PR checks and
six receiving push workflows passed; the two automatic native jobs were skipped.
Every planned slot survives interruption. Actual positive draft activity,
matching returned tokens and stop types, and complete process/resource proof
remain necessary for its functional fidelity endpoint.

The full active offline gate on received #72 plus this slice passed **594 tests
and 819 subtests**, with five explicit D03-export-dependent skips. Strict typing
passed for all seven package files; source/archive guards, registry/dashboard
and consumer validation also passed. The same complete gate passed again after
preserving the separate functional-registry work received at
`a1c611b0b377f81f3007f09fa63d16f339f550da` (594 tests, 819 subtests, five skips;
test duration 9.55 seconds). The 17 focused inert tests passed without
model execution. Independent engineering/scientific review passed after
checking the pinned ReaderField and speculative-startup source interfaces;
its separate focused run passed all 17 tests and ten subtests. Source receiving
completed in #76 in disabled form. The later 3/3 native load observation above
supplied readiness evidence for activation #78. No drafting activity, task score
or speed gain is inferred from these software checks or load observations.

The [first native greedy run](https://github.com/edithatogo/models_lang/actions/runs/52481704035)
on that exact received source failed on its first baseline after retaining one
actual generation response containing 24 tokens. The collector expected the
speculative-type echo `none`; the pinned runtime reported `none,none`, combining
its default NONE entry with the CLI-appended NONE entry. This was a collector
assumption failure after generation, not a repair to model output.

The [original evidence archive](evidence/native-greedy-20261229/run-52481704035/)
preserves **0 completed / 1 failed / 63 unattempted arm slots** out of 64,
confirmed cleanup, and the original receipt's `inference_executed: null`.
That null is unchanged; the raw 24-token response independently establishes
actual generation. Accelerated modes were not attempted, so no token-agreement,
draft-activity or paired-timing result exists for that attempt. The failed run
and full planned denominator remain part of the record.

### Echo correction received; second native failure

[PR #79](https://github.com/edithatogo/models_lang/pull/79) received the bounded
echo correction, first-run failure evidence and exact text DSpark sampled
compatibility review at `1ee2f67deb6798800cc19b01cc382649e2216b90`, tree
`af9172741f0424661aab657ec3fda3f3c99668a1`, with parent
`b27062e4ade3345e4dae2ff3476274f6c6dbaea1`. Eight applicable PR checks
passed, both automatic native jobs were skipped, and all six receiving push
workflows passed. The complete local gate passed 598 tests and 842 subtests,
with five explicit D03-export-dependent skips and strict typing of seven package
files. Independent source/scientific/evidence review accepted the bounded
change. At that receiving the registry retained seven functional records, including the first
run's failed DFlash2 comparison and DSpark comparison blocked before execution;
no original result was promoted by the corrected parser.

The correction validates the pinned ordered echoes `none,none`,
`none,draft-dflash2` and `none,draft-dspark`; it does not normalize or reorder
responses or change settings sent to the server. The two accelerated strings
were source-predicted at receiving, not accelerated observations from the first
failed run.

The [corrected native greedy job](https://github.com/edithatogo/models_lang/actions/runs/52484516541/job/162367106144)
was separately dispatched on that exact received main source, manual attempt 1.
It failed with **5 completed / 1 failed / 58 unattempted arm slots**, preserving
the full 32-pair/64-arm denominator. Six actual completion responses were
retained; this run's original receipt records `inference_executed: true` and
`canary_fidelity_complete: false`. DFlash2 completed **2/16 pairs**, both with
matching returned tokens and stop types and positive accelerated draft activity.
DSpark was not reached. These partial observations do not meet either method's
full fidelity endpoint or establish task qualification.

The [second-run evidence archive](evidence/native-greedy-20261229/run-52484516541/README.md)
is the receiving reference for the 101 exported JSON files / 400,106 bytes and
their exact identities. Arm `005` retains a completed worker record, valid
parent terminal-resource acknowledgement, and zero worker and server exits.
The parent subsequently reported `native resource observation unavailable`
during teardown and recorded the slot as failed. The retained reason does not
identify which resource field was unavailable or establish its underlying
cause. The original failed slot remains failed; the completed worker record
does not replace the supervisor's outcome.

All six attempted arms confirmed cleanup and the required rest; temporary
assets were removed. The original failed load and first greedy attempts remain
unchanged. The narrow lifecycle correction and subsequent terminal-accounting correction
were independently reviewed and received in #80. Its catalogue update adds a
failed DFlash2 comparison and DSpark blocked before execution, bringing the
received registry to nine functional records while preserving all prior entries.
The held sampled contract described below is also received; no new sampled or
vision result is inferred. The exact squash checksum producer review was
received in Repository Standards #772 and its pin in consumer #81. The fresh
full-history audit passed with the coverage limits below. The third manual
observation subsequently completed and passed independent evidence verification;
its archive reference and registry records were subsequently received in #83.

The correction continues resource sampling during cleanup and reuses the
unchanged Liquid reader only after the bound terminal acknowledgement.
Explicit retired descendants are distinguished from missing or ambiguous live
processes. Low or unknown headroom and known RSS breaches still fail before
any worker-exit handling. A departed worker needs separate fresh headroom and
the same final cleanup proof; no zero-RSS measurement is invented. Active and
terminal sampling, numerical limits, deadlines, workflow, condition and frozen
protocols are unchanged. Future manifests also bind the reused reader and its
capacity source.

Independent verification of the first lifecycle candidate passed 23 native
tests and 26 subtests. Its integrated offline gate passed **603 tests / 858 subtests**, with five
explicit D03-export-dependent skips, and strict typing of seven package files.
An earlier development test failed because its inert fixture released the
retired server before a later probe; the fixture handshake was made
deterministic without relaxing product checks. The archive and registry review
verified all 63 imported original JSON files, all 40 registry evidence
references, seven unchanged prior registry records and 237 unchanged historical
evidence files. These are source and evidence checks, not another native run.

The later integration with the held sampled contract exposed two failed
subtests in the post-acknowledgement resource controls: the parent had already
observed low headroom, but missing or invalid terminal worker JSON replaced its
known failure with `unknown`. The retained log records worker exit `-2`; it does
not establish the precise interruption point. This is a product accounting
correction, not a relaxed fixture expectation. The controller now preserves
the parent's established failed/timed-out/cancelled outcome and records the
terminal-evidence error separately. Unvalidated response fields and dispatch
counts remain unknown. Without a prior parent failure, missing terminal data
still means unknown; unconfirmed cleanup/rest still forces unknown.

Author and independent native checks passed **24 tests / 30 subtests** after
the deterministic correction. The final integrated local offline gate passed
**616 tests / 956 subtests**, with five explicit D03-export-dependent skips
and strict typing of seven package files. The earlier two-subtest failure is
retained in `qs04-greedy-cleanup-sampled-full-check.log`; the passing final
result is `qs04-greedy-final-integrated-check.log`. No resource threshold,
deadline, fixture timing, execution condition or frozen denominator changed.

### Lifecycle source received; exact squash review

[PR #80](https://github.com/edithatogo/models_lang/pull/80) received the original
second-run evidence, two functional registry entries, lifecycle and
terminal-accounting corrections, and held sampled source contract at
`6ac688654892db42626e9d4326c457c02ff1794a`. The receiving tree
`53477cdd9f30b01bbb745b1515b4b4ec416bc3d9` matches tested merge
`3487c48ccfb7251a78badc69fc823ca65c35c9df`. Independent union review confirmed
all concurrent QS-03 #74 files and its exact Conductor append were preserved.
The parent is `bd9799aa64b67fa271e9960a1ec30635b7ecc25c`.

All eight applicable PR checks succeeded; two automatic native jobs were
skipped. Hosted validation passed **618 tests / 956 subtests**, with five
explicit D03-export-dependent skips and strict typing of seven files.
The PR privacy check accounted for 24 detections, 24 reviewed nonsecrets and
zero blocking findings. Its received producer was Repository Standards #770
at `e4d77d7a74b97d436025d1cc63810e46efb19f50`.

The actual squash has a different commit identity. Its
[receiving privacy job](https://github.com/edithatogo/models_lang/actions/runs/52494629761/job/162401115337)
retained **12 detections / zero reviewed / 12 blocking findings**, corresponding
to eight distinct exact checksum identities in three unchanged evidence files.
Presidio covered all 81 selected files, with eleven advisory observations and
zero blocking findings. The failed check is preserved. It required the exact
reviewed producer pin and a fresh manual full-history privacy audit on received
main before another native observation; both subsequently completed below. Ordinary
PR/push commit-range scans do not recheck the ancestor squash after a later pin
update. No scan rule, historical outcome or runtime condition is relaxed by
that receiving work.

### Exact squash checksum producer received

[Repository Standards #772](https://github.com/edithatogo/repository-standards/pull/772)
received the eight exact findings for the actual #80 squash at
`8df686d5d608f2345173b0b3fd90e0db842f7f6b`. Its received tree
`b435a978b07d9753c34c5f5726fa79dc75f583e6` matches the independently verified
current-base test merge; the separate peer documentation from #771 is preserved.
All 31 applicable PR checks passed, with five explicit skips. Its
[hosted policy gate](https://github.com/edithatogo/repository-standards/actions/runs/52499182974/job/162416400239)
passed 364 modules and 4,718 tests, with 140 explicit skips, zero failures and
zero errors. The earlier local AF_UNIX capability failures remain recorded in
the producer PR; they are not relabelled as a local pass.

The reviews classify the supplied metadata and returned-token checksums using
their complete original blobs. All 437 prior review objects, thirteen existing
copy bindings, scanner rules and capacities remain unchanged. The reviewed
registry contains 445 records; no future source identity is pre-authorized.
The consumer workflow subsequently adopted that exact received pin in #81.
Producer receiving checks completed with 40 successful checks and seven conditional
skips. The original failed job and failed native arm remain unchanged; checksum
classification establishes no decoder fidelity.

### Consumer #81 received; full-history audit completed

[PR #81](https://github.com/edithatogo/models_lang/pull/81) received the producer
pin, offline sampled replay and status reconciliation at
`0c6921281761e7c4829e18a3548d3aaa5ddd3b8c`, tree
`ec8a3757f930951faa14675dab84556f6078cf31`, with sole parent
`6ac688654892db42626e9d4326c457c02ff1794a`. Eight applicable PR checks passed
and two automatic native jobs were skipped. Local validation passed **628 tests /
1,027 subtests**, with five explicit D03-export-dependent skips in **29.59 seconds**;
hosted validation passed the same counts in **28.79 seconds**. Strict typing
passed for seven package files. All six receiving push workflows passed.

The fresh [manual full-history privacy audit](https://github.com/edithatogo/models_lang/actions/runs/52501907316/job/162425681522)
completed successfully on that exact source, attempt 1. Gitleaks reported
**18 detected / 18 reviewed / zero blocking** findings in `full_history` scope.
Presidio covered **497/501 files**, with **208 advisories / zero blocking**
findings. The four historical binary gaps remain under
`training/fine-tuning/lfm2.5-1.2b-intel-lora-smoke/`:

- `adapter_smoke.pt`
- `model.onnx`
- `openvino-int8/model_int8.bin`
- `openvino-ir/model.bin`

Those gaps are retained coverage limits, not successful text inspections.
The original #80 receiving failure and earlier failed audits remain unchanged.
This audit rechecks the ancestor findings under the received pin; the ordinary
PR/push commit-range checks alone would not provide that full-history result.

### Third native greedy observation independently verified

[Run 52502286928, native job 162427170265](https://github.com/edithatogo/models_lang/actions/runs/52502286928/job/162427170265)
completed on received source
`0c6921281761e7c4829e18a3548d3aaa5ddd3b8c`, manual attempt 1. Its original
receipt reports **64/64 arms complete**, 64 received completion responses and
zero unknown dispatches. Every planned pair is retained: **16 pairs / 32 arms
per method**, 32 pairs / 64 arms overall. Independent evidence verification passed;
the archive reference and registry records were subsequently received in #83.

| Method | Completed pairs | Token and stop matches | Accelerated arms with draft activity | Valid JSON, baseline; accelerated | Correct, baseline; accelerated |
| --- | ---: | ---: | ---: | --- | --- |
| DFlash2 | 16/16 | 16/16 each | 16/16 | 16/16; 16/16 | 14/16; 14/16 |
| DSpark | 16/16 | 16/16 each | 16/16 | 16/16; 16/16 | 14/16; 14/16 |

These are the original receipt's descriptive projections, confirmed by the
independent verifier. The receipt SHA-256 is
`9a69998b9acce0e15ae5cb7a9d5b3e16cab6dacc1ac494827a8b86bd05bbadfd`.
It records `inference_executed: true`, `canary_fidelity_complete: true`,
`native_qualification: false`, `admission: none` and temporary assets removed.
The reconstructed export contains **913 JSON files / 2,932,691 bytes**, with
138 complete diagnostic files and a separately limited runtime-help excerpt.
Independent verification confirmed 1,047 manifest identity links and 1,046
complete-file byte proofs; runtime-help retains only 8,192 of its declared
64,511 bytes. The excerpt is not a complete-file byte proof. All 64 zero-exit
cleanup and rest proofs passed, with 985 resource samples and a largest recorded
gap of 0.256932149 seconds. Temporary assets were removed. The derived independent
review SHA-256 is
`1d7f3c572ddecfe6f82e4ec1ccaf86c7d632d7abc7463877c8a34146b6378738`.
Its verification of the retained source, runtime, device, resource and terminal
bindings is separate from archive/registry receiving and scientific admission.

Both earlier failed runs remain unchanged. The eight authored cases and their
repetitions do not provide independent task qualification. This was the first
complete fresh greedy run. The subsequent fourth attempt is recorded below;
within-run repetitions do not substitute for a second complete full run.

### Fourth greedy repeat: failed full run, repeated DFlash2 output

[Run 52505309411, native job 162437474216](https://github.com/edithatogo/models_lang/actions/runs/52505309411/job/162437474216)
executed received source `a821010dd77dd107ccb457929ac8157a6c85b5dc`, tree
`7fb4156cf0eb83aefd57731f028fcf3a65263b16`, manual attempt 1. Independent
verification preserves the original **38 completed / 1 failed / 25 unattempted**
result. DFlash2 completed 16/16 pairs with token/stop agreement and positive
activity; DSpark completed 3/16. The run retained 39 completion responses and
zero unknown dispatches. The failed response remains unscored.

Arm `038` failed because live cleanup RSS was unavailable while available
headroom remained known at 15,425,052,672 bytes. Its valid terminal observation
and acknowledgement, response and later zero exits do not repair the missing
live observation. The original reader did not retain its underlying exception;
no particular process/thread transition is established. All 39 attempted arms
have confirmed cleanup/rest and zero exits, and temporary assets were removed.
A diagnostic-only source change is prepared, preserving every limit and failure
decision; it is not yet received.

The [fourth-run receiving bundle](evidence/native-greedy-20261229/run-52505309411/README.md)
binds the original receipt, SHA-256
`8e28588052b8a754e8d3ea66fa5e5379af63000cf328ab4c30c1b99896209c20`.
It retains `inference_executed: true`, `canary_fidelity_complete: false`,
`native_qualification: false` and `admission: none`. The complete Library
archive is `models-lang-qs04-greedy-52505309411.zip`, 2,807,956 bytes, SHA-256
`7ba3407c5e8583bcd353a75a419033fe01756a4ed73bd3d29e05228c3cbba322`.
Its 563 original JSON documents total 1,846,193 bytes; 88 diagnostics are
complete and runtime-help retains 8,192/64,511 bytes. Of 647 producer-manifest
identity links, 646 have complete-file byte proofs. The archive reference and
registry records were subsequently received in #83.

#### Two actual native host profiles

Both allocations were standard public Ubuntu 24.04 x86_64 runners with four
CPUs. The exact observed CPU and selected CPU library differ:

| Run | Observed CPU | Selected CPU library | Inventory SHA-256 prefix |
| --- | --- | --- | --- |
| `52502286928` | Xeon Platinum 8573C | `libggml-cpu-sapphirerapids.so` | `a8a28bb4317ad0c6` |
| `52505309411` | Xeon Platinum 8370C | `libggml-cpu-icelake.so` | `4741adfb997e032d` |

The archived receipts bind the complete inventory digests. The independent
cross-run comparison, SHA-256
`3b4cdaa0400859b26af88944c251d33a9fd453046d0cbcd9e47eb54de9c87430`,
matches all 32 corresponding DFlash2 token arrays, contents, stop types,
prompt identities and scoring records. Both schedules retain 14/16 correct
outputs per arm; the chronology error repeats. This establishes repeated
DFlash2 output under the declared host class, not identical-device/backend
replication, general speedup or independent task quality. **DSpark and the
full 64-arm condition still have only one complete run.**

The registry received in #83 has thirteen functional records: the third run's
two passed method records and the fourth run's passed DFlash2/failed DSpark
records append to the original nine without replacing them. No task-qualified
record is created. The fourth failure, both earlier failures and the complete
third run all remain distinct observations.

### Greedy evidence received; disabled sampled source prepared

[PR #83](https://github.com/edithatogo/models_lang/pull/83) received both compact
native receiving bundles, their complete-archive references and the thirteen-record
functional registry at `e999a63112bcd97352d3da0a175bf075d310fc2c`, sole parent
`a821010dd77dd107ccb457929ac8157a6c85b5dc`. Candidate, test-merge and receiving
trees match `de1001a1d8d1e8a8032bd83b0e66699af5649fd4`. All six PR checks and
all eight receiving checks passed. Historical failures,
raw receipts and the peer QS-03 work are preserved.

The next source candidate combines the disabled sampled collector/ledger,
diagnostic-only resource detail and a strict receiver/manual-workflow delta.
Independent focused checks passed 14 tests / 36 subtests for the sampled slice
and six tests / 25 subtests for the diagnostic slice. Those results do not
stand in for review of the additional receiver/workflow delta. The candidate
is prepared for receiving; both sampled execution switches remain false and
its activation reference remains null. Real activation is a separate later
change bound to received source and the reviewed failure disposition.

### Sampled and vision readiness

Independent source reconciliation preserves the existing
[extension protocol](../../../training/decision_models/paired_decoder_extensions/protocol.json)
and its full **288-pair / 576-arm** denominator. The received greedy controller implements
only the greedy text parent; it does not execute these extensions.

| Frozen extension | Pairs / arms | Concrete remaining implementation |
| --- | ---: | --- |
| Sampled text | 128 / 256 | Run52515117129 retains70 completed /1failed /121unattempted /64unsupported arms and35/64DFlash2 pairs. Source is retired, original evidence received in #87. Preserve missing resource proof; new execution needs separate source review and no sampled dispatch is enabled. |
| Greedy image-text | 32 / 64 | Fresh verification of the four vision files, projector loading, multimodal rendering/encoding witnesses, vision-aware native collection and contrast-group scoring |
| Sampled image-text | 128 / 256 | Both sets of prerequisites, independently established for the exact vision heads |

At the pinned runtime revision, the
[DFlash2 implementation](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/speculative.cpp#L1759-L1824)
has a probabilistic draft path. The
[DSpark branch](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/speculative.cpp#L1529-L1543)
requires the effective `has_markov_context` flag for probabilistic drafting.
The corrected load's complete text DSpark startup log reports that flag false.
The [source-bound compatibility review](evidence/native-compatibility-20261229/),
received in #79, therefore classifies this exact text head/runtime's frozen probabilistic-draft/
rejection condition as unsupported. Its **64 pairs / 128 arm slots remain
planned, with zero sampled observations**. The flag's raw GGUF presence is
unknown; the effective runtime value is observed. The distinct vision heads
remain unverified, and this conclusion does not classify greedy DSpark support.
The
[server selects an alternate path](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-context.cpp#L4939-L4958)
when draft probabilities are absent; substituting it would not complete the
frozen probabilistic condition. The original extension protocol is unchanged.

The [native multimodal input route](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-common.cpp#L1214-L1253)
accepts a structured prompt and image bytes when a compatible projector is
loaded. The current text-token transaction and three-file allowlist supply no
image-encoding evidence. Vision therefore needs its own preparation, image-byte,
preprocessing/context and native observation bindings. Historical byte checks
are not current possession or native vision acceptance. Each extension still
needs a bounded independently reviewed execution condition; the sampled
canaries remain descriptive and the confirmatory design remains unscheduled.

## Held sampled-text source contract

The [prospective source contract](sampled-text-native-contract-draft.md),
[offline plan and echo validator](../../../training/decision_models/paired_decoder_sampled_contract.py)
and [focused regressions](../../../training/tests/test_paired_decoder_sampled_contract.py)
were received in #80. They reuse the frozen extension planner and greedy
request builder. The complete 288-pair / 576-slot extension bindings and
128-pair / 256-slot sampled-text schedule remain intact. DFlash2 retains 64
pairs / 128 held slots; DSpark retains all 64 pairs / 128 slots, with its exact
accelerated path unsupported and its baselines held. Observations are empty.

The explicit supplement proposes `top_k`, `top_p`, then `temperature`, fixes
inactive settings and validates the pinned serializer's complete 49-field
settings echo with exact binary32 projections. It binds the exact source,
runtime, assets, seeds, order and compatibility review. The saved-response
validator checks settings only and expressly does not establish completion,
execution, probabilistic rejection or distributional equivalence. There is no
launcher or `run` command. No workflow, frozen protocol, resource condition or
actual outcome is changed by this supplement.

Author and independent focused runs each passed 12 tests and 94 subtests.
The author also passed 73 tests and 178 subtests across the sampled contract,
frozen extensions and existing greedy canary group. Independent source review
checked the pinned serializer and sampler wiring. The larger workload's separate execution condition remains required. These supplemental settings were received in #80 as explicit additions to
the four sampling values already frozen in the extension protocol.

### Offline sampled transaction replay

The additional [offline sampled-transaction replay](../../../training/decision_models/paired_decoder_sampled_replay.py)
was received in #81. It validates a saved four-step journal against the
held settings contract and reuses the existing completion scoring helpers.
Its results retain `synthetic_contract_fixture`, `admission: none` and disabled
execution. It does not authenticate runtime provenance or clocks, create an
observed receipt, or establish native sampled behavior.

The [focused tests](../../../training/tests/test_paired_decoder_sampled_replay.py)
passed **10 tests / 71 subtests** in both author and independent runs, without
skips. The author's combined replay, contract and extension run passed
**29 tests / 174 subtests**. Review verified exact arm/seed/request bindings,
raw/effective template distinctions, differing sampled outputs, and separate
positive/zero/missing draft activity. Positive proposals with zero accepted
tokens remain activity; malformed counters are rejected. Direct verifier-branch
observation remains false. Native collection, source/resource/terminal binding
and portable observed-receipt assembly remain separate requirements.

### Disabled native sampled increment

A reviewed disabled source candidate now adds the sampled native collector,
complete sampled ledger and observed-receipt binding while reusing the existing
acquisition, process supervisor, transaction replay and descriptive projections.
It is prepared for receiving and is not yet received. Both execution switches
remain false and the activation reference is null. The strict receiver and
manual-workflow source are prepared as a separate delta for this
disabled-source candidate; their review/receiving and the later real activation
remain required. No native execution is enabled.

The candidate preserves all 128 sampled-text pairs / 256 slots. Only DFlash2's
64 pairs / 128 arms are prospective; 64 DSpark baselines remain held and 64
accelerated slots unsupported. Even successful DFlash2 collection would leave
the global sampled plan incomplete. Qualification, equivalence and direct
verifier-branch admission remain none/false.

The fixed 21,000-second total includes 1,500 seconds of preparation and a
300-second terminal reserve; 128 arm allowances consume 18,816 seconds,
leaving 384 seconds for other overhead. It fits the documented
[six-hour hosted-job ceiling](https://docs.github.com/en/actions/reference/limits#existing-system-limits)
on the existing standard public `ubuntu-24.04`
[free-compute route](https://docs.github.com/en/billing/concepts/product-billing/github-actions).
The 32 MiB JSON export cap and per-arm resource limits remain unchanged;
complete execution and log retention must be verified from the actual run.

The sampled export additionally requires exact diagnostic bytes for independent
receipt replay. Its separate prospective limits are 4 MiB per diagnostic file
and 16 MiB total, with an 8 MiB reserve before another arm starts. Missing or
oversized required diagnostics prevent a complete export; UTF-8 excerpts cannot
substitute for full bytes. The default greedy exporter and its historical
receipts remain unchanged.

One explicitly diagnostic sampled observation can follow reviewed/received
source, the diagnostic-only correction and strict activation, with no paid or
local fallback. The fourth failure remains an observed stop on missing required
evidence, not proof that DFlash2 sampled execution is unsupported. Preserve that
failure and its unknown underlying exception. Full-condition C4 reproducibility
is a separate acceptance question, not an additional generic permission gate.

### Sampled source received and separate activation bound

[PR #84](https://github.com/edithatogo/models_lang/pull/84) received the reviewed
source at `26c4a6df3feaadc7ccd5bdd2e6b7445e8feb875e`, tree
`08aba82599c72287ed1af7f3616b103f70fc3b5d`. All nine applicable PR checks and
all eleven applicable receiving checks passed; three native jobs were skipped
on each event. The final local harness passed 662 tests and 1,130 subtests with
six skips, followed by strict typing for seven files. Independent exact-export
checks passed nine tests and 15 subtests. These counts overlap.

The [separate activation receipt](evidence/native-sampled-activation-20261229/activation.json)
binds that actual received source, its review, unchanged helpers/workflow,
three-profile load readiness and both original parent greedy receipts. Only
the condition execution switch and activation reference change; all remaining
condition fields preserve canonical digest
`3e63bbe420b8e74b3e8d8962b74d3019e62645ecab25a58d1a5accb235b873fc`.
The source switch is enabled separately. This increment contains no native
sampled result. PR/push checks stay offline; one fresh explicit manual
observation follows activation receiving and its checks.

The [sampled execution and receiving guide](../../../docs/paired-decoder-native-sampled.md)
explains the denominator, exact log transport and finite bounds. Held-state
tests use an explicit false/null fixture; the strict switch matrix remains,
and an unmocked test checks actual activation without executing a worker or
probing hosted context. The 29-test guard command passed in 30.048 seconds.

### Sampled dispatch and disabled vision load source

[PR #85](https://github.com/edithatogo/models_lang/pull/85) received activation at
`a519efb1c4577c150fe97a4e292cdf81faae2f89`, tree
`e556132bd28fa9d1c7610ffdde68aa67556061db`. Its nine applicable PR checks and
eleven receiving checks passed; three automatic native jobs were skipped on
each event. The hosted harness passed 663 tests and 1,130 subtests with six
skips. The single manual first-attempt
[sampled observation](https://github.com/edithatogo/models_lang/actions/runs/52515117129/job/162470708808)
was dispatched on that exact source. Finalized raw evidence and its result
require separate receiving; dispatch alone is not a completed canary.

The separate [vision load source](../../../docs/paired-decoder-vision-load-only.md)
reuses the acquisition, CPU-affinity, library, resource and cleanup helpers.
It verifies all four exact vision assets and their role-specific licence
bytes, includes the projector, and observes standard, DFlash2 and DSpark
readiness with `/health` and `/props`. Its permitted requests perform no image
encoding or completion. Actual modality/media-marker and head metadata are
observations to collect, not values inferred from text-model results.

The vision source and condition switches remain false, with a null activation.
The strict receiver binds actual local Git source/tree/ancestry, unchanged
helpers, workflow and retained review bytes. These byte checks do not
authenticate reviewer independence or GitHub receiving; those are separately
verified. A manual attempt-1 public-main condition retains zero spend, four
CPUs, 3,300 seconds overall, a 60-second terminal reserve and the original
load-resource bounds. Complete and partial evidence use the already received
exact diagnostic exporter. PR/push checks remain offline.

The current sampled gate is explicitly retired because this increment changes
its shared acquisition helper. Both sampled switches return to false and its
activation reference to null. The original activation, source and dispatched
run remain unchanged; the [retirement receipt](evidence/native-sampled-retirement-20261229/retirement.json)
records that separation. No old failed result or unsupported slot is repaired.

### Sampled failure retained and vision load activation prepared

The [sampled receiving bundle](evidence/native-sampled-20261229/run-52515117129/README.md)
records the failed manual attempt-1 run
[52515117129 / job 162470708808](https://github.com/edithatogo/models_lang/actions/runs/52515117129/job/162470708808)
on received source `a519efb1c4577c150fe97a4e292cdf81faae2f89`.
The full 128-pair / 256-slot plan remains: **70 completed, one failed,
121 unattempted and 64 unsupported slots**. DFlash2 completed 35/64 pairs,
with 70 completed arms, one failed arm and 57 unattempted arms; DSpark retains
64 held baselines and 64 unsupported accelerated slots. There are 71 retained
completion responses and zero unknown dispatches. The exact receiving bundle
is prepared; it preserves the original failed result and admits no qualification.

Arm `070`, accelerated DFlash2, failed a required cleanup RSS observation:
RSS is null while available memory is 15,554,658,304 bytes. The bounded
diagnostic identifies `process_tree_rss` and `ValueError`, with errno null and
proc entry unknown. The exact reader guard and process/thread transition
remain unestablished. The response, terminal acknowledgement, later zero exits
and confirmed cleanup/rest do not repair the failed arm. Its final scores
remain null. These repeated authored cases and partial sampled results establish
neither independent task quality nor distributional equivalence.

[PR #86](https://github.com/edithatogo/models_lang/pull/86) received the disabled
vision load source and sampled-gate retirement at
`8d3661f98bd821644538a2691ce97b222ee51e01`, tree
`8627ed07b462c9d9b9887df1752af7569f8430bd`. The separate
[vision activation candidate](evidence/native-vision-load-activation-20261229/activation.json)
binds that exact received source, its retained review and unchanged helpers,
including the resource sampler. The preserved condition digest is
`27a76d9bcbc87652a63f3b70e786dc0cecff4c2a7a5478ed71121f1bbc5ea344`.
Activation receiving precedes one explicit manual attempt-1 observation on
standard public `ubuntu-24.04`, within the existing US$0, four-CPU, 3,300-second
condition and 60-second terminal reserve. All three load slots are retained.
This scope verifies the four exact assets/licences and projector with health
and properties requests; image encoding, preprocessing verification, native
image inference/replay and vision-head sampled admission remain held. No vision
observation is supplied by the activation. Personal-device tests remain the
user's local follow-up.

## Bounded remaining acceptance

This checklist separates completed evidence slices from the remaining QS-04
acceptance. It does not declare the whole work package complete or transfer
personal-device testing back into this hosted session.

| Slice | Current state and remaining acceptance | Owner / boundary |
| --- | --- | --- |
| Hosted inventory and load readiness | Received: six hosted inventory profiles and 3/3 exact text load profiles with retained witnesses and cleanup. Preserve the original failures and unknown measurements. | Completed hosted snapshots; no personal-device equivalence or decoder-fidelity inference. |
| Corrected greedy text | One complete full run, followed by the independently verified fourth failure at 38/1/25 arms. DFlash2 completed 16/16 pairs in both; DSpark completed 16/16 then 3/16. Both receiving bundles and the thirteen-record registry received in #83; diagnostic-only source is received in #84. | Keep all failures and full denominators. Later cleanup or a retained response does not repair a failed live resource observation. |
| C4 run-twice reproducibility | All 32 corresponding DFlash2 outputs repeat across the two observed public CPU/backend profiles. DSpark and the full 64-arm condition have one complete run. | This is declared-host-class functional repetition, not identical-device/backend replication. Full-condition repetition and broader device qualification remain open. |
| DFlash2 sampled text | Source #84 and activation #85 produced failed run `52515117129`: 35/64 pairs and 70/128 arms complete, one failed arm and 57 unattempted DFlash2 arms, with 71 retained responses. The exact receiving bundle is prepared. Source #86 retired the current sampled gate. | Keep the full 256-slot plan, including 64 held DSpark baselines and 64 unsupported accelerated slots. The unavailable cleanup RSS and unknown underlying cause remain recorded; no equivalence or direct verifier-branch admission. |
| Exact text DSpark sampled condition | Received source-bound unsupported classification for the probabilistic-draft/rejection condition; keep all 64 pairs / 128 slots and zero sampled observations. No fallback substitution. | Compatibility conclusion is resolved for these exact identities; it is not an executed sampled canary or a claim about another head/runtime. |
| Greedy and sampled vision | Three-profile load source, strict receiver and manual workflow received in #86. The separate activation candidate binds its exact source/tree and preserved condition; receive it before one bounded native load observation. | All four assets/projector and three load profiles need actual receipts. Image encoding, preprocessing and native image-transaction/replay remain held; preserve 32 greedy and 128 sampled pairs and verify each vision head's sampled path independently. |
| Personal-device evidence | Await the user's local inventory and runtime-test receipts. The current paired native interfaces are hosted-only; personal runtime qualification still needs a device-specific local condition/collector and actual outcome/cleanup evidence. | User-owned local follow-up under the [handoff instructions](../../../docs/device-inventory.md#personal-device-handoff); no remote connection or access setup is requested. Inventory remains distinct from runtime qualification. |
| Useful task qualification / C5 | Receive independent labels, source-grouped splits, prespecified criteria, task metrics and uncertainty, plus resource and review-burden evidence through QS-03. | Existing consumer task owner and evaluator; authored fixtures and repeated decoder canaries do not replace this evidence. |

The existing lifecycle comparison supports retaining shared capacity helpers
and distinct terminal semantics. No speculative supervisor extraction is a
prerequisite. Confirmatory sampled equivalence remains a separate unscheduled
design; completing the descriptive canary would not establish it.

Record the implemented interface, actual new receipts and exact source/test
receiving here as they become available. Keep engineering checks, actual-device
observations, hosted functional results and independently assessed task utility
separate. Do not mark all QS-04 complete while an acceptance item remains open;
report the completed slice and the precise remaining observation or access need.