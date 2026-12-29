# D03 empty-evidence readiness snapshot — 29 December 2026

This is an offline preparation record. The received consumer evaluator was
called with **zero saved decision responses and zero saved reranker responses**.
It retained all ten missing native decisions. No model was loaded or executed,
and no task-qualified registry record was created.

## Source and attribution

The cohort descriptors and generated report derive from
[`edithatogo/repository-standards` at `3008994c03eb57472baa63f842b61853dad8ae0f`](https://github.com/edithatogo/repository-standards/tree/3008994c03eb57472baa63f842b61853dad8ae0f),
under Apache-2.0. Its unchanged licence is preserved as
[`LICENSE.repository-standards`](LICENSE.repository-standards).
The consumer's received native contract package is
[`models_lang` at `195c374eb6cdc585dcfae538a4bd41f3bc308fe8`](https://github.com/edithatogo/models_lang/tree/195c374eb6cdc585dcfae538a4bd41f3bc308fe8),
version 0.2.0. The preparation used a temporary copy of that exact package,
not the new intake implementation.

[`source-manifest.json`](source-manifest.json) records exact source commits,
Git trees/blobs, file sizes and SHA-256 values. It is a static source inspection,
including function-local imports for future nonempty replay; its
`execution_performed: false` describes that inspection.
[`preparation-receipt.json`](preparation-receipt.json) separately records the
actual empty-evidence evaluator call and the 23 consumer modules imported.
Local file bytes were checked against the pinned Git objects. A Python audit
guard was configured to reject socket and subprocess entry points during
preparation; none was attempted.

## What was prepared

| Population | Count | Meaning |
| --- | ---: | --- |
| Authored cases | 14 | Seven development and seven diagnostic cases |
| Deterministic controls | 4 | No native request is planned for these cases |
| Native residual requests | 10 | Five development and five diagnostic cases |
| Planned native answers | 111 | Eleven questions per residual, plus one duplicate question |
| Declared residual family labels | 7 | Descriptive labels; independence is unverified |
| Supplied decision/reranker records | 0 / 0 | No native observations are present |
| Missing native decisions | 10 | Preserved in both paired arms |
| Eligible reranker cases | 0 | No observed decision made a case eligible |

[`request-inventory.json`](request-inventory.json) records the original case IDs,
family labels, split membership, authored labels, roles, expected question counts
and request/snapshot/policy/identity digests. It does not introduce new labels,
repartition the public cases, or claim an independent holdout. Only one frozen
case has a duplicate candidate, and it has only one candidate.

The Liquid identity is an **expected target declaration** from the existing
functional canary, with explicit `liquid_lfm3_median` semantics. Its runtime hash
identifies an expected runtime record; it does not show that this D03 workload
ran. The earlier eight-request/four-case Liquid functional result belongs to a
different fixture and contributes no responses to this report.

## Reproduction and intake

With the two repositories checked out at the commits above, put the consumer's
`scripts` directory and the received native package's `src` directory on the
Python module search path. No third-party Python dependency or model asset is
needed for the following preparation:

```python
import json
from systemone_issue_benchmark import evaluate_native

with open("request-inventory.json", encoding="utf-8") as stream:
    identity = json.load(stream)["declared_native_identity"]
report = evaluate_native({}, {}, identity=identity)
with open("consumer-report.json", "x", encoding="utf-8") as stream:
    json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
    stream.write("\n")
```

Run reproduction in a separate empty output directory. The recorded report's
SHA-256 is `adcd8daa13ca224f0801c322a8298eb4ebdc400891c011e86b2ca6cdef181423`.
The preparation receipt hashes the generated files and copied licence.

The new intake command checks this report without importing or executing any
consumer source. From the `models_lang` repository root:

```sh
PYTHONPATH=src python -m models_lang_decisions.consumer_evaluation \
  --root . \
  --intake catalog/evaluations/repository-standards-d03-20261229.json \
  --summary
```

A successful check means `review_only`. All execution, promotion, provenance,
independent-label and qualification claims remain false. Missing native data
are valid preparation evidence; they are not successful model outcomes.
The consumer's original metric populations and null values are retained,
including unscaled Brier values in 0–2 and resource units in USD cents.
Actual paired observations, independent labels, frozen source groups and
holdout, prespecified utility criteria and owner review remain prerequisites.
