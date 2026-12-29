# Native decision trial execution

For the three candidates requested on 16 December 2026, the current [free public runner policy](free-public-decision-runners.md) governs execution. The paid proposal is cancelled. Generic transport capabilities below do not authorize private/self-hosted or paid execution for this trial.

## Fit-gap and ownership

The enrolled queue resolves candidates; it did not provide a portable typed
response contract or a saved-response format. Consumer harnesses already own
their datasets, labels, task scoring and admission. The models-lang-decisions
package fills the shared transport/recording gap without replacing those
benchmarks. The existing qualification-result schema v1 and historical results
remain unchanged. This separately versioned run ledger is always unqualified.

Install from the exact reviewed Git commit, using Python 3.11 or newer:

    pip install "models-lang-decisions @ git+https://github.com/edithatogo/models_lang.git@<reviewed-40-character-commit>"

Import models_lang_decisions.contract for validation. The package has no runtime
dependencies and includes py.typed. Consumer lockfiles pin a commit, not a branch.

## Native semantics

Requests contain model, state and questions, with choice, noul and score
primitives. They are not chat requests. Every declared question must return.
Choice requires a complete probability distribution and an argmax-consistent
selection. Nouls are scalar probabilities of true; their complementary binary
distribution is derived without inventing provider confidence. By default,
score is an expected ordinal level index, checked against its complete level distribution.
A supplied legend must match the ordered rubric.

Starting with package 0.2.0, an explicit
`normalize_response(..., score_semantics="liquid_lfm3_median")` profile supports
the pinned Liquid LFM3 readout. It checks the emitted score against the first
numeric rubric level whose sequentially accumulated probability reaches one
half. The original `score` and distribution remain intact; `derived_expectation`
records the separately calculated mean, and `score_semantics` names the profile.
Provider fields cannot select this interpretation. The expectation default and
its normalized output shape remain unchanged.

Extended request bundles and run ledgers use schema version 2. Optional
`model_alias` and `score_semantics` fields bind the explicit wire identity and
readout interpretation; at least one must be present. Runs must preserve the
bundle version and each optional field's presence and value. The actual model
repository remains `candidate_id`, independently of its serving alias. Historical
version-1 bundles and runs retain their existing shape and accept neither new
profile field. Older readers reject version 2 rather than ignoring its profile.
The recorder carries the same version and bindings into interrupted reservations.

Version-2 profiles initially supported preflight and replay only. Package 0.3.0
adds one explicit [Liquid CPU admission](liquid-cpu-canary.md), schema 3, for the
exact frozen eight-request issue workload. Other optional profiles remain held;
they do not inherit CUDA or Nemotron CPU admission. The separate Liquid condition
records the owner's confirmed use-specific eligibility for this frozen canary;
its native workflow still defaults off and requires explicit manual dispatch.
See the [held preparation](liquid-issue-triage-canary.md) for the unchanged
source-bound mixed-question workload and its remaining runtime prerequisites.

Provider confidence is retained independently of the selected probability; it is
not established probability of correctness. Absent usage counters stay absent.
Reported usage counters are preserved as nonnegative integers. Native qev can
report one output token per decision; that counter does not establish prose
generation and must not be rewritten to zero. The model echo only checks the
wire identity; it does not authenticate the loaded checkpoint.

request_bytes() is compact UTF-8 JSON with insertion order preserved. Its SHA256
binds the native option and question order. Never recursively sort a bundle's
keys: doing so changes an order-sensitive request. canonical_bytes() is for
metadata only. Bundle-file SHA256 covers the actual saved file bytes and is
recorded at run.provenance.bundle_sha256. Consumers verify that file hash before
scoring. Protocol and fixture fields bind their raw file bytes.

## Offline recording and replay

    PYTHONPATH=src python training/decision_models/freeze_canary.py --model baselabs/elephant-1 --output /tmp/elephant-bundle.json
    PYTHONPATH=src python -m models_lang_decisions.runner --bundle /tmp/elephant-bundle.json --output /tmp/elephant-preflight.json

Repeat freezing separately for the other enrolled model IDs. The prospective
canary uses two synthetic support tickets, all three decision primitives and two
choice orders (four requests per candidate). Its oracle labels diagnose basic
behavior; they are not independent held-out evaluation or calibration evidence.

For saved outputs, provide a JSON object mapping each case_id to its raw native
response envelope:

    native-decision-trial --bundle bundle.json --mode replay --responses responses.json --output replay.json

Preflight never invokes a callback. Replay validates software and saved outputs,
sets inference_executed to false, and does not invent inference latency.
Every request remains in its original position, including missing, invalid and
failed responses. Invalid but serializable raw objects may be retained in
raw_response; error records have response:null and normalized:null. Fixed error
codes avoid embedding private exception messages. Receipts are created
exclusively: an existing file is not overwritten. Starting with recorder 0.1.1,
the CLI reserves the destination before invoking any callback. An existing path
or an output directory that cannot be written prevents all dispatch. The
reservation is flushed to disk with `status:incomplete` and a distinct evidence
kind; it is not a valid run receipt. An interruption retains that marker, so
reusing the same path cannot silently repeat an uncertain call. A completed run
replaces the reservation through the already-open handle. Retain an incomplete
or unreadable file for reconciliation; a different filename is not permission
to repeat an uncertain experiment.

## Explicit local native execution

The live CLI accepts only an explicit HTTP literal-loopback endpoint on an
unprivileged port with path /v1/systemone. It disables proxies, credentials,
redirects and retries. No hosted API or model downloader is included.

    native-decision-trial --bundle bundle.json --mode live --endpoint http://127.0.0.1:8080/v1/systemone --admission reviewed-admission.json --output native-run.json

The admission object requires schema_version:1, purpose:synthetic_native_canary,
the bundle's six identity fields, asset_manifest_sha256, runtime_review_sha256,
licence_disposition:synthetic_research_permitted, hardware.cuda_available:true,
a positive hardware.gpu_memory_bytes, and runtime_ready:true. Runtime details
can be recorded under runtime. These are bindings to reviewed evidence, not a
substitute for checking assets, licences or hardware. Do not fabricate them.

The request count is capped at 1,000, each request at 64 KiB and each response at
1 MiB. Socket timeout defaults to 60 seconds (maximum 120). An elapsed budget
defaults to 300 seconds (maximum 3,600), checked between calls; remaining records
become elapsed_budget_exhausted. A socket timeout is not an absolute wall-clock
deadline. Use an external job deadline for a hard compute/cost bound.

Recorder 0.1.1 halts further live dispatch after the first failed or invalid
response, including timeouts, transport failures and explicit quota errors.
Earlier responses and the failed call remain recorded; every later planned row
is retained as `not_attempted_after_live_error`, with no response or latency.
Replay remains exhaustive so independent saved responses can still be checked.
The direct Python callback API returns its ledger in memory; callers using it
must persist their own reservation before invocation. The CLI provides that
file reservation. Neither interface establishes current free capacity or
authorizes an execution route.

A successful live record means a native response was observed through the
caller-selected runtime. It does not attest the checkpoint, demonstrate task
quality or authorize deployment. The run remains unqualified. The caller must
retain asset/runtime evidence, actual hardware and complete token-count checks.
Public or clinical data need a separate workload admission; this initial live
recorder admits synthetic canaries only.

## Runtime preparation still required

Base Labs candidates require their pinned OneJev/qev runtime and
checkpoint-specific serving patch. Nemotron requires its native decision
pipeline/readout, reviewed custom code, compatible CUDA hardware and BF16
capacity. Do not load these checkpoints through ordinary generation. The pinned
publisher sources and revisions are in catalog/candidates.json and the trial
plan. Consumer-specific comparisons, baselines and promotion remain with their
existing owners. These requested trials permit only free public runners; paid jobs are excluded.

CI executes contract, transport-boundary and ledger tests with mocks, plus an
offline freeze/preflight and an installed-package/type check. CI does not load a
decision model or establish inference performance.

## Hosted Elephant observation

The [four-call hosted canary](../conductor/tracks/local-model-qualification_20261108/evidence/elephant-zerogpu-canary-20261216/README.md) returned choice, noul and score successfully, with identical repeats at returned precision. Its model field is empty and its Space downloads an unpinned checkpoint, so it cannot satisfy the pinned run contract. The original evidence is retained separately. The actual output_tokens counter is three, which is preserved in the new native contract rather than confused with generated prose.
