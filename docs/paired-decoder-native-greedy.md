# Frozen native greedy development canary

This condition implements the existing **32 pairs / 64 arm slots** for the
eight authored text cases, two repetitions and two draft methods. It is a
personal noncommercial synthetic development canary. It does not establish
independent task quality, sampled-distribution equivalence, vision support or
support on another device.

The [controller](../training/decision_models/paired_decoder_native_condition.py),
[condition](../training/decision_models/paired_decoder_native_condition.json) and
[workflow](../.github/workflows/paired-decoder-native-greedy.yml) are separate
from the historical held protocol. **Execution remains disabled.** The source
flag is false and the received load-readiness reference is absent. Offline
tests, a passing workflow plan or an available command do not enable inference.

## Prerequisites and execution boundary

Activation needs a separately received successful
[three-profile load observation](paired-decoder-load-only.md), bound by exact
receipt bytes, with all eight prompt witnesses matching across standard,
DFlash2 and DSpark. It also needs independent source/scientific review, a
separate reviewed source change binding that receipt and enabling execution,
and ordinary receiving checks. Preserve each failed earlier attempt.

Once those gates are complete, the workflow accepts only an explicit manual
first-attempt dispatch on received `edithatogo/models_lang` main. It selects
the standard public `ubuntu-24.04` runner and retains the existing US$0 bound.
It has no paid or larger-runner fallback, automatic retry, model cache or
artifact upload. PR and push jobs run offline checks only.

The condition reuses the exact runtime, target, drafters, licences, pinned
GGUF reader and reader wheels from the load condition. It rechecks their bytes
during the actual run. The original input fixtures, ordering, counterbalancing,
sampling settings, token-serialization rules and frozen protocol remain intact.

| Bound | Condition |
| --- | --- |
| CPU affinity | Four logical CPUs |
| Initial capacity | At least 12 GiB effective available memory and 4 GiB free disk |
| Overall wall time | 3,300 seconds, including preparation |
| Per-arm readiness / task / cleanup / rest | 45 / 90 / 10 / 2 seconds |
| Resource sampling | Every 0.25 seconds over the owned worker/server tree |
| Stop conditions | Observed RSS above 8 GiB, available memory below 2 GiB, or unavailable required resource evidence |
| JSON retention | At most 1 MiB per file and 4 MiB total exported JSON |

These are the received development bounds, not estimates of model memory fit
or a service-level guarantee. RSS observations are sampled; they are not a
kernel-measured true peak. Energy remains unknown. Frequency and temperature
snapshots are recorded only when the runner exposes numerical sensors.

## Tokenizer and native startup evidence

The raw target and draft tokenizer manifests must satisfy the existing exact
common-field relationship. The drafters additionally carry a mask-token field.
One further read-only process in the pinned reader environment decodes the
vocabulary count, mask ID and block-size metadata before any arm. Its 55-second
limit is also bounded by the overall deadline. The decoded record binds the
exact assets, raw field bytes, original metadata receipts, reader source and
reader wheels. It does not load a model or make a completion request.

Before accelerated completion, startup diagnostics must identify the exact
configured implementation, draft size, freshly decoded mask and block size.
The mask must be within the observed vocabulary. An unexplained draft-size
clamp fails the condition. A configured implementation is still not proof of
draft activity: positive native draft counters are required separately for the
accelerated fidelity endpoint.

The portable receipt's `target.chat_template_sha256` retains its original
meaning: the raw GGUF template's UTF-8 identity. Each actual properties response
separately retains the effective runtime template identity and its exact pinned
lexer projection. Neither digest substitutes for the other.

## Per-arm accounting

The entire durable 64-slot ledger is initialized before acquisition. Each arm
starts a fresh owned worker process group; its server is a direct child in that
group. The worker verifies the executable, readiness, CPU affinity, mapped
libraries and startup diagnostics before collecting the existing four-step
transaction: properties, chat-template rendering, tokenization and one
completion. It checks the prompt against the received load witness.

Successful HTTP response bytes are journaled before parsing. The completion
record keeps exact returned token IDs and stop type. The reported task latency
uses the existing transaction boundary; server startup is recorded separately.
The operating system's file cache is not cleared, so this is not a cold-storage
startup measurement.
The worker leaves its server alive after the transaction until the parent has
recorded final process-tree RSS and available memory, then shuts down and reaps
the server. A completed arm requires matching terminal evidence, readiness,
worker exit status zero, confirmed server/group cleanup and the fixed rest
interval. Failure stops further arms and retains every remaining planned slot.

The current transport collector retains successful HTTP bodies. Transport and
non-200 failures retain reasons and bounded diagnostics, rather than a complete
error-response body. Interrupted completion dispatch may therefore be unknown;
it is not converted into a claim of zero model execution.

## Retained evidence and interpretation

Finalization reconstructs the entire ledger after success or interruption.
Observed portable receipts are built from actual preparation, device,
process and transaction evidence. Replay checks the raw responses, launch
descriptor, prompt/tokenizer witnesses, mapped-library digest, terminal
acknowledgement and cleanup. Fixture receipt headers are not promoted into
observed provenance.

Each method needs all 16 planned pairs complete with equal returned token IDs,
matching stop types and positive activity in every accelerated arm for its
functional fidelity endpoint. Missing, failed, timed-out, cancelled,
unsupported and unattempted slots remain in the denominator. A complete local
result with incomplete or oversized retained evidence remains unknown.

The logs-only export preserves bounded complete and partial JSON with file
hashes, plus explicitly labelled diagnostic excerpts. The evidence manifest
distinguishes full local log-file hashes from the exported excerpts. Temporary
model/runtime assets must be removed and that cleanup recorded. These receipts
retain `admission: none` and do not create a task-qualified registry entry.

The [QS-04 plan](../conductor/tracks/qualification-system_20261229/qs04-devices-runtimes.md)
records actual review, receiving and execution results. Personal-device testing
remains the user's local follow-up under the
[device inventory instructions](device-inventory.md).
