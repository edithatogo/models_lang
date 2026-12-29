# Qualification system implementation — 29 December 2026

**Status: authorised implementation; source changes require ordinary review and receiving.**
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
| Device matrix | Candidate profiles and runtime hypotheses | Actual support on the user's machines |
| OpenVINO smoke | Synthetic training/export/quantisation pipeline; INT8 mean latency was slower in that tiny experiment | Real-checkpoint quality, fidelity or acceleration |
| Catalogue | Discovery entries, including unresolved revisions | Execution eligibility or task qualification |

The [Liquid functional receipt](../local-model-qualification_20261108/liquid-cpu-functional-receipt-20261229.md)
binds these statements to source, artefact and consumer identities. The #60 raw
evidence failure and #63 compacted digest receipt remain distinct historical
records. Repeated answers from four authored cases are not 100 independent
labelled observations.

## Work packages and acceptance

Status values are `planned`, `implemented-pending-receiving`, `received`,
`blocked` and `deferred-measured-gap`. A code check verifies engineering behavior;
only the evidence criteria below can establish task or device qualification.
Work-package IDs are local to this track and do not renumber C1–C7 or consumer tracks.

| ID / priority | C1–C7 | Work and acceptance | Initial status / dependency |
| --- | --- | --- | --- |
| QS-01 / P0 | C1, C4, C7 | Consolidate current documentation and historical ledger; provide one deterministic command covering all active offline tests, catalogue/contract checks and conflict markers; run it in ordinary PR CI. Preserve existing specialised CI and CodeQL. Keep historical evidence outside automatic dependency updates. | Planned; no native execution needed |
| QS-02 / P1 | C1, C4, C5, C7 | Add a versioned qualification registry with exact identities, evidence links, statuses, units, denominators and invalidation; validate offline. Add deterministic constraint selection that returns qualifying exact profiles or an explicit no-match. Preserve v1 historical result compatibility. | Planned; selector must not promote functional-only evidence |
| QS-03 / P0 | C3, C5, C7 | Complete useful consumer decision/reranker comparisons with independent labels and grouped holdout; compare deterministic, classical, native-decision, structured-generative and conditional-rerank routes on matched inputs and budgets. | Blocked on consumer-owned native scorer, paired observations and labels |
| QS-04 / P1 | C2, C4, C5 | Record actual device inventories and supported runtime configurations; finish bounded paired-decoder qualification; extract shared lifecycle code only where measured semantics match. | Planned; device access and exact native receipts needed for qualification |
| QS-05 / P2 | C3, C4, C5, C6 | Make training/retrieval preparation reproducible; pin source/data revisions, seeds and splits; validate all dataset rows; improve retrieval persistence where evidenced. Compare prompt/retrieval/calibration before adaptation and compare exports on a held-out set. | Planned; offline fixes first, training only after measured gap |
| QS-06 / P1–P2 | C1, C7 | Version releases and compatibility; preserve large permitted evidence at immutable archive revisions; generate reports from the registry; verify effective repository protection and settle root code licensing. | Planned; archive rights/access and owner/admin decisions remain separate |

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

## Implementation ledger

| Work | Evidence / receipt | State |
| --- | --- | --- |
| Recommendations reconciled with C1–C7 and consumer ownership | This track and linked programme index | Planned source checkpoint |
| Offline harness, registry/selector and reproducibility changes | Add exact source and test receipts after implementation | Planned |
| Native/task/device qualification | Existing immutable experimental receipts; dependencies above | Open; no new result inferred |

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
