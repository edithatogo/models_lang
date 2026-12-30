# Held greedy image-text source

This source reconstructs a held native collector from the received contracts.
It does not recover the earlier unpublished source or its reviews. The eight
original PNG fixtures, four contrast groups, 32 pairs and 64 arm slots remain
unchanged. Both execution switches are false and the activation reference is
null. Source reconstruction, offline validation and an observed model run are
separate evidence classes.

The [native controller](../training/decision_models/paired_decoder_vision_native_condition.py)
implements fresh verified acquisition and metadata reading, serial owned
processes, five-step transactions, image-encoding witnesses, terminal resource
acknowledgement, cleanup/rest, complete slot accounting and bounded original
evidence export. The [workflow](../.github/workflows/paired-decoder-vision-greedy.yml)
checks the candidate offline. Its native job remains conditional on separate
received source activation and an explicit first-attempt public `main`
dispatch. This source change performs no native inference or dispatch.

## Prepared transaction and offline checks

The [source](../training/decision_models/paired_decoder_vision_greedy.py) reuses
the vision asset/licence identities, inert projector launch preparation,
strict native response scoring and bounded loopback transport. It constructs
only the fixed image/text requests, without including reference answers.
The saved transcript retains all original response bodies and canonical
requests in five ordered steps:

1. `/props`: the target template, context, modality and process media marker.
2. `/apply-template`: the actual image/text chat request.
3. `/tokenize`: a text-only diagnostic of the normalized rendered prompt.
4. `/chat/completions/input_tokens`: the complete image/text context count.
5. `/completion`: the normalized prompt with the original PNG bytes.

The pinned runtime's
[template route](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-context.cpp)
uses a fresh media marker for each request. The adapter replaces exactly one
32-character marker with the separately pinned process marker, retaining both
the raw response and explicit normalization witness. It rejects missing,
duplicate or unexpected marker shapes. The image bytes and normalized prompt
are compared across corresponding arms.

The same source implements the full-context count using image placeholders.
The separate
[structured completion route](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-common.cpp)
accepts the rendered prompt and original image bytes. Full count plus the
128-token output allowance must fit the unchanged 2,048-token context before
completion is requested. The completed response must independently report
that same evaluated-token count and no truncation. The text-only tokenizer
count is never substituted for the multimodal count. Subtracting the two is
not an image-token measurement. The transaction witness leaves image tokens
unknown; only the separately retained actual encoder diagnostic can fill that
field.

```sh
PYTHONPATH=src python3 -B -m training.decision_models.paired_decoder_vision_greedy \
  plan --output /tmp/vision-greedy-plan.json
PYTHONPATH=src python3 -B -m training.decision_models.paired_decoder_vision_greedy \
  validate /tmp/vision-greedy-plan.json
PYTHONPATH=src python3 -B -m training.decision_models.paired_decoder_vision_native_condition plan
PYTHONPATH=src python3 -B -m unittest \
  training.tests.test_paired_decoder_vision_greedy \
  training.tests.test_paired_decoder_vision_runtime \
  training.tests.test_paired_decoder_vision_native \
  training.tests.test_paired_decoder_vision_admission -v
```

The planner refuses to overwrite an existing output file. The validator
compares the entire supplied plan with the source-bound current plan. These
commands perform no model download or execution. Tests use explicitly authored
responses and an owned inert loopback HTTP service.

Offline replay preserves raw bytes, checks every request and response binding,
and retains the existing exact JSON key/value/type scoring. Its summary
requires all 64 slots, keeps incomplete statuses and unknown outcomes, and
reports greedy token agreement separately from correctness. Each visual
contrast requires both different images to be completed and correct; missing
outcomes remain unknown. The two existing portable receipt schemas retain
per-arm prompt/decode/whole-task timing, token counts, draft counts, status,
correctness, output-token identity and observed process-tree memory. The
authored references are development fixtures. An independent review of the
actual eight PNGs and their references must be retained before activation.

## Actual image-processing evidence

The [image witness parser](../training/decision_models/paired_decoder_vision_runtime.py)
follows the exact runtime revision
`08c00f2becc85024ef5cb4d705e402bf9a65b0a0`. The
[image preprocessor](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/mtmd/mtmd-image.cpp),
[projector metadata loader](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/mtmd/mtmd-model.cpp)
and [encoder](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/mtmd/mtmd-subcontext.cpp)
are bound by their Git blob identities in the source plan.

Immediately before the single completion, the worker saves the original
server-log offset and prefix hash. After the server is reaped, a completed arm
requires exactly one ordered batch-encoding line, actual copied image
dimensions and successful output embedding shape in the subsequent bytes.
The shape log occurs after successful graph computation in the pinned source.
The parser also checks the runtime's effective pixel limits, any microbatch
cap, patch/merge geometry and the exact observed projector metadata. Missing,
duplicated, failed or inconsistent encoder diagnostics prevent completion.

The launch explicitly selects debug verbosity, plain logs and no logger
prefix or timestamps using the pinned
[argument contract](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/arg.cpp).
This keeps the required encoder lines inspectable without interpreting a
placeholder count as encoding. Original logs remain byte-for-byte evidence;
they are never rewritten into normalized logs.

The already received projector metadata records patch size 16, merge 2,
bicubic resize, minimum 65,536 pixels, maximum 16,777,216 pixels and RGB
mean/std `[0.5, 0.5, 0.5]`. For the existing 192 by 112 PNGs, this source
geometry predicts 352 by 224 pixels and 77 image tokens under the supported
runtime cap. This prediction is an offline source calculation. The collector
must still observe those dimensions and tokens in each native completion.
The original load-only run supplied no image encoding or preprocessing
observation; its facts remain unchanged in the
[received archive](../conductor/tracks/qualification-system_20261229/evidence/paired-hosted-35af-20261229/paired-vision-52557389537-original-receiving.zip).

The witness distinguishes applied source-and-metadata settings plus observed
encoder geometry/output from an independently replayed pixel tensor. It
records no crop or padding for the pinned LFM3 path and records the source's
RGB normalization rule. `pixel_tensor_replay_verified` stays false. Logs and
metadata by themselves do not authenticate a hosted run; receiving must also
verify the original GitHub run, source, manifest, process ownership, resource
observations and cleanup evidence.

## Resource, lifecycle and retention bounds

The worker uses the existing native supervisor, through a narrow durable
journal extension. The original four-step text journal remains the default.
The vision journal adds the full-context count and image witness hooks, while
the parent retains responsibility for terminal resource acknowledgement and
owned cleanup. A response alone cannot repair a missing live RSS observation.
The existing proved worker-exit cleanup exception is retained with its exit
and fresh-headroom evidence; a zombie task count is never assumed to be zero.

| Condition | Held value |
| --- | --- |
| Runner and spend | Public standard `ubuntu-24.04`, 4 logical CPUs, USD 0 |
| Fresh capacity | At least 12 GiB effective available memory and 4 GiB free disk |
| Observed process-tree RSS / available memory | At most 8 GiB / at least 2 GiB |
| Ready / task / cleanup / rest | 45 / 90 / 10 / 2 seconds per arm |
| Sampling / maximum observation gap | 0.25 / 1 seconds |
| Preparation / terminal reserve | 1,800 / 300 seconds |
| Overall collector | 12,000 seconds; all 64 phase allowances total 9,408 seconds |
| JSON retention | 1 MiB per file, 32 MiB total; 17 MiB next-arm and 4 MiB terminal reserves |
| Diagnostic retention | 4 MiB per original log, 16 MiB total; 8 MiB next-arm reserve |

These are stop limits, not a promise that all 64 arms will finish. The next arm
requires both its full time allowance and retained-evidence capacity. A stop
leaves every later slot explicitly unattempted. Started and partial slots
remain failed, timed out, cancelled or unknown as supported by the durable
ledger. The first incomplete attempted arm stops the serial condition.

Evidence includes exact canonical requests and original HTTP bodies, launch
descriptors, observed metadata, five durable step records, transaction and
image-processing witnesses, owned worker results, parent supervision,
resource acknowledgement, all 64 ledger outcomes, a complete stable-file
manifest, two portable paired receipts and a visual-contrast summary. The
always-run report step exports bounded JSON and base64 chunks of original
diagnostics to job logs, including partial evidence after a validation error.
There is no artifact upload, cache or retry. Private assets are removed after
collection. Per-file or total overflow remains explicitly incomplete.

## Source receiving and separate activation

The retained load-only receipt for run `52557389537` on source
`35af8227bc62824fd2170e3965dbfaaa98e7fe7c` is readiness for the exact four
assets. The collector reuses its verified acquisition path and does not
rerun the successful three-profile load-only condition.

Before any native run, receive this disabled collector and its independent
source review. A later activation must retain that actual commit/tree,
unchanged helper hashes, exact review bytes, the load-readiness reference and
an actual image/reference review. It must explicitly authorize this fixed
32-pair greedy image-text scope. The shared admission verifier checks local
Git ancestry, retained files and helper bytes; the only allowed module
activation edits are the dedicated execution literal and condition digest.
No future source identity, review or approval is prefilled. Retaining a review
assertion does not independently authenticate the reviewer.

Commit the separate activation candidate before validating its read-only `plan`:
the activation and original reviews must exist at that candidate's `HEAD`.
Offline tests retain explicit held-condition fixtures and exercise activation
against real temporary Git commits. Those authored fixtures establish neither
protected receiving nor a native image observation. Keep the underlying request
plan prospective, with its own false execution flag and null activation.

The source and condition bind `liquid_cpu_isolation.py` explicitly. Any later
diagnostic change there requires refreshing the held vision source-plan and
condition hashes before independent source receiving. It cannot be introduced
as part of activation. Historical failed runs and their original receipts
remain unchanged. A separate hosted observation and independent receiving are
still required to establish native results; all qualification flags remain
false and admission remains `none`.

## Shared scorer and sampled compatibility

The text scorer now calls a shared saved-response function with the length of
its witnessed text token sequence. The image caller supplies the separately
witnessed full prompt count. All stopping, cache, duration, output, draft-count
and exact-reference checks remain shared. This does not fabricate a multimodal
token sequence or rewrite original completions.

The held sampled-text source plan consequently changes only its scorer-source
digest. The condition's plan digest and controller's condition digest are
updated together. Its 128 pairs, 256 slots, settings, resource budgets,
unsupported DSpark slots, false execution switches and null activation remain
unchanged. Historical receipts are untouched.

Shared lifecycle changes are limited to overridable journal path/property
validation and post-collection/post-cleanup hooks. Existing text callers keep
their four steps and no-op hooks. Shared runtime/reader/device provenance and
source-admission checks are factored for reuse with their existing defaults.
The vision controller binds its own additional source files and workflow.
