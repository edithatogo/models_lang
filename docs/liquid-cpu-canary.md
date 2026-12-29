# Bounded Liquid CPU execution condition

This C4 implementation supplies the execution path for the existing [frozen
Liquid issue-triage canary](liquid-issue-triage-canary.md). The original protocol
and fixture bytes are unchanged. The separate
[execution condition](../training/decision_models/liquid_cpu_condition.json)
is **enabled for explicit manual execution** following the owner's 29 December
2026 confirmation that Liquid may be used in this context. The workflow input
still defaults false, and actual runtime admission is mandatory. Source tests
and owner confirmation do not qualify a model.

Package 0.3.0 adds admission schema 3, specific to `liquid_d1_q4_cpu_v1`.
Native bundle/run schema 2 and the explicit `liquid_lfm3_median` readout are
unchanged. Legacy CUDA and Nemotron admission and historical results retain
their behavior. Repository Standards continues consuming its received 0.2.0
pin until a separate consumer change is needed.

## Exact workload and assets

The condition binds the actual compact, order-preserving bundle bytes, not only
the fixture hash fields. Its bundle SHA-256 is
`b3d8ba8beb04b36816e28149db73547d7e2c310d4d91ebae2a66c45a423412c4`.
It admits eight native `/v1/systemone` requests and 100 answers, using the four
frozen synthetic consumer requests in their original forward/reverse order.
Replacement questions, reordered options and different data cannot be admitted.

The model is `LiquidAI/d1-2B-GGUF` at
`4a181094d1b6addfaa3a0956f78e7ab2aa406a0c`, Q4_0, served as
`liquid-d1-q4-research`. The runtime is llama.cpp b11960, source
`8642541b255bfb5dc39cd351a178be09013a55d6`. Complete model and archive bytes must
match the existing size and SHA-256 pins. Extracted files, executable, version,
actual process executable, arguments, working directory and mapped dependencies
are checked or recorded separately from the declared runtime-reference hash.

The only native route is a first-attempt manual dispatch on received `main` in
public `edithatogo/models_lang`, standard `ubuntu-24.04`, US$0. The workflow input
defaults false and the native job also requires the separate condition to be
enabled. Pull requests and pushes run offline checks. No paid runner, model
provider API, credential, automatic retry or weight upload is introduced.

## Complete token accounting before inference

The pinned endpoint renders and evaluates each question separately. Its chat
template endpoint cannot establish decision counts, and `/v1/systemone` has no
decision dry-run branch. The [prompt module](../training/decision_models/liquid_prompt_tokens.py)
specializes the source behavior for only the four frozen requests. After full
asset verification, it reads a bounded GGUF metadata prefix and requires the
named `tokenizer.chat_template.systemone` template. Its exact 1,380-byte value
has SHA-256 `ee5fc62461a9bbbcb8389c57f4cd2cd694ccb0dec19521576bd1419049490d8b`.

The module preserves the already serialized state string, question and option
order, rubric newlines and actual control-token escaping. Unsupported metadata
or ambiguous vocabulary overrides produce a hold. Adapted source retains the
upstream MIT notice.

The metadata reader retains a 262,144-item limit for vocabulary and other
arrays. Only the named, non-retained BPE merge string array is consumed using
a bound derived from the remaining 32 MiB metadata allowance: at least eight
bytes per string length. Individual strings remain limited to 256 KiB. All
merge bytes contribute to the metadata digest, and declared/consumed counts are
recorded without retaining merge text. This parser rule changes no model-input,
runtime or experiment budget.

Before a decision request, the loaded runtime handles 20 tokenizer-only label
probes and the 50 complete prompts in the four unique requests. Choice labels,
score digits and yes/no token availability are checked. Full prompts use
`add_special=false`, `parse_special=true`; label probes use `parse_special=false`.
Receipts retain prompt hashes, token-vector hashes and counts. Repeated rows
bind the same request and token evidence. Tokenizer call count and elapsed time
are recorded separately from the eight native workload calls.

Every individual question and the **sum of all questions per native request**
must fit 8,192 tokens. No character estimate, single-question substitution or
truncation is accepted. Context, logical batch and physical batch are explicitly
8,192 with one parallel slot. Native `usage.input_tokens` must match the
precomputed total and `usage.output_tokens` must be zero.

Pinned sources: [decision parsing/rendering](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/tools/server/server-decision.cpp),
[LFM2 template](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/conversion/lfm2.py),
[LFM3 converter](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/conversion/lfm3.py),
[vocabulary initialization](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/src/llama-vocab.cpp),
[native handlers](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/tools/server/server-context.cpp).

## Resource limits and cleanup

One uniquely named transient systemd service runs as the unprivileged runner
user with a private network namespace, private devices, a read-only system view
and a writable experiment directory. The server binds private loopback. GPU
layers are zero; inference and batch threads are three. Warmup, prompt caching,
memory mapping, multimodal-projector loading and UI are disabled. The minimal
offline worker environment cannot download assets through its private network.

The pinned b11960 [argument parser](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/common/arg.cpp#L2702-L2720)
uses `--load-mode none` for ordinary allocated loading. Its
[loader](https://github.com/ggml-org/llama.cpp/blob/8642541b255bfb5dc39cd351a178be09013a55d6/src/llama-model-loader.cpp#L550-L565)
does not enable memory mapping for that mode. The historical `--no-mmap`
spelling was rejected in [run 52430215977](https://github.com/edithatogo/models_lang/actions/runs/52430215977);
the original failed evidence remains preserved. Worker and admission use the
same fixed argument tuple and digest, with no automatic option fallback.

| Control | Ceiling or prerequisite |
| --- | --- |
| Native request / response | 64 KiB / 1 MiB |
| Native requests / answers | 8 / 100 |
| Per-request / aggregate native time | 60 / 480 seconds |
| Pre-inference setup, including load and tokenizer probes | 120 seconds |
| Active worker / reserved cleanup / total worker | 640 / 20 / 660 seconds |
| Kernel cgroup memory / swap | 6 GiB / zero |
| Sampled process-tree RSS stop threshold | 6 GiB |
| Outer effective available memory / disk before launch | At least 8 GiB / 4 GiB |
| Separate asset-acquisition time | 180 seconds |

Both systemd and the external monitor stop active work by 640 seconds, reserving
cleanup inside the original 660-second worker ceiling. Native 60/480-second
limits are absolute wall-clock limits; socket timeouts alone are insufficient.
The monitor reads durable pre-call timestamps and retains interrupted active
calls as unknown outcomes. The complete memory hierarchy must be observable.

`memory.max` limits cgroup-accounted bytes, including cache; it is not a literal
RSS counter. Private weight loading avoids relying on model mappings charged to
another cgroup. Sampled process-tree RSS is separately recorded as a stop policy:
shared pages may be double-counted and between-sample peaks may be missed.
Controller limits, peak, events, process containment and network isolation are
read back. Unknown controls cannot admit inference.

Liquid's RSS sampler excludes only a non-root descendant whose process status
explicitly reports `Z (zombie)` or `X (dead)`, has no `VmRSS` field, and has a
readable singleton task with no children. Such an exited process has released
its address space. The worker itself must remain
live; missing, unreadable, contradictory or unknown process records remain
failures. This handles ordinary child shutdown without changing Nemotron's
sampler. Every verified cgroup peak is retained before RSS sampling, and fixed
observation-stage labels identify a later sampling failure. Successful worker
exit, final terminal-memory proof and owned-service cleanup remain mandatory.

The worker cleans up its owned server group even when the leader has exited.
The parent stops only its verified owned service and checks that its group is
empty or gone. Timeout, cancellation or unknown cleanup cannot become a passing
canary. Terminal memory observations are saved before exit because systemd can
prune a finished service's cgroup. Tests use inert or mocked workloads; actual
hosted model resource fit remains unobserved.

Primary references: [systemd resource controls](https://www.freedesktop.org/software/systemd/man/255/systemd.resource-control.html),
[service runtime/exit behavior](https://www.freedesktop.org/software/systemd/man/255/systemd.service.html),
[execution isolation](https://www.freedesktop.org/software/systemd/man/255/systemd.exec.html)
and [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html).

## Evidence and failure behavior

An exclusive reservation freezes all eight rows before acquisition. Atomic,
durable checkpoints precede each native call and save raw JSON before semantic
and usage checks. The first failure stops later dispatches; all unattempted
slots remain. Valid responses establish observed inference; failed transport
and interrupted calls retain explicit unknown outcomes.

Finalization reconstructs interrupted evidence without another request,
rechecks the frozen bundle and binds counts and rows to durable observations.
Final files cannot overwrite previous receipts. JSON, logs and owned partial
staging files are hashed and uploaded for seven days; asset directories and
model/runtime archives are excluded. The receipt cap is 28 MiB: three retained
copies of eight 1 MiB responses plus 4 MiB fixed provenance. The native response
cap remains 1 MiB.

Evidence includes `bundle.json`, `assets.json`, `metadata.json`, `tokenization.json`,
`receipt.json`, `native-run.json`, `supervision.json`, `summary.json` and
`manifest.json` as far as the attempt reached. Missing files and partial writes
are interruption evidence. A finalization error does not assert that no model ran.

The bounded metadata observation records parsed key names, captured scalar and
template values of at most 8 KiB each, array lengths and the consumed prefix's
hash. Longer values retain only length and digest; key names are capped at 128
with an explicit truncation flag. Vocabulary and tensor data are not copied.
Rejected metadata retains its fixed reason code and failure phase. This
diagnostic record grants no admission and supplies no fallback values.

## First hosted execution

The [first manual run, 52428451765](https://github.com/edithatogo/models_lang/actions/runs/52428451765),
on received source `03e24ebfa47ded786a1fa8dfe860045ebe72a397`, verified the
model/runtime assets and isolation controls, then failed during metadata
validation before starting the model server. It attempted zero of eight native
requests and received zero of 100 planned answers. Cleanup was confirmed.
The old exception handler retained only `PromptError`, so the particular
metadata rejection is unknown. [Original artifact bytes and the bounded
interpretation](../conductor/tracks/local-model-qualification_20261108/evidence/liquid-cpu-52428451765/README.md)
are preserved separately from the diagnostic correction. Actual loaded-model
fit, token counts and native responses remain unobserved.

The [second run, 52429364527](https://github.com/edithatogo/models_lang/actions/runs/52429364527),
on received diagnostics source `f45c108f4d11b75daabd244ed5cca2e10c70c6f9`,
identified `gguf_array_limit` at `tokenizer.ggml.merges`. It again stopped before
server startup, with zero attempts and confirmed cleanup. The named template
had not yet been reached. Its [nine original evidence files](../conductor/tracks/local-model-qualification_20261108/evidence/liquid-cpu-52429364527/README.md)
are preserved unchanged. The targeted merge-table reader correction retains
the original byte, string and experiment limits and requires a later run to
establish whether subsequent admission checks pass.

## Rights disposition and remaining acceptance

The [pinned model licence](https://huggingface.co/LiquidAI/d1-2B-GGUF/blob/4a181094d1b6addfaa3a0956f78e7ab2aa406a0c/LICENSE)
is LFM Open License v1.0, 10,574 bytes, SHA-256
`4d28ca14dedc0b3d0fcc2b3339f0e79931faa33874f3d24f522183a8fc70068c`.
Its use conditions require a workload-specific eligibility decision. The owner
confirmed on 29 December 2026, "I can use liquid in this context", and instructed
continuation. The condition records that confirmation for this exact authored
synthetic issue-triage functional canary. It does not infer personal, commercial,
entity or revenue facts. The earlier unresolved disposition at #55 receiving
is preserved in the Conductor history. Documented clearance and the execution
switch remain separate fields; the workflow input continues to default false.

After receiving this enablement, one explicit manual
canary can establish mounted identities, token counts, native responses,
timing, memory and cleanup. Failed fit retains the same limits and denominator.
Independent issue labels, grouped held-out accuracy, calibration, reranker
benefit, routine inference and consumer writer authority remain separate.
A functional canary does not close C4/C5/C7 or promote the model.

## Offline verification

Use Python 3.12 on Linux for the harness; the shared typed package retains its
Python 3.11-or-newer support.

```sh
PYTHONPATH=src python -B -m training.decision_models.liquid_cpu_canary plan
PYTHONPATH=src python -B -m unittest \
  tests.test_liquid_admission \
  training.tests.test_liquid_issue_canary \
  training.tests.test_liquid_prompt_tokens \
  training.tests.test_liquid_cpu_isolation \
  training.tests.test_liquid_cpu_canary -v
python -m mypy --strict src/models_lang_decisions
```

These commands perform no model downloads, trained execution or workflow dispatch.

## Observed functional execution — 29 December 2026

[Run 52437603316](https://github.com/edithatogo/models_lang/actions/runs/52437603316)
from received source `960c5b3d8d21398532200169c6c5bc6f0944687e` passed the
frozen eight-request, 100-answer canary. Actual native work took 156.946 seconds;
the longest request took 27.875 seconds, and verified kernel memory peaked at
1,202,970,624 bytes under the unchanged 6 GiB cap. Final worker exit,
terminal-memory proof and owned cleanup were all confirmed.

The exact saved-response consumer replay also passed, preserving all original
bindings and native score semantics. All eight decisions requested maintainer
review, so the conditional reranker prepared no request. These observations
establish functional execution and integration for this frozen workload; they
supply no accuracy, calibration or ranking-benefit estimate. See the
[complete Conductor receipt](../conductor/tracks/local-model-qualification_20261108/liquid-cpu-functional-receipt-20261229.md)
for original artifact identity, receiving status and remaining qualification.
