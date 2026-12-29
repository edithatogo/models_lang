# Exact text DSpark sampled compatibility review

29 December 2026. **Source-bound unsupported condition; no sampled execution or
qualification admission.** This review concerns the exact LFM3-1.7B DSpark
Q4_0 text head, QAD-Q4_0 target and pinned llama.cpp revision identified in
[compatibility-review.json](compatibility-review.json). It preserves the
[frozen extension protocol](../../../../../training/decision_models/paired_decoder_extensions/protocol.json)
and all **64 planned pairs / 128 arm slots** for that sampled text comparison.

## Observed evidence

The corrected [load-only job](https://github.com/edithatogo/models_lang/actions/runs/52479507213/job/162350421953)
ran on received source `b48681cc317f4ddca27d4e9f962b1ed31d82066d`, attempt 1.
Its complete [DSpark startup log](dspark-server.log) reports the selected
`draft-dspark` implementation and effective `has_markov_context=false`, with
`sample_from_anchor=true`. This is a byte-exact copy of the original complete
1,944-byte diagnostic, SHA-256
`08ae1fda188a06a3ae62b82e162f953c6e78f92174c4a59afdf39b64d3503f78`.
Warnings and all other log content are preserved. The load receipt's SHA-256 is
`cc60e28d491e5664aa5d96420d703aa394c24aa9890a9061c27200c6062784c7`.

The effective runtime value is observed. The retained tokenizer manifest does
not establish whether the raw GGUF field was explicitly false or absent and
therefore assigned the source default. Raw-field presence remains unknown.
No sampled completion is supplied by this load run or by this review.

## Source interpretation

At runtime revision `08c00f2becc85024ef5cb4d705e402bf9a65b0a0`, the
[DSpark implementation](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/speculative.cpp#L1404-L1669)
requires the effective Markov-context flag for its probabilistic branch. That
branch supplies the draft distributions used by rejection verification. The
[server clears old distributions before drafting](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-context.cpp#L3889-L3926)
and [selects rejection verification only when the current distributions exist](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-context.cpp#L4936-L4958).
The observed false flag therefore prevents this exact head/runtime combination
from implementing the frozen probabilistic-draft/rejection condition.
Independent source review confirmed this interpretation.

This classification concerns the specified algorithm. It does not establish
that all DSpark generation, the separate greedy condition, or target sampling
is unsupported. Substituting the server's alternate verification path would
change the frozen sampled condition and is not accepted as its result.

## Denominators and remaining evidence

Retain all 64 pairs, including 64 baseline and 64 accelerated arm slots. There
are **zero sampled observations**. An unsupported accelerated arm carries no
invented timing, tokens or correctness; an unexecuted baseline remains
`not_attempted`. This review does not manufacture a native outcome ledger or
reduce the overall extension denominator of 288 pairs / 576 arm slots.

The distinct vision heads remain unverified. DFlash2's source-supported
probabilistic path still requires its own native verification, exact sampler
contract and full accounting. A different head, runtime or algorithm requires
fresh evidence. No task, device, fidelity or statistical equivalence admission
is created. The [current QS-04 record](../../qs04-devices-runtimes.md) tracks
the separate greedy attempt and remaining work.
