# Pinned native decision canaries — 16 December 2026

Three native Elephant requests completed on a free, task-owned ZeroGPU Space. A fourth dispatch was rejected by the anonymous ZeroGPU runs limit before the native handler ran. The operator stopped immediately. Nemotron loaded its verified checkpoint and returned preflight evidence, but no inference request was sent. Mammoth remains a prepared candidate. No paid compute was launched.

This is a functional canary using two synthetic support-ticket states and three native questions (`choice`, `noul`, ordinal `score`). It is not model qualification, held-out accuracy, calibration, a downstream consumer benchmark, or permission to change production defaults. All three candidates remain unqualified.

## Exact identities and observed execution

| Candidate | Immutable checkpoint | Observed outcome |
| --- | --- | --- |
| `baselabs/elephant-1` | `2e80345f1e41b2c1eaff8ae2538c0ac657210c44` | Three successful native responses from four transport dispatches; fourth quota rejection |
| `nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16` | `23d5cfcfa6df559b92b1d4be81c7d980055f829e` | Seventeen assets verified; custom model loaded; zero inference |
| `baselabs/mammoth-1` | `858aab610d4d124315ebf72d2f36c5e7341f758f` | Twelve selected asset identities recorded; no download, model load, or inference |

The Base Labs modifications use MIT terms, with Apache 2.0 base-model terms. Nemotron uses OpenMDW 1.1. Publisher license/notice files are part of the frozen asset inventories. These native decision runtimes are separate from chat-completions model allowlists.

The executed Elephant Space source was observed at `46b971742f4c622f361b5f0cdedffbecc0b885eb`; its boot ID was `745c3e5b-c072-4910-b750-b99a9ec3a0b6`. The loaded Nemotron Space source was observed at `4fccbec6cfa6eb96fee86f075b4e96c7a08a3504`; its boot ID was `57f1e274-f56b-44bf-85f1-a3783221d920`. Observed Hub HEAD alone does not prove loaded code: each app also checked the actual source-file bytes against `sources.lock.json`, verified all selected checkpoint assets, and asserted all 118 observed installed package versions before loading.

## Inputs, outputs, and runtime

The original protocol is preserved byte-for-byte in both candidate directories. It was frozen at `2026-12-16T12:25:27.862Z`, before inference, with SHA-256 `296e9a1231b82ec3d910f36efced34b6cd6e1d2197436fcf86e41494973324ca`. Reference labels remain outside the request. The order is outage, invoice query, outage repeat, invoice-query repeat.

| Call | Native outcome | Native milliseconds | Selected queue | Interruption `noul` | Expected impact 0–2 |
| --- | --- | ---: | --- | ---: | ---: |
| 01 | Response | 956.409 | `service_operations` | 0.999535 | 1.999919 |
| 02 | Response | 755.190 | `billing` | 0.001774 | 0.010409 |
| 03 | Response, outage repeated | 787.628 | `service_operations` | 0.999535 | 1.999919 |
| 04 | Scheduler quota rejection | — | — | — | — |

The measured GPU was `NVIDIA RTX PRO 6000 Blackwell Server Edition MIG 2g.48gb`, with 50,868,518,912 visible VRAM bytes. The maximum observed peak CUDA allocation was 20,294,564,864 bytes. The provider's `zero-a10g` catalog label is not the physical GPU identity. Timings are synchronized native-call measurements from this runtime; they do not establish performance across hardware or workloads.

Every qev response retains the empty raw `model` echo and `usage.output_tokens=3`. The checkpoint identity comes from the separate verified loader evidence. These native receipts are not fabricated shared-runner response ledgers. Native `confidence` is preserved separately from each option probability and is not established as probability of correctness. The repeated outage answer dictionaries match at returned precision; the invoice repeat is missing because of quota.

## Evidence layout and integrity

- `elephant/` and `nemotron/` preserve the exact deployed app, protocol, candidate configuration, source lock and requirements; Elephant also includes the reviewed qev runtime and its license.
- `evidence/elephant/call-01` through `call-04` preserve exact anonymous MCP arguments, raw HTTP/SSE bodies, timestamps and transport latency. Only calls 01–03 have native receipt files.
- `evidence/*/preflight-*` retain status, actual asset verification, installed environment and initial journal state. The post-quota server receipt result contains exactly three entries.
- `research/external-attempt-ledger.json` is halted and retains every dispatch. Do not resume this experiment or clear its ledger.
- `research/independent-consistency-review.json` records a separate read-only review of source/protocol/assets/environment identities and native output constraints. It involved no new inference.

The Space journal lives on ephemeral storage and only enforces its four-call count within one container lifetime. The external operator consumes a slot before dispatch, verifies the boot identity and prior receipts, and fails closed on an unknown result. It is the cross-boot stopping control. The GPU endpoint must never be used for cache checks or invalid requests; those paths would still allocate a GPU before the decorated handler rejects them.

The original temporary workspace reset after execution. Source files and complete responses were recovered from retained tool state and immutable Space sources without rerunning models. Recovery checked every source-file hash against the frozen locks and preserved protocol bytes. No weights, wheels, credentials, account permission records or private inputs are committed.

## Free-route and follow-up boundaries

**Current policy, 16 December 2026:** the user requires free public runners only. The paid A100 follow-up below is superseded and cancelled; no spending request remains and no paid job was launched. See [current policy](../../../../../docs/free-public-decision-runners.md). Historical execution, protocol, payload and response bytes remain preserved.

Anonymous MCP calls sent no Authorization or Cookie header. The fourth response said: `You have exceeded your ZeroGPU runs limit. Authenticate with a Hugging Face token for more quota - https://huggingface.co/settings/tokens`. The operator did not switch identity or use authenticated quota. Account or organization entitlements can affect paid overage, so an environment flag alone was not treated as proof of zero cost.

The separate A100 experiment under `jobs/` is superseded preparation. It contained four new frozen requests per model and never completed this interrupted ZeroGPU run. Its proposed US$5 budget was never approved; the current maximum spend and maximum jobs are both zero. No archived payload may be submitted under the free-public-only policy.

## Primary sources

- [Elephant model and pinned runtime assets](https://huggingface.co/baselabs/elephant-1/tree/2e80345f1e41b2c1eaff8ae2538c0ac657210c44)
- [Mammoth model and pinned runtime assets](https://huggingface.co/baselabs/mammoth-1/tree/858aab610d4d124315ebf72d2f36c5e7341f758f)
- [Nemotron BF16 model and reviewed custom code](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16/tree/23d5cfcfa6df559b92b1d4be81c7d980055f829e)
- [Publisher OneJev runtime](https://github.com/OmniJev/OneJev/tree/81ce62f1597c91e46767d4d02d6ac2e18534fe94)
- [Reviewed Elephant Space adaptation](https://huggingface.co/spaces/hugging-apps/elephant-1/tree/a3e3a05f626e3bc2652a68c338ff8e1a40e18c68)
- [Executed Elephant Space source](https://huggingface.co/spaces/edithatogo/pinned-native-elephant-canary-20261216/tree/46b971742f4c622f361b5f0cdedffbecc0b885eb)
- [Loaded Nemotron Space source](https://huggingface.co/spaces/edithatogo/pinned-native-nemotron-canary-20261216/tree/4fccbec6cfa6eb96fee86f075b4e96c7a08a3504)
- [ZeroGPU quota and model-loading documentation](https://huggingface.co/docs/hub/spaces-zerogpu)
- [Space ephemeral-storage documentation](https://huggingface.co/docs/hub/spaces-storage)
- [Hugging Face Jobs documentation](https://huggingface.co/docs/hub/jobs)

## Closure after evidence preservation

Both task-owned Spaces were updated to a sealed app with no GPU decorator, model download or native execution path. The ZeroGPU platform rejects such an app with `No @spaces.GPU function detected during startup`; both now report `RUNTIME_ERROR` and advertise no tools. They are not platform-paused, and the intended read-only archive is not serving. The source updates are reversible and preserve the executed commits; complete evidence remains in Git. Exact sealed commits and the observed limitation are recorded in [research/space-closure.json](research/space-closure.json). No new GPU endpoint or paid hardware was added to work around this restriction.
