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
