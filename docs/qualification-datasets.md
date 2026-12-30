# Qualification dataset preparation

`qualification-dataset` validates a versioned, byte-bound preparation and can
freeze it into a new directory. It does not score predictions, select models,
execute a benchmark, authenticate independent labels or grant qualification.
The core implementation uses the Python standard library and the existing
contract error/JSON helpers; consumers retain their scoring implementation.

See the [D03 independent-label review pack](d03-review/README.md) for the development census,
blinded forms, prospective sampling design and acceptance gates.

## Current prepared datasets

The [D03 manifest](../catalog/datasets/d03-development-20261229/manifest.json)
retains all **14 authored cases** from Repository Standards commit
`f295b29315cc1763f73ed2d7b05212f6ed9cc52d`. The exact source modules and their
Apache-2.0 licence are preserved under that dataset's `source` directory. This
licence applies to the copied upstream material; it does not choose a licence
for this repository's other code.

Every case is development data. Original `development` and `diagnostic`
designations, truth and question labels remain in metadata. Calibration and
holdout are empty. The four deterministic controls, ten residual requests and
111 planned answers remain distinct accounting units. The single-candidate
duplicate example is not presented as meaningful retrieval/ranking evidence.
There are no new labels, model outputs or performance measurements in this
dataset. Validation returns `blocked`, with zero independently authenticated
labels and every qualification, deployment and execution flag false.

The separate [multi-candidate pilot](../catalog/datasets/d03-multicandidate-development-20261229/manifest.json)
preserves the exact authored inputs and draft references from Repository
Standards `6df7e32428b66b90773524cce719e18b259fc566`, with its licence verified
at that same revision. Its **16 development families / 64 candidate slots**
contain 12 proposed ranking cases and **four no-relevant controls**. The binary
projection preserves the original relation labels in metadata and marks only
`same_outcome_same_scope` as relevant. The controls count separately for
abstention and remain in the full denominator; they supply no ranking-benefit
evidence. Six pairs share normalized input/candidate material within development,
as reported by the deterministic screen. All cases remain under one authored
source group, with empty calibration and holdout. Its proposed metric definitions
await consumer design/evaluator review; this package computes no scores.

The existing consumer endpoints remain authoritative. In particular,
`question_brier` has a **0–2** range; it is never silently divided by two.
`correctness_on_frozen_cohort` and coverage use all planned cases. The
consumer's conditional false-acceptance and question-score endpoints retain
their own denominators and must be shown alongside planned, missing,
abstained, invalid, unavailable, refused and failed counts.

## Commands

From the repository root, after installing the package:

```sh
qualification-dataset validate --root . \
  --manifest catalog/datasets/d03-development-20261229/manifest.json

qualification-dataset validate --root . \
  --manifest catalog/datasets/d03-multicandidate-development-20261229/manifest.json

qualification-dataset freeze --root . \
  --manifest catalog/datasets/d03-development-20261229/manifest.json \
  --output /tmp/models-lang-d03-frozen

qualification-dataset validate --root /tmp/models-lang-d03-frozen \
  --manifest /tmp/models-lang-d03-frozen/manifest.json
```

Without installation, use `PYTHONPATH=src python -m
models_lang_decisions.dataset` in place of `qualification-dataset`. Valid
preparation exits zero even when its scientific status is `blocked`; malformed
inputs or changed evidence exit two. Read the status and blockers rather than
treating the process exit code as qualification.

Freeze creates a previously nonexistent directory, copies every declared
source/licence/procedure/adjudication/configuration file with its expected
bytes and writes the canonical manifest last. Existing destinations, including
failed partial exports, are never overwritten. A partial directory without its
manifest is not a completed freeze; preserve it for diagnosis and use a fresh
destination. Validation of the returned bundle checks every file digest again.
The printed manifest digest binds all declared evidence identities, partition
membership, references, criteria and limitations. This is a file export, not a
Hugging Face publication or proof of power-loss durability.

Reproduce the development conversion without invoking the consumer evaluator:

```sh
python catalog/datasets/d03-development-20261229/build_d03.py --check
python catalog/datasets/d03-multicandidate-development-20261229/build_pilot.py --check
```

The converter verifies the exact three upstream files and evaluates only the
original `build_cohort` and its bounded fixture helpers. It does not import the
consumer evaluator, execute embedded example text, fetch data or call a model.
Its ordinary write mode also refuses an existing manifest.
The pilot converter reads its two exact JSON sources and maps their preserved
draft relations deterministically; it also performs no evaluation or model call.

## Contract and checks

The [v1 schema](../contracts/qualification-dataset.schema.json) describes the
file shape. The dependency-free validator additionally enforces these relations:

| Element | Required meaning and deterministic check |
|---|---|
| Sources and rights | HTTPS provenance, immutable source revision or content identity, original content/licence hashes and lengths, explicit rights scope. Local references cannot escape the declared root. Hashes authenticate bytes, not legal permission or origin. |
| Label definitions | Versioned task type, rubric, required fields and allowed values. V1 supports classification, extraction and structured decisions with flat string references, plus candidate relevance grades for retrieval. Consumers own semantic scoring. |
| Adjudication | Original author labels stay `authored`. Declared independent records bind complete case, label-definition and reference digests, distinct annotators and adjudicator, blinding/independence declarations and original evidence files. Missing records block preparation for external review. Identities, blinding and label independence remain externally verified facts. |
| Partitions | Every case appears exactly once in development, calibration or holdout. Source, family and related-example groups must each remain wholly in one partition. A family means a related template/problem lineage; `task_type` is the broader task category. |
| Duplicates | NFKC normalization, case folding and word normalization detect exact duplicates. Word-trigram Jaccard similarity at least 0.85 flags near duplicates. Inputs and candidate passages are screened across cases. Cross-partition matches are rejected; same-partition matches are counted. |
| Retrieval | At least two distinct candidates and complete integer relevance grades 0–3. Mixed grades are ranking-eligible; all-zero cases require explicit `metadata.no_relevant_control: true` and count separately as abstention controls. Candidate text is byte-bound. Single-candidate and no-relevant controls cannot establish ranking benefit; their planned population remains visible. |
| Outcomes | Unique versioned primary/secondary metric definitions, explicit ranges, direction and denominators. Ratio and Brier units remain separate. Tolerances must lie inside the stated range. Unspecified primary tolerances remain blocked. |
| Resources and sample size | Explicit latency, sampled/peak-memory interpretation in the protocol, overall time and spending ceilings. Unknown budgets remain null and blocked. The independent-group target, rationale and claim are explicit; absent holdout groups cannot meet a positive target. |
| Holdout use | Optimisation is restricted to development/calibration. Final holdout use requires a byte-bound frozen configuration. A manifest cannot prove that an operator has never inspected holdout data; access governance and external review remain necessary. |

This is a conservative preparation screen for at most 2,000 cases. It is not
an embedding similarity service or a complete contamination detector. Review
paraphrases, shared documents, revisions, source relationships and pretraining
exposure separately. Do not resolve an actual overlap by arbitrarily renaming
group identifiers. A larger dataset needs a reviewed external leakage audit
and an appropriate versioned contract, not a silent skip of these checks.

## Scientific completion remains separate

`prepared_for_external_review` means that the required declarations and local
bytes are present. It still returns `independent_labels_authenticated: false`,
`rights_authenticated: false`, `task_qualified: false`,
`deployment_authorized: false` and `execution_authorized: false`. It emits no
qualification-registry record. Only the existing reviewed consumer evaluation
and receiving pathway can support a later task-specific decision.

The [adjudication and sample-size procedure](../catalog/datasets/d03-development-20261229/adjudication.md)
specifies blinded annotation, disagreement resolution, grouping, freezing and
the remaining evidence. A zero-failure exact binomial bound is a possible
precision-planning tool for a future independent binary endpoint; it is not
comparative power. When a unit is a multi-case group, its bound concerns the
group-level event, not a per-case error rate. Paired comparisons need their own
prespecified meaningful difference, discordance, dependence and missingness
assumptions. The current fourteen authored cases supply none of that independent
qualification evidence.

Before final holdout use, freeze the exact models, runtimes, prompts, thresholds,
retrieval/index settings, scoring code and statistical plan in the configuration
file. Do not tune any of them from final-holdout observations. Preserve negative
and inconclusive outcomes and all planned cases. A revised configuration needs
new independent evidence; it must not overwrite the earlier frozen dataset.
