# Paired decoder native load readiness

This is the QS-04 load-readiness condition for the already received LFM3 text
assets and llama.cpp controller. It observes **standard, DFlash2 and DSpark**
as three separate load profiles. It sends no completion request and makes no
inference-fidelity, speedup, task-quality or consumer-admission claim.

The [condition manifest](../training/decision_models/paired_decoder_load_condition.json)
and [orchestrator](../training/decision_models/paired_decoder_load_condition.py)
reuse the [existing load-only controller](../training/decision_models/paired_decoder_load_only.py),
launch preparation, asset identities and public CPU resource readers. The
original paired-inference gate and frozen 32-pair/64-arm greedy schedule remain
separate. The existing sampled and vision schedules are not executed here.

## Reviewed source and exact scope

The condition is `lfm3-text-load-only-public-cpu-20261229`. It continues the
received [PR #50](https://github.com/edithatogo/models_lang/pull/50) load-only
lane and its existing personal, noncommercial synthetic-research scope. The
reader uses thirteen immutable source blobs from llama.cpp revision
`08c00f2becc85024ef5cb4d705e402bf9a65b0a0` and the previously observed,
hash-locked NumPy 2.5.5 and PyYAML 6.0.5 wheels in an isolated Python 3.12
environment. These are preparation dependencies, not new package requirements.

Before native use, the wrapper verifies the b13358 archive, its GitHub
attestation and exact server executable, then each model and licence file.
The verified metadata must match the target/drafter tokenizer and template
relationship already observed in the reader preflight. A prior check alone
does not establish the bytes acquired for a new run.

Independent source review corrected terminal accounting so overall completion
requires three completed observations **and explicit temporary-asset cleanup**.
The existing controller also received fixes for transient readiness timeouts,
HTTP protocol failures and deleted shared-library mappings. Regression tests
use mocks, inert files and owned synthetic servers; their success is not a
native model observation.

### Raw and effective template identities

The first [actual run](../conductor/tracks/qualification-system_20261229/evidence/native-load-20261229/run-52465040043/README.md)
loaded the standard target but failed a collector assumption about `/props`.
Its failed outcome is retained. The pinned runtime's
[lexer](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/jinja/lexer.cpp#L34-L60)
normalizes CRLF and CR to LF, then removes one final LF only if the original
input ended in LF. The chat constructor stores this effective source, which
`/props` reports. It does not generally trim spaces or template content.

The collector therefore retains the raw GGUF template's original hash and a
separate exact projection with the pinned source identities, raw/effective
byte lengths and hashes. Native collection requires this projection and exact
agreement with the reported effective template. Older fictional fixtures keep
their exact raw-template comparison when no projection is supplied. Neither
comparison establishes prompt equivalence by itself; native rendering and
tokenization remain required observations.

The same pinned `/props` API supplies nested default task settings. Its
`params["speculative.types"]` field reports `none` for the newly constructed
default task; it is not an active-drafter indicator. The collector records
that reported default separately from the decoder mode in the verified launch.
Draft activity and decoder compatibility stay unverified in load-only evidence.
Actual positive draft counts and output fidelity require the separate paired
generation path.

## Execution and resource bounds

The [workflow](../.github/workflows/paired-decoder-load-only.yml) runs offline
condition checks for relevant PRs and main pushes. Native work requires the
received load-only source flag, a manual `workflow_dispatch` on this public
repository's `main`, `execute_load_only=true`, and the first run attempt.
The input defaults to false. A PR event cannot start a model load.

| Condition | Required bound |
| --- | --- |
| Runner | Standard public `ubuntu-24.04`, observed Linux x86_64, exactly four affinity CPUs |
| Cost | US$0; no larger, paid or self-hosted fallback |
| Fresh capacity | At least 12 GiB effective available memory and 4 GiB free working disk |
| Overall wall budget | 3,300 seconds from before inventory and acquisition |
| Per-profile controller | 45-second readiness, 90-second task, 10-second cleanup, two-second rest |
| Sampled resources | Stop above 8 GiB observed process-tree RSS or below 2 GiB available memory; 0.25-second poll |
| Native HTTP operations | Owned IPv4 loopback health, properties, template rendering and tokenization |
| Model generation | Zero completion requests and zero planned inference attempts |

The resource stops are sampled observations, not a kernel memory cap or a
claim to measure every transient peak. Unknown effective capacity fails the
preflight. Actual inventory is collected on the allocated machine and bound
by SHA-256. Hosted observations never identify or qualify a personal device.

To inspect the plan without acquiring or launching anything:

```sh
PYTHONPATH=src python3 -B -m training.decision_models.paired_decoder_load_condition plan
```

The native workflow is the execution interface. It requires a clean checkout
whose source identity matches the dispatched commit and creates a fresh owned
working directory. Preparation commands and the load controller receive
deadlines capped by the overall budget; the workflow timeout is an outer bound.
It does not automatically retry, expand limits or substitute a runtime.

## Complete and partial evidence

All three planned slots are reserved before acquisition. If preparation fails,
they remain unattempted; an invoked profile without a terminal receipt stays
unknown. A noncompleted profile stops later profiles. Successful readiness
includes the exact launch, observed mapped libraries, native tokenizer/template
witnesses, sampled resources and owned-process cleanup. Across completed
profiles, the native prompt witnesses must agree with the standard profile.
Even matching witnesses do not demonstrate draft-token use or acceleration.

The workflow's final reporting step emits exact JSON bytes to job logs in
bounded Base64 chunks. Each chunk identifies its relative evidence filename,
index/count, full byte length and SHA-256. Reconstruct all chunks and verify
the full-file digest before retaining a receipt. Diagnostic logs have separate
hashes and explicitly labelled excerpts; an excerpt is not the complete log.
Export bounds are 1 MiB per JSON file and 4 MiB total, with an explicit incomplete
export result if exceeded. There are no artifact uploads or dependency caches.
Cleanup of temporary model, runtime and reader files is attempted; completion
requires confirmed removal. These private files are never exported.

The [QS-04 evidence record](../conductor/tracks/qualification-system_20261229/qs04-devices-runtimes.md)
tracks actual outcomes and receiving. Load readiness is one prerequisite for
the frozen greedy comparison. Sampled/vision support, repeated execution,
personal-device observations and independently assessed task utility remain
distinct acceptance items.
