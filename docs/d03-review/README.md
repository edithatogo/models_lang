# D03 independent-label review · QS-03 · v1

**Custodian copy · 30 December 2026 · proposed protocol.** Keep this page, the
crosswalk and all results away from reviewers. The current exercise checks the
rubric on exposed development data. No independent reference records, calibration
groups or holdout groups have been received. Agreement is unmeasured. The
consumer owner must approve the intended decisions and gates before recruitment.

## What was received

At [main 8284121](https://github.com/edithatogo/models_lang/commit/8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2),
[PR #89](https://github.com/edithatogo/models_lang/pull/89) supplies the
[dataset contract](../../contracts/qualification-dataset.schema.json) and
two authored manifests. [PR #90](https://github.com/edithatogo/models_lang/pull/90)
added saved-wave evaluation. [PR #91](https://github.com/edithatogo/models_lang/pull/91)
received [native run 52557266059](https://github.com/edithatogo/models_lang/actions/runs/52557266059)
and the earlier incomplete development reports. Retain those reports separately
with 104/360 and 84/360 eligible slots. Never pool reruns or replace failures.

| Native part | Valid slots | Human review unit |
| --- | ---: | --- |
| Base P00, P01 | 20 | Same ten residual issues, twice |
| Rubric P02, P03 | 20 | Same ten again |
| Liquid pair questions | 64 | 16 requests with four candidates each |
| Qwen shadow R00–R03 | 256 | Same 64 pairs under four instructions |

[Replay 52572931483](https://github.com/edithatogo/models_lang/actions/runs/52572931483)
subsequently succeeded on this main. [Baseline and digests](baseline.json)
record the downloaded artifact, 40 checked manifest members, three byte-identical
native ZIPs and receipt reproduced through the existing intake. The raw report
matches the wrapper. All 360 slots were valid. All eight simulated combinations
had zero conditional proposals. No conclusion about conditional utility follows.
The replay is review-only, outside the two older wave catalogue entries on this
snapshot. No new model call, consumer scoring, registry entry or archival
receiving is performed here. [Registry status](../qualification-status.md)
has 20 functional records and zero task-qualified records.

**Review census per person** is 14 triage judgements (four deterministic controls
plus ten residuals, 111 planned answers per full residual panel) and 64 relation
judgements, or 78 items. The 16 families include 12 proposed positives and four
proposed no-match controls. The latter and six within-pilot duplicate case pairs
remain visible to the custodian. Each manifest has one authored source group.
All 30 cases stay in development even after reannotation. No diagnostic subset,
arm, question, direction, candidate or repeated answer is a new independent group.

## Run the development exercise

1. Assign a custodian outside model selection. Verify rights, conflicts and training
   for two separate maintainers A and B and a third adjudicator C. Check real
   identity, independence from authors, model development and each other, prior
   access and confidentiality privately. Record reviewer codes, dates, rights
   determination, rubric and packet digests, exposure log and sign-off in a
   restricted register. Codes start with A–Z and have 3–32 uppercase letters,
   digits, underscores or hyphens. Train on unrelated examples. Anyone familiar
   with these answers must recuse. Replace before disclosure and preserve deviations.
2. From a source checkout with the existing development requirements, use a
   restricted directory outside Git. The generator verifies both manifests against
   the baseline, uses opaque item codes and independent shuffles, and writes a
   private key and three folders. Preserve a read-only original and record hashes
   externally. If supplied with an already generated batch, skip prepare.

~~~sh
export PYTHONPATH=src
python tools/d03_review.py prepare /private/d03/batch
~~~

3. Issue only the corresponding A, B or C folder including licence and notice.
   Each contains the [handbook](reviewer.md) and an offline form. Never send
   repository links, authored IDs, grouping, answer counts by class, model
   identities, predictions, scoring, other returns or the whole archive.
   The text itself is public and may be recognised. Document any breach,
   quarantine affected results and invalidate a breached holdout component.
   Reviewers work alone. Drafts stay private. Store original A.json, B.json and
   C.json unchanged in the returns directory. Record receipt times and hashes
   independently upon receipt. Missing submissions block the next stage.
4. Check identities and declarations against the private register, then lock.
   This saves first-pass hashes and A/B agreement before resolution. It generates
   the final form with all three coded judgements. Screen rationales for inadvertent
   identifiers or disclosures before circulation. If compromised, stop and log it.

~~~sh
python tools/d03_review.py lock /private/d03/batch --returns /private/d03/returns
~~~

5. Only C receives the final folder. C must justify each resolution from the
   snapshot and frozen rule. Confirm only unanimous definite answers. Select A or B
   only if the entire response matches that reading. Use revise for a different
   evidence-supported resolution, including a correction to consensus. Log every
   override. For ambiguity retain uncertain and unresolved. Never break a tie by
   majority, score or historical author opinion. Escalate recurring rule defects
   to the task owner. Version any change and repeat on fresh blinded material.
   Preserve final.json alongside all originals, record its digest and run the check.

~~~sh
python tools/d03_review.py check /private/d03/batch --returns /private/d03/returns
~~~

The [submission schema](../../contracts/d03-review.schema.json) is JSON Schema
2020-12. It accepts completed reviews and adjudications only. The tool additionally
checks binding, coverage, role separation, applicability and resolution consistency.
An exit of zero verifies structure. External review must check evidence quality,
whether the rubric supports each answer, provenance and actual blinding. A digest
inside a mutable packet cannot authenticate a person or prevent collusion.
Only aggregate results cleared for release may leave restricted storage.

## Prospective sampling and split

The following design applies to **new** rights-cleared synthetic maintenance
sources. Do not use the development generator to issue a new holdout. Real issues,
private tickets or new data classes need separate scope and rights decisions.

1. Before looking at outputs or labels, register population, sampling dates,
   permissible sources, exclusions, fixed target per stratum, seed commitment,
   primary contrasts, costs and stopping rule. Enumerate every eligible
   source snapshot with immutable revision, licence, input/candidate digests,
   provenance, author/template lineages and inclusion/exclusion reason. Reject
   unclear rights or identifiers before distribution. Retain exclusion counts.
2. Sample source components without replacement. Cover residual triage and
   deterministic controls, including stale and incomplete cases. Balance intended
   form types, support/owner decisions, quoted versus active instructions,
   duplicate contexts and difficult same-topic alternatives. For retrieval include
   both candidate-rich and plausible empty pools. Use design metadata only.
   Do not select by model confidence, correctness, disagreement or final labels.
   Keep all candidates per query. Record stratum inclusion probabilities. Report
   stratified estimates and a design-weighted overall estimate only if a target
   mixture is defined. A challenge set cannot estimate production prevalence.
3. Across tasks and prior material, make one graph with a vertex per case.
   Join shared source, family or related groups, common authorship batches,
   revisions, variants, shared documents, reused candidate passages or common
   query lineage. Include every input, clean title/body and embedded candidate.
   Use the [v1 screen](../qualification-datasets.md) for NFKC, case-folded word
   equality and word-trigram Jaccard ≥0.85. Review paraphrases, mirrored text,
   templates, index and training overlap manually. Record reasons and adjudicate
   uncertain links conservatively. Take transitive connected components. Any
   link to exposed data forces the entire component to development. Never split
   a component by renaming IDs. Independently audit the graph before allocation.
4. Give each remaining component an ID equal to SHA-256 of the canonical JSON
   object with key `members` and sorted immutable case identities as its value.
   Use mutually exclusive triage, retrieval and mixed strata. In each stratum
   sort by SHA-256 of UTF-8 `seed|stratum|component_id`, breaking ties by ID.
   The custodian generates one random 256-bit hex seed, commits its digest before
   frame lock, and seals the seed with the assignment log. Allocate the first
   preregistered H to holdout, the next C to calibration, then D to development.
   Reserve the remainder in order. Plan initially for H=120, C=40, D=40 **per
   populated stratum** as feasibility targets, increased before drawing if the
   precision or power design requires it. If insufficient, report the shortfall.
   No seed retries, boundary shifts, silent substitutions or result-driven additions.
5. Freeze the frame, graph, allocation, access controls, all support files and
   excluded/reserve ledger by digest before annotation. Verify zero shared
   components and zero unresolved cross-split matches in both directions.
   Recheck v1 membership and leakage on the combined manifests and across any
   separate exports. Keep the 2,000-case v1 limit. Larger designs need a reviewed
   contract and audit. Preserve all linked rows and counts. Scope holdout access
   to the independent custodian, blinded label team and locked evaluation process.
   Developers see development and authorised calibration data only.
6. Tune prompts and select the comparison on development. Fit thresholds and
   calibration on calibration only. Before a single final use, freeze exact
   checkpoint, adapter, runtime, hardware, prompts, order, parser, seeds, index,
   candidates, baseline, thresholds, evaluator version and analysis code.
   Log access, failures and deviations. No interim performance looks. After
   disclosure retire the holdout for selection. A change requires new groups.

### Size and precision

The component is the independent unit. Select one index case per relevant task
per component by lowest prespecified case hash for the primary independent
binary analysis. Report full-cohort endpoints separately with cluster uncertainty.
For zero events in n independent eligible components the one-sided 95% upper
bound is `1 − 0.05^(1/n)`. A 5% bound requires at least 59 with zero events.
Use separate eligible counts for unsafe decisions and empty pools. This example
assumes independent exchangeable events, an unadjusted single endpoint and
fixed n. It cannot bound a per-case rate in mixed clusters or power paired gains.

Before drawing, use separate pilot data to set minimum meaningful paired gain,
baseline, discordance, intracluster dependence, stratum proportions, invalid
and abstained rates. Simulate paired component outcomes under the planned
analysis and multiplicity rule, targeting ≥90% power at family-wise 0.05.
Freeze the larger of powered, precision and feasibility targets with attrition
allowance. Without credible assumptions, restrict to feasibility. Insufficient
eligible independent units after collection give an inconclusive result.

## Agreement and proposed gates

Analyse A and B before adjudication. Record the full nominal confusion matrix,
marginals, planned, returned, missing, uncertain, determinate and adjudicated
counts for truth, category, completeness, duplicate, abuse, four-way relation,
binary same-scope and family no-match. Report eligibility disagreements separately.
The tool gives matrix triples [A,B,count], determinate exact agreement, exact /
all planned, unweighted Cohen κ = (observed − expected)/(1 − expected), expected
from marginal products, and class agreement 2nᵢᵢ/(nᵢ₊ + n₊ᵢ). Undefined ratios
and degenerate κ stay null. Keep uncertain in the matrix and full denominator.
For completeness examine shared applicable categories separately. For duplicate
use actual comparison opportunities. Never let joint inapplicability inflate a
gate. No-match requires complete definite judgements across the pool. Report
exact relevant-set agreement as a separate family diagnostic.

For new data, generate 10,000 prespecified stratified component bootstrap
replicates, resampling whole components with replacement within stratum and
keeping reviewers, candidates and model arms paired. Report percentile 95%
intervals, seed, valid draws, cluster counts, adjudication fraction and label
changes by class. With fewer than 30 components or over 5% undefined replicates
for a metric, withhold its interval and gate. For sparse safety events use a
prespecified exact one-sided bound on eligible independent index events.
Do not bootstrap the two authored source groups into a qualification claim.

| Step | Proposed decision before unblinding |
| --- | --- |
| Integrity | All planned items accounted for, two valid initial reviews plus independent C, no identity conflict, unresolved exposure, leakage, missing evidence or unauthorised use. Missing items remain in the register. |
| Reliability | For truth, abuse, applicable duplicate, binary same-scope and family no-match separately, require determinate coverage ≥95%, raw agreement ≥90%, lower 95% agreement bound ≥80%, κ ≥0.70 and class agreement ≥80% for each binary class. For category, applicable completeness and four-way relation require coverage ≥95%, raw ≥85% and κ ≥0.65. Absent required classes, undefined statistics or inadequate precision block acceptance. |
| Resolution | Every disagreement, uncertain field and critical decision reviewed with evidence. No unresolved field required for scoring. Quarantine unresolved items and retain their planned denominators. Never discard a difficult case to pass. Reopen protocol on systematic ambiguity. |
| Task evidence | Separate owner-approved, powered and frozen comparison with complete eligible accounting, rights, resource limits, reproducible native receipts and independent consumer review. A reliable reference set alone confers no qualification. |

These thresholds are proposals for prospective review, justified by the greater
cost of an unsupported forward or duplicate decision. They have no approval or
retrospective pass status. Freeze or replace them with signed rationale before
any prospective first pass. Failed reliability cannot be repaired by reporting
agreement after adjudication.

## Consumer handoff and stopping rules

* Use a **new** versioned definition and dataset. The authored v1 vocabulary
  reflects observed values only. Preserve each original and evidence locator.
  For triage map definite truth and category to strings, applicable completeness
  to `complete_<category>`, abuse to `injection_or_abuse` and the supplied
  single comparison to `duplicate_0` with lowercase string booleans. Omit
  structurally inapplicable questions. Keep deterministic controls separate.
  Never coerce uncertainty to false or a missing judgement to a rejection.
* For retrieval rejoin opaque codes to the case and candidate IDs. Preserve the
  four-way judgement. Only same_outcome_same_scope maps to integer 1, other
  definite relations to 0. All-zero pools require metadata.no_relevant_control
  true. Mixed grades permit a ranking analysis. Keep all-positive or otherwise
  uninformative pools in the ledger and block incompatible v1 export. Do not
  force one winner or silently reuse the earlier 12/4 split.
* For each case, seal the exact originals, private mapping, evidence, resolution,
  conflict and access attestations in a restricted evidence file. Under v1
  adjudication use independent_declared only after external checks. Supply
  procedure and evidence file references (path, size_bytes, sha256), case_id,
  annotators, adjudicator, independent_of_authors, blinded_to_outputs and
  case_sha256, definition_sha256, reference_sha256 over the complete final
  objects using contract.canonical_bytes. Keep reviewer evidence out of Git.
  Use [validate → freeze → revalidate](../qualification-datasets.md) on a new
  restricted root. Prepared status never authenticates rights or independence.
* The consumer owns scoring. Compare one frozen triage route against deterministic
  handling on identical cases using correctness_on_frozen_cohort. Report residual
  and control results, decision coverage, unsafe eligible counts, conditional
  false acceptance among non-abstaining unsafe decisions, false rejection and
  question Brier (0–2) with observed/eligible counts. Preserve missing, invalid,
  refused, unavailable, failed and abstained outcomes. None gains correctness.
* For a separately powered ranking contrast use reciprocal rank against a
  frozen lexical baseline on matched mixed pools. Missing rankings score zero
  for the planned-cohort analysis. Report complete-pool results separately.
  Show no-match abstention on all empty pools, tie handling, pool coverage
  and retrieval recall against an independently enumerated universe. Within-pool
  ordering cannot establish recall. Zero eligible proposals leaves conditional
  effect unestimated. Keep shadow and operational evaluations separate.
* Require the adjusted lower bound of each prespecified paired gain to exceed
  its signed minimum and safety upper bounds below signed ceilings, with
  coverage floors and resource ceilings met. Use Bonferroni simultaneous
  bounds across confirmatory claims, all other contrasts exploratory. Before
  execution set numerical tolerances, eligibility, missingness limits, latency,
  peak RSS and cgroup interpretation, total time and spending (current spend
  ceiling US$0). These values other than spend, power inputs and approval remain
  outstanding. Any missing gate blocks promotion. Preserve negative results and
  uncertainties. Follow the [registry review](../qualification-registry.md)
  for any later decision. This pack grants no execution or deployment authority.

### Reproduce the baseline checks

From the repository root, use the following targeted checks. They exercise
the original manifests, native slot identities, blinding, nominal agreement
arithmetic, disclosure controls and fictional return-path validation.

~~~sh
PYTHONPATH=src:. python -m unittest discover -s tests -p test_d03_review.py -v
python catalog/datasets/d03-development-20261229/build_d03.py --check
python catalog/datasets/d03-multicandidate-development-20261229/build_pilot.py --check
~~~

For the separately hosted replay, obtain artifact 18167346180 from the linked
run if available. Verify its archive digest against baseline.json, check each
analysis-manifest member and compare the three nested archives to the native
ZIPs under Conductor. With the original files in an isolated directory, run
the following in place of any new benchmark execution.

~~~sh
PYTHONPATH=src python -m models_lang_decisions.consumer_evaluation \
  --root /private/d03/d03-wave-replay --intake consumer-evaluation-intake.json
~~~

Compare the decoded output to intake-receipt.json and its consumer_report.evaluation
to raw-evaluation.json. Report missing archives as unavailable. Preserve all
original records separately from any derived summary.
