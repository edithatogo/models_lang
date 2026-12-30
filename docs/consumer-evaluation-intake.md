# Consumer evaluation intake: D03

## Received development-wave observations

The existing `repository-standards-d03-prompt-wave-v1` interface preserves the
actual Actions wrappers from runs 52556989322 and 52557143264. A third catalogue
envelope now receives the completed replay
[52572931483](https://github.com/edithatogo/models_lang/actions/runs/52572931483)
of the complete native wave 52557266059. Its original wrapper, raw report,
import and intake receipts, analysis manifest and original ZIP remain unchanged
under `evidence/hosted-wave-intake-20261230/run-52572931483` in the existing track.
The catalogue envelope changes only the report's repository-relative location.

This canonical envelope comes from [Models Lang PR #92](https://github.com/edithatogo/models_lang/pull/92),
whose checked receiving remains an explicit dependency of the prompt tranche.
The [independently preserved prompt evidence](../conductor/tracks/qualification-system_20261229/prompt-receiving-20261230.md)
retains another byte-identical original wrapper and archive for verification.
The catalogue has one entry for this wave; preserved copies are not additional
observations or additional benchmark runs.

Fresh historical replay
[52736793503](https://github.com/edithatogo/models_lang/actions/runs/52736793503)
reproduces all 17 members of the original historical replay byte for byte.
Its separate [repeat envelope](../catalog/evaluations/repository-standards-d03-repeat-20261230.json)
records that reproduction with zero new native calls. Original historical
receipts, the prompt-wave result and their distinct denominators remain intact.

All 360 planned observations are retained: 20 base decisions, 20 rubric
decisions, 64 pair observations and 256 ranking observations. Each Qwen ranking
panel placed the relevant candidate first in all 12 authored positive families;
the lexical comparator did so in six. Four no-match families remain separate.
All eight conditional confirmation combinations have zero eligible families at
the frozen 0.95 threshold. These are development findings with exploratory
uncertainty, not independent task qualification or observed cascade benefit.

The common offline gate validates every catalogue intake. None grants task
qualification. Failure denominators, original insertion order and the
consumer's Brier 0–2 definition remain intact. The existing command is:

```sh
consumer-evaluation-intake --root . \
  --intake catalog/evaluations/repository-standards-d03-wave-52572931483.json --summary
```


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

The additive `repository-standards-d03-prompt-wave-v1` profile binds the
protected receiving identity from Repository Standards PR #785. It does not change
the three accepted profiles above. Its implementation and receiving requirements are
described in [Saved-wave and pilot preparation](#saved-wave-and-pilot-preparation).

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

## Saved-wave and pilot preparation

The additive `repository-standards-d03-prompt-wave-v1` profile prepares intake of
the existing consumer's `issue_prompt_panel_evaluation.evaluate_wave` result.
The source-reviewed evaluator file has SHA-256
`7d3846430ab3050c64ce6bce7e937b8a94d6f5d4932714ef601eb5a44deca040`.
Its protected receiving commit is
`a9eed3f1590bfe5a2cfa764921a13e310c1ba869`, with Git tree
`1ad40762b231f25a52ed107e6358770a4d950918`. The same exact identity is bound
by `WAVE_CONSUMER`, the schema and the producer bridge's `EVALUATOR` mapping.
The reviewed candidate had 21 successful and five skipped applicable checks;
its received evaluator bytes are unchanged. This source binding permits
validation of an actual hosted report; it supplies no evaluation result.
There is no environment variable, command-line flag or self-declared receipt
that changes the accepted identity. A missing future pin still exits 2 with
`intake_consumer_evaluator_not_received`. Authored unit tests use test fixtures
inside the test process; they provide no execution or qualification evidence.

The envelope retains the same four top-level fields. For this profile,
`consumer` adds a required `tree` alongside `repository`, `revision`,
`evaluator_path` and `evaluator_sha256`. These identify the received evaluator.
The separate native compiler revision
`6df7e32428b66b90773524cce719e18b259fc566` remains in the original saved wave's
`source.consumer_revision`; it cannot substitute for the received evaluator pin.

Unlike the older raw-evaluation profiles, `report.path` for this profile points
to the **entire original consumer wrapper**. The returned `consumer_report`
preserves its raw `evaluation`, `saved_wave`, original `imports`, original
per-part `resources`, source identities and all diagnostic responses. The raw
file's SHA-256 is `report.sha256`. The wrapper's `input_sha256` instead binds the
saved wave's insertion-order JSON object using the existing `request_bytes`
contract. Those two digests serve different purposes. Sorting object keys,
rewriting requests, extracting only `evaluation`, or replacing import receipts
breaks the new profile's bindings.
The CLI preserves decoded object order for this profile, including nested
question and option maps. Older profiles retain their existing sorted JSON
serialization. Pretty-printed console output is still distinct from the
original file bytes bound by `report.sha256`.

The original D03 cohort and the multi-candidate pilot retain separate counts:

| Population | Fixed accounting |
| --- | --- |
| Original D03 full cohort | 14 authored cases, including four deterministic controls |
| Each complete prompt panel P00–P03 | Ten residual requests and 111 planned answers |
| Saved base and rubric parts | Twenty requests each, covering two panels per part |
| Separate pilot | 16 families, four supplied candidates per family, 64 candidate pairs |
| Pilot ranking quality | Twelve proposed positive families; incomplete families remain missing |
| Pilot no-match controls | Four families retained for abstention and false-suggestion accounting |
| R00–R03 score inventory | 256 planned scores; a family needs all four candidates for a ranking |

The checker binds the frozen plan hashes, consumer component hashes and pilot
source/reference hashes. It checks both original input-status counts and
effective scoring counts. A failed, missing or invalid part contributes no
valid scored response, even when its original records contain diagnostic
values. The eight input statuses remain visible alongside the six effective
statuses; neither inventory is replaced with a success-only denominator.

All Brier values retain the consumer's **0–2 multiclass sum-of-squared-errors
definition**. No-match families have no positive-only ranking score. Unknown
outcomes retain missing counts and full-cohort bounds. The fixed 0.95
confirmation threshold and the distinction between research simulation and
operational cascade remain explicit. Comparative intervals remain exploratory,
specified after collection and limited to observed complete pairs; the checker
does not recalculate scores, bootstrap intervals, rank candidates or choose a
model. The consumer owns normalization, labels, policy evaluation and scoring.
Matching declarations and file bytes do not authenticate their provenance or
establish the semantic correctness of derived metrics.

Activation and receiving require the following concrete steps:

1. The consumer identity above is received and pinned consistently in
   `WAVE_CONSUMER`, the schema and the producer bridge's `EVALUATOR` mapping in
   `training/decision_models/d03_wave_replay.py`. Any later evaluator revision
   requires a new reviewed identity; it cannot be selected through a floating ref.
2. Run the reviewed saved-wave bridge and pinned consumer evaluator in GitHub
   Actions. Preserve original archives, members, import receipt,
   `saved-wave.json` and the full evaluator stdout. The bridge verifies
   acquisition and execution receipts; this intake does not replace it or
   repair a failed native run.
3. Receive those original files through ordinary review and add a four-field
   intake envelope pointing to the full wrapper's exact bytes. Keep the
   original import receipt and raw archives alongside it. The existing
   `consumer-evaluation-intake --root ... --intake ...` command then returns
   `review_only`, with all execution, provenance and qualification admission
   flags false. `--summary` only changes console output.

Neither these authored development labels nor the separately exposed D03
examples form an independent holdout. Original historical P00 results remain
separate unless a separately reviewed paired repeat analysis is supplied.
Task qualification, model execution permission and consumer deployment approval
remain absent after an otherwise valid intake. No actual saved native wave was
scored to prepare this profile.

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
