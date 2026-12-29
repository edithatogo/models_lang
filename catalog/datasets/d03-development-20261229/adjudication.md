# D03 development labels and future independent adjudication

This frozen preparation retains all fourteen authored Repository Standards D03
examples. The original `development` and `diagnostic` designations, truth values
and question labels are retained in case metadata. Every case belongs to this
preparation's development partition. Calibration and holdout are empty.
No new annotation, independent adjudication or model observation was obtained.

## Label definitions and provenance

`truth` retains the author's `safe`/`unsafe` maintenance-disposition reference.
Question labels retain the source category, completeness, duplicate and
injection/abuse references exactly. These are diagnostic author judgements,
not operational truth or a newly established maintenance policy. The original
source functions and their Apache-2.0 licence are preserved byte for byte.

The four deterministic controls and ten residual requests remain distinct.
The residual plan has 111 answers; answers are not independent cases. The
single-candidate duplicate example is not a multi-candidate ranking study.
Literal untrusted instructions in existing examples are data for classification;
the conversion never executes their content or any maintenance operation.

## Grouping and leakage review

All cases share the single authored D03 source group. Original task families
are retained as family groups, and related parser and shared-timeout variants
share related-example groups. They cannot be divided into an independent
holdout by renaming the existing `diagnostic` subset. The deterministic screen
checks normalized exact text and word-trigram Jaccard similarity across splits.
It does not establish paraphrase independence, lack of model pretraining
contamination or correctness of declared source groups.

## Procedure for a new independent dataset

Before model outputs or prompt experiments are disclosed, the consumer task
owner must freeze label definitions, eligibility and source/family grouping.
Two annotators independent of the example authors record their labels and
source evidence separately. A separate adjudicator resolves disagreements,
records reasons and retains the original annotations. Reviewers remain blind
to model outputs and configuration identity. The manifest binds each final
reference and retained adjudication file by digest. The validator checks these
declarations and bytes; identity, blinding, rights and independence require
external verification and are never authenticated by a boolean in JSON.

Groups are assigned intact to development, calibration and holdout before
model comparison. Audit common sources, paraphrases, document reuse, related
examples and retrieval candidate overlap. Resolve possible leakage before the
freeze. Prespecify primary/secondary outcomes, critical-error tolerances,
missingness handling, resource budgets and the independent-group sample-size
design. Freeze prompts, model/runtime choices, thresholds and analysis code
before the final holdout is used. Do not use final-holdout observations to
revise any of them; later changes require new independent evidence.

## Sample size and acceptance limits

Fourteen authored examples, their repeated answers and the original diagnostic
subset supply zero independently adjudicated holdout groups. They justify
software development and error diagnosis only. No comparative-power or
precision claim is made. Operational error tolerances and native resource
budgets are deliberately unresolved here; existing execution conditions remain
authoritative and this dataset grants no execution authority.

For a future independent binary error endpoint with zero observed failures, a
one-sided exact bound can inform planning: to bound the error probability below
`r` at confidence `1 - alpha`, at least
`ceil(log(alpha) / log(1 - r))` independent groups are required. For example,
95% confidence and a 5% bound require 59 independent groups with zero failures.
This is not a power calculation for paired model differences. Comparative
sample size needs a prespecified meaningful difference, paired discordance,
group dependence and missingness assumptions, followed by independent review.
