# Nemotron CPU experiment 50565325850

This failed experiment stopped during its tiny random sharded-loader software proof, before downloading trained weight shards or attempting trained-checkpoint inference. It remains **unqualified**, with no accuracy evaluation.

## Provenance and preservation

- Reviewed source: `da3d111e902042330c4a5a77a70222a52847751e`.
- Public run: <https://github.com/edithatogo/models_lang/actions/runs/50565325850>, attempt 1, triggered by the reviewed `ready_for_review` event.
- Runtime job: <https://github.com/edithatogo/models_lang/actions/runs/50565325850/job/156024944519>.
- Route: standard public GitHub-hosted `ubuntu-24.04`; maximum spend US$0.
- Checkpoint revision: `23d5cfcfa6df559b92b1d4be81c7d980055f829e`.

The five durable files listed in `experiment-manifest.json` were reconstructed from the final JSON objects printed in the completed job log, using the writer's original UTF-8, two-space indentation, non-ASCII preservation, and terminal newline. **All five reconstructed byte lengths and SHA256 hashes exactly match the final manifest.** The manifest was reconstructed from its own final printed JSON object. These are preserved first-experiment receipts; any later experiment belongs in a separate run-ID directory.

## Observed outcome

The exact locked CPU runtime installed successfully, and the offline guard job passed 70 tests. The random resident phase produced four responses through 12 successful software forwards. All four sharded-reload request rows remained `not_attempted`; the software proof is `incomplete`. Its preserved raw publisher objects and their recorded representations match and validate.

All four trained-checkpoint requests remained `not_attempted`: zero trained-shard downloads started, zero trained weight loads started, zero native request attempts, zero native forward attempts or successes, and zero native responses. The native run ledger preserves all four rows with `not_attempted_after_supervisor_stop`; this is the ledger's generic recovery label. The execution receipt records the precise unattempted states, and the supervisor's actual `stop_reason` is `null`.

The supervisor observed child exit code 1 after 7.7755524 seconds, a maximum sampled process-tree RSS of 652,460,032 bytes, and minimum observed available memory of 15,197,925,376 bytes. No resource or deadline stop was recorded. These measurements describe the incomplete software proof, not full-checkpoint feasibility.

## Grounded failure cause

The execution receipt records `ValueError: dictionary update sequence element #0 has length 3; 2 is required`. The log shows all three random checkpoint shards were written and checkpoint dispatch completed. In the reviewed source, `load_and_verify()` then passes `checked`, a list of three-key tensor dictionaries, to `digest()`. That helper calls mapping-only `canonical_bytes()`, whose `dict(metadata)` conversion raises the recorded error. A pure offline reproduction produced the identical exception. Wrapping that payload list in a mapping is the separately reviewed repair; it does not alter these failed-run receipts.

The failure retained the complete planned denominator:

| Native request | Execution-receipt state | Publisher response |
|---|---|---|
| `duplicate-invoice:original_order` | `not_attempted` | `null` |
| `duplicate-invoice:reversed_choice_order` | `not_attempted` | `null` |
| `service-outage:original_order` | `not_attempted` | `null` |
| `service-outage:reversed_choice_order` | `not_attempted` | `null` |
