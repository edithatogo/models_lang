# Qualification system implementation — 29 December 2026

**Status: active programme; the first source tranche is received in [PR #64](https://github.com/edithatogo/models_lang/pull/64).**
Owner: `models_lang`. This track implements the repository review requested on
29 December 2026 under the existing [C1–C7 programme](../local-model-qualification_20261108/index.md).
It is the maintained work queue; the earlier track retains its chronological
experimental history. No experimental result or consumer acceptance changes
merely because a work item is implemented.

## Purpose and boundaries

Make this repository the shared catalogue, reproducible evaluation and
qualification layer for exact task/model/runtime/device combinations. Reuse
existing inference engines and consumer evaluators. Qualify useful existing
candidates before expanding the discovery catalogue. Preserve the import-light,
dependency-minimal native-decision package and its older admission routes.

The user authorised recording these recommendations and implementing unblocked
work. The initial implementation is offline engineering, schema/registry work,
training reproducibility and documentation. Native runs retain their existing
explicit conditions; evidence publication requires a permitted destination and
rights-cleared content. Existing Liquid use-specific approval remains recorded.
No new paid resource, model deployment, consumer write, clinical admission or
training campaign is implied by a source implementation.

## Current evidence

| Subject | Recorded state | What it does not establish |
| --- | --- | --- |
| Liquid CPU canary | [Run 52437603316](https://github.com/edithatogo/models_lang/actions/runs/52437603316): eight valid responses, 100 structurally valid answers, verified cleanup and terminal memory | Task accuracy, calibration, reranker benefit or service approval |
| Exact consumer replay | Eight of eight rows take maintainer review; zero eligible rerank rows and zero reranker observations | Ranking effectiveness or independent labelled examples |
| Earlier Liquid run | Run 52434072150 remains failed because final supervision failed | A retrospective pass after the later repair |
| Nemotron CPU canary | Three of four responses completed; fourth reached its declared timeout; further trained execution disabled | Completed canary or model qualification |
| Device matrix | Six hosted inventory receipts and source-bound public CPU runtime observations | Actual support on the user's machines; personal testing remains user-owned |
| OpenVINO smoke | Synthetic training/export/quantisation pipeline; INT8 mean latency was slower in that tiny experiment | Real-checkpoint quality, fidelity or acceleration |
| Catalogue | Discovery entries, including unresolved revisions | Execution eligibility or task qualification |

The [Liquid functional receipt](../local-model-qualification_20261108/liquid-cpu-functional-receipt-20261229.md)
binds these statements to source, artefact and consumer identities. The #60 raw
evidence failure and #63 compacted digest receipt remain distinct historical
records. Repeated answers from four authored cases are not 100 independent
labelled observations.

## Current receiving and ownership

The [30 December receiving and execution record](qualification-receiving-20261230.md)
now maintains current source, original reports, new native failure and owner
decisions. The dated observations below remain historical. Original work-package
criteria and identifiers remain unchanged.

The [current native development receiving tranche](native-development-receiving-20261229.md)
The [actual PR92 receiving record](evidence/pr92-received-20261231/receiving.json)
binds the received main at `c6d402b580f96a949b4a62878dbe2927dfba2fbf`, tree
`cd8aecf4072b4ca0edcc3a5f65bcee571d6357f9`, observed on 31 December AEST.
PR92 received package 0.7.1, the 22 functional registry records, the original third
D03 report, PAWS preparation, the failed greedy receipts and the ef77 privacy-action
pin. The original 67-path continuation remains unreceived and has no PR number;
this additive receiving record is a further documentation path. The original post-merge privacy
run `52798861066`, job `163430841207`, failed with 14 detected, zero reviewed and
14 blocking findings. Exact single-parent source review remains pending. Of the
27 observed terminal checks, 21 passed and five native jobs were skipped; those
skips do not qualify native execution. The actual c6 offline gate passed 906
tests and 1,406 subtests, with seven skips, two warnings and strict8. No clean
full-history result is claimed.

The [earlier native development receiving tranche](native-development-receiving-20261229.md)
records PR90, RS785/788 and standards_check226 receiving, two hosted consumer
reports, the complete new 360-slot native wave, first vision load and a failed
greedy observation. New source/evidence requires its own receiving gates.
Main administrative protection is verified in active ruleset30886117; the individual owner retains the sole bypass.

The [current receiving record](qualification-receiving-20261230.md) and
[machine-readable programme status](programme-status-20261229.json) reconcile
all existing QS-01–QS-06 and C1–C7 identifiers. They retain each acceptance
criterion, owner, dependencies, source/functional/task/deployment boundary,
evidence, next action and unresolved blocker. The older dated sections below
remain historical observations. Package/source completion does not admit task
qualification or downstream deployment.

The [held vision source receiving record](held-vision-source-20261230.md) records the independently reviewed disabled collector, bounded diagnostics and activation-test preparation. These changes remain in the unreceived continuation. The earlier activation-test preparation gate at `c0ae2e7` passed 954 tests and 1,507 subtests; actual activation remains separately bound to received source. The [additional source-preparation receipt](evidence/qualification-preparation-20261230/source-review.json) records the historical 1,082-test combined gate, SQuAD2 source preparation and reviewed ColBERT CPU descriptor freeze; all execution and scientific holds remain explicit.

The [31 December source checkpoint](evidence/preparation-checkpoint-20261231/source-review.json) adds seven reviewed D03 reference-preparation files and records the complete 1,088-test/1,516-subtest gate at `0fcd978`. Those files and the two reviewed D03 quality fixes remain unreceived continuation source. Its historical baseline remains unchanged; current independent labels, agreement and holdout remain absent. The private interface derivative preserves the original packet, cases and IDs and remains unissued.

The [source validation checkpoint](evidence/source-validation-20261231/validation.json) records the complete gate at `765cf37`: 1,090 tests and 1,520 subtests passed, seven skips, strict typing across eight modules. The actual received ef77 privacy producer reviewed all 14 detections in `8284..765cf37` with zero blocking findings. Those results do not qualify the single-parent c6 receiving source or the new continuation ancestry. The reconstruction retained the reviewed a4c tree and published bfa ancestry. This reconciliation changes three mutable views and one additive receipt; executable and action bytes remain unchanged. Current continuation hosted checks and ordinary receiving remain. RS PR836 received the privacy component with 13 applicable checks passing, and PR92 received its consumer pin. PR831 closed unmerged; its cancellations and PR805/e05 failures remain preserved.

## Work packages and acceptance

Current status distinguishes `source-complete`, `functionally qualified`,
`task-qualified`, `blocked`, `deferred` and `not applicable`. Historical source
records also retain `planned`, `implemented-pending-receiving` and `received`.
A code check verifies engineering behavior; only the evidence criteria below
can establish task or device qualification.
Work-package IDs are local to this track and do not renumber C1–C7 or consumer tracks.

| ID / priority | C1–C7 | Work and acceptance | Current state / remaining dependency |
| --- | --- | --- | --- |
| QS-01 / P0 | C1, C4, C7 | Consolidate current documentation and historical ledger; provide one deterministic command covering all active offline tests, catalogue/contract checks and conflict markers; run it in ordinary PR CI. Preserve existing specialised CI and CodeQL. Keep historical evidence outside automatic dependency updates. | Common offline/provenance harness received at8284; candidate adds third installed-package intake and PAWS source-acquisition workflow. Current source/evidence needs integrated offline, independent review, hosted and ordinary PR receiving. Central exact privacy review805 awaits dependency remediation. |
| QS-02 / P1 | C1, C4, C5, C7 | Add a versioned qualification registry with exact identities, evidence links, statuses, units, denominators and invalidation; validate offline. Add deterministic constraint selection that returns qualifying exact profiles or an explicit no-match. Preserve v1 historical result compatibility. | Unchanged registry/selector/dashboard contracts; candidate appends failed DFlash2 and unattempted DSpark records, preserving20 prior entries. Independent comparable task evidence absent; no admitted consumer selection profile. |
| QS-03 / P0 | C3, C5, C7 | Complete useful consumer decision/reranker comparisons with independent labels and grouped holdout; compare deterministic, classical, native-decision, structured-generative and conditional-rerank routes on matched inputs and budgets. | Third original completed D03 report52572931483 retained through existing intake; PAWS external-reference preparation implemented. Independent adjudication, document grouping, calibration/holdout, final configurations and matched broader baselines absent; original PAWS acquisition unverified. |
| QS-04 / P1 | C2, C4, C5 | Record actual device inventories and supported runtime configurations; finish bounded paired-decoder qualification; extract shared lifecycle code only where measured semantics match. | Held Debian13 adapter/return route received inPR91. New greedy52737469376 failed6complete1failed57unattempted; diagnostic and held vision source are separate preparation. Full repeated greedy, sampled/vision fidelity, relevant native backends and physical-device receipts remain incomplete. Held source needs actual received activation. |
| QS-05 / P2 | C3, C4, C5, C6 | Make training/retrieval preparation reproducible; pin source/data revisions, seeds and splits; validate all dataset rows; improve retrieval persistence where evidenced. Compare prompt/retrieval/calibration before adaptation and compare exports on a held-out set. | Existing revision/seed/split preparation, Intel fixes and fake-engine sidecar durability tests retained. No independent matched holdout or real-checkpoint OpenVINO/PyLate quality/durability evidence. Tiny synthetic INT8 result remains negative. |
| QS-06 / P1–P2 | C1, C7 | Version releases and compatibility; preserve large permitted evidence at immutable archive revisions; generate reports from the registry; verify effective repository protection and settle root code licensing. | Package0.7.1/Apache2.0 scope prepared; original D03 archives privately preserved. Active exact-main ruleset30886117 independently verified with sole owner bypass. Release destination/provenance and exact raw-HF publisher scope remain open. Whole-history privacy findings need separate review/capacity work; main protection is verified. |
| QS-01 / P0 | C1, C4, C7 | Consolidate current documentation and historical ledger; provide one deterministic command covering all active offline tests, catalogue/contract checks and conflict markers; run it in ordinary PR CI. Preserve existing specialised CI and CodeQL. Keep historical evidence outside automatic dependency updates. | Harness received at8284; PR92 at c6 receives the third D03 intake,PAWS preparation,22-record registry,package0.7.1/Apache2.0 and ef77 action pin. The separate67-path reconstructed continuation remains unreceived. Historical765 gate passed1090/1520/7,strict8; it does not qualify c6 post-merge privacy. Original c6 post-merge privacy failed with 14 detected, 0 reviewed and 14 blocking findings; exact-source review remains pending. The continuation has no PR number and still needs current hosted checks and receiving. Historical failures and cancellations remain preserved. |
| QS-02 / P1 | C1, C4, C5, C7 | Add a versioned qualification registry with exact identities, evidence links, statuses, units, denominators and invalidation; validate offline. Add deterministic constraint selection that returns qualifying exact profiles or an explicit no-match. Preserve v1 historical result compatibility. | Registry,selector and dashboard source received through PR92 at c6. Failed DFlash2 and unattempted DSpark records preserve all20 previous complete records. Independent comparable task evidence absent; no admitted consumer selection profile. |
| QS-03 / P0 | C3, C5, C7 | Complete useful consumer decision/reranker comparisons with independent labels and grouped holdout; compare deterministic, classical, native-decision, structured-generative and conditional-rerank routes on matched inputs and budgets. | Third original D03 report and PAWS source received through PR92 at c6. SQuAD2 and D03 protocol/schema/blank-form/helper preparation remain in the unreceived continuation. The private batch and interface derivative remain blank and unissued; no independent labels or prospective holdout exist. Actual public payload and source-group/duplicate audits, independent reference adjudication, contamination assessment, protocol/reviewer/rights sign-off, claim-specific sample size, tolerances, budgets and frozen final configuration remain unresolved. D03 development reannotation cannot create a holdout; SQuAD2 task transfer is unestablished. |
| QS-04 / P1 | C2, C4, C5 | Record actual device inventories and supported runtime configurations; finish bounded paired-decoder qualification; extract shared lifecycle code only where measured semantics match. | Held Debian13 adapter/return route received inPR91. Reconstructed vision collector,bounded diagnostics and four-file activation-test/guide preparation remain in the unreceived continuation. Local,vision and sampled execution holds remain; text-greedy switch is unchanged. Historical765 offline gate is source evidence only. Full repeated greedy, sampled/vision fidelity, relevant native backends and physical-device receipts remain incomplete. Held source needs actual received activation. |
| QS-05 / P2 | C3, C4, C5, C6 | Make training/retrieval preparation reproducible; pin source/data revisions, seeds and splits; validate all dataset rows; improve retrieval persistence where evidenced. Compare prompt/retrieval/calibration before adaptation and compare exports on a held-out set. | Existing retrieval/training source is preserved. The reviewed disabled ColBERT/PyLate collector and metadata-reviewed72-wheel descriptor remain unreceived continuation source; no payload or runtime qualification is inferred. Nine non-weight model hashes remain unknown; earlier asset-transfer completion is unconfirmed after automatic approval review rejected continuation. Actual received-source activation,payload verification,installation,native durability,retrieval quality and independent matched holdout remain incomplete. |
| QS-06 / P1–P2 | C1, C7 | Version releases and compatibility; preserve large permitted evidence at immutable archive revisions; generate reports from the registry; verify effective repository protection and settle root code licensing. | Package0.7.1 and original-code Apache2.0 scope are received through PR92 at c6. Original D03 archives remain privately preserved; administrative main protection and sole owner bypass retain their recorded evidence. Original c6 post-merge privacy failed; exact-source review and current continuation receiving remain pending. Release destination/provenance and exact raw-HF publisher scope remain open; no clean-history claim. |

### QS-01 — foundation and immutable provenance

The common offline harness must discover active suites in `tests/` and
`training/tests/`, avoid executing historical evidence copies as current tests,
and fail visibly on any failed check. It must run without model weights,
external inference, paid services or implicit dependency installation. Optional
heavy training/runtime environments remain isolated. Include a stable CI job
name suitable for the repository's existing protection policy.

Freeze committed historical evidence inputs against Renovate updates; maintain
current dependency locks separately. Never rewrite an old requirements file or
rehash old receipts to make an earlier run appear to use a newer dependency.
Preserve original failed checks. Reconcile the stale inventory in quality issues
#1–#3 through source-linked evidence; closing an issue requires its own criteria.
Do not bypass privacy scans when preserving raw evidence.

### QS-02 — registry and deterministic selection

Keep the existing v1 result contract readable. A new version or complementary
registry binds candidate/checkpoint, quantisation, runtime, hardware, task,
fixture and evidence identities. Distinguish `functional`, `task-qualified`,
`failed`, `blocked`, `unverified` and invalidated evidence. Record the population,
unit, independent-case count and interval method for metrics when available;
unknown values remain unknown. Native receipt schemas remain authoritative for
their tighter asset/process requirements.

Apply hard constraints before comparing candidates: exact task/device/runtime,
rights/admission scope, permitted data class, offline requirement, resource and
latency ceilings, and required measured quality. Return an explicit no-match
when evidence is absent or stale. If several profiles pass, retain a reproducible
Pareto set or a declared deterministic tie-break; do not invent a universal
quality score or use an LLM to choose. A successful synthetic canary cannot
satisfy a task-qualified request. Consumers retain deployment approval.

### QS-03 — utility and scientific comparison

The next existing consumer dependency is the Qwen reranker's pinned native
scorer and receipt collection under `repository-standards` F03/F06 SM03/SM08,
then the distinct frozen D03 collection. That owner retains its source paths,
labels and gates. This track may export compatible records; it does not take
over or duplicate that evaluator.

Freeze cases, labels, selection criteria and group-disjoint
training/development/calibration/holdout splits before measuring a benefit.
Include failures, timeouts, missing responses and abstentions in the planned
denominator. Compare quality and human-review burden alongside latency, memory,
and cost per useful completed task. Measure retrieval recall separately from
ranking and duplicate-decision correctness. Native choice/score semantics
remain distinct from token-generation scoring.

Reuse an established general evaluation harness after a fit-gap check (choose
one suitable route such as LM Evaluation Harness or Lighteval), existing
retrieval metrics such as ranx, and maintained statistical routines rather than
building a parallel metric library. Keep optional dependencies out of the core
package. Relevant outputs include classification metrics, calibration and Brier
score, selective risk/coverage, retrieval recall/MRR/nDCG, structured-output
validity plus semantic correctness, confidence intervals and paired comparisons.
Report grouping and missingness explicitly. A small repeated canary is descriptive.

### QS-04 — device, runtime and optimisation

Inventory OS/ISA, physical and accelerator memory, driver/runtime revisions,
actual device identity and measurement method. Record verified, unsupported and
untested separately for available Windows/Linux/macOS/ARM/CPU/CUDA/Metal/MLX/
OpenVINO environments; add Android only with an actual task and device receipt.
Public GitHub CPU conditions retain their US$0 and resource bounds.

Complete exact drafter/target/runtime asset verification, greedy comparisons,
then sampled and vision extensions using the already frozen paired-decoder
contracts. No lineage-based pairing assumption or speed claim without native
observations. Measure end-to-end latency as well as prefill/decode, prompt and
output token counts, peak memory, storage and energy only where measured.

Evaluate quantisation, context/prompt reduction, prefix/KV reuse, batching,
compilation, speculative decoding or distillation only for a named workload.
Extract shared supervision/resource/receipt helpers only after tracing existing
Liquid and Nemotron semantics and preserving their separate terminal proof,
cleanup and failure guarantees. No new inference backend is required.

#### Active QS-04 phase — 29 December 2026

The [device/runtime plan and evidence matrix](qs04-devices-runtimes.md) records
the phased acceptance, current access observations and existing lifecycle
boundaries before implementation. The collector and six-label hosted inventory
workflow were received in [#69](https://github.com/edithatogo/models_lang/pull/69)
with all six actual collection/validation jobs passing. The separate
[native load condition](../../../docs/paired-decoder-load-only.md) was received
in #70. Its first actual run loaded the standard target but failed the
properties check; later modes were unattempted and cleanup was confirmed.
The exact failure and source-backed API corrections are recorded in the plan;
the corrections and original evidence were received in #72. Exact privacy
reconciliation and the fresh full-history audit passed after #77. The corrected
[load-readiness observation](evidence/native-load-20261229/run-52479507213/)
at received source `b48681cc317f4ddca27d4e9f962b1ed31d82066d` completed all
three profiles: standard, DFlash2 and DSpark. Eight prompt witnesses matched
across them; cleanup was confirmed and no inference was attempted. The
[frozen greedy controller](../../../docs/paired-decoder-native-greedy.md) and
its exact readiness binding were activated through #78 at received source
`b27062e4ade3345e4dae2ff3476274f6c6dbaea1`. The first native greedy run
`52481704035` retained one actual 24-token generation response, then failed
collector validation on the first baseline. It completed 0/64 arms; one failed
and 63 remain unattempted, with confirmed cleanup. The original evidence is
preserved. The collector correction and compatibility evidence were received
in [#79](https://github.com/edithatogo/models_lang/pull/79) at
`1ee2f67deb6798800cc19b01cc382649e2216b90`; all six receiving push workflows
passed. The [corrected native observation](https://github.com/edithatogo/models_lang/actions/runs/52484516541/job/162367106144)
on that source, manual attempt 1, failed with **5 completed / 1 failed /
58 unattempted arms**, retaining six actual completion responses. Two of 16
DFlash2 pairs completed with matching returned tokens and stop types and
positive draft activity; DSpark was not reached. Arm 005 failed a later parent
resource observation despite its valid terminal acknowledgement, completed
worker record and zero exits. Cleanup/rest and temporary-asset removal were
confirmed. The unavailable field and underlying cause are not established by
the retained failure detail. Preserve this [second failure](evidence/native-greedy-20261229/run-52484516541/README.md)
and the original failed run. The lifecycle and terminal-accounting corrections
were independently reviewed and received in [#80](https://github.com/edithatogo/models_lang/pull/80)
at `6ac688654892db42626e9d4326c457c02ff1794a`. The exact receiving checksum
producer review was received in Repository Standards #772 and adopted in
[#81](https://github.com/edithatogo/models_lang/pull/81) at
`0c6921281761e7c4829e18a3548d3aaa5ddd3b8c`. The fresh
[manual full-history audit](https://github.com/edithatogo/models_lang/actions/runs/52501907316/job/162425681522)
passed with 18 detected / 18 reviewed / zero blocking Gitleaks findings.
Presidio covered 497/501 files with 208 advisories and zero blocking findings;
four historical binary gaps remain. The original failed audit is unchanged.
The [third native greedy job](https://github.com/edithatogo/models_lang/actions/runs/52502286928/job/162427170265)
completed on that received source, manual attempt 1. Its original receipt
reports 64/64 arms complete and, for each method, 16/16 pairs with matching
returned tokens and stop types and 16/16 accelerated arms with positive draft
activity. Independent evidence verification passed; archive references and registry
records were subsequently received in #83. The receipt retains
`native_qualification: false` and `admission: none`.
The [fourth greedy repeat](evidence/native-greedy-20261229/run-52505309411/README.md)
on `a821010dd77dd107ccb457929ac8157a6c85b5dc` failed with 38 complete,
one failed and 25 unattempted arms. DFlash2 completed 16/16 pairs; DSpark
completed 3/16 before a missing live cleanup RSS observation. All attempted
cleanup/rest and zero-exit proofs remain valid without repairing that failure.
All 32 corresponding DFlash2 outputs match the preceding run, but the observed
8573C/Sapphire Rapids and 8370C/Ice Lake CPU/backend profiles differ. This is
repeated output under the declared host class, not identical-backend replication
or a second complete full run. DSpark/full-condition C4 repetition remains open;
the diagnostic-only correction is received in #84 without changing that failed result.
Preserve separate records for the accessible executor, each hosted runner and
any personal device. Load readiness is not decoder fidelity or task qualification.

The session access check found no Tailscale CLI/socket, configured SSH target or
agent, or installed remote executor for the user's personal devices. The SSH
binary alone supplies no connection. That access observation does not block
inventory tooling, source review or the existing public GitHub route.
GitHub source/CI and manual workflow access are available. Existing permissions and received source
are reconciled against their exact conditions rather than reopened as new
generic approval requirements.

The user subsequently confirmed they will test their own devices locally.
That local testing is user-owned follow-up under the collection instructions;
hosted runtime implementation continues here without requesting another connection.

The actual failure evidence, reviewed lifecycle correction and producer pin
are received, and the fresh full-history audit has completed. Preserve the
failed slots independently of their worker results. The independently verified
third and fourth receiving bundles and thirteen functional records were received
in [#83](https://github.com/edithatogo/models_lang/pull/83) at
`e999a63112bcd97352d3da0a175bf075d310fc2c`, tree
`de1001a1d8d1e8a8032bd83b0e66699af5649fd4`; all six PR checks and all eight
receiving checks passed. A separately held [sampled-text source contract](sampled-text-native-contract-draft.md)
and offline plan/echo validator were independently checked and received in #80;
they preserve the complete frozen schedule and enable no native execution.
The additional [saved-transaction replay](../../../training/decision_models/paired_decoder_sampled_replay.py)
was independently checked and received in #81; it validates supplied
journals while leaving runtime provenance, clocks and native execution unverified.
The [disabled native sampled increment](qs04-devices-runtimes.md#disabled-native-sampled-increment)
was received in #84 at `26c4a6df3feaadc7ccd5bdd2e6b7445e8feb875e`, with nine
applicable PR checks and eleven receiving checks passing. Its exact log export
closes the independent full-byte replay gap. The
[separate activation receipt](evidence/native-sampled-activation-20261229/activation.json)
binds that source for one bounded diagnostic observation after activation
receiving. That activation was received in #85. The
[failed sampled observation](evidence/native-sampled-20261229/run-52515117129/README.md)
retains 70 completed, one failed, 121 unattempted and 64 unsupported slots,
35 complete DFlash2 pairs and 71 responses. Its bundle is prepared for receiving;
the failed required cleanup RSS observation is preserved and its underlying
cause remains unknown. Vision load source was subsequently received in #86 at
`8d3661f98bd821644538a2691ce97b222ee51e01`; the separate
[activation candidate](evidence/native-vision-load-activation-20261229/activation.json)
binds that actual commit and tree for three-profile load readiness only.
Activation receiving and the first vision load observation remain separate;
native image inference/replay is held. Full-condition C4 reproducibility is
still open. The [sampled compatibility review](evidence/native-compatibility-20261229/), received
in #79, binds the observed text DSpark flag and pinned source: its exact probabilistic-
draft/rejection condition is unsupported, with all 64 pairs / 128 arm slots
retained and no sampled observations. Raw GGUF flag presence is unknown;
vision heads remain unverified. Sampled and vision conditions retain their own
support and evidence requirements. The [bounded remaining checklist](qs04-devices-runtimes.md#bounded-remaining-acceptance)
separates hosted work, the user's local follow-up and consumer-owned utility
qualification.
Keep the common capacity helpers and distinct Liquid, Nemotron and paired
terminal guarantees. The work is in progress; QS-04 and C2/C4/C5 are not declared
complete by a source implementation, historical hosted result or synthetic test.

### QS-05 — retrieval and measured-gap adaptation

Pin model/tokenizer/dataset revisions and explicit seeds; freeze the split
manifest by source/query group. Validate and normalise every accepted training
row, not only the first row. Give real training an independent evaluation path;
keep preflight and synthetic smoke modes truthful about their limits. Preserve
isolated PyLate/FastPLAID and OpenVINO/NNCF environments.

For the existing ColBERT sidecar, check atomic metadata persistence, index/metadata
consistency, rebuild behavior, deletion/invalidation and exact checkpoint
identity before claiming durable retrieval service behavior. Reuse the current
late-interaction engine. Qualify embeddings, late interaction and cross-encoder
reranking separately on a shared labelled retrieval task.

Compare base/rules, prompt or structured-output changes, retrieval/context and
calibration before LoRA/QLoRA. Real-checkpoint export/quantisation checks must
measure held-out quality and numerical fidelity as well as latency and memory.
Retain negative results, including the slower synthetic INT8 smoke. Distillation
or more complex adaptation is deferred until a measured gap justifies it.

### QS-06 — portable delivery and maintenance

Release versioned interfaces with compatibility notes and pinned consumer
examples. Keep compact non-sensitive manifests and validated summaries in Git;
archive permitted larger raw outputs at immutable Hugging Face revisions when
an authorised publishing route and rights disposition exist. Record content
hashes and retrieval verification before treating an archive as durable.
Existing seven-day Actions retention is not permanent preservation.

Use simple JSON/Parquet and deterministic SQL/joins where sufficient. Raw
receipts, validated per-case records, comparative summaries and consumer
profiles can form optional Bronze/Silver/Gold/Platinum layers without requiring
Iceberg, graph storage, embeddings or GraphRAG. Generate a static dashboard from
validated records once there is useful content, rather than hand-maintaining
another status source. Refresh discovery only when a task gap justifies it.

A root code licence requires the owner's choice and does not relicense model
weights or third-party assets. Effective branch protection requires an
admin-capable read; the connector's previous 403 is not proof of absent policy.
Do not weaken checks, require a new mandatory human gate, or change repository
administration merely to complete this implementation.

## Phase 2 — consumer evaluation intake

**Status: source phase implemented; initial intake received in [PR #67](https://github.com/edithatogo/models_lang/pull/67). Actual utility qualification remains open.**
This is the next bounded QS-03/C3/C5/C7 increment after the received foundation.
The [consumer intake guide](../../../docs/consumer-evaluation-intake.md) describes
the source-bound profile, command and unchanged scientific limits.
The phase plan was checkpointed before implementation at
[`8d2f6cf`](https://github.com/edithatogo/models_lang/commit/8d2f6cf28e0a824c26a6f7683fd42e735f5f3284).
It prepares evidence for task-owner review while the consumer's native scorer,
independent labels and paired observations remain separate dependencies. It
adds no model execution, task admission or consumer deployment authority.

### Frozen first consumer and scientific boundary

The first intake profile is `repository-standards-d03-native-v1`, bound to
`edithatogo/repository-standards` source
[`3008994c03eb57472baa63f842b61853dad8ae0f`](https://github.com/edithatogo/repository-standards/commit/3008994c03eb57472baa63f842b61853dad8ae0f),
its existing `scripts/systemone_issue_benchmark.py` evaluator and the frozen
fixture `ab233f9d9ca6819c9509e9d4c2e66b1cb62059caef0b2d2a2501d1e160363456`.
Keep the source evaluator and paired-maintenance metrics as the consumer's
implementation; do not build a second evaluator here.

| Cohort property | Frozen interpretation |
| --- | --- |
| Full cohort | 14 authored cases: seven development and seven diagnostic |
| Native residual workload | Ten requests, five in each split, with 111 planned answers |
| Deterministic controls | Four zero-request controls, retained separately from residual outcomes |
| Residual family labels | Seven source-declared family strings; verified independence is unknown |
| Label origin | `author_constructed_not_independently_adjudicated` |
| Holdout and calibration | Neither partition exists in this diagnostic; do not relabel the existing public cases |
| Ranking evidence | One duplicate case with one candidate; no independent relevance labels or ranking benefit |

Some controls reuse development wording. Counting distinct family strings is
not proof of source-disjoint independent cases. The eight-request/100-answer
Liquid producer canary is a different workload; its exact replay supplied zero
reranker observations and cannot fill the D03 response inventory.

The Qwen scorer in consumer [PR #750](https://github.com/edithatogo/repository-standards/pull/750)
is incumbent-owned. At the phase's initial reconciliation its candidate head was
`d2e102d4897d532dcbfed62b762e332f0c3579fd`; it was not received evidence and the
inspected workflow's native execution job was skipped. Its separate authored
three-candidate canary and manual execution condition do not establish ranking
quality. Recheck its receiving state before any later dependency admission;
this intake phase neither takes over that source nor dispatches it.

### Bounded source delivery and acceptance

1. **Source-bound intake envelope.** Add a versioned profile that declares the
   consumer repository, exact revision, evaluator path and evaluator SHA-256,
   plus a local report path and report SHA-256. Validate the named profile,
   source declaration, file identity and expected report structure offline.
   The reviewed source descriptor supplies the real evaluator hash; no invented
   hash, mutable default or silent alternate evaluator is accepted.
2. **Faithful report receiving.** Preserve the full existing consumer report and
   its original provenance, label and admission flags. Reconcile its frozen
   14/10/4 population and per-case statuses. Missing, invalid, refused and
   unavailable observations remain distinct. A valid empty-response diagnostic
   is preparation evidence, not a native observation or a completed benchmark.
3. **Explicit review-only result.** A successful intake means the supplied
   structure and byte/source declarations match the profile. Output stays
   `review_only`, with `execution_authorised`, `qualification_admitted` and
   `provenance_verified` false. It does not append to the qualification registry
   or transform authored diagnostic evidence into a passing task result.
4. **Offline checks and review.** Cover correct empty and populated structural
   examples, source/fixture/report mismatches, incomplete or inconsistent case
   inventories and forbidden promotion flags using inert synthetic data. Keep
   any constructed test observation unmistakably separate from actual evidence.
   Use the common offline gate and ordinary independent/hosted receiving.

Consumer input hashes establish the bytes inspected, not authenticated model
execution or the truth of its labels. The native evaluator already records
`model_executed`, `independent_labels_verified`, `input_provenance_verified`,
`held_out_evaluation`, `reranker_benefit_evaluated`, `promotion_authorized` and
`write_authorized` as false. Intake must preserve those limits.

Keep metric definitions and populations intact. Question Brier is an unscaled
multiclass sum of squared errors with range 0–2, not the existing registry v2
ratio unit capped at one. Cost in USD cents also has no matching v2 unit.
Preserve these consumer outputs outside the qualification registry; never
silently rescale, clip or relabel them. False-acceptance/rejection denominators
are observed non-abstaining class-conditional cases, whereas correctness and
coverage retain their declared frozen population. Brier uses observed labelled
questions; resource deltas use paired known measurements. A zero denominator
stays null. Planned answers and repetitions are not independent sample counts.

In the initial empty report, the consumer's frozen-denominator correctness and
coverage are `0/10` for residuals and `4/14` for the full cohort, solely because
of the deterministic controls. These are counts of documented outcomes, not
model accuracy estimates. All ten model responses remain missing; unobserved
Brier, token totals and resource measurements remain null.

### Remaining requirements for actual utility qualification

The intake implementation can close evidence preparation only. A future task
qualification still needs fresh independently adjudicated cases/relevance
labels; an audited source/family grouping and development/calibration/locked
holdout manifest; prespecified task-owner error and resource criteria; actual
paired observations from received native conditions; and a review of missingness,
uncertainty, rights and applicability. Use the incumbent evaluator and record
all planned rows. Retrieval recall must be measured before attributing an
improvement to ranking. No numerical threshold or sample-size claim is invented
from the current small authored cohort.

### Source review and local verification

The implementation adds the zero-dependency `consumer-evaluation-intake` command
in package source version 0.5.0, the complementary envelope schema, the frozen
[empty-response report and request/source inventory](evidence/d03-readiness-20261229/),
and common/installed-package CI checks. Existing registry records and archived
experiments are unchanged. The empty report's SHA-256 is
`adcd8daa13ca224f0801c322a8298eb4ebdc400891c011e86b2ca6cdef181423`.

Independent source review identified and resolved three accounting defects:
impossible regressions against the fixed abstaining baseline, explicit failures
being counted as correct coverage, and unequal outcome summaries for identical
decision/cascade observation inventories. Decimal score syntax/bounds, native
question inventories and identity digests also have focused checks.

Local verification after these corrections passed **510 tests and 734 subtests**,
including **82 intake tests**, plus strict mypy over seven package source files.
The 0.5.0 wheel built and installed in a fresh environment with no runtime
dependencies; all three entry points, the typing marker and actual intake were
checked. Its packaged intake source matched the reviewed source bytes.
An independent reviewer also accepted an unchanged nonempty report generated by
the pinned consumer using one **authored structural test response**, with the
other nine responses missing. That check is interoperability evidence, not a
model observation or a utility result.

The reviewed intake module SHA-256 is
`ab0d2eb2ffb9702932b063e3a0f6d7848ec3ec17f2237a868be30f0534a0e161`;
the focused test file SHA-256 is
`be7edd2b8596ffbb16faa0ac7236abd3bfd65cd89c7f19006cb5df8820a76b7e`.
PR #67 was received at `86d374a46fe0aaf4c5e9168d337884451f6da447`.
Its tested merge `668f11327f32ad03bbfc91e2f921ce1105711c8f`, reviewed candidate
`293a3ef23b38519e1b2303c2ac7babe47899e3fe` and received commit all have tree
`531ff91f3ea7ba1b1951e587ed6eb4c8caed6395`. The
[hosted offline gate](https://github.com/edithatogo/models_lang/actions/runs/52449962351)
confirmed 510 tests, 734 subtests and seven typed source files; the
[installed-package check](https://github.com/edithatogo/models_lang/actions/runs/52449962367)
verified package 0.5.0 and the intake command. All eight applicable checks passed;
the two actual-native jobs were skipped as designed. All six subsequent push
workflows also passed, including
[main's offline validation](https://github.com/edithatogo/models_lang/actions/runs/52450172878).
QS-03 utility qualification remains open.

### Compatible collector follow-through

During receiving, the consumer merged the Qwen scorer in
[#750](https://github.com/edithatogo/repository-standards/pull/750) at
`1220816902d14e24bb2efeb5431b1d2c316af32c`, then the D03 collection boundary in
[#751](https://github.com/edithatogo/repository-standards/pull/751) at
`c2295df0a283dbf154e36bab336cd1f1f6686db5`. Independent source inspection found
all 25 frozen consumer modules and the model-profile bytes unchanged from
`3008994c…`. The new collector retains the raw D03 report inside `evaluation`
and adds wrapper/import receipts; these receipts must remain separate and intact.

The small source correction was recorded here before its edits. Source version
0.5.1 adds `repository-standards-d03-collection-v1`, bound only to `c2295df…` and
the unchanged evaluator digest. It preserves the original profile/source pairing
and rejects crossed declarations. The intake continues
to receive the raw `evaluation` object; it does not execute or replace the
collector, discard its wrapper provenance, or authenticate a native run.
The [source comparison receipt](evidence/d03-collector-compatibility-20261229/receipt.json)
and [deliberate extraction procedure](../../../docs/consumer-evaluation-intake.md#receive-a-collected-replay)
preserve the original wrapper and report-byte identities. Existing evidence
and catalogue entries are unchanged.

Local verification of the compatibility increment passed **521 tests and 734
subtests**, including **93 intake tests**, and strict typing over seven source
files. The 0.5.1 wheel built and installed in a fresh environment with no runtime
dependencies; both explicit profile fixtures, all three commands and the typing
marker passed. Ordinary hosted checks and receiving are recorded on the
implementation pull request; this record grants no model execution or admission.

The first Qwen manual attempt
[52448309695](https://github.com/edithatogo/repository-standards/actions/runs/52448309695)
failed during asset acquisition before native scoring was observed. Incumbent
[#752](https://github.com/edithatogo/repository-standards/pull/752) owns acquisition
diagnostics/compatibility. Preserve the failed attempt; a received scorer is
not a successful native run. Actual Qwen scoring, a distinct producer D03
execution condition, paired collection and scientific qualification remain open.

## Implementation ledger

The plan was checkpointed before code implementation at
[`dc70ddd`](https://github.com/edithatogo/models_lang/commit/dc70dddff0e78c13a4c53b82438369704edaad8f).
The source increments below passed integrated local checks, independent agent
review and ordinary hosted receiving. No new native model execution or task
qualification is claimed by this ledger.

| Work | Implemented source / bounded evidence | State and remaining acceptance |
| --- | --- | --- |
| Recommendations and current state | This track, programme index and README; removed stale merge marker/duplicate history; corrected obsolete `conductor/` ignore | Received in #64; historical plan checkpoint retained |
| QS-01 common offline gate | [One-command harness](../../../tools/check.py), [PR/push workflow](../../../.github/workflows/offline-tests.yml), pinned lightweight development requirements, conflict-marker check, archived-evidence and registry-history guards, Renovate archive exclusion | Received in #64; hosted gate passed; issues #1–#3 reconciled with remaining broader criteria open |
| QS-02 registry and selection | [Qualification module](../../../src/models_lang_decisions/qualification.py), complementary [v2 result schema](../../../contracts/qualification-result-v2.schema.json) and [registry schema](../../../contracts/qualification-registry.schema.json); constrained selection and generated status report | Received in #64; schema, three-record registry, selector and report checks passed; functional evidence remains ineligible for task selection |
| QS-05 training preparation | [Intel revision/seed controls, optional bounded evaluation and dynamic padding](../../../training/fine-tuning/intel_lora_train.py) and [ColBERT complete-row normalisation, seeded grouping and final validation evaluation](../../../training/mem0/lfm2_colbert_finetune.py) | Received in #64; independent source review and the complete hosted suite passed; real training remains unqualified |
| QS-05 sidecar correctness | [Atomic metadata replacement and real rebuild behavior](../../../training/mem0/lfm2_colbert_sidecar.py); ten focused tests cover failure preservation/reopen, rebuild after initialisation and explicit recovery after a failed index rebuild | Bounded source received in #64; native engine compatibility and durable index/metadata coordination remain open |
| QS-03 / QS-04 native, utility and device qualification | Existing immutable experimental receipts, corrected three-profile load evidence and consumer dependencies above | One complete full greedy run and a preserved failed fourth repeat. DFlash2 output repeats across two observed CPU/backends; DSpark/full-condition repetition remains incomplete. Both receiving bundles and thirteen functional records received in #83, with all prior results retained. Diagnostic-only and sampled source are received in #84; separate manual activation binds that source. Native sampled observations, vision, personal-device testing and independent task qualification remain open |
| QS-06 archive, releases and administration | Generated registry report is included in QS-02; permitted archive route, release receipt, root licence choice and effective protection read remain separate | Open; no publication or administration change inferred |

Training controls preserve optional revision arguments for compatibility. An
omitted or mutable revision is exploratory. The ColBERT partition is grouped
validation data, not an independently adjudicated final test set; shared-document
and paraphrase independence need a study-specific grouping audit. Intel can now take a finite prefix of a separately named evaluation split,
use dynamic padding while preserving real causal labels and masking added label
padding, and save final loss metrics when requested. Distinct split names do not
establish source/family independence; that path has only mocked offline checks.
Persisting a frozen split/asset/environment receipt, independently audited final
holdout evaluation, assistant-only loss where appropriate and real-model export
fidelity remain open.

Sidecar metadata replacement preserves its previous in-memory and disk state if
the temporary write or replacement fails. Rebuild reuses the loaded model and
indexes the merged retained/updated/new document set. An instance lock serialises
upsert/search operations, and an index or metadata update failure blocks further
serving until an explicit rebuild succeeds. PLAID and metadata commits remain
separate: recovery across process restarts, multiple processes/adapters sharing
storage and native retrieval quality are not qualified.

## Integrated local verification

On Python 3.12.16 with the pinned lightweight development environment:

```sh
.venv/bin/python tools/check.py --base-ref 3ffb2783f9196587cc05efa007bcaf2cd32799ec
```

The complete gate passed: source/history guards; three valid registry records;
current generated status; **428 active tests and 734 subtests**; and strict mypy
over six package source files. One upstream Starlette TestClient deprecation
warning remains visible. No historical experiment suite was re-executed and no
model weights, native inference or training were run by this validation.

The 0.4.0 wheel built and installed successfully. Both command entrypoints work,
`py.typed` is included and package metadata declares no runtime dependencies.
The existing native package/admission contracts remain unchanged. The installed
wheel is a packaging check, not a published release or consumer rollout.

Independent agent reviews covered registry/selector boundaries, evidence
preservation, training/grouped-validation behavior and sidecar failure recovery.
Review findings were resolved in source and regression checks before submission.
The full candidate also passed ordinary hosted receiving, recorded below.
Local and hosted software checks do not establish model qualification.

## Received source and hosted evidence

[PR #64](https://github.com/edithatogo/models_lang/pull/64) was squash-merged using
GitHub's ordinary merge operation, with an expected-head condition and every
observed applicable check passing. Repository policy permits squash merges.
No required check, native execution condition or review rule was bypassed.

| Binding | Receipt |
| --- | --- |
| Reviewed candidate | `35789ca0574e38a477963085ef63047b5b341f1f` |
| Received source | `49c0bd150315bac6b3bf26a7f3d331583b01c2f8` |
| Candidate, test-merge and received tree | `f11501df6fc9c6caf603b440d9b314936dbdbd85` |
| GitHub test merge | `30bccabd52d18268d162ba668bb49dfa360b87bc` |
| Hosted complete gate | [52445043002](https://github.com/edithatogo/models_lang/actions/runs/52445043002): 428 tests, 734 subtests, strict typing and registry/history checks passed |
| Native decision plan/package | [52445042988](https://github.com/edithatogo/models_lang/actions/runs/52445042988): passed |
| Privacy and secrets | [52445042986](https://github.com/edithatogo/models_lang/actions/runs/52445042986): passed |
| CodeQL Python and Actions | [52445038894](https://github.com/edithatogo/models_lang/actions/runs/52445038894): both passed |
| Existing native workflow guards | Liquid [52445042984](https://github.com/edithatogo/models_lang/actions/runs/52445042984) and Nemotron [52445043001](https://github.com/edithatogo/models_lang/actions/runs/52445043001): guards passed; native execution jobs skipped under their existing conditions |
| Post-merge push | All six workflows passed, including complete offline validation [52445234505](https://github.com/edithatogo/models_lang/actions/runs/52445234505) |

The exact remote candidate matched all 307 local source blobs before merge.
The received tree matched the independently reviewed and hosted test-merge
candidate. The three older quality issues [#1](https://github.com/edithatogo/models_lang/issues/1),
[#2](https://github.com/edithatogo/models_lang/issues/2) and
[#3](https://github.com/edithatogo/models_lang/issues/3) now retain their historical
inventories beneath a source-linked reconciliation. They remain open for their
unresolved applicability, settings and coverage criteria. There is no new task,
model, hardware, training-quality or consumer-deployment admission.

### Separate test-environment maintenance

Renovate [PR #65](https://github.com/edithatogo/models_lang/pull/65) subsequently
updated the active development requirement from pytest 9.0.2 to 9.0.3. The
reviewed one-line candidate `fb65f004115fbc55682e877d4cef1f223d1c3560` was received
at `a6aeee7f2fabcbfdf843699688e8cf2544bf81dc`. Independent review confirmed the
supported patch release and the exact one-file scope.
[Hosted validation 52445356770](https://github.com/edithatogo/models_lang/actions/runs/52445356770)
confirmed actual pytest 9.0.3 installation, dependency consistency, all 428 tests
and 734 subtests, registry/history checks and strict typing. All five head checks
passed before the ordinary expected-head merge. The original #64 environment
and receiving receipt above remain historical facts; no archived requirements
or experimental evidence was rewritten.

## Receiving and next-owner handoff

Keep source changes reviewable and independently inspect the complete diff.
Run the relevant offline checks and applicable hosted checks, retaining failed
checks and explicit skips. Record the accepted source/PR and test results in
this ledger. A passing implementation gate closes only the specified source
work; it does not close the experimental prerequisites in QS-03–QS-06.

The next agent should read this current ledger, then the exact linked receipts,
and advance the first unblocked acceptance item. Do not replay resolved runtime
repairs, overwrite historical evidence, reopen the recorded Liquid use-specific
approval, or claim actual-device/model quality from configuration alone.


### QS-03 D03 execution candidate (29 December)

See [the frozen D03 producer condition and receiving boundary](./d03-producer-execution-20261229.md).
The candidate implements a distinct ten-request/111-question path, not a change to the historical eight-request condition. Hosted source checks, ordinary receiving, native execution and downstream paired evaluation remain separate gates.


### QS-03 prompt-panel comparison programme (29 December)

[Cross-model prompt panels and catalogue coverage](./qs03-prompt-panel-comparison-20261229.md) continue the D03 diagnostic without changing its historical evidence. Repository Standards owns the semantic compiler and evaluator. This candidate maps the named model inventory to role-appropriate experiments; exact native qualification, independent labels, execution and task-local admission remain separate.
