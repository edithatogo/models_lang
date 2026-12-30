# Frozen synthetic maintenance pilot: annotation and admission

Original synthetic content is contributed under Apache-2.0. No public scrape,
real person or private issue is represented. Inputs and rubric were frozen on
30 December 2026 before any model output for this cohort. The manifest source
revisions are content SHA-256 values, not Git commit identities.

The actual scope is **36 source families**, each with two manually worded issue
variants. Sixteen families also have four candidate requests. The existing
dataset contract contains **72 issue rows and 16 ranking rows: 88 rows**, with
64 candidate slots. All nine existing categories are represented in author
intentions. This is smaller than the requested 64–96-family programme and is
only an exploratory pilot.

## Frozen partitions

Family identifiers are opaque shuffled IDs. Sort them by SHA-256 of
`maintenance-prompt-split-v1:<family_id>` and allocate 18 families to
development, 9 to calibration and 9 to reserved holdout. This deterministic
rule uses neither reference labels nor model responses. Every related query,
candidate and paraphrase stays in its source family. Row counts are 44, 23 and
21; ranking-family counts are 8, 5 and 3 respectively.

The split is not category-stratified. Categories or ranking/control conditions
may be absent from a partition; report actual denominators and never estimate
an absent-category result. Source/family/related group fields carry identical
lineage IDs. Authored scenario lineage and exact/trigram screening do not
prove semantic independence or absence of pretraining contamination.

## Independent annotation

Give two independently working raters only the frozen inputs.json, rubric.json,
LICENSE and blind freeze manifest. Do not provide draft-reference.json, a
manifest containing author labels, other raters' labels or model outputs.
Record each rater's identity, role, byte digests and process declarations.

Each rater labels every issue variant for category, applicability, auxiliary
completeness and expected category abstention, with a short reason. For the
first issue variant in each ranking family, label every candidate as
same_outcome_same_scope, related_distinct, broader_or_narrower or unrelated.
Keep both original annotation files unchanged.

A third adjudicator, distinct from author and raters, records disagreement,
uncertainty and resolution before any model outputs. Bind each full case,
definition and final reference to annotation evidence using the existing
dataset adjudication contract. Report raw and chance-corrected agreement by
field, with denominators and missing judgments. Agent-panel review is
process-level independent annotation, not human task-owner validation. Local
validator acceptance does not authenticate independence.

## Task boundaries

Primary tasks are category classification and candidate-equivalence ranking.
The four-way relation labels retain related and parent–child distinctions.
The retrieval projection is one for same_outcome_same_scope and zero for all
other relations. Four author-intended controls have no equivalent candidate;
independent adjudication may disagree. Such controls stay in the full cohort
and their own abstention denominator.

Completeness is an **auxiliary semantic task** whose rubric differs from
historical/P03 Repository Standards prompts. Do not directly score these
labels against those prompts. A cross-rubric comparison requires separately
reviewed alignment. Completeness does not require implementation to have
occurred. Category abstention is distinct from operational review or
publication policy.

## Qualification remains held

The authored manifest retains pending independent labels, missing task-owner
tolerances and native resource budgets, an unfrozen experimental configuration,
and an unmet independent-sample target. Maximum spend remains US$0. Source
preparation and annotation do not permit native execution, routine use, issue
mutation, publication or model promotion.

Nine reserved held-out families cannot support precise model selection,
calibration or rare-error claims. Approximately 385 independent held-out
binary units are needed for a worst-case 95% half-width near five percentage
points. That is a planning approximation, not paired-comparison power or an
approved error tolerance. Paraphrases and candidates do not increase n.

Select prompts on development, fit calibration on calibration, and freeze exact
models, runtimes, prompts, policy and scoring before final holdout use. Preserve
this authored snapshot when receiving labels or expanding the pilot; append
versions with provenance. This builder runs only construction and leakage
checks, never a model or benchmark scorer.

## Reproduce construction

From the repository root, using the existing offline environment:

```sh
PYTHONPATH=src .venv/bin/python catalog/datasets/maintenance-prompt-qualification-20261230/build_dataset.py --check
PYTHONPATH=src .venv/bin/python -m pytest tests/test_maintenance_prompt_dataset.py -q
```

The builder writes only a new output path without `--check`; it refuses to
overwrite an existing manifest. Changing this procedure changes its bound
manifest digest, while the frozen input and rubric identities remain intact.
