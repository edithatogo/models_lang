# Liquid runtime argument receipt 52430215977

The third manual canary passed complete metadata validation and verified the
pinned runtime version, then failed during server argument parsing. It
attempted zero of eight native requests and received zero of 100 planned
answers. Runtime fit, tokenization and model accuracy remain unmeasured.

## Provenance and preservation

- Received source: `b353f2e5dd4a550b6fa5641f49e242a0804da3ec`,
  [merge-table reader PR #58](https://github.com/edithatogo/models_lang/pull/58).
- [Run 52430215977](https://github.com/edithatogo/models_lang/actions/runs/52430215977),
  `workflow_dispatch`, attempt 1, `main`, created 29 December 2026 at
  12:04:50 pm Brisbane (`2026-12-29T02:04:50Z`). It subsequently left the queue;
  native execution completed at approximately 12:26:15 pm Brisbane.
- [Native job 162196937742](https://github.com/edithatogo/models_lang/actions/runs/52430215977/job/162196937742).
  Offline guards succeeded; native preparation failed; evidence upload succeeded.
- [Original artifact 18108256416](https://github.com/edithatogo/models_lang/actions/runs/52430215977/artifacts/18108256416):
  16,393-byte ZIP, SHA-256
  `91fbbae10b71dc5554a1d02a6da0e66933e0e67ba700bde0344bbe681073e0d5`.

All ten original members are copied unchanged. The ZIP and all nine manifest
entries were verified independently. This README is a later interpretation
outside the original manifest. Both earlier failed attempts remain preserved.

## Observations

Metadata validation completed and admitted all 45 keys after 8,231,949 prefix
bytes. The merge table declared and consumed 293,320 strings; the exact named
1,380-byte template matched its required SHA-256. The runtime version reported
build 11960 and commit `8642541b2`.

`receipt.json` records `liquid_server_exited_during_load` at `loading`, with
server return code 1. The complete 35-byte `server.log` states
`error: invalid argument: --no-mmap`. Model loading did not complete; no
tokenizer call, runtime admission or native decision request occurred. This
is an argument compatibility failure, not evidence of inadequate memory.

The server group and listener were absent at cleanup, and controller cleanup
confirmed the owned cgroup empty or removed and service inactive. No OOM or
forced kill was recorded. The 34,689,024-byte cgroup peak and separately sampled
38,432,768-byte RSS describe preparation only; they do not establish model fit.
The original 6 GiB memory limit, zero swap and private network were verified.

## Narrow correction

At the exact pinned source, [the argument parser](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/common/arg.cpp#L2702-L2720)
accepts `--load-mode none`, which selects `LLAMA_LOAD_MODE_NONE`.
[The loader](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/src/llama-model-loader.cpp#L550-L565)
enables memory mapping only for the auto, mmap and mmap-with-lock modes. The
replacement preserves ordinary allocated loading without memory mapping.

The central argument tuple and its derived digest are shared by the worker
and admission validator. Replace only the unsupported spelling, retaining
exact argument binding and rejecting auto/mmap fallback or historical argv.
No model/runtime pin, condition, workload, resource ceiling, isolation control,
score semantics or workflow default changes. Subsequent native evidence must
come from a distinct authorized first-attempt run of reviewed received source.
