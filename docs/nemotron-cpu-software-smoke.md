# Nemotron CPU and disk-offload software smoke

This separate condition tests the pinned native implementation with a tiny,
seeded random model on a standard public GitHub Ubuntu 24.04 CPU runner.
Its evidence kind is `software_cpu_offload_smoke`. It cannot qualify the trained
8B checkpoint, produce model-accuracy evidence, or authorize a full-weight run.

The [workflow](../.github/workflows/nemotron-cpu-smoke.yml) runs offline guards
on draft pull requests. Runtime installation and the tiny forward passes remain
skipped until the reviewed PR is marked ready; the same bounded job is also
available through manual dispatch after merge. Only the public standard runner
is permitted, with read-only permissions, no stored checkout credentials, no
cache or artifact upload, a 20-minute timeout, and a maximum spend of US$0.
The [central free-public policy](free-public-decision-runners.md) still applies.

## Observed result — 20 December 2026 reconciliation

The actual [public run 49922400245](https://github.com/edithatogo/models_lang/actions/runs/49922400245)
completed successfully on 17 December. Its eight ordered software responses
contain 24/24 forward passes, twelve CPU BF16 block entries and twelve meta
exits. All four resident/offload pairs have maximum absolute error 0.0.
No trained checkpoint weights were loaded and no trained-checkpoint call ran.
[PR #26](https://github.com/edithatogo/models_lang/pull/26) merged on 19 December.

The [frozen CI receipt and extraction record](../conductor/tracks/local-model-qualification_20261108/evidence/nemotron-cpu-preparation-20261217/README.md)
preserves the final JSON log line and binds every observed runtime archive.
Its 42 installed non-bootstrap distributions now supply the complete exact
wheel lock for the separately reviewed [full CPU/offload canary](nemotron-cpu-canary.md).
This retrospective lock does not change the original exploratory condition.

## Exact software condition

The [condition manifest](../training/decision_models/nemotron_cpu_smoke.json)
binds the original candidate, asset receipt, synthetic fixture and protocol
bytes without changing them. It permits exactly 12 source, configuration,
licence and tokenizer files (17,330,986 bytes) at NVIDIA revision
`23d5cfcfa6df559b92b1d4be81c7d980055f829e`. Each public metadata download has a
bounded size and verified SHA256 plus its recorded publisher Git/LFS identity.
All four trained safetensors shards and their index are excluded.

The three custom source files remain byte-exact. The script instantiates their
native `NemotronForDecision` class directly, with two layers, width 64, four
attention heads, two key/value heads and the original 131,072-token vocabulary.
It loads the original tokenizer, decision template, labels and decision config
locally. Every parameter is CPU BF16; SDPA and `state_sees_own_question` are
explicit. Original maximum-context metadata does not enlarge the smoke test:
each prepared question is limited to 512 tokens.

The new CPU condition uses Torch 2.13.0+cpu, Transformers 5.25.0 and Accelerate
1.15.0. Transformers' native decision APIs and Ministral3 source were checked
at its release commit `100a003cfc8854ef2d743c259304ae05d4b97b1e`.
The Transformers and Accelerate wheel URLs and SHA256 values are frozen.
Torch's CPU version and exact wheel filename are selected from the official
CPU-only index; its actual wheel SHA256 must be present in pip's installation
report. A preobserved Torch wheel hash is not claimed.

The three direct installed versions and the selected wheel identities are
checked before constructing the tiny model. Every resolved install archive
and installed package version is recorded; `pip check` must also pass.
Transitive packages are resolved by pip for this exploratory proof, so this is
not a fully locked runtime qualification. The archived CUDA requirements are
unchanged. Failures do not trigger retries or a paid fallback.

## What the test actually proves

The two existing synthetic cases, each in original and reversed choice order,
are evaluated once with resident tiny weights and once after forcing decoder
block 1 to disk with explicit `Ministral3DecoderLayer` whole-block preloading.
This makes eight software requests and 24 native forward
attempts, with no trained-checkpoint inference calls. Expected fixture answers
are not used for scoring; random weights have no accuracy claim.

The offload proof verifies the block is on the `meta` device when idle, that the
disk files contain the same BF16 bytes as the resident baseline, and that the
block actually enters each forward on CPU with those exact weights and returns
to `meta` afterwards. The embedding and output head stay on CPU. Corresponding
resident/offloaded responses must agree within the declared absolute/relative
tolerances. Original and reversed option orders are separate conditions; their
predictions are not required to match.

Raw publisher responses are retained without adding a trained-model echo.
Shared response validation uses a separately labelled synthetic toy identity
and preserves provider confidence separately from the probability vector.
Malformed, nonfinite or inconsistent outputs fail. A failure halts subsequent
software requests; remaining planned rows retain `not_attempted`.

## Receipt and limits

The output path is reserved exclusively and flushed before metadata downloads
or software callbacks. An existing receipt prevents execution; interruption
leaves an incomplete marker. The complete eight-row plan exists before execution.
Atomic, fsynced snapshots surround software calls and forward/offload observations;
concise flushed CI-log checkpoints retain counts and each raw response once.
An interrupted call stays `in_progress_unknown_if_interrupted`; counters are
checkpoint lower bounds and inference is unknown until a completed forward is
observed. Earlier successful observations remain explicit after interruption.
A completed JSON receipt is emitted to the CI log
with source hashes, synthetic weight digest, runtime versions, raw responses,
actual attempted/successful software forward counts and observed offload
transitions. It always records `trained_checkpoint_weights_loaded: false`,
`full_checkpoint_inference_attempts: 0`, `accuracy_evaluated: false` and
`qualification_status: unqualified`. Actual toy forward passes are explicitly
recorded as inference; they are not described as a no-execution preflight.

A successful tiny test establishes API/kernel/offload compatibility for this
small condition only. It does not establish the full checkpoint's loader
working set, peak memory, disk behaviour, latency, native model identity
envelope, or scientific task performance. Any larger experiment needs its own
reviewed CPU admission, resource bounds, runtime lock and complete attempt
ledger. Existing CUDA admission is unchanged and is never fabricated.
