# Qualification registry and constrained selection

The registry indexes exact model/task/runtime/hardware evidence. It adds an
offline inspection and selection interface to `models-lang-decisions` 0.4.0;
the package still has no runtime dependencies. It never downloads a model,
starts inference, changes a native admission condition, or approves a consumer
deployment. The original v1 result schema and native decision APIs remain
unchanged.

## Current evidence

[`catalog/qualifications.json`](../catalog/qualifications.json) indexes nine
observations: the fourth failed Liquid canary, the fifth passing
Liquid functional canary, the incomplete Nemotron CPU experiment, the passing
D03 Liquid diagnostic, the separate passing authored Qwen reranker canary, and
two method-specific entries from each of the first two native greedy runs.
Both retain DFlash2 as failed and DSpark as blocked before execution. The first
run has no complete pair; the second retains two complete DFlash2 pairs out of
16 planned before a resource-monitor failure. Their
local source receipts are bound by SHA-256. Loading the registry verifies those
local bytes; it does not re-download original model weights or remote artifacts.
The original receipts retain the full asset/runtime and execution evidence.
The successful Liquid record uses byte-identical, versioned snapshots of the
dated functional receipt and its execution condition, with their original
source paths and commit in an archive manifest. Later edits to the active
condition therefore do not rewrite this historical record.

All nine records have **functional** scope. The earlier passing Liquid run returned
eight valid responses and 100 structurally valid answers. Its consumer replay
produced zero reranker observations. Four authored cases repeated twice do not
constitute an independent labelled holdout. There are currently **no passing
task qualifications** in this registry, so a task selector returns `no_match`.

The [generated status page](qualification-status.md) is derived from the
registry. Existing failed observations remain visible alongside later results.
This initial index is not a census of every historical experiment.

## Validate and inspect

From a checkout, without installing the package:

```sh
PYTHONPATH=src python -m models_lang_decisions.qualification validate --root .
PYTHONPATH=src python -m models_lang_decisions.qualification dashboard \
  --root . --output docs/qualification-status.md --check
```

After installing the package, replace `python -m
models_lang_decisions.qualification` with `model-qualification`. A source
checkout or export containing the registry and referenced evidence is still
required; evidence files are not bundled into the package wheel.

The one-command development gate, `python tools/check.py`, also validates the
registry, detects stale generated status, runs all active offline tests and
checks package typing. Install the isolated development environment described
in [CONTRIBUTING](../CONTRIBUTING.md) first. The checker never installs packages.

## Select only within a declared scope

```sh
PYTHONPATH=src python -m models_lang_decisions.qualification select \
  --root . \
  --task-id authored-issue-triage-canary \
  --hardware-id github-public-ubuntu24.04-x86_64-cpu-3threads \
  --data-class synthetic \
  --rights-scope authored_synthetic_issue_triage_functional_canary \
  --as-of 2026-12-29
```

The current result is `no_match`, with reasons for every excluded record.
Selecting a functional canary cannot promote it to a task qualification.
Malformed or changed evidence causes exit status 2. A valid no-match is an
ordinary JSON result with exit status 0; callers must check its `status`.

Selection requires an exact task, hardware profile, data class and rights scope.
`--runtime-id` optionally narrows the runtime identity. Local inference is
required by default; `--allow-hosted` only relaxes that filter and grants no
provider access, data transfer, expenditure or execution authority.

Optional `--minimum NAME=VALUE` and `--maximum NAME=VALUE` constraints refer to
explicitly measured metrics. An absent or null measurement excludes the record.
For example, a future accepted profile could be required to meet
`--minimum accuracy=0.95 --maximum latency_p95_seconds=2`. These names and
values are example constraints, not measurements of the current candidates.
Metrics with the same name must have the same units across a registry.
Bounds compare reported point estimates; confidence intervals remain visible
and must be handled by the task's prespecified acceptance review. Selection does
not recalculate confidence intervals or create a universal quality score.

All eligible profiles are returned in deterministic `record_id` order. That
order is a stable listing, not a performance ranking or a claim that different
evaluation cohorts are comparable. No winner is silently chosen. A Pareto
comparison is deferred until multiple profiles have comparable accepted task
evidence. Every result retains `execution_authorised: false`.

## Result v2 and evidence admission

The new [v2 evidence envelope](../contracts/qualification-result-v2.schema.json)
is separate from the historical [v1 contract](../contracts/qualification-result.schema.json).
The [registry schema](../contracts/qualification-registry.schema.json) contains
v2 records and append-only invalidation entries. Runtime validation additionally
checks local evidence bytes, unique IDs, actual dates, unit consistency and
cross-field denominator rules that JSON Schema alone does not express.

Each record binds a full checkpoint commit, source commit, runtime and hardware
identities, task, fixture digest, data/rights scope, observed/planned case counts,
source-group counts, measurements, limitations and evidence references. The
identity strings identify exact profiles; they do not establish support on
another machine. Mobile platforms can use explicit hardware profile IDs without
mislabeling them as a v1-supported desktop OS.

A `task` / `passed` record requires all of the following:

- A held-out evaluation, at least one observed outcome and identified independent
  groups. Missing responses remain in the planned denominator.
- A named measured quality metric whose sample and group counts match that
  evaluation. Unknown quality is not replaced with structural validity.
- Locally hash-bound run, task-review and use-rights evidence, an explicit
  approval scope, and a finite validity date.
- A task owner's review of labels, grouping, prespecified acceptance criteria,
  missingness, uncertainty, rights and limitations. The validator verifies
  representation and evidence identity; it cannot establish the scientific
  truth of an asserted review or confer clinical approval.

Functional records may contain useful resource or response-validity metrics
without satisfying those requirements. A reported sampled RSS value is kept
separate from a verified terminal cgroup peak. Aggregate time is not fabricated
into per-request p95. None of the initial records contains an accuracy estimate.

## Invalidation and maintenance

Keep original experimental records and evidence files unchanged. Append a new
record for a fresh run. If a prior qualification no longer applies, append an
entry to `invalidations` with its `record_id`, effective date and reason. Do not
rewrite a historical passing run as a failure or remove a failed run after a
repair. An invalidation excludes the old record without altering its result.

Selection requires `--as-of` to match the registry's `as_of` date, and refuses
expired records. This makes snapshot use explicit; it is not an online
revocation service. A consumer must obtain and review a current registry
revision, verify that no newer invalidation applies, and retain the exact
revision it used. Changing a date by itself does not revalidate a model.

After a reviewed registry change, regenerate the status page without `--check`.
The PR archive guard rejects modification or deletion of already committed
files under `conductor/tracks/**/evidence/**`; new evidence must use a new path.
Routine dependency maintenance operates on current environments rather than
rewriting historical requirements or receipts.

## Compatibility and remaining work

Version 0.4.0 adds the registry CLI and leaves `native-decision-trial`, bundle
versions, median/expectation semantics and prior admission routes unchanged.
Consumers can continue pinning 0.2.0 or 0.3.0 until they deliberately adopt the
new interface. This source change is not a package-index release or a consumer
rollout.

The remaining programme is tracked in the
[Conductor implementation queue](../conductor/tracks/qualification-system_20261229/index.md):
independent task labels and native consumer comparisons, actual-device evidence,
paired decoder qualification, held-out adaptation/export comparisons, durable
rights-cleared remote archives and release receiving. Existing native runtime
validators remain authoritative for model bytes, process identity, budgets,
cleanup and admission.

### D03 and Qwen receipts — 29 December 2026

The [D03 functional receipt](../conductor/tracks/qualification-system_20261229/evidence/d03-qwen-functional-20261229/liquid-d03-functional.json) binds the original producer run and exact consumer replay. Ten requests and 111 answers were structurally valid, with zero eligible reranker cases. The [Qwen functional receipt](../conductor/tracks/qualification-system_20261229/evidence/d03-qwen-functional-20261229/qwen-functional.json) binds the separate three-forward authored canary, not a paired Liquid/Qwen observation. The original archives were checked against GitHub artifact digests, and all 29 manifest-listed members were verified; the consumer replay matched the ten actual response objects. The new registry entries are functional-only, approval `none`, with zero independently adjudicated groups. No task selector may infer promotion from these results. Prior records and invalidations are unchanged.

### First native greedy observation — 29 December 2026

[Run 52481704035](https://github.com/edithatogo/models_lang/actions/runs/52481704035)
returned one baseline completion before the collector rejected the pinned
runtime's exact `none,none` speculative-type echo. The registry retains the
DFlash2 comparison as `failed` and the untouched DSpark comparison as `blocked`.
Each record preserves 16 planned pairs / 32 arm slots and zero complete paired
observations; these states do not establish a model-quality failure or an
unsupported greedy decoder. The full run retained one failed and 63 unattempted
arms. The response proves an actual generation even though the original
aggregate receipt conservatively retains `inference_executed: null`.

The [receiving archive](../conductor/tracks/qualification-system_20261229/evidence/native-greedy-20261229/run-52481704035/README.md)
identifies its exact transaction/accounting subset and the complete bounded
export in the public log and Library checkpoint. All five earlier records and
invalidations are unchanged. Correcting the collector does not rewrite this
failed observation; any later run receives new records.

### Second native greedy observation — 29 December 2026

[Run 52484516541](https://github.com/edithatogo/models_lang/actions/runs/52484516541)
retained six actual completion responses, five completed arms, one failed arm
and 58 unattempted slots. DFlash2 has two complete pairs out of 16 planned;
both agree on returned token IDs and stop type, with positive draft activity
in their accelerated arms. DSpark was not reached. The entries remain
`failed` and `blocked`, respectively; neither is a passing fidelity result.

The sixth arm's worker reported completion, acknowledged the terminal resource
sample and exited cleanly with its server. Its parent subsequently reported
unavailable resource data during teardown. The missing field and underlying
cause were not retained. The original parent failure is preserved; a future
lifecycle correction cannot retrospectively promote this arm. One admitted
baseline chronology answer was incorrect under the frozen reference.

The [receiving archive](../conductor/tracks/qualification-system_20261229/evidence/native-greedy-20261229/run-52484516541/README.md)
identifies 63 original JSON files covering all started-arm completion and
terminal records, both partial portable receipts, and the full planned
denominator. The complete 101-JSON / 400,106-byte export remains in the public
job log and named Library checkpoint. All seven earlier records and
invalidations are unchanged. No task admission, sampled/vision support,
personal-device support or general speedup is inferred.
