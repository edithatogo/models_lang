# Independent statistical review: historical full-text ranking comparator

Review date: 31 December 2026, Australia/Brisbane. Reviewer: `/root/review_statistics_fulltext`.

## Disposition

**No blocking scientific or statistical implementation finding remains in the frozen four-file increment. It is suitable for the proposed read-only Actions diagnostic, within its declared retrospective development scope.**

This is approval of the analysis definition and bounded interpretation, not confirmation of an empirical result or permission for task admission. The actual preserved-data import, historical-report parity and comparison must still complete in GitHub Actions. A held or failed run supplies no comparison result.

I inspected source and statistical definitions and ran four authored toy-fixture tests. I did not load or score the real cohort, aggregate its actual labels, execute a model, change repository source, fit a calibrator, tune a threshold, dispatch a workflow or mutate remote state. No actual comparison value is reproduced or independently estimated by this review.

## Frozen source

Task-start base: `a4e1f56faa399cc5a27340169bf3a2fb307215df`. All four files matched their staged Git objects at verification.

| Path | Bytes | SHA-256 |
| --- | ---: | --- |
| `training/historical_ranking_fulltext.py` | 19,950 | `072bbfe3aaed7857b822d36f946863148587b497cdb9cbe73d27b31b113182de` |
| `training/tests/test_historical_ranking_fulltext.py` | 15,927 | `c2bcea4448de2b6946ba190d470b5c5b252ca588ea5c149783e12a0464c5b08a` |
| `docs/historical-ranking-fulltext.md` | 5,087 | `37b8c6d2f3c39b56da4ca51e93e8f6cde355964ed6e0d9cc2c016e5e8b7cad2a` |
| `.github/workflows/offline-tests.yml` | 3,618 | `94da5e8f09da204436c77ae3b522021d572ea1e880078f2cddc9a3671f1f8bc4` |

The reused ranking helper has SHA-256 `c6450cd2f47f9f4dbc7b9683408b6a5b235a8322be8468844ae5a2949be1a34d`; the saved-wave receiver has SHA-256 `801e4660b86de6265fa8fb8160bf0609157cc75d9f8bb5de66b971e902897d0c`.

I inspected the preserved historical evaluator at the required [protected RS revision](https://github.com/edithatogo/repository-standards/blob/a9eed3f1590bfe5a2cfa764921a13e310c1ba869/scripts/issue_prompt_panel_evaluation.py). Its local script bytes have SHA-256 `7d3846430ab3050c64ce6bce7e937b8a94d6f5d4932714ef601eb5a44deca040`, matching the declared evaluator. This script-byte inspection is not a successful full-checkout/import test; the known incomplete local checkout remains unqualified for that integration.

## Labels, population and estimand

The protocol fixes 16 supplied families, four candidates per family and four native panels: 64 candidate pairs and 256 preserved native scores. Those scores do not constitute 256 independent replicates. `reference_targets` requires the original author-proposed development reference, its exact family/candidate inventory and explicit false values for independent adjudication and holdout status. No new benchmark partition, relabeling or independent truth is inferred.

Binary relevance means equivalent requested outcome and scope. Related, broader/narrower and unrelated candidates are all nonpositive for this particular duplicate-ranking estimand. The diagnostic therefore cannot establish the broader usefulness of recommendations about related work or parent–child issues. Its narrower relevance definition is consistent with the declared task.

The new lexical comparator changes the information available to the baseline from titles to titles and bodies, while retaining the same tokenizer and set-Jaccard definition. This gives a more directly comparable input-information baseline for the preserved native task. It does not establish that full-text Jaccard is the strongest lexical approach, nor does it guarantee that adding bodies improves every ranking. Such improvement must be observed in the hosted result. Claims against other lexical, embedding or generative methods remain unsupported.

## Ranking metrics and ties

The implementation reuses `lexical_scores`, `rank_family` and `rank_summary` rather than introducing a second metric implementation. Native scores are validated canonical float32 yes-minus-no logit strings, then ordered as Decimal values. They remain margins; neither their magnitude nor their relation to a lexical similarity score is interpreted as a probability. Comparisons concern within-pool ordering and do not require cross-model score calibration.

All systems rank the same four supplied candidates. Descending-score sorting preserves the original candidate order for exact ties. Tie groups and top ties are explicit, and a tied top score does not claim a unique winner. The resulting metrics are conditional on this frozen tie rule. They are not tie-averaged performance estimates and should not be described as such.

The binary formulas are appropriate:

- Rank-one success is the relevance indicator of the first candidate.
- MRR uses the first relevant candidate's reciprocal rank.
- Recall at each cutoff divides retrieved relevant candidates by all relevant candidates in that supplied pool. With multiple positives, Recall@1 differs from rank-one success.
- Binary nDCG@4 uses all positive candidates and the ideal ranking for their count, rather than the single-positive shortcut.

Complete positive pools have Recall@4 equal to one by construction. It is a completeness diagnostic here, not a discriminating ranking endpoint or evidence of corpus retrieval coverage. No-match families retain completion counts and null relevance metrics. They are not counted as correct rankings, and no rejection or duplicate-suggestion threshold is invented. The explicit false retrieval-recall and abstention-evaluation flags are necessary and correct.

Historical parity is checked per family, including rankings, ties, completion, rank-one success, MRR and nDCG, as well as aggregate denominators and no-match counts. This prevents a new comparator result from silently changing the historical baseline while leaving a similar aggregate mean. Actual parity remains an Actions acceptance gate.

## Pairing, missingness and uncertainty

Each paired comparison uses one metric value per positive-reference family. The grouping map assigns each family to itself, so the resampling unit is the family, not individual candidates or repeated R00–R03 scores. The comparison direction is consistently challenger minus baseline. Every native arm is compared against both lexical baselines, and full-text lexical ranking is compared against title-only ranking. The code reports all these comparisons and does not select a winning arm.

The unchanged historical helper performs 2,000 seeded percentile-bootstrap resamples of complete paired family differences. In this diagnostic there is one scalar difference per family, so family and observation weighting coincide. The use of an existing helper with a broader clustered interface does not introduce candidate-level pseudoreplication here.

Missing family results remain in planned denominators. Observed-only means, the explicitly named failure-as-zero diagnostic and frozen mean bounds are separate. Paired intervals use complete pairs only; missing pairs remain counted with full-cohort bounded differences. The generic difference bounds can be conservative when one member of a pair is observed, but they do not overstate precision by filling in unknown outcomes.

At the actual entry point, inconsistent, invalid or incomplete bound evidence holds the whole analysis: the planned population remains, usable admitted scores are zero and the metric payload is null. This is an evidence-admission failure, not an observed zero-quality outcome for the historical model. The lower-level partial-score fixture behavior does not turn such a held real run into a partial successful evaluation.

The intervals are defensible only as descriptive resampling spread for this authored cohort. Family independence and representative sampling are unverified; author-proposed labels, retrospective comparator design and multiple correlated endpoints preclude a nominal population-coverage or confirmatory inference claim. A degenerate interval when all observed differences coincide is a consequence of the empirical resampling distribution, not proof that the true effect is known without uncertainty. The report's `independence_verified: false`, complete-pair interval scope and postcollection timing retain these limitations.

No multiplicity adjustment is applied. That is acceptable for the declared exploratory screen, which reports the comparisons openly and withholds selection/admission authority. A later report must not convert a favorable interval into a claim of statistical confirmation, general superiority, established model choice or operational benefit.

## Resource and qualification boundaries

Diagnostic wall/CPU/peak-memory measurements describe this saved-response verification and comparison process. They exclude checkout/dependency setup; CPU excludes child-process CPU, while Linux peak RSS covers the Python process lifetime including startup/imports. Their labels distinguish these scopes. They do not estimate the native model's inference cost. Model-token use and monetary cost remain null, and new model calls remain zero.

No result from this diagnostic establishes probability calibration, classification confidence, conditional-cascade eligibility, end-to-end retrieval recall, safe issue mutation or reviewer-workload reduction. It may establish an observed paired ranking difference in the supplied historical development pools. The new independently annotated benchmark and future native stage remain distinct evidence populations. Task admission, threshold changes and operational policy changes remain false/held.

## Independent fixture verification

I ran four existing authored-fixture tests only, with the optional exact-consumer environment variable removed:

1. Full-text versus title-only behavior, ties and the separate no-match denominator.
2. Multiple positives, distinguishing rank-one success from Recall@1.
3. Partial toy scores, missing family/pair denominators and bounds.
4. Refusal of changed per-family historical metrics, ties and denominators.

All four passed with zero skips, failures or errors in 0.007 seconds. The log is `review-historical-ranking-fulltext-statistical-fixtures.log` beside this report. No actual cohort loader or scorer was invoked by these tests. I did not execute the optional protected-consumer integration or claim that it passed.

## Receiving conclusion

Proceed with the declared Actions diagnostic and retain its original report/manifest, including any held result. Report any observed benefit as a paired difference on these supplied authored development pools with the stated tie, label, sampling, missingness and postcollection qualifications. Keep model/prompt selection provisional until independent task evidence supports it.

This review introduces no new source change or acceptance waiver. It does not certify current branch protection, hosted CI, unrelated receiving dependencies or the root's separate metadata increment.
