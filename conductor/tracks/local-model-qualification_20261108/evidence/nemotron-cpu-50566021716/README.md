# Nemotron CPU experiment 50566021716

The corrected experiment verified and loaded the trained checkpoint, then obtained **3 structurally valid native responses from 4 planned requests** before the reviewed 300-second native deadline interrupted the fourth request. The experiment is `failed`, qualification remains `unqualified`, and `accuracy_evaluated` is `false`.

## Provenance and exact preservation

- Reviewed source: `2a888dd378d02831dd3c0be27b7a35f9ddfef245`.
- Public run: <https://github.com/edithatogo/models_lang/actions/runs/50566021716>, attempt 1, from its separately reviewed `ready_for_review` event.
- Runtime job: <https://github.com/edithatogo/models_lang/actions/runs/50566021716/job/156027051530>.
- Route: standard public GitHub-hosted `ubuntu-24.04`; maximum spend US$0.
- Trained checkpoint: `nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16` at `23d5cfcfa6df559b92b1d4be81c7d980055f829e`.

The five durable files listed in `experiment-manifest.json` were reconstructed from their final printed JSON objects with the writer's original UTF-8, two-space indentation, non-ASCII preservation, and terminal newline. All five byte lengths and SHA256 hashes matched the final manifest before these files were materialized. The manifest was reconstructed from its own final printed object. The earlier experiment remains separately preserved in `../nemotron-cpu-50565325850/`.

## Software proof and trained loading

The offline guard job passed 71 tests, and the exact 42-wheel CPU runtime installed successfully. The random sharded-loader proof passed with 8 responses and 24 successful forwards from 24 attempts; all four resident/reload parity comparisons had zero maximum absolute error.

The run acquired and verified all 17 frozen files: 13 metadata/source/tokenizer files and 4 trained shards. It verified 309 trained BF16 tensors totaling 16,979,107,840 tensor bytes, including exact key/shape/dtype and payload identities. Embedding, head, and normalization parameters were resident on CPU, all 34 decoder blocks used disk offload, and the native rotary buffers retained their checked FP32 identities. This identity derives from the verified loaded assets; the publisher did not echo a model identifier.

## Actual native rows

| Request | Recorded result | Native call latency |
|---|---|---:|
| `duplicate-invoice:original_order` | Structurally valid response | 84.793 s |
| `duplicate-invoice:reversed_choice_order` | Structurally valid response | 92.490 s |
| `service-outage:original_order` | Structurally valid response | 91.490 s |
| `service-outage:reversed_choice_order` | Attempted; no publisher response before interruption | Unavailable |

The complete four-row denominator is retained. There were 4 request attempts, 11 observed forward attempts, and 10 observed successful forwards. Every decoder block recorded 10 CPU entries and 10 meta exits. These counters are durable observed lower bounds after interruption; the last active primitive has no recorded completion. The fourth row's stored `transport_unavailable` error is the recorder's generic label for `OSError`, which also catches the supervisor's `InterruptedError`. It is not evidence of a network failure. The supervisor explicitly records `native_deadline_exhausted`.

The three completed publisher responses are preserved unchanged, separately from the serving identity and normalized envelopes. No fourth answer is reconstructed or inferred.

## Supervisor and resource observations

The worker exited with code 1 after 533.149500294 seconds overall. The enforced native-call deadline was 300 seconds; the overall worker allowance remained 2,400 seconds. Maximum observed process-tree RSS was 5,763,162,112 bytes during trained loading and 3,150,880,768 bytes during native calls. Minimum observed effective available memory was 12,468,404,224 bytes. No resource-limit stop was recorded. These are sampled observations under this exact public CPU condition; the recorded stop was the native elapsed-time bound.
