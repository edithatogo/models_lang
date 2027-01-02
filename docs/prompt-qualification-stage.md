# Bounded prompt qualification development stage

Status: **implemented candidate; execution held**. This stage extends QS-03
with one separately named development condition,
`maintenance-prompt-stage-cpu-v1`. It does not admit a model, change the
qualification registry, or alter the historical D03 conditions or plans.

## Frozen comparison

The stage selects the 18 development families and their 36 issue presentations
from the immutable
[maintenance pilot](../catalog/datasets/maintenance-prompt-qualification-20261230/source/inputs.json).
Its input SHA-256 is
`b8706e06d9f573cf60af30e1c20428888cc63440993e72ca051467dc22a4b9e9`.
It reads each family's partition before inspecting issue text. It does not
select calibration or holdout issues, candidate sets, examples or reference
labels when compiling prompts. The independently declared AI adjudication
manifest is separately bound at SHA-256
`ddeb1a47b85a35b6286c264976bbb89294b4205c6f10c4630affeb3774d0f813`.
Evaluation selects only the matching development references and checks their
exact input text and family bindings.

| Arm | Registry condition | Prespecified change |
| --- | --- | --- |
| `p00` | P00 / historical | Historical eleven-question bundle with the new development issue state |
| `instructions` | P01 / instructions | Category task instruction only |
| `definitions` | P01 / definitions | Category definitions only |
| `combined` | P01 / combined | Both category changes; checks their joint behavior |

All four arms use the same issue ordering, current-issue-only structured state,
empty candidate list, category option order and eleven-question bundle. No
deterministic gate removes difficult or incomplete issues. Only the category
wording changes. This P00 comparator preserves historical question wording and
the native wire contract on **new inputs**; it is not an exact replay of the
historical ten-case D03 cohort. Historical artifacts remain unchanged.

The model is `LiquidAI/d1-2B-GGUF`, checkpoint
`4a181094d1b6addfaa3a0956f78e7ab2aa406a0c`, Q4_0, through the existing pinned
llama.cpp b11960 CPU assets and native `/v1/systemone` interface. Existing
native template, tokenizer, label tokens, process, dependencies, model bytes
and server arguments must pass their original checks. Native choice
probabilities and Liquid median score semantics are preserved; no generated
text is reinterpreted as a native probability.

The received consumer source must be pinned in both the module and all three
workflow checkouts. The current candidate pin is
`61739374c9e1ff8c5493fb5f4c3e940d99a755e8`, tree
`9ac7e1a36d879abbcfadfaf0abfc1ad584210d43`. Its candidate status is why
`EXECUTION_ENABLED` remains false. This is not a receiving receipt.

| Arm | Exact plan SHA-256 |
| --- | --- |
| `p00` | `71d204a45afebf40cb69f41baf27879d1dc466721dae50a31031108909d3ab61` |
| `instructions` | `8e1c04a32ba7e2134bed77608f6993d2154a063f729f1bb2baddb6f55244043c` |
| `definitions` | `23ff44977e572e216bd48c108a10c7ba48085b033adbfe030f2a0b4c1973cdd2` |
| `combined` | `e65bdd50444c2d2373a3bc68991b0e010fdad1369c172b045bd1c4de28bac541` |

## Execution and evidence boundary

The public Actions workflow is manual, default false, main-only, attempt one,
and restricted to the exact repository ID and workflow reference. It creates
four workers, at most two in parallel: 144 planned calls and 1,584 planned
native answers. It has no schedule and is separate from routine maintenance.
Every worker retains the existing 6 GiB cgroup limit, zero swap, three-CPU quota,
three CPU threads, private network, read-only assets, process containment,
120-second load limit, 60-second request limit, 480-second aggregate inference
limit, and bounded cleanup within the existing 660-second worker allowance.
Asset acquisition remains bounded at 180 seconds. There is no retry, paid
provider, new runtime dependency or automatic budget expansion.

The supervisor recognizes only four explicitly named `prompt-stage-*` work
reservations and dispatches the fixed `training.prompt_qualification_stage`
module. Invalid reserved names and wrong worker identities fail closed. Tests
retain byte hashes of all historical command forms; their dispatch and limits
are unchanged.

The new collector reuses the existing asset acquisition/verification, native
renderer, server verification, token accounting, timed collection and external
supervisor. Its fixed private HTTP reader saves every received bounded response
body to `response-NNN.bin` **before** decoding. A malformed response remains as
original bytes; HTTP error bodies are saved before rejection. Chunked reading
retains available prefixes and incomplete-read bytes on transport failure.
Content-length mismatches, interrupted reads and oversized bodies are marked
incomplete and rejected. Response files are reserved before the request, so an
existing file cannot trigger a duplicate call. Each response has a digest,
length, HTTP status and completeness fields. `plan.json` preserves every order-sensitive
request object whose exact `request_bytes()` digest is bound in the plan.
The receipt, tokenization, metadata, asset identities, supervision, logs and
top-level evidence manifest are uploaded together. Weights are excluded.
Before an arm contributes scores, its hashed inventory must include
`receipt.json`, `plan.json`, `supervision.json`, `tokenization.json`, `assets.json`,
`metadata.json` and `server.log`, together with the per-response bytes already
bound by the receipt. Optional hashed diagnostics remain permitted. The new
receiver reuses the existing Liquid token-admission validator with the exact
planned request/answer counts: envelope model/runtime/template identity,
typed tokenizer flags and label IDs, ordered per-question prompt/token-vector
digests, positive integer counts, complete-input sums and identical repeated
requests must agree. The renderer digest must match the unchanged native
renderer source. These declaration checks do not rerun tokenization or alter
original evidence, and they confer no model or operational admission.
Failures and unattempted cases remain in the original receipts. Artifacts have
seven-day retention, so protected receiving must preserve original archives
and run identities before expiry.

## Prespecified category-only analysis

The evaluator runs in a separate job after collection, using the same source
and run identity. It verifies each artifact manifest, plan, model/runtime,
response bytes, native contract, timing, token receipts and successful terminal
supervision before using an arm. Missing artifacts contribute 36 missing
observations. Unverified or terminally failed arms contribute 36 invalid
observations; their original data remain available for failure investigation.
This conservative whole-arm rule is fixed before collection.

Reported accuracy uses all 36 planned presentations, counting missing, invalid
and equal-maximum predictions as unsuccessful. A probability tie is unresolved;
the evaluator never chooses a label by option order. Confusion matrices retain
separate tie and unavailable columns. Per-category recall includes every
reference-supported case. Precision is undefined when no predictions exist;
macro precision reports how many defined, reference-supported categories it
averages. Balanced accuracy and macro F1 use categories with reference support,
with their explicit denominators. Categories absent from this partition remain
visible with zero support and undefined recall.

Brier score uses the multiclass 0–2 convention. Native probability rounding
may produce a sum error within the existing `1e-5` contract tolerance. A raw
Brier score above 2 within `tolerance² + 1e-12` is bounded at 2 **only for the
diagnostic score and paired comparison**. Raw per-case Brier, raw mean, excess
limit and clamp count remain explicit; native probabilities are unchanged.
Brier and log loss use only
validated distributions and disclose that smaller denominator. Log loss has a
prespecified numerical probability floor of `1e-12`; probabilities themselves
are not rescaled or calibrated. No missing probability is imputed.

Each challenger is compared with P00 on identical case/family IDs. Improvements
and regressions use complete valid pairs. The existing consumer
`paired_difference` helper provides correctness and Brier differences, full
cohort missing-result bounds, and descriptive 95% paired family percentile
intervals (2,000 bootstrap replicates, seed 20261229). Its numerical algorithm
is unchanged; this stage labels its own protocol as specified before collection.
Families are resampled as blocks, keeping paired arms and paraphrases together.
These intervals are complete-pair diagnostics, not verified population
inference, simultaneous intervals, or a model-selection admission test.

Actual input tokens, zero native output tokens, call latencies, process CPU
time and observed cgroup/process-tree memory peaks are reported only when
receipts supply them. The spending ceiling is zero; monetary billing is
unobserved rather than invented as measured cost. No completeness,
applicability, abstention-policy, ranking, calibration, threshold fit or holdout
evaluation is performed. Native completeness answers are preserved but are not
scored against incompatible auxiliary benchmark labels.

## Activation and receiving

Before native dispatch, the QS-03 receiving owner must bind a protected-received
consumer commit/tree, independently review the runtime extension and statistical
plan, and receive the exact producer tree and its CI. Then the separately
reviewed condition may enable `EXECUTION_ENABLED` on main. Changing source pins
must reproduce all plan hashes; semantic changes require a new condition and
new hashes. The user's existing authorization covers permitted execution; this
hold records unresolved source/review dependencies, not a new permission request.

Local verification uses inert construction and authored fixtures only:

```sh
PYTHONPATH=src .venv/bin/python -B -m unittest \
  training.tests.test_prompt_qualification_stage \
  training.tests.test_liquid_cpu_isolation \
  training.tests.test_d03_wave -v
```

The workflow adds exact-consumer compiler integration tests before enabling its
native jobs. Inventory success is not native execution. After an actual run,
archive the four original native artifacts and the paired report, record every
missing/failed denominator, and receive findings through the existing registry
and Conductor process. All operational, write, merge, policy-change, promotion
and task-qualification admission flags remain false.
