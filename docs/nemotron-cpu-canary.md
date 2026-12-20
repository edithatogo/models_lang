# Reviewed Nemotron BF16 CPU/offload canary

This is a separate, explicitly reviewed experimental condition for the exact
`nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16` revision
`23d5cfcfa6df559b92b1d4be81c7d980055f829e`. It prepares one bounded
four-request run on a free public standard GitHub runner. It does not qualify
the model or enable a consumer. The [US$0 policy](free-public-decision-runners.md)
continues to apply.

## Current gate — 20 December 2026

`training/decision_models/nemotron_cpu_canary.json` has
`full_checkpoint_execution_enabled: false` after the reviewed experiment reached
the declared native deadline. The complete four-request condition remains
incomplete; further trained execution is held for a separate review. Ordinary
CI exports the validated switch as a job output, so the disabled condition
skips native job allocation on ready events and manual dispatches as well as
ordinary pushes. All source/resource checks and the original limits remain.

The [frozen prerequisite evidence and extraction record](../conductor/tracks/local-model-qualification_20261108/evidence/nemotron-cpu-preparation-20261217/README.md)
binds the successful [tiny software run 49922400245](https://github.com/edithatogo/models_lang/actions/runs/49922400245):
eight ordered responses, 24/24 forward passes, twelve actual offload entries
and exits, and zero trained-checkpoint calls. All four resident/offload pairs
have maximum absolute error 0.0. The complete runtime lock derives from its
42 observed non-bootstrap wheels; no hash or package identity was inferred.

The corrected resource receipt from [run 49922492259](https://github.com/edithatogo/models_lang/actions/runs/49922492259),
after 17 probe tests passed, records 15,838,965,760 effective available memory
bytes and 91,099,389,952 free disk bytes with complete cgroup accounting.
Ordinary CI revalidates the exact bound evidence without installing runtime
packages or admitting execution. Re-enablement would still require the
explicit reviewed trigger below and fresh resource gates. These prerequisites
remain distinct from the trained-model observations below.

The first reviewed [run 50565325850](https://github.com/edithatogo/models_lang/actions/runs/50565325850)
stopped during construction of the tiny sharded-loader receipt: the payload
list was passed to a mapping-only digest helper. All twelve resident tiny
forwards succeeded; reload-phase calls and all four trained-model requests
remained unattempted. No trained asset download began and no resource limit
was reached. The [complete failed experiment](../conductor/tracks/local-model-qualification_20261108/evidence/nemotron-cpu-50565325850/README.md)
is preserved separately. The correction binds the ordered payload list inside
an explicit mapping; a new reviewed source and new experiment ID are required
before another bounded execution. The original run is never overwritten or
rerun.

## Actual trained-model result — run 50566021716

The corrected [public run](https://github.com/edithatogo/models_lang/actions/runs/50566021716)
at source `2a888dd378d02831dd3c0be27b7a35f9ddfef245` passed its separate
sharded tiny proof: eight ordered responses and 24/24 random-weight forwards,
with maximum absolute difference 0.0 in every resident/reload pair. It then
verified all seventeen trained-source assets and 309 BF16 tensors, loaded the
checkpoint with the declared CPU/disk map, and reached native inference.

| Frozen request | Actual outcome | Completed request latency |
| --- | --- | ---: |
| Duplicate invoice, original order | Valid native response | 84.793 seconds |
| Duplicate invoice, reversed order | Valid native response | 92.490 seconds |
| Service outage, original order | Valid native response | 91.490 seconds |
| Service outage, reversed order | Interrupted; no complete publisher response | Not available |

The supervisor stopped at `native_deadline_exhausted`: the unchanged
300-second native budget was exhausted. The worker recorded four request
attempts, eleven observed forward attempts and ten observed completions.
Interrupted counters are durable lower bounds, and the last active primitive's
terminal outcome is not observed. The raw `transport_unavailable` row label
is preserved: the shared recorder catches the supervisor's `InterruptedError`
as `OSError`. It does not establish a network failure.

Observed process-tree RSS peaked at 5,763,162,112 bytes during trained loading
and 3,150,880,768 bytes during native calls, below their respective limits.
Total worker elapsed time was 533.149500294 seconds. This was an elapsed-time
stop, not memory exhaustion. The [complete manifest-bound evidence](../conductor/tracks/local-model-qualification_20261108/evidence/nemotron-cpu-50566021716/README.md)
preserves all raw responses, the incomplete fourth row, source identities,
the successful software proof and the failed overall experiment status.

These observations demonstrate three functional native responses under the
tested free CPU/offload condition. They do not establish a complete canary,
latency distribution, accuracy, calibration or consumer admission. No limit
was increased, no response was fabricated or replayed, and no additional
trained experiment is launched by the receiving merge.

The ordinary public workflow runs stdlib guards and prints an offline plan.
The native job is excluded from opened, synchronize, reopened and push events.
It only permits an explicit same-repository `ready_for_review` event, or a
later manual dispatch from main. Both workflow and script reject run attempts
other than 1. Marking a draft ready is an execution decision after independent
review of the exact enabled source and its actual prerequisite receipts; the
draft must remain held until then. There is no automatic retry or paid fallback.

## Prerequisites and ordered execution

1. Freeze the actual successful PR26 receipt and the corrected PR25 resource
   receipt as new files, with their exact raw byte hashes. Keep the original
   observations unchanged. The gate revalidates all eight tiny observations,
   ordered request hashes, finite native outputs and resident/offload parity.
   A derived resource summary means known inventory/headroom, not proven model
   feasibility.
2. Derive a complete CPU wheel lock from the successful tiny receipt's actual
   pip observations and final installed versions, including every transitive
   distribution except bootstrap pip. The three direct versions are
   Torch 2.13.0+cpu, Transformers 5.25.0 and Accelerate 1.15.0. No Torch hash is
   invented. Installation uses exact public wheel URLs, hashes, no index,
   no dependency resolution, no cache, no retry, and then pip check.
3. Reserve the new run-ID-bound experiment directory, frozen bundle and all
   four planned native rows before starting the isolated worker. Existing
   destinations fail before another worker or callback can start.
4. Download only the thirteen pinned source/configuration/tokenizer/index
   assets, anonymously. Locally generate a tiny seeded model using the real
   vocabulary, native decision code and exact decision configuration. Preserve
   native FP32 rotary buffers. Save its BF16 weights into sharded safetensors
   and exercise the same meta/sharded loader used by the full condition.
   Compare four resident and four reloaded requests, with all three native
   primitives and both original/reversed orders. This is actual software
   forward execution on random weights: it records 24 forward attempts and
   successes if complete, and zero trained-checkpoint calls.
5. Only after that proof passes, fresh controller-aware capacity and explicit
   CPU preparation admission permit streaming the four trained shards. Check
   all seventeen complete files against both archived SHA256 and the publisher
   Git/LFS identities before loading.
6. Construct the exact model on meta, derive every expected tensor shape, and
   independently compare the complete safetensors/index key set, BF16 dtypes,
   shapes, contiguous payload ranges, shard assignment and byte totals.
   Accelerate's `strict=True` does not replace this check. The full manifest
   contains 309 tensors and 16,979,107,840 payload bytes.
7. Use `load_checkpoint_and_dispatch` with an explicit map, BF16,
   `offload_state_dict=True`, `strict=True` and
   `preload_module_classes=["Ministral3DecoderLayer"]`. Restore the pinned
   decision configuration and pass the local tokenizer explicitly. Validate
   every materialized CPU tensor and disk-offload tensor against its original
   payload hash. Confirm actual whole-block offload hooks and device/dtype
   states. Never call `model.to()` after dispatch.
8. Admit at most the four unchanged frozen requests and twelve own-question
   forward attempts, within the 300-second native deadline. Check the full
   prepared token count, capped at 512, before each request. Record native
   choice, noul and score distributions and provider confidence separately.
   Stop after a failed or invalid call; later rows remain in the denominator.

The historical ZeroGPU experiment, source/fixture/protocol hashes and consumer
pins are unchanged. This experiment does not reuse historical outputs.

## Memory and isolation

| Quantity | Bound or identity |
| --- | ---: |
| Embedding, output head and final norm on CPU | 2,147,491,840 trained tensor bytes |
| All 34 decoder blocks | Disk offload |
| One active decoder block | 436,224,000 bytes |
| Steady inference process-tree RSS cap | 6 GiB |
| Runtime reserve in tensor-budget arithmetic | 2 GiB |
| Largest original shard | 4,999,819,336 bytes |
| Separate loader RSS cap | 9,294,794,824 bytes |
| Minimum fresh effective available memory before loading | 11,442,278,472 bytes |
| Minimum available disk before each capacity gate | 50,000,000,000 bytes |
| Overall worker deadline | 2,400 seconds |

The loader cap derives from the largest shard plus materialized CPU weights and
a 2 GiB reserve. It is larger than the steady cap because shard loading can
create transient copies. The full resident BF16 checkpoint does not fit the
observed standard runner RAM. The offload route remains an experiment, not a
capacity guarantee.

A separate stdlib parent process samples total child-tree RSS every 0.25 seconds,
checks controller-aware remaining memory every second, and enforces elapsed
limits even if the child is blocked in a loader or native forward. Unknown
memory accounting stops work. Remaining effective memory below 512 MiB stops
work. The parent signals only its owned process group, then uses a bounded
grace period before a hard stop when necessary. Sampled peaks can miss
between-sample peaks; summed process RSS can count shared pages more than once.
The receipt labels both limitations.

The job uses fixed public `ubuntu-24.04`, read-only permissions, an immutable
checkout action, no stored Git credentials, no GPU, no service or listener,
no artifact upload and no automatic cancellation policy.

## Rotary buffers and software identity

The pinned Transformers native YaRN initializer keeps `inv_freq` and
`original_inv_freq` as nonpersistent CPU FP32 buffers. They are not BF16
checkpoint tensors. Scoped BF16 parameter construction with
`init_empty_weights(include_buffers=False)` preserves this distinction.
The loader checks both buffers' shapes, bytes, nonpersistent registration and
attention scaling against the native initializer before/after dispatch and
each request. This separate tiny sharded condition does not rewrite PR26's
earlier declared blanket-cast software condition.

The tiny model remains explicitly random and untrained. A software pass
establishes only that the tested small configuration can exercise the chosen
code path. It cannot establish full-model memory use, latency or accuracy.

## Identity and interruption receipts

The pinned publisher `system_one` returns `answers` and `usage`, without a
model echo. The serving adapter therefore preserves the entire unchanged
publisher object and its ordered JSON digest, and labels its separate
`model` field as derived from verified loaded assets. It never calls this a
publisher identity assertion. Raw usage counters, including nonzero output
counters, remain unmodified; a runtime counter alone does not prove generated
prose.

The CPU receipt records actual request/forward attempts and successes and the
four complete row states. It checkpoints atomically before and after calls and
prints bounded flushed observations to public logs. An interrupted active row
has an unknown terminal outcome. Counters in incomplete receipts are lower
bounds, not proof that nothing ran.

The shared native ledger retains its existing definition of
`inference_executed`: live mode with at least one structurally valid response.
Use the separate CPU receipt to interpret actual forward attempts, malformed
outputs and interruptions. No successful response is created by replaying a
callback after a stop. Earlier valid responses, raw publisher outputs and all
later errors remain linked to the frozen denominator.

The final native ledger is written to a unique staging file, flushed and fsynced, then published atomically with an exclusive hard link. Interrupted staging bytes remain intact; recovery uses a new staging file and never replaces an existing complete ledger. Once the complete ledger is published, the child also leaves its referenced CPU receipt unchanged after a later signal or error; supervision records the terminal failure separately.

The final manifest binds raw hashes for the bundle, CPU execution receipt,
software-loader proof, supervision receipt and native run. These are printed
to public logs without an artifact upload. Even a complete passing canary is
`unqualified`: it does not evaluate independent task accuracy, calibration,
clinical suitability or consumer admission.

## Offline inspection

```bash
PYTHONPATH=src python3 -m training.decision_models.nemotron_cpu_canary --mode plan
PYTHONPATH=src python3 -m unittest tests.test_cpu_admission training.tests.test_native_tensor_inventory training.tests.test_nemotron_cpu_canary training.tests.test_nemotron_cpu_supervisor -v
```

Publisher source:
[exact checkpoint](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16/tree/23d5cfcfa6df559b92b1d4be81c7d980055f829e).
Reviewed runtime source:
[Transformers 5.25.0](https://github.com/huggingface/transformers/tree/100a003cfc8854ef2d743c259304ae05d4b97b1e)
and [Accelerate 1.15.0](https://github.com/huggingface/accelerate/tree/6afc1e5ee217051fde702b23de2813344dc0fd33).
