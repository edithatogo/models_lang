# Liquid metadata diagnostic run 52429364527

The second manual preparation attempt **failed at the tokenizer merge-array
count check**, before model/server startup. It attempted zero of eight native
requests and received zero of 100 planned answers. All rows remain in the
failed, unqualified ledger. No model accuracy or runtime fit was measured.

## Provenance and preservation

- Received source: `f45c108f4d11b75daabd244ed5cca2e10c70c6f9`,
  [diagnostics PR #57](https://github.com/edithatogo/models_lang/pull/57).
- [Run 52429364527](https://github.com/edithatogo/models_lang/actions/runs/52429364527),
  `workflow_dispatch`, attempt 1, `main`, created 29 December 2026 at
  11:58:39 am Brisbane (`2026-12-29T01:58:39Z`).
- [Native job 162184828096](https://github.com/edithatogo/models_lang/actions/runs/52429364527/job/162184828096).
  Offline guards succeeded; native preparation failed; evidence upload succeeded.
- [Original artifact 18106296752](https://github.com/edithatogo/models_lang/actions/runs/52429364527/artifacts/18106296752):
  15,363-byte ZIP, SHA-256
  `59d4590c9f29c45ed689613f89757c8c616bbe96442c5f78bc2411ea9d13b65e`.

All nine original members are copied unchanged. The ZIP digest and every one
of the eight original manifest entries were independently verified. This README
is a later interpretation outside the original manifest. The first attempt
remains separately preserved in `../liquid-cpu-52428451765/`.

## Exact observed rejection

`receipt.json` records `gguf_array_limit` at `metadata_validation`.
`metadata.json` places the rejection at `tokenizer.ggml.merges`, after 35
metadata keys and 2,685,449 consumed prefix bytes. The executed reader raises
this error when an array declares more than 262,144 items. This attempt did
not record its exact declared count or element type.

Captured values are `lfm3`, `lfm3-d1`, non-causal attention, `gpt2` tokenizer
and `lfm2` pre-tokenizer. Token and token-type arrays each contain 128,000
entries. Those values match the expected profile, but full metadata validation
did not complete. The named template was **not reached**, not proven absent.
`metadata_read_complete` and `metadata_admitted` are both false.

Frozen model/runtime bytes and actual service controls were verified. There
was no version command, server startup, tokenizer measurement, runtime
admission or native request. Cleanup confirmed an inactive service and empty
or removed owned cgroup, without errors or forced kill. Memory limits remained
6 GiB and zero swap, with no OOM events. The 27,877,376-byte cgroup peak,
1.337-second supervision and 0.275-second cleanup describe preparation only.

## Targeted correction

The reader applied one array-count ceiling to vocabulary entries and the
separately stored BPE merge table. The correction stream-consumes only the
named, non-retained `tokenizer.ggml.merges` string array. Before iteration its
count must fit the remaining metadata bytes divided by the eight-byte string
length prefix. Every item still passes through the existing 256 KiB string
and 32 MiB total metadata bounds, truncation checks and digest. Declared and
consumed merge counts are recorded; merge strings are not retained.

The 262,144-item ceiling remains for vocabulary and other arrays. Exact model,
template, tokenizer, source, workload and runtime checks remain mandatory. No
request/token/time/memory/spending budget or workflow default changes. This
repair lets the reader reach later checks; it does not establish that complete
metadata validation, model loading, tokenization or the native canary will pass.
