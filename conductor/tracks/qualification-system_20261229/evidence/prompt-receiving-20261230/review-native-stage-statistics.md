# Independent statistical review: native prompt development stage

Reviewer role: independent scientific/statistical agent panel member. Review
date: 30 December 2026, Australia/Brisbane. Source base: Models Lang
`a26e1ec6d61d8f49b2dc889fc5777edf56ee8cc8`, with the separately owned native
stage candidate in the working tree.

## Disposition

**No unresolved statistical blocker to this bounded development experiment.**
One reproducible numerical-bound failure was found, repaired by the author,
and independently rechecked. This conclusion concerns the specified source and
analysis design. It does not establish native execution, successful collection,
model quality, calibration, task qualification or operational admission.

The candidate retains its execution hold. Protected receiving of the consumer
pin, runtime review, exact producer CI/receiving and the explicit activation
change remain necessary. Replacing the candidate consumer commit/tree must
reproduce the frozen plans and preserve the inspected analysis semantics.

## Reviewed source identities

| File | SHA-256 at closure |
| --- | --- |
| `training/prompt_qualification_stage.py` | `a5ce1e69a5a499c50612cfb9dce743169db298c3c48eff3abbc1f885527846c1` |
| `training/tests/test_prompt_qualification_stage.py` | `b59431db3876b2b96e2dad42fd75693a2e17503c16b7a3a97f1ff2b68e72f15e` |
| `docs/prompt-qualification-stage.md` | `c27730a832db0d5764d415b214a0b09dd02fafd4bb12f02c7ea9f277cf26bdd0` |
| `.github/workflows/prompt-qualification-stage.yml` | `9c6a91f3d701a88a2acf2fb0f11a63f624103df73da71d1b17f4ae67b2215aff` |
| Existing RS `scripts/issue_prompt_panel_evaluation.py` | `7d3846430ab3050c64ce6bce7e937b8a94d6f5d4932714ef601eb5a44deca040` |

The source was inspected with the benchmark rubric and annotation procedure,
the native probability contract, and the existing paired-family numerical
helper. No actual cohort annotation, model response or benchmark performance
was scored in this review. Only inert authored fixtures were executed.

## Scientific design and estimands

The four arms vary category instructions and definitions in a small factorial
screen: historical wording, instructions alone, definitions alone, and both.
The same 36 presentations from 18 declared development families, question
bundle, category option order, structured issue state and empty candidate
list apply to all arms. Ten other questions remain constant. Compilation
selects development membership before using issue text and never uses reference
labels. Calibration and holdout data are not selected for inference or scoring.

P00 is accurately described as historical wording on new inputs, not a replay
of the original ten-case cohort. The three declared paired comparisons each
use P00 as baseline. The combined arm measures joint behavior; the output does
not claim to estimate a formal interaction effect.

Category references are selected by exact development case IDs, family IDs
and input text. Only the nine-category nominal task is scored. The source
appropriately excludes auxiliary applicability/completeness judgments and
operational abstention policy, whose meanings differ from the corresponding
prompt questions. Native probabilities are used directly, with no inference
that other model families have interchangeable score semantics.

The analysis plan is specified before this stage's collection. It is a
development analysis designed after the pilot and historical evidence were
available, not an independently registered confirmatory study. AI-agent
annotation agreement does not establish human validity or independent model
biases. The source and documentation retain these limits.

## Metrics, missing observations and uncertainty

- All 36 planned cases remain in each arm's inventory. Missing artifacts and
  invalid/terminally failed arms remain explicit. The whole-arm invalidation
  rule is fixed before collection; partial original data remain diagnostic
  evidence rather than silently becoming accepted observations.
- All-planned accuracy counts missing, invalid and tied maxima as unsuccessful.
  Validated-only accuracy is separately named. A tie is unresolved rather than
  broken by answer order.
- Confusion matrices retain `tie` and `unavailable` columns. Class recall and
  F1 include missing outcomes through their support. Categories absent from
  the development partition remain visible. Macro precision excludes undefined
  precision and explicitly reports its category denominator; it must not later
  be described as a conventional fixed-category macro score without that
  qualification.
- Brier and floored log loss use only validated probability observations and
  publish their denominator. Log loss records its fixed `1e-12` floor.
- Pairing uses case IDs and family IDs, not array positions or independently
  filtered arm samples. Improvements and regressions count complete valid
  pairs. Missing pairs have separate bounded full-cohort diagnostics and are
  not imputed as probability values.
- The unchanged numerical helper resamples family blocks, preserving paired
  arms and the correlation between presentations. Its 2,000 replicates and
  seed are fixed. Returned intervals are descriptive complete-pair percentile
  intervals, with independence explicitly unverified and no multiplicity
  adjustment. They do not supply a population guarantee, particularly for
  saturated or degenerate results. The complete-pair difference is not the
  difference between all-planned accuracy measures when observations are
  missing.
- No calibrated probability, threshold selection, policy acceptance rate or
  winner admission is produced. Nine reserved calibration families remain
  insufficient for the existing calibration guards. This stage does not
  satisfy the larger programme's precision or cross-model comparison goals.

Resource reporting distinguishes actual receipt fields from unavailable
measurements. Zero is the permitted spending ceiling, not an observed billing
result. Native usage checks support zero generated output tokens. Resource
variation across hosted workers remains relevant to any future latency claim.

## Finding S1: tolerance-valid Brier exceeded the helper bound — closed

The native probability contract permits absolute sum error up to `1e-5`.
An inert three-option example with truth `bug` and probabilities
`{bug: 0, question: 1, unknown: 0.000005}` therefore passed the probability
validator. Its raw Brier was `2.000000000025`. The original new evaluator sent
that value to the unchanged paired helper with bound 2, which raised
`paired_value` and would abort the entire report.

The repair preserves native probabilities, raw per-case Brier and raw mean.
It checks that an excess is at most `TOLERANCE**2 + 1e-12`, then bounds only the
diagnostic score at 2 and records the excess limit and clamp count. The same
bounded diagnostic is used for the point estimate and paired comparison.
This handles rounding within the existing contract without changing the
historical helper or hiding a transformation of the native distribution.

The author added a regression and documented the treatment. Independent
re-execution of the original example against the actual frozen paired helper
passed: raw mean stayed above 2, bounded mean was 2, two fixture observations
were counted as clamps, and comparison of identical arms returned zero with
the expected degenerate descriptive interval. The probability dictionary
remained unchanged.

## Verification performed

1. `PYTHONPATH=src .venv/bin/python -B -m unittest
   training.tests.test_prompt_qualification_stage -v`: **13 tests, 12 passed,
   one exact-consumer integration skip**, no failures or errors. The skip is
   explicit; this review does not claim that separate integration gate passed.
2. Independent hand-calculation fixtures with four cases in two family blocks
   confirmed accuracy, Brier endpoints, floored zero-probability log loss,
   supported-category macro scope, paired improvements/regressions, family
   counts, empty-observation bounds and absent-interval behavior.
3. The tolerance-bound defect was independently reproduced before the fix and
   independently rechecked after it, using the actual unchanged paired helper.

No weights were loaded, no model endpoint was called, and no actual cohort
performance was computed locally. The remaining runtime/software review and
protected receiving gates are owned by their separate reviewers and the
coordinator.
