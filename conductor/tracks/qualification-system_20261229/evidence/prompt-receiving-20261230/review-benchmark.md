# Independent benchmark construction review

## Decision and scope

The reviewed snapshot is a reproducible **authored, blocked exploratory pilot**. Its actual inventory and limits are represented accurately. The bounded construction tests pass, frozen input/rubric digests match the supplied identities, and the existing dataset validator retains the expected qualification blockers.

There are **two integration findings** below: explicitly separate the applicability target from Repository Standards P02, and preserve/check the external blind-freeze bytes named by the local freeze record. Neither requires changing the frozen inputs or rubric. The integrator has acknowledged both and plans to address them while appending a separate adjudicated version. This initial review does not claim those subsequent edits have already been verified.

I reviewed source inputs, rubric, builder, authored-manifest construction, annotation procedure, structural tests, and the new `tools/check.py` manifest entry. I did **not** read actual rater outputs, adjudicator output, agreement reports, or any model responses. I did not compute agreement, task performance, calibration or other label-quality metrics. Only structural checks and file identity checks ran.

## Findings

### B1 — Medium / P2: applicability has a different target from P02, beyond the already declared completeness mismatch

**Locations:** `catalog/datasets/maintenance-prompt-qualification-20261230/source/rubric.json:18–21`; `build_dataset.py:51–57`; `adjudication.md`, Task boundaries; related Repository Standards `profiles/issue-prompt-registry-v2.json`, `wording.applicability` and variant P02.

The pilot defines applicability as whether the text contains an identifiable **repository-maintenance request or question**. P02 instead asks: **“Is the primary purpose of the current issue identifiable from its title and body?”** These are distinct events.

Two source examples show the difference without using any rater judgments or computing a score:

- MP-004 describes an explicit promotional travel-club advertisement with no software request. Its purpose is identifiable, while it is outside the pilot's maintenance-applicability target.
- MP-011 presents two equally important maintenance requests with no primary objective. A maintenance request is present, while a single primary purpose is not identifiable.

The current compatibility warning correctly isolates auxiliary completeness from historical/P03 prompts, but does not yet isolate applicability. The builder's definition description also calls “category/applicability” primary even though the primary metric declarations and annotation procedure identify category classification and equivalence ranking as the primary tasks.

**Precise fix:** preserve the frozen rubric and source bytes. In the appended receiving documentation and manifest definition/metadata, identify applicability as an auxiliary task with a target distinct from P02. Require a separately reviewed semantic adapter or a newly versioned native question before comparing these applicability labels against P02 outputs. Keep category classification and candidate-equivalence ranking as the stated primary tasks. Do not treat a shared field name or yes/no representation as evidence of semantic compatibility.

**Integrator response:** acknowledged; plans to document category/ranking as primary and applicability/completeness as auxiliary with explicit alignment gates in a separate adjudicated manifest version. Closure of those additions is outside this initial snapshot review.

### B2 — Low / P3: the blind-freeze digest needs its exact external bytes and a checked reference

**Locations:** `catalog/datasets/maintenance-prompt-qualification-20261230/input-freeze.json`, field `blind_bundle_freeze_sha256`; `tests/test_maintenance_prompt_dataset.py:64–73`.

The local record binds the input/rubric/license bytes and partitions, which are all checked. It also names `blind_bundle_freeze_sha256`, but the reviewed dataset directory does not contain the referenced external freeze file, and the current test does not validate that field.

The integrator clarified that the value hashes the exact external **blind-benchmark/freeze.json** bytes; it is not a self-digest of the local envelope. That scope is legitimate, but the receiving package should make it explicit and reproducible rather than leaving an unexplained digest that can change without a test failure.

**Precise fix:** preserve the exact external freeze bytes under a stable dataset-relative name, add an explicit reference or documentation of the digest scope, and test that those bytes hash to `7cb217300ba46fb8bc07ed75cf957d64925fded03993a3ea0e01ca3537d5164d`. Do not reconstruct or reserialize the external file to make a new object look like the original blind bundle.

**Integrator response:** plans to preserve `blind-bundle-freeze.json` and test its binding. That added file/test has not been reviewed here.

## Construction and leakage assessment

The supplied source and manifest agree on the following structural inventory:

| Unit | Total | Development | Calibration | Reserved holdout |
| --- | ---: | ---: | ---: | ---: |
| Source families | 36 | 18 | 9 | 9 |
| Issue presentations | 72 | 36 | 18 | 18 |
| Four-candidate ranking sets | 16 | 8 | 5 | 3 |
| Manifest rows | 88 | 44 | 23 | 21 |

The 16 ranking sets contain 64 candidate slots. Ranking uses the first issue presentation from each relevant family; the second presentation is a classification paraphrase, not a second independent ranking family. The authored manifest contains four intended no-equivalent controls, correctly declared provisional pending adjudication.

The SHA-256 allocation rule uses family identifiers rather than labels or responses. The builder checks each declared family partition against that rule. Both issue presentations and their related ranking query/candidates share the same source/family/related identifiers and partition. The general dataset validator also checks exact/normalised/trigram overlap across the texts, including candidate passages. The regression that moves one member of a family into another partition is rejected with `dataset_group_leakage`.

I found no direct cross-partition reuse of the same issue/paraphrase/candidate in the supplied prose. That is a bounded inspection, not proof of semantic independence. All three lineage fields currently repeat the author-assigned family ID, so they cannot discover an unrecorded cross-family relationship by themselves. Shared scenario styles and normative subjects still require a semantic lineage review in any expanded qualification dataset.

The nonstratified split limitation is material and honestly stated. For example, the explicitly promotional scenarios are allocated to development; this source construction does not guarantee every reference category or ranking/control condition in calibration and holdout. Do not turn an absent stratum into an estimated success rate. No rater-derived class distribution was computed in this review.

The snapshot remains **authored** with empty adjudication records. That is correct while independent labels are being received separately. New annotation evidence should be appended in a distinct version, preserving this author reference and the original rater records; updating the source label flags or overwriting the authored manifest would not establish independent adjudication. The planned separate version 1.1 is consistent with this boundary.

## Task compatibility and future evaluation requirements

The category rubric distinguishes defects, new capabilities, shared-rule changes, local exemptions, documentation, questions, irrelevant submissions, promotional spam and unresolved purposes. It explicitly separates known-category incompleteness from an unknown primary category. The relation rubric preserves same-outcome/same-scope, related-but-distinct and broader/narrower distinctions. Its binary retrieval projection keeps the original relation labels in metadata. These are useful, reviewable task definitions; independent annotation may still change individual draft references.

The auxiliary completeness mismatch is already clearly stated in the rubric, manifest metadata, limitations and annotation procedure. It must remain separate from the historical/P03 operational completeness requirements. Expected category abstention also concerns whether a primary category can be assigned; it is not a reference label for an operational hold, publication decision or human-review policy.

### Full-text lexical baseline is a prerequisite for a useful ranking comparison

Every candidate title is exactly **“Candidate request”**. Consequently, a title-only Jaccard comparator receives identical candidate strings within each query and cannot meaningfully distinguish the candidates. Any apparent title-baseline ranking result would depend on its tie rule/order rather than candidate evidence.

Before an empirical ranking comparison, freeze a lexical comparator using the actual candidate content, with explicit tokenisation and tie treatment. Compare rankers on identical pools and report no-equivalent controls separately. The historical title-only baseline must not be reused silently for this pilot. The primary MRR declaration measures ordering inside a supplied candidate pool; it does not measure candidate retrieval recall from a repository corpus.

The secondary no-equivalent-abstention metric also needs a prespecified no-match decision rule. A maximum reranker margin or first-ranked candidate does not supply an abstention threshold automatically. Leave this endpoint unavailable for models/conditions without an admitted decision rule rather than deriving it after viewing the evaluation results.

## Resource and precision claims

The scope is expressly smaller than the requested 64–96-family programme. Calling the 88 manifest rows or 64 candidate slots independent cases would overstate the data; the source-family counts are the relevant grouping units for uncertainty.

The approximately 385-unit planning statement is correctly qualified as a worst-case 95% half-width near five percentage points for independent binary units. It is not claimed as paired-comparison power, a rare-error certification threshold or demonstrated independence. The nine reserved holdout families, of which only three have ranking pools, do not reach that planning objective.

There are also only nine calibration families. This is below **all** current calibration-engine engineering holds: 20 for temperature, 40 for logistic and 100 for isotonic, with additional class-support requirements. Independent annotation does not create more calibration families. Preserve those holds when this pilot is evaluated; do not lower them merely to obtain a fitted result. Expansion with documented lineage and a new frozen version remains necessary for the proposed fitting stage.

Maximum spend is US$0, while latency, memory and total-runtime budgets remain null. The manifest therefore correctly remains resource-blocked. The file/row inventory is preparation evidence, not an observed native token count, runtime measurement, cost result or permission to execute. Freeze actual model/runtime/prompt/scorer configuration, tolerances and resource limits before the separately reviewed Actions condition.

## Verification performed

```sh
PYTHONPATH=src .venv/bin/python -m pytest tests/test_maintenance_prompt_dataset.py -q
PYTHONPATH=src .venv/bin/python catalog/datasets/maintenance-prompt-qualification-20261230/build_dataset.py --check
```

Results:

- **6 structural tests passed**.
- The builder reproduced the saved manifest exactly, with digest `973c07a6af158062b99e7b51c47539291ed2aebbea1bec07803fb174d55fa21f`.
- Status remains **blocked**, with `model_executed: false` and `task_qualified: false`.
- The validator retains `labels_not_independently_adjudicated`, `primary_tolerances_incomplete`, `resource_budgets_incomplete`, `independent_sample_size_not_established` and `configuration_not_frozen`.
- The new `tools/check.py` entry invokes the existing dataset validator; it does not add native execution or task scoring.

## Reviewed snapshot identities

All paths below are relative to `models_lang`. These identities describe the authored snapshot reviewed before the integrator's subsequent adjudication additions.

| File | SHA-256 |
| --- | --- |
| `catalog/datasets/maintenance-prompt-qualification-20261230/source/inputs.json` | `b8706e06d9f573cf60af30e1c20428888cc63440993e72ca051467dc22a4b9e9` |
| `catalog/datasets/maintenance-prompt-qualification-20261230/source/rubric.json` | `92970dbface9c28f522bfc2fb51a754213e9157214f427630063cc30b4a7a4f3` |
| `catalog/datasets/maintenance-prompt-qualification-20261230/source/draft-reference.json` | `f71d220ed1e2f8478d17c598a79ce7158827a40624ceff397337150c0b3baa34` |
| `catalog/datasets/maintenance-prompt-qualification-20261230/source/LICENSE` | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |
| `catalog/datasets/maintenance-prompt-qualification-20261230/input-freeze.json` | `9a301e51587f4d590643154ab0d33bc61e93c1f056471baa6ec238618ebaa986` |
| `catalog/datasets/maintenance-prompt-qualification-20261230/build_dataset.py` | `c005fd50be79724d7897fb1dc39c4cd5ce3a7faa034535b3e1c8b32de8e837f8` |
| `catalog/datasets/maintenance-prompt-qualification-20261230/manifest.json` | `973c07a6af158062b99e7b51c47539291ed2aebbea1bec07803fb174d55fa21f` |
| `catalog/datasets/maintenance-prompt-qualification-20261230/adjudication.md` | `3b7c125e533d35a9ad8813162d169f7c2a162519c691f0c625d405b8812607c6` |
| `tests/test_maintenance_prompt_dataset.py` | `8abca10393287826935b45515535dede133f3b7bfde97a0086ebf7017c7ea206` |
| `tools/check.py` | `7a2dc8944fe4cd28604672f6a3956f85f407ce7ae4f0a26a08b4cf1ae0957900` |

The new agreement-report implementation, actual rater/adjudicator contents and eventual adjudicated manifest were deliberately not part of this review.
