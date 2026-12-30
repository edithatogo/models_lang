# QS-03: complete prompt-wave evidence and historical reproduction

This additive package reuses the existing consumer evaluator, intake catalogue
and functional registry. It preserves the original native observations and
failed waves. No model runtime, operational threshold or deployment authority
changes. The maintained [programme status](programme-status-20261229.json)
records the remaining gates.

## Reconciled baseline and actual hosted execution

Models Lang main `8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2`, tree
`393110bf3b89666db8817a2acd7937bd4419fa2b`, received PR91 and already included
the complete native-wave profile. Live inspection found that
[hosted replay 52572931483](https://github.com/edithatogo/models_lang/actions/runs/52572931483)
had also passed. Earlier current-status prose saying its evaluation was pending
was stale. This package receives that original output rather than repeating
native collection.

| Observation | Exact source | Result and boundary |
| --- | --- | --- |
| [Liquid canary 52437603316](https://github.com/edithatogo/models_lang/actions/runs/52437603316) | `960c5b3d8d21398532200169c6c5bc6f0944687e` | Eight responses, 100 answers; functional canary only. |
| [Native D03 52467004338](https://github.com/edithatogo/models_lang/actions/runs/52467004338) | `5283a57a15b4ccd49cf71257a57f9d15f67b8011` | Ten responses, 111 answers; distinct original diagnostic. |
| [Original D03 replay 52468582497](https://github.com/edithatogo/models_lang/actions/runs/52468582497) | `0f328e7a79ef41f8ec909f80e41393ead320788b` | Original import and conditional paired evaluation. |
| [Complete native wave 52557266059](https://github.com/edithatogo/models_lang/actions/runs/52557266059) | `35af8227bc62824fd2170e3965dbfaaa98e7fe7c` | All 360 planned slots terminal-verified. |
| [Complete-wave replay 52572931483](https://github.com/edithatogo/models_lang/actions/runs/52572931483) | `8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2` | Existing consumer evaluated every native part in Actions. |
| [Fresh historical replay 52736793503](https://github.com/edithatogo/models_lang/actions/runs/52736793503) | `8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2` | New first-attempt manual Actions execution reproduces all 17 original replay members byte for byte. |

The fresh historical replay ran on 30 December 2026 at 11:05 UTC and made zero
new inference calls. The independent local receipt-only bridge reproduced its
14 import members exactly from the original 87,356-byte native archive. The
complete-wave bridge independently reproduced `saved-wave.json` and
`import-receipt.json` byte for byte and verified all 40 analysis-manifest
members. Local work checked bindings; task scoring remained in Actions.
[Verification receipt](evidence/prompt-receiving-20261230/verification.json)
and [live run/artifact identities](evidence/prompt-receiving-20261230/hosted-identities.json)
record the concrete checks.

## Original bytes and existing intake

The [evidence directory](evidence/prompt-receiving-20261230/) retains complete
original workflow ZIPs, full wrappers, native requests/responses, import
receipts, resource observations and terminal evidence. Historical paths are
unchanged. The new receiving manifest hashes every preserved file.

| Original artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Complete-wave replay, artifact 18167346180 | 870,925 | `dfdbf7ca804c4cd6b2a25ee4e517da0e8c2a97ebbb7dd7cf674ddbd916b1323e` |
| Fresh historical replay, artifact 18235142396 | 57,918 | `71d6634490bc27378b86a4d3ecccf054953e7fd77a6a0c58b533d850c1acd55e` |
| Original historical replay, artifact 18123520109 | 57,918 | `514227eaa4c7178621b77c725660286c1aaeb7c11f8446f295dbf4e4977e7269` |
| Original native D03, artifact 18121078467 | 87,356 | `29e79cb1cb99262d1ac451c381d2b415d8b0d2c08fe29f70d15d306b51820372` |

The differing replay ZIP hashes identify distinct archives; all 17 internal
files are identical. New catalogue envelopes use the existing
`repository-standards-d03-prompt-wave-v1` and
`repository-standards-d03-bundle-v1` profiles and return `review_only`.
The wave evaluator stays pinned to Repository Standards
`a9eed3f1590bfe5a2cfa764921a13e310c1ba869`; the historical diagnostic stays
pinned to `f295b29315cc1763f73ed2d7b05212f6ed9cc52d`.

Four additional **functional** registry records index the exact original base,
rubric, pairs and rank parts, with separate plan and terminal-memory bindings.
All original 20 records remain unchanged. Concurrent PR92 also adds two
separate failed/blocked greedy-development records. The reconciled 26 records
comprise 13 passed, eight failed and five blocked; **zero are task-qualified**. New
records have `approval: none`, zero independently adjudicated groups and no
quality metric. Development comparisons remain in the consumer report.

## Observed prompt effects

This table preserves the **legacy** panel identifiers and meanings. They must
not be reassigned silently to a later P00–P15 specification. Each arm uses ten
authored native cases and 111 answers; four deterministic controls stay
separate. Brier is the consumer's multiclass sum of squared errors, range 0–2.

| Legacy arm | Transformation | Correct category | Category Brier | Residual abstentions |
| --- | --- | ---: | ---: | ---: |
| P00 | Historical prompts | 10/10 | 0.1300668757 | 9/10 |
| P01 | Explicit task/intent wording | 9/10 | 0.2158760827 | 9/10 |
| P02 | Distinguishing category definitions | 10/10 | 0.0087194519 | 9/10 |
| P03 | Concrete completeness criteria | 10/10 | 0.1300668757 | 9/10 |

Values are copied from the [original hosted report](evidence/prompt-receiving-20261230/run-52572931483/raw-evaluation.json).
P02 minus P00 Brier is −0.1213474238, with exploratory 95% family-bootstrap
interval [−0.1939599920, −0.0665398716]. P01 minus P00 is +0.0858092070,
interval [−0.0134498121, +0.2051880581]. Category accuracy does not improve
above the historical 10/10. The uncertainty method was specified after
collection and uses seven declared development families of unverified
independence. It is not a confirmatory or multiplicity-adjusted selection result.

The original replay still has ten valid responses, 111 answers, nine residual
abstentions and one quarantine-review disposition. Category Brier remains
0.1300668757. The sole duplicate case retains duplicate probability
0.9482722239, category probability 0.5713670907 and completeness probability
0.4039749485, against unchanged category/duplicate thresholds of 0.90/0.95.
Conditional eligibility remains zero, with identical decision-only and
conditional-cascade outcomes.

P02 exposes a prompt-sensitive category-confidence problem but does not
explain away all abstention. Its reported policy reasons are two content-safety
uncertainties, one tracker-classification uncertainty, five completeness
uncertainties and one remaining category uncertainty. Spam still takes
quarantine review. P03 changes completeness answers but leaves the historical
category question unchanged, so the category gate remains. These results
support separately testing gate composition and combined definitions/
completeness on new development cases; they do not justify relaxing policy.

## Reranking and duplicate wording

The separate pilot contains 16 authored families with four supplied candidates
each: 12 proposed same-outcome/same-scope positives and four no-match controls.
Liquid answered 64 paired states; Qwen produced 256 scores across R00–R03.
Every native part passed terminal supervision.

| Within-pool diagnostic | Positive families observed | Rank-one rate | MRR | Binary nDCG |
| --- | ---: | ---: | ---: | ---: |
| Title-token Jaccard | 12/12 | 6/12 | 0.7013888889 | 0.7769554849 |
| Qwen R00 | 12/12 | 12/12 | 1.0 | 1.0 |
| Qwen R01 | 12/12 | 12/12 | 1.0 | 1.0 |
| Qwen R02 | 12/12 | 12/12 | 1.0 | 1.0 |
| Qwen R03 | 12/12 | 12/12 | 1.0 | 1.0 |

Qwen versus lexical rank-one difference is +0.50, exploratory 95% interval
[+0.25, +0.75]; MRR difference is +0.2986111111, interval
[+0.1385416667, +0.4791666667]. No R01–R03 improvement over R00 is observed
on these endpoints. This is measured ranking value in the supplied development
pool, not independent retrieval recall or operational benefit. The four
no-match controls are complete but have no positive-ranking score; no duplicate-
suggestion threshold is admitted for the reranker alone.

Legacy P12 duplicate-scope wording lowers hosted pairwise Brier by 0.0079386865
relative to the original question, but its exploratory interval
[−0.0456709011, +0.0360286345] includes improvement and regression. All eight
confirmation simulations have zero eligible proposal families at the unchanged
0.95 threshold. Conditional ranking benefit remains unobserved despite the
separate within-pool ranking diagnostic.

## Qualification boundary and next implementation

Labels remain `author_proposed_not_independently_adjudicated`; all cases remain
development. Reusing them for prompt selection does not create an independent
holdout. No calibration was fit here. There is no evidence of benefit from
temperature, logistic or isotonic calibration, or any newly qualified architecture.

## New grouped benchmark and annotation version

The new [pilot directory](../../../catalog/datasets/maintenance-prompt-qualification-20261230/)
contains 36 declared synthetic families, 72 issue presentations, 16 ranking sets
and 64 candidate slots. The existing dataset contract represents these as 88
rows. Family-level development/calibration/holdout splits are 18/9/9, with
44/23/21 rows and 8/5/3 ranking sets. The frozen split is label-blind and is not
category-stratified. This is an exploratory pilot, not the unmet 385-independent-
holdout-unit precision target; two presentations do not double independent n.

The original authored `manifest.json` is preserved. A separate
`adjudicated-manifest-v1.1.0.json` binds two blind AI rater files and a third
adjudicator's original judgments to every case and definition. The agents used
fresh contexts without author labels or model outputs. This is process-level
independent AI annotation, with possible shared model biases and no human
task-owner validation. The exact external blind freeze is also retained.
The [annotation procedure](../../../catalog/datasets/maintenance-prompt-qualification-20261230/adjudication-v1.1.0.md)
states the boundaries and immutable byte bindings. Agreement was measured in
[Actions run 52748033238](https://github.com/edithatogo/models_lang/actions/runs/52748033238)
at candidate `8a66f716147604cb2480d91886b415f8c298e343` by
`tools/prompt_reference_agreement.py`; local tests use inert fixtures.
The full hosted gate passed 951 tests, 1,406 subtests and strict typing in eight
modules, with seven existing skips. The source and agreement steps succeeded.

| Reference field | Paired judgments | Agreement | Nominal Cohen kappa |
| --- | ---: | ---: | ---: |
| Category | 72/72 | 100% | 1.0 |
| Auxiliary applicability | 72/72 | 100% | 1.0 |
| Auxiliary completeness | 72/72 | 100% | 1.0 |
| Expected category abstention | 72/72 | 100% | 1.0 |
| Candidate relation | 64/64 | 98.4375% (63/64) | 0.9781196581 |

There are no missing judgments. The sole relation disagreement concerns
`MP-022-C2` (related versus unrelated); the separate adjudicator preserves the
reasoned resolution. These are descriptive agent-agreement results, not
correctness or independent human validity. No IID interval is supplied for
nested presentations/candidates. The [original hosted report](evidence/prompt-receiving-20261230/annotation-agreement-52748033238.json)
and original artifact 18239082959 are retained. The ZIP SHA-256 is
`36103a66e5b4df4a3199b99e38f31e657199f30f496f82d93c942bd5d17fa95a`;
the report SHA-256 is
`a7d3d620770dd333ae6ff2796d1c7ac760f64af0afce33c65107d2d91f312daf`.

Applicability and completeness are auxiliary labels. Applicability measures a
maintenance request's presence, not P02 primary-purpose identifiability;
completeness also differs from historical/P03. Those labels cannot directly
score those prompt arms. Candidate titles are identical, so future ranking
comparisons need a full-text lexical baseline with a frozen tie rule.

The v1.1 manifest removes only the independent-annotation blocker. Task-owner
tolerances, resource budgets, independent-sample support and exact experimental
configuration remain held. Nine calibration families are below all three
calibration-engine minimums. No model has run on this new cohort and no
calibrator has been fit. The existing native-wave condition permits only its
received main-branch workflow and four frozen legacy plans; a candidate branch
cannot safely substitute this corpus. A new condition must be separately
reviewed and received, reusing the qualified runtime.

Preserve P00 and legacy IDs, retain category definitions as a promising
development arm, and keep generic R00 as the simplest current reranker
comparator. Freeze an appropriately supported development experiment, then
collect actual Actions receipts before calibration or holdout selection.

Maintenance delivery is separate: the models_lang caller is manual-only. This
package does not claim twice-daily natural delivery from replay or cron
configuration. Integration must link actual schedule observations and preserve
any delivery failure. Candidate receiving still requires the common offline
gate, independent review and applicable hosted checks. The initial absence of
administrative protection is historical: the connector subsequently verified
active ruleset `models-lang-main` (30886117), updated at 21:32 Brisbane on
30 December. It requires a PR, resolved threads, current-base checks and
`Offline validation`, `privacy-and-secrets`, `Analyze (python)` and
`Analyze (actions)`. No bypass is used.

The initial [receiving-control observation](evidence/prompt-receiving-20261230/receiving-controls-20261230.json)
also records RS ruleset 29688322 and its then-unknown review setting. A fresh
[visible GitHub controls check](evidence/prompt-receiving-20261230/review-cost-controls-verified-20261230.json)
supersedes that uncertainty for both repositories: no automatic Copilot review
rulesets, and all AI review/security scan/autofix features disabled. No setting
was changed. Independent reassessment confirms that the provider-neutral policy
does not require access to a Codex account page absent a configured trigger.
Ordinary CI and protected receiving still apply.

Concurrent [PR92](https://github.com/edithatogo/models_lang/pull/92) appeared
after this candidate was prepared and already owns the canonical completed-wave
intake. The reconciliation uses its single catalogue envelope and preserves
both original evidence copies as provenance; there is no second catalogue
record for that run. Its package, licensing, PAWS and greedy-failure changes
remain untouched. Prompt-specific work depends on its receiving, including the
existing central privacy-action dependency, before a protected main merge.
