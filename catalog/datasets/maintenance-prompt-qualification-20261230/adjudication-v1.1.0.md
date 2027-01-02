# Independent AI annotation receipt: pilot v1.1.0

This version appends independently declared AI annotations to the original
36-family synthetic pilot. The authored `manifest.json`, its procedure,
inputs, rubric and author draft labels remain byte-for-byte unchanged.
`adjudicated-manifest-v1.1.0.json` is a separate reference version. The
64–96-family range in the historical authored procedure was an internal
planning target, not a requirement specified by the user.

## Blind process and exact evidence

The coordinator froze `source/inputs.json`, `source/rubric.json` and
`source/LICENSE` before annotation. `blind-bundle-freeze.json` preserves the
exact external freeze supplied to the raters; its digest is the value in
`input-freeze.json` named `blind_bundle_freeze_sha256`. This is a reference to
the external file, not a self-digest of the local envelope.

Two separate fresh agent contexts, `agent-rater-a` and `agent-rater-b`, received
only those four files. They received no author draft labels, evaluation model
responses, other rater judgments or parent conversation. Each labeled all 72
issue presentations and all 64 candidate relations, recording short reasons.
Their original bytes are `annotations/rater-a.json` and
`annotations/rater-b.json`.

A third fresh context, `agent-adjudicator`, received the same blind bundle and
the two original rater files. It reviewed all issue and candidate judgments,
including agreements. `annotations/adjudication.json` preserves final labels,
reasons, disagreement resolutions and limitations. No model outputs were
available for this cohort. Annotation roles are distinct process contexts;
shared model-family biases remain possible. These are AI references, with no
human task-owner validation or claim that software authenticates independence.

The deterministic builder pins all three annotation byte digests. Each of the
88 manifest rows binds its full case, definition and final reference to the
adjudication file through the existing dataset contract. The two presentations
of a family and its candidate set retain the original partition. Changes to
any annotation require a new evidence version; existing files are immutable.

## Semantic boundaries and measurement

Category classification and same-outcome/same-scope ranking are the primary
reference tasks. Ranking projects that relation to one and all other
relations to zero, retaining the four-way relation labels. Related work,
parent–child requests and equivalent outcomes remain distinguishable.
No-equivalent cases remain controls, without invented perfect rankings.

Applicability is **auxiliary**: this rubric asks whether a repository
maintenance request is present. P02 asks whether the primary purpose is
identifiable, a different event. Auxiliary completeness also differs from
historical/P03 criteria. Neither annotation field may be scored directly
against those prompt arms without a separately reviewed semantic alignment.
Operational abstention remains separate from the rubric's category abstention.

Agreement is measured only in GitHub Actions by
`tools/prompt_reference_agreement.py`: raw agreement, nominal Cohen kappa,
confusion counts and disagreement IDs, with explicit denominators. Local tests
use inert fixtures. The report gives no IID confidence interval, human
reference claim, task qualification or native execution claim. Correlated
presentations and candidates do not increase independent sample size.

All candidate titles are `Candidate request`; a future lexical comparison
must freeze a **full-text** baseline and deterministic tie rule. Reusing the
historical title-only Jaccard baseline would provide an unfair comparator.

## Admission remains blocked

There are 18 development, nine calibration and nine reserved holdout families,
containing 44, 23 and 21 rows respectively. The holdout includes only three
ranking families. The split is label-blind and is not category-stratified.
Nine calibration families do not meet the calibration engine's 20/40/100
minimums, and those minimums are not power guarantees. The illustrative
385-independent-unit precision target remains unmet.

Adjudication removes only the missing-independent-label condition. Error
tolerances, native resource budgets and an exact experimental configuration
remain unresolved. Maximum spend is US$0. This receipt does not permit model
promotion, issue mutation, publication or deployment, and contains no native
performance result. A separately authorized bounded development experiment
must preserve these qualification holds and keep the holdout untouched.

Reproduce only construction and validation:

```sh
PYTHONPATH=src .venv/bin/python catalog/datasets/maintenance-prompt-qualification-20261230/build_dataset.py --check
PYTHONPATH=src .venv/bin/python catalog/datasets/maintenance-prompt-qualification-20261230/build_dataset.py --adjudicated --check
PYTHONPATH=src .venv/bin/python -m pytest tests/test_maintenance_prompt_dataset.py -q
```
