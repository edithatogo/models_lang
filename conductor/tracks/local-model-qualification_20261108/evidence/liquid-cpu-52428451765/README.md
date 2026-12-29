# Liquid CPU canary 52428451765

The first owner-enabled canary **failed during GGUF metadata validation before
starting the model server**. It attempted zero of eight decision requests and
received zero of 100 planned answers. All eight request rows remain present.
Qualification is `unqualified`; semantic accuracy was not evaluated.

## Source and original artifact

- Received enablement: [#56](https://github.com/edithatogo/models_lang/pull/56),
  source `03e24ebfa47ded786a1fa8dfe860045ebe72a397`.
- [Run 52428451765](https://github.com/edithatogo/models_lang/actions/runs/52428451765),
  `workflow_dispatch`, attempt 1, `main`, created 29 December 2026 at
  11:51:35 am Brisbane (`2026-12-29T01:51:35Z`).
- [Native job 162181792301](https://github.com/edithatogo/models_lang/actions/runs/52428451765/job/162181792301).
  Offline guards passed; the native job failed; evidence upload succeeded.
- Standard public GitHub-hosted `ubuntu-24.04`; maximum spend US$0.
- Condition SHA-256:
  `3d499622a12d5811535db80bc58021125312505f716c343264e13745b72c7baa`.
- Frozen bundle SHA-256:
  `b3d8ba8beb04b36816e28149db73547d7e2c310d4d91ebae2a66c45a423412c4`.
- Original [artifact 18106595076](https://github.com/edithatogo/models_lang/actions/runs/52428451765/artifacts/18106595076),
  `liquid-cpu-evidence-52428451765-1.zip`, 14,364 bytes, SHA-256
  `98923c0c8888b4b22a86dbfa2cfbce148da239c681eea6156987b1383925ccea`.

All eight original artifact members are copied unchanged into this directory,
including the empty `worker.log` and original `manifest.json`. The ZIP digest
matches the GitHub artifact digest; every one of the seven manifest entries
matches its byte length and SHA-256. This README is a later interpretation and
is deliberately outside that original manifest. No weights, runtime binaries,
reconstructed answers or replacement receipts are included.

## Observed boundary

The model asset (1,049,617,728 bytes) and runtime archive (22,686,210 bytes)
matched their frozen digests. The archive's 61 extracted regular files were
recorded. The received worker verifies these bytes again before calling
`prompts.read_metadata(model)`.

The durable receipt records `failure_kind=PromptError`, `admission=null`,
`native_request_attempts=0` and server cleanup `not_started`. In the exact run
source, metadata reading occurs before the runtime version command, server
creation, tokenizer calls and native admission. No runtime version, running
model, complete tokenizer count, native response, model latency or model memory
fit was observed. The exception handler preserved the exception class but
discarded its fixed reason code. **The original receipt cannot identify which
metadata check failed.** A later diagnostic change must not reinterpret that
unknown as an observed template or architecture mismatch.

The controller observed the intended private network, contained worker,
6,442,450,944-byte cgroup memory limit, zero swap, and no OOM events. The
pre-exit snapshot and controller record agree on the worker identity and
27,774,976-byte observed cgroup peak. That peak describes metadata preparation,
not a loaded model. Cleanup was confirmed in 0.271 seconds; the owned cgroup
was empty or removed and the service became inactive. Supervision remains
`failed` with `worker_exit_or_evidence_failed` because the worker failed.

## Follow-through

The ordinary correction retains PromptError's static reason code and a bounded
metadata observation, while keeping every asset, template, tokenizer, source,
resource and request gate unchanged. It does not create a fallback renderer or
allow inference after rejected metadata. Any later manual run has a distinct
run ID and source receipt; these failed-run files remain immutable.

The eight-request/100-answer workload, model/runtime pins, 60-second request
and 480-second aggregate native limits, 120-second preparation limit, 660-second
total worker limit and US$0 condition are unchanged. Task quality, calibration,
reranker benefit, routine inference and consumer writer authority remain open.
