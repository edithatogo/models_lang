# Liquid issue-triage canary preparation

This is a bounded C4 producer increment for the existing Repository Standards
F03/F06 issue-triage work. It prepares and replays the full consumer request
shape without downloading assets, starting a runtime or admitting inference.
The frozen preparation remains non-executing and unqualified. Existing CUDA and Nemotron CPU
conditions, historical results and the US$0/free-public policy remain separate.
The subsequent [Liquid CPU execution condition](liquid-cpu-canary.md) implements
a separately gated native path without changing this frozen preparation or its
protocol. Its separate execution condition records the owner's 29 December 2026
confirmation and permits explicit manual execution only after actual runtime admission.

## Why the native profile is explicit

The pinned llama.cpp LFM3 decision implementation reports a severity `score`
as the median rubric level. The existing shared contract expected the
probability-weighted mean. They can differ for a valid distribution. The
explicit `liquid_lfm3_median` profile validates the emitted median and preserves
it with the entire probability distribution and provider confidence. A derived
mean is recorded as `derived_expectation`; it does not replace the native score.

Source evidence is the [pinned decision implementation](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/tools/server/server-decision.cpp)
and [endpoint task assembly](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/tools/server/server-context.cpp).
The endpoint accepts mixed `choice`, `noul` and `score` questions. This Liquid
path evaluates them separately and aggregates their answers and input-token
usage. One HTTP request therefore does not establish one model evaluation or
the resource cost of the previous binary-question probe.

Package 0.2.0 introduces a version-2 request bundle and run ledger for explicit
response profiles. `model_alias` preserves the serving name independently of
the model repository and checkpoint. `score_semantics` is selected from the
frozen bundle, never from provider output. Replay checks the version and both
bindings again. Version-1 historical records and the expectation default retain
their previous behavior. Package 0.2.0 generic live recording rejects the new
profile before creating a transport or invoking a callback. Package 0.3.0 adds
only the exact, separately reviewed Liquid schema-3 CPU admission; arbitrary
optional profiles remain held.

## Frozen consumer workload

The [fixtures](../training/decision_models/liquid_issue_canary/fixtures.json)
were exported through `issue_triage_native.prepare()` at received Repository
Standards commit `3f7abd1236011d8e7ee66c5be79cb77c525055f9`
([PR #736](https://github.com/edithatogo/repository-standards/pull/736)). They
contain benign authored documentation cases, original synthetic snapshots,
exact requests, insertion-order-sensitive request hashes, snapshot and policy
hashes, declared model/runtime identity, and selected source-file hashes.
There are no model outputs or oracle labels in the frozen inputs.

| Case | Retrieved candidates | Questions per request |
| --- | ---: | ---: |
| `candidates_0` | 0 | 11 |
| `candidates_1` | 1 | 12 |
| `candidates_2` | 2 | 13 |
| `candidates_3` | 3 | 14 |

The [protocol](../training/decision_models/liquid_issue_canary/protocol.json)
repeats the four cases in reverse order for the second repetition: eight
prospective requests and 100 question answers. Every planned row remains in
the ledger, including missing or invalid saved responses. These are functional
interface/readout cases; they are not independently adjudicated task labels,
calibration data, a retrieval benchmark or a held-out issue-quality comparison.

To reproduce the export, check out the exact consumer commit, verify the
`source.files` digests, and call its `prepare(case["snapshot"],
identity=case["native_identity"])` for each case. Compare the request and every
exported digest, preserving question, option and state insertion order. The
snapshot digest uses the consumer's ASCII-escaped, sorted compact JSON; the
shared request digest uses its order-preserving wire bytes. Do not recursively
sort the exported request. Fixture and protocol hashes cover their saved bytes.

## Expected assets and runtime

| Item | Declared reference |
| --- | --- |
| Model | `LiquidAI/d1-2B-GGUF` |
| Checkpoint | `4a181094d1b6addfaa3a0956f78e7ab2aa406a0c` |
| Serving alias | `liquid-d1-q4-research` |
| Weight | `d1-2B-Q4_0.gguf`, 1,049,617,728 bytes |
| Runtime | llama.cpp `b11960`, source `8642541b255bfb5dc39cd351a178be09013a55d6` |
| Platform | Linux x86-64, Q4_0, CPU |

The protocol retains the existing model and archive SHA-256 pins. Its
`runtime_reference` is an expected runtime description, with
`actual_runtime_verified: false`. The consumer's `runtime_sha256` binds the
canonical description; the archive and model byte hashes remain separate
fields. Neither an alias nor this description attests a loaded model, actual
runtime binary, licence disposition, hardware or isolation.

## Prospective bounds

| Limit | Declared ceiling |
| --- | ---: |
| Serialized request / response | 64 KiB / 1 MiB |
| Complete expanded input tokens per HTTP request | 8,192 |
| Per-request / aggregate request time | 60 / 480 seconds |
| Load / cleanup / worker time | 120 / 20 / 660 seconds |
| CPU threads / GPU layers | 3 / 0 |
| Resident memory | 6 GiB |

These are planned ceilings, not measured fit. Complete input accounting must
include every rendered per-question prompt and its state, options and template;
it cannot use one question's count or a character-count estimate. Actual
tokenization and context fit remain unknown, and silent truncation is not
permitted. Replay does not measure model latency, memory or CPU resource use.
Native admission needs actual mounted asset/runtime identities, capacity and
isolation receipts, complete token counts, external deadline/RSS supervision,
cleanup evidence and a separate reviewed condition. No budget is expanded or
an execution flag enabled by this preparation.

## Offline commands

From this repository, with Python 3.11 or newer:

```sh
PYTHONPATH=src python training/decision_models/liquid_issue_canary.py preflight

PYTHONPATH=src python training/decision_models/liquid_issue_canary.py \
  replay --responses /tmp/liquid-saved-responses.json

PYTHONPATH=src python -m unittest training.tests.test_liquid_issue_canary -v
```

The wrapper emits JSON on stdout and offers no live mode. Replay input maps
the frozen bundle's case IDs to saved response objects; any synthetic responses
used in software tests remain test data, not model observations. The shared
recorder retains the raw response, normalized median and separately derived
expectation, complete request denominator and explicit non-live status.

## Remaining acceptance

Source review and passing offline CI establish this software path. They do not
close Liquid-specific CPU admission, native workload execution, rights and
resource qualification, independent issue labels, held-out calibration,
decision-versus-reranker benefit, consumer package-pin acceptance or routine
inference. The consumer's existing pin is not changed by this producer PR.
F03 issue mutation and publication remain separate authorities.
