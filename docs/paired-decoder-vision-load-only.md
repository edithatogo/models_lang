# Bounded vision load readiness

The vision load controller is a separate condition for the pinned LFM3-VL
target, projector, DFlash2 head and DSpark head. Its disabled source was received
in [PR #86](https://github.com/edithatogo/models_lang/pull/86) at
`8d3661f98bd821644538a2691ce97b222ee51e01`, tree
`8627ed07b462c9d9b9887df1752af7569f8430bd`. It reuses the existing acquisition
and load observer. The next native step is three-profile load readiness.

The separate [activation candidate](../conductor/tracks/qualification-system_20261229/evidence/native-vision-load-activation-20261229/activation.json)
binds that actual source/tree, its review and unchanged helpers. This change
enables the two execution switches and records that exact activation reference;
activation receiving and one explicit manual attempt-1 observation remain
separate. No vision load result is supplied by source or activation. Image
encoding, applied preprocessing and native image inference/replay remain held. The [QS-04 record](../conductor/tracks/qualification-system_20261229/qs04-devices-runtimes.md)
separates implementation, receiving and actual observations.

## Inspect the plan

This command reads source and retained identities without acquiring or running
a model:

```sh
PYTHONPATH=src python3 -B -m training.decision_models.paired_decoder_vision_load_condition plan
```

The plan retains all three load slots: `standard`, `dflash2` and `dspark`.
Each attempted slot must retain its original status, observed properties,
resource samples, mapped libraries, affinity, cleanup and rest result. An
earlier failure leaves subsequent slots explicitly unattempted. A load pass
does not imply draft activity or a valid image response.

## Exact assets and runtime

The [condition](../training/decision_models/paired_decoder_vision_load_condition.json)
pins all four files, revisions, sizes and SHA-256 values, for a total of
1,853,222,080 bytes. The existing runtime is pinned to
`08c00f2becc85024ef5cb4d705e402bf9a65b0a0`; its archive, server binary and reader
source bytes are verified by the shared acquisition condition.

| Role | Fixed file | Observed requirement |
| --- | --- | --- |
| Target | `LFM3-VL-2B-QAD-Q4_0.gguf` | Exact target metadata and tokenizer observations |
| Projector | `mmproj-LFM3-VL-2B-F16.gguf` | Exact projector bytes and actual CPU-only load |
| DFlash2 | `LFM3-VL-2B-DFlash2-Q4_0.gguf` | Exact head metadata and load result |
| DSpark | `LFM3-VL-2B-DSpark-Q4_0.gguf` | Exact head metadata and effective startup flag, including unknown values |

Target/projector licence bytes are pinned separately from the two drafter
licences. The recorded personal noncommercial synthetic-use scope is retained.
The earlier historical byte checks establish neither current possession nor
successful loading; each native observation verifies its own temporary files.

The launch includes the exact projector and disables projector offload. It
retains actual `/health` and `/props` responses, including modality support and
the runtime's media marker. It sends no image, tokenize, apply-template or
completion request. A text head's sampled compatibility finding cannot be
transferred to a vision head.

## Source receiving and manual execution

The disabled source and retained review are received in #86. The separate
activation candidate binds that actual commit and tree, the unchanged helper
and workflow bytes, and preserved condition digest
`27a76d9bcbc87652a63f3b70e786dc0cecff4c2a7a5478ed71121f1bbc5ea344`. The
receiver verifies local Git ancestry and permits only the reviewed source flag
and condition-digest literal changes in the controller. Activation and review
bytes must exist at the current source revision. These checks bind bytes and
assertions; independent review and GitHub receiving are checked separately.

The [vision load workflow](../.github/workflows/paired-decoder-vision-load-only.yml)
accepts only an explicit manual first attempt on received public `main`, with
the workflow revision matching the checkout. PR and push events run offline
guards. The native job uses the standard `ubuntu-24.04` runner, no paid fallback,
cache or artifact upload, and records removal of temporary assets. The owned
work directory must be new and inside that job's runner temporary directory.

| Bound | Value |
| --- | --- |
| Maximum spend | US$0 |
| CPU affinity / initial effective available memory | 4 logical CPUs / at least 12 GiB |
| Initial free disk | At least 4 GiB |
| Overall time / terminal reserve | 3,300 / 60 seconds |
| Readiness / task allowance / cleanup / rest | 45 / 90 / 10 / 2 seconds per profile |
| Observed process-tree RSS / minimum available memory | At most 8 GiB / at least 2 GiB |
| JSON file / aggregate | 1 MiB / 4 MiB |
| Exact diagnostic file / aggregate | 4 MiB / 16 MiB |

Unknown required resource observations stop the condition. These are finite
stop rules and sampled resource observations, not completion guarantees or
true peak-memory measurements. No automatic native retry is introduced.

## Receiving a result

Retain the original terminal receipt, plan, full three-slot summary, source
bindings, asset and runtime proofs, raw HTTP bodies, resource and cleanup
records, and exact bounded diagnostics. The job-log exporter records file
sizes, hashes and completeness flags. Missing or truncated required evidence
prevents complete receiving; a later successful cleanup cannot repair an
earlier failed required resource observation.

The receiving review must verify actual source identities and original bytes
without finalizing or rewriting saved outcomes. Preserve unknown values and
failed or unattempted profiles. Hardware inventory, load readiness, image
encoding, decoder fidelity and useful task quality remain separate findings.

The current sampled text gate is
[retired as shared helpers change](../conductor/tracks/qualification-system_20261229/evidence/native-sampled-retirement-20261229/README.md).
Its dispatched run keeps its original source and outcome. Personal-device
testing remains the user's local follow-up under the
[device inventory handoff](device-inventory.md#personal-device-handoff).
