# Consumer evaluation intake: D03

Package source version 0.5.0 introduced an offline intake interface alongside the
registry introduced in 0.4.0. It checks a declared consumer source, local report
bytes and frozen cohort structure, and returns `review_only`. It preserves the
existing consumer report and metrics without running its evaluator or a model.
Version 0.5.1 also accepts the explicitly reviewed collection-source profile.
Version 0.6.0 adds the exact bundle-preparation source used by the actual
collected replay, retaining both earlier profiles and their original reports.
The version change does not publish a package, upgrade consumers or admit a task
qualification. This work belongs to [QS-03, phase 2](../conductor/tracks/qualification-system_20261229/index.md#phase-2--consumer-evaluation-intake).

## Supported frozen profiles

| Profile | Required consumer source revision |
| --- | --- |
| `repository-standards-d03-native-v1` | `3008994c03eb57472baa63f842b61853dad8ae0f` |
| `repository-standards-d03-collection-v1` | `c2295df0a283dbf154e36bab336cd1f1f6686db5` |
| `repository-standards-d03-bundle-v1` | `f295b29315cc1763f73ed2d7b05212f6ed9cc52d` |

Each profile accepts only its paired revision. The
[compatible-source receipt](../conductor/tracks/qualification-system_20261229/evidence/d03-collector-compatibility-20261229/receipt.json)
records that the 25 frozen consumer Python modules, model-profile file and
licence are byte-identical at these sources. The second source adds the
[received collection interface](https://github.com/edithatogo/repository-standards/blob/c2295df0a283dbf154e36bab336cd1f1f6686db5/docs/systemone-issue-collection.md).
Both profiles preserve the same evaluator, raw report and scientific limits.
The third profile binds the later bundle source with the same evaluator bytes;
its [compatibility and derivation records](../conductor/tracks/qualification-system_20261229/evidence/d03-intake-20261229/)
retain the actual replay wrapper and all original import evidence separately.

| Binding | Value |
| --- | --- |
| Consumer | `edithatogo/repository-standards` |
| Evaluator | `scripts/systemone_issue_benchmark.py` |
| Fixture | `ab233f9d9ca6819c9509e9d4c2e66b1cb62059caef0b2d2a2501d1e160363456` |
| Full cohort | 14 authored cases: seven development, seven diagnostic |
| Residual workload | Ten native requests, five in each split; 111 planned answers |
| Controls | Four deterministic zero-request cases |
| Residual family labels | Seven declared strings; independent source units are unverified |
| Label origin | `author_constructed_not_independently_adjudicated` |

The [consumer source](https://github.com/edithatogo/repository-standards/blob/3008994c03eb57472baa63f842b61853dad8ae0f/scripts/systemone_issue_benchmark.py)
uses its existing paired-maintenance evaluator. Some controls reuse development
wording. Neither split names nor family counts establish an independent holdout.
The sole duplicate case has one candidate and no independently adjudicated
relevance labels. The producer's eight-request/100-answer Liquid functional
canary is a different workload and cannot fill this D03 response inventory.

## Run the check

After the lightweight [development setup](../CONTRIBUTING.md#development-and-validation),
run from a source checkout:

```sh
PYTHONPATH=src .venv/bin/python -m models_lang_decisions.consumer_evaluation \
  --root . --intake catalog/evaluations/repository-standards-d03-20261229.json
```

With the package installed, the equivalent command is:

```sh
consumer-evaluation-intake --root . \
  --intake catalog/evaluations/repository-standards-d03-20261229.json
```

Add `--summary` to omit the full `consumer_report` from console output. Both
forms perform the same validation. The original report stays unchanged; the full
form returns its decoded contents. The common offline checker uses summary mode.
Evidence is not bundled into the wheel: `--root` must identify a checkout/export
containing the referenced files. Relative `--intake` paths resolve under that root.

The [initial envelope](../catalog/evaluations/repository-standards-d03-20261229.json)
follows the [intake schema](../contracts/consumer-evaluation-intake.schema.json):

| Field | Meaning |
| --- | --- |
| `schema_version` | Envelope version, currently `1` |
| `profile` | Exact supported profile name |
| `consumer.repository`, `consumer.revision` | Expected repository and immutable source commit |
| `consumer.evaluator_path`, `consumer.evaluator_sha256` | Reviewed evaluator path and file identity |
| `report.path`, `report.sha256` | Local report location and expected original byte identity |

A different source, evaluator or fixture requires a separately reviewed profile. Merely
updating a declaration to match changed bytes does not validate their provenance
or scientific claims.

## Receive a collected replay

The received D03 collection CLI exports exact requests, imports saved files and
replays them through the existing evaluator. Its output is a wrapper containing
`evaluation` and separate collection/import receipts. Keep that original wrapper,
indexes, saved responses and execution receipts intact. The intake consumes only
the raw `evaluation` object; it does not validate or replace the collection
importer's file checks.

For a replay from the exact supported `c2295df…` source, deliberately export its
evaluation and use the collection profile. For example, in a directory containing
the original `collection-replay.json`, the following creates new files without
overwriting an earlier export:

```python
import hashlib
import json
from pathlib import Path
from models_lang_decisions.contract import as_object, decode_object

wrapper = Path("collection-replay.json")
original = wrapper.read_bytes()
evaluation = as_object(decode_object(original, 16 * 1024 * 1024)["evaluation"])
raw = (json.dumps(evaluation, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
report = Path("d03-evaluation.json")
with report.open("xb") as stream:
    stream.write(raw)

envelope = {
    "schema_version": 1,
    "profile": "repository-standards-d03-collection-v1",
    "consumer": {
        "repository": "edithatogo/repository-standards",
        "revision": "c2295df0a283dbf154e36bab336cd1f1f6686db5",
        "evaluator_path": "scripts/systemone_issue_benchmark.py",
        "evaluator_sha256": "69bde1ab1f31c53dbc3137f5925a890da5887dbfff7b8158a6268b03720ec13a",
    },
    "report": {"path": report.name, "sha256": hashlib.sha256(raw).hexdigest()},
}
extraction = {
    "original_wrapper": wrapper.name,
    "original_wrapper_sha256": hashlib.sha256(original).hexdigest(),
    "exported_report": envelope["report"],
    "provenance_verified": False,
}
for name, value in (("d03-intake.json", envelope), ("d03-extraction.json", extraction)):
    with Path(name).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
```

Then run `consumer-evaluation-intake --root . --intake d03-intake.json --summary`.
The extraction record binds the original wrapper and exported report for review;
the intake does not authenticate it. A report from any other source must not be
relabeled as either accepted revision.

## Receive the actual ten-response D03 replay

The separate envelope below receives the actual saved replay from producer
[52467004338](https://github.com/edithatogo/models_lang/actions/runs/52467004338)
and consumer replay
[52468582497](https://github.com/edithatogo/models_lang/actions/runs/52468582497):

```sh
consumer-evaluation-intake --root . \
  --intake catalog/evaluations/repository-standards-d03-received-20261229.json --summary
```

The new evidence directory preserves all 17 original replay-archive members
byte for byte, including the collector wrapper, imported response files,
indexes and execution binding. The extracted `evaluation.json` is a new derived
file, with its original wrapper and derivation identified in `derivation.json`.
The original empty readiness envelope remains unchanged and independently
checkable. Both envelopes run in the common offline and installed-package checks.

All ten residual responses and 111 answers were observed. The consumer reports
nine residual abstentions and one correct rejection: correctness is 1/10 in the
residual cohort and 5/14 including the four deterministic controls. These are
descriptive results on authored development/diagnostic cases. No independent
holdout uncertainty or task qualification follows. No case was eligible for
conditional reranking, and there are no D03 reranker observations or ranking
benefit in this report. The later prompt-panel wave is a distinct experiment.

## Meaning of a successful intake

Validation establishes agreement with the supported source declaration, report
byte identity and structural rules. It does not authenticate a model call,
independently recompute scientific truth or prove that saved responses came from
the declared checkpoint. Its result retains:

- `status: review_only`
- `execution_authorised: false`
- `qualification_admitted: false`
- `provenance_verified: false`

The checker validates exported identities, answer inventories and accounting.
Probability normalization, the advisory policy and task scoring remain the
consumer's responsibility; saved probability contents are not independently
revalidated by this interface. Its preserved metrics are assertions for review.

The original report's false flags for model execution by its evaluator,
independent-label verification, input provenance, holdout evaluation, reranker
benefit, promotion and write authority are preserved. Byte identity and
authenticated model provenance are different claims.

The initial [readiness evidence directory](../conductor/tracks/qualification-system_20261229/evidence/d03-readiness-20261229/)
contains an offline empty-response preparation report and source/request manifest,
not new model observations. Deterministic control outcomes can still appear:
the consumer's `native_cases: 4` denotes zero-request controls, not four model
responses. All ten residual model-response slots remain missing until actual
bound records are supplied.

## Preserve metric definitions

| Consumer output | Population or interpretation |
| --- | --- |
| Decision coverage and correctness | Declared frozen full cohort or residual subset, retaining missingness and abstention |
| False acceptance/rejection | Observed, non-abstaining cases in the relevant truth class |
| Question Brier | Observed questions with authored labels; unscaled multiclass squared-error sum, range 0–2 |
| Resource deltas | Paired cases with known measurements in both arms |
| `cost_usd_cents` | Reported USD cents; not authenticated spend |
| Reranker diagnostics | Eligible/observed rows, separately from not-applicable and decision-unobserved rows |

Zero denominators stay null. Missing measurements do not become zero, and zero
reranker observations are not a zero-error ranking result. The 111 planned
answers are neither the Brier denominator nor 111 independent cases.

The initial empty report retains the consumer's frozen-denominator bookkeeping:
residual correctness and coverage are `0/10`; full-cohort values are `4/14`,
solely from deterministic controls. These count documented outcomes among planned
cases and are not estimates of model accuracy. The missing model responses stay
missing, while unobserved Brier scores, token totals and resource measurements
remain null.

These consumer metrics remain outside the qualification registry. Its v2 ratio
unit is capped at one, so it cannot represent this Brier definition unchanged;
cost in USD cents also lacks a matching v2 unit. Intake never silently rescales,
clips or relabels metrics, invents confidence intervals, or chooses a universal
performance score.

## Remaining utility qualification

The Qwen scorer and collection interface in consumer PRs #750–#751 are received.
The acquisition diagnostics in #752, pinned-small-file retrieval repair in #753,
bundle preparation in #754 and terminal-transition correction in #755 were also
received. The original failed attempts, including
[52450747874](https://github.com/edithatogo/repository-standards/actions/runs/52450747874),
remain historical failures. The exact three-candidate Qwen canary subsequently
completed in [52462073969](https://github.com/edithatogo/repository-standards/actions/runs/52462073969)
and its compact functional evidence was received through models_lang #75.
That bounded functional result establishes neither ranking benefit nor D03
task qualification. The original Liquid eight-request/100-answer canary,
Qwen three-candidate canary, D03 ten-request/111-answer collection and later
prompt-panel development wave retain separate identities.

A future task qualification requires:

- Fresh independent adjudication and relevance labels, an audited grouping rule,
  and explicit development, calibration and locked-holdout membership.
- Prespecified task-owner acceptance criteria and error/resource budgets. Do not
  derive qualification thresholds from the small authored diagnostic.
- Actual paired observations under received native conditions, retaining every
  planned case and missing, invalid, refused or unavailable outcome.
- Retrieval recall, appropriate ranking outcomes, uncertainty and review burden,
  with denominators matched to the task.
- Exact source/asset/runtime bindings, applicable use rights and a review of
  limitations and fitness for the intended use.

Consumers retain task scoring and decisions. A later reviewed receipt may enter
the separate [qualification registry](qualification-registry.md); a successful
intake alone cannot create that receipt or authorise execution.
