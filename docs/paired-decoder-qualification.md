# Portable paired-decoder qualification receipt v1

**Candidate contract; no runtime, model, deployment or consumer admission.** This
is an additive sibling to [qualification-result v1](../contracts/qualification-result.schema.json),
not a replacement or migration. It does not alter the native decision trial
contract, prior results, execution switches or existing device approvals.

## Intended use

[paired-decoder-qualification.schema.json](../contracts/paired-decoder-qualification.schema.json)
is the Draft 2020-12 wire shape for one prespecified, matched comparison of
standard decoding and one accelerated decoder (DFlash2 or DSpark). Portable
receipts are model-ID neutral but the v1 decoder enum is deliberately bounded
to those two candidate families. A new algorithm requires reviewed contract
evolution. Windows, Linux, macOS, Android and iOS are separate OS values.
A different device, runtime build, target revision, quantisation, modality,
context, target configuration or accelerated verifier requires a separately
identified condition/receipt; do not pool these as the same experiment.

The common target, hardware, runtime and conditions are recorded once to
prevent alternate targets/configurations being silently substituted per arm.
The accelerated arm carries its own drafter revision, asset and licence
manifest identities, intended target revision and verifier type (tree,
single-path, or explicitly other). Runtime source/build and environment,
target/tokenizer/template, shared sampling/configuration and fidelity protocol
are bound by exact identities. Drafter-to-target identity matching in a
receipt does not prove publisher training lineage or compatibility.
The frozen protocol must define modality, inputs, token serialization,
warm/cold runs, batching, clock boundaries, power measurement, temperature
and scheduling/carryover controls. Both arms use the same target configuration.
The arm-specific config digests identify the only planned decoding differences.

## Evidence and denominator semantics

- `synthetic_contract_fixture` is a fictional wire-format example, not a
  model run. `observed` requires a rights-review digest and external evidence;
  neither value establishes institutional or product permission.
- `schedule` enumerates every pair, fixture, input digest, repetition, intended
  first arm and (required for sampled conditions) seed. `observations` must
  include exactly one row for each planned pair and both outcomes; no silent
  survivor-only results. The schedule is the planned order, not proof of actual
  execution order. Verify actual order and any deviations against the retained
  raw evidence manifest; do not claim matched hardware performance from
  unverified order or differing runtime conditions.
- Status is one of completed, failed, timed_out, cancelled, unsupported,
  not_attempted or unknown. Partial observations may carry measured values,
  but cannot assert a final output or correctness. Unsupported and unattempted
  outcomes have null measurements. Reasons are required for non-completion.
- The receipt stores output token sequence digests, not text; the protocol
  defines their canonical serialization, token identity and stopping convention.
  A complete observation requires a final token digest, token count,
  positive whole-task latency and raw receipt digest. No private raw inputs,
  outputs, credentials or device serial numbers belong in a portable export.
- Durations are milliseconds, memory is bytes, energy is joules, and draft
  counts are tokens. Load/prefill/decode/whole-task are separate measurements.
  A missing measurement is null, not zero; zero is an observed value only.
  Partial durations may overlap and are not automatically summed.
- The validator reports planned and complete pairs, each arm's full status
  counts, independently assessed and correct completed tasks, and greedy
  exact-token agreement on completed pairs. A complete receipt is not a
  passing fidelity or utility result; mismatches and incorrect tasks remain
  visible. In sampled mode the greedy agreement field is null: seedwise token
  equality is not a universal distribution-equivalence test. Use the frozen
  fidelity protocol and independently reviewed statistical analysis with
  prespecified tolerances, repetitions, uncertainty and a complete denominator.
- Cost per correct completed task is a downstream analysis requiring total
  resource usage, cost assumptions, assessed task coverage and uncertainty.
  Decode tokens/sec alone is not whole-task speed or cost. Missing energy,
  latency or correctness must not be imputed as measured.

## Validation

Apply a conforming JSON Schema Draft 2020-12 validator (with date-time format
checking), then the offline semantic/reference validator for cross-field and
cross-row constraints. The reference uses the Python standard library; it
does not require an inference library, network, device, model assets, or paid
service. No code is downloaded or executed by receipt validation.

```sh
python3 -m unittest training.tests.test_paired_decoder_receipt -v
python3 training/decision_models/paired_decoder_receipt.py path/to/receipt.json
```

The CLI prints a non-admitting summary and SHA-256 of the input bytes; it
rejects duplicate JSON keys and nonfinite numeric constants. The shape
contract is portable; the Python implementation is a deliberately narrow
reference for v1, not a general-purpose JSON Schema engine. Keep the original
receipt and raw evidence separately. Example constructors in the test module
are fictional fixtures, never observed qualification evidence.

## Review and admission boundary

A valid receipt establishes structural consistency only. Independently verify
asset/manifest bytes, source and runtime build identities, rights decisions,
actual hardware/configuration/order, trace completeness, task reference
labels, measurement methods and scientific/statistical conclusions against the
protocol. An independently reviewed consumer decision is still required,
including expiration/invalidation and rollback on relevant model/runtime,
device/configuration, rights or task changes. `admission` is always `none`
in this receipt; there is intentionally no execution or approval switch.

Review the candidate with the existing agent-panel and applicable expert,
scientific and institutional review. Consumer adoption follows ordinary
protected checks and receiving-main evidence. No weight bundling, inference,
new native run, workflow dispatch, paid fallback or deployment is authorised
by this contract. The separately held native decision experiments and
historical evidence remain untouched.

## Additive sampled and image-text extension — 23 December 2026

The existing greedy text freeze is unchanged (32 pairs, 64 planned arm
attempts). The [extension protocol](../training/decision_models/paired_decoder_extensions/protocol.json)
is a dependent candidate, not a change to the frozen parent experiment.
The same v1 receipt shape is used: mode, seed, fixture/input digest, shared
target/runtime/configuration and evidence manifests bind the additional
condition-specific details. Verify the extension manifest, actual decoded
image bytes and projector/processor/configuration identities separately.
No observations or runtime approvals are created by the planner.

| Development canary | Fixtures | Repetitions per fixture | Decoder comparisons | Planned pairs | Planned arm slots |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sampled text | 8 | 8 | 2 | 128 | 256 |
| Greedy image-text | 8 | 2 | 2 | 32 | 64 |
| Sampled image-text | 8 | 8 | 2 | 128 | 256 |
| Extension total | | | | 288 | 576 |

All conditions have batch size one, 2048 context tokens and at most 128
output tokens. Baseline is standard decoding; accelerated arms are DFlash2
or DSpark single-path, separately. The text target and its drafters retain
their exact parent revisions. Image-text uses the pinned LFM3-VL-2B QAD-Q4_0
target, matching Q4_0 vision drafters and the F16 mmproj file, not a text-only
drafter or inferred projector. The [pinned vision drafter card](https://huggingface.co/LiquidAI/LFM3-VL-2B-DFlash2-GGUF/blob/029d22bdaef815fd6ec44e9a6b01521b947a1729/README.md)
reports a text-only GGUF fidelity check, not demonstrated visual parity.
The [upstream runtime documentation](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/docs/speculative.md)
describes DFlash2 probabilistic verification and particular DSpark support;
it does not establish probabilistic support for the exact LFM3 DSpark head
in every modality. Hold unsupported or unverified combinations rather than
silently change sampler or substitute a greedy drafter.

### Sampled protocol and interpretation

Candidate target settings: temperature 0.7, top-p 0.95, top-k 50, repeat
penalty 1.0. These are deliberately chosen fixed exploratory settings,
not vendor-recommended production tuning. Before execution freeze the actual
sampler chain, all additional defaults, RNG implementation, thinking/template
settings, stopping and tokenizer conventions; match target settings across
arms and verify that the accelerated path actually implements the intended
sampling algorithm. If exact support is absent, record the condition as
unsupported with its full planned denominator. No approximate sampler
substitution. For each sampled condition eight repetitions per fixed fixture
use a deterministic distinct seed per pair, shared between its two arms.
Balance first-arm order per fixture and alternate fixture-order direction.
Reset runtime state according to the reviewed clock/thermal/resource protocol.
The deterministic canary seeds support reproducibility; they are not evidence
of independent probabilistic draws sufficient for inferential qualification.

The four bounded projections are completion, valid JSON success, exact
reference success, and normalized output length (token count divided by
128). Define valid JSON success as completed and valid strict JSON object;
exact reference success additionally requires exactly the independent expected
keys, values and scalar types. An incomplete arm contributes zero to these
binary success endpoints but has no final output length; it is never relabelled
as an observed wrong answer or successful output. Report the full status
counts and both arm denominators. Length contrast is unavailable if any
pair is incomplete; completed-pair descriptive timing is conditional and
does not establish all-attempt speed or cost. Bind the per-arm scores to the
raw receipt, plan, output bytes and independent reference; the reference
summarizer checks provided score/denominator consistency, not their external
authenticity. Preserve individual fixture results and contrast groups.
Canary summaries must never state equivalence. Equal seeds do not imply
equal token sequences; aggregate correctness alone also does not establish
equivalent output distributions.

**Confirmatory design (not scheduled).** Prespecify four conditions (sampled
text/image-text by DFlash2/DSpark), four bounded features per condition,
familywise alpha 0.05 and provisional absolute practical equivalence margins
of 0.10. For each feature calculate accelerated-minus-baseline paired
differences in [-1,1]; use an equally weighted fixed eight-fixture estimand
and an equal number of independent fresh-seed pairs per fixture. A
distribution-free simultaneous Hoeffding half-width is
sqrt(2 log(2 K / alpha) / n), K=16 and n pairs per condition. At half-width
at most 0.05 this conservative design needs 5,176 pairs per condition
(647 per fixture), 20,704 pairs and 41,408 arm slots across the four
conditions. This is a fixed-sample precision calculation under independence,
not measured variance or a guarantee of power for alternatives.
To claim bounded-feature equivalence all predeclared intervals must lie
inside their margins, all planned observations must be accounted for, and
the length endpoint requires complete pairs. Report deviations and missing
evidence; failure to reject a difference is not equivalence. Separately
report empirical output categories and per-fixture error patterns. The
projections do not identify the full sequence distribution or establish
equivalence outside the fixed fixture population. Obtain independent
statistical review of margins, estimand, power, feasibility and multiplicity,
and freeze a new independently drawn seed schedule before confirmatory
observations; no adaptive sample extension after examining results. Given
the large conservative requirement, a reviewed tighter design may be
warranted before scheduling; retain the canary as exploratory. No
confirmatory resource budget or execution has been authorized by this
precision calculation.

### Vision-language fixtures

The [fixture manifest](../training/decision_models/paired_decoder_extensions/vision-fixtures.json)
contains eight original synthetic 192 x 112 monochrome PNGs as base64; the
[reference answers](../training/decision_models/paired_decoder_extensions/vision-references.json)
are separate. Four two-image contrast groups cover table lookup, bar-chart
comparison, spatial relation and document-header reading. Within each group
the textual question is identical but the correct answer changes with the
pixels. Image byte SHA-256 and canonical prompt/image-hash input digest are
computed without a model; the fixture source remains versioned. Before
native evaluation a reviewer must inspect actual images and references and
verify the runtime input is those pixels, not captions or answer labels;
record projector, resizing, cropping, preprocessing, image-token count,
context truncation and decode-specific timings. Both members of a contrast
group must be correct before claiming evidence of visual grounding for that
group. Distinguish visual correctness from greedy token agreement; two arms
can agree and both be wrong. All inputs are single still images; videos,
patient records, natural-image coverage and clinical deployment are outside
this functional canary.

```sh
python3 -m unittest training.tests.test_paired_decoder_extensions -v
python3 training/decision_models/freeze_paired_decoder_extensions.py --output /tmp/paired-decoder-extension-plans.json
```

These commands produce prospective schedules, no model calls. All original
rights, device/software, independent review, protected receiving, zero-cost
and explicit native execution prerequisites apply. The extension is not
approval to run the original or new conditions.
