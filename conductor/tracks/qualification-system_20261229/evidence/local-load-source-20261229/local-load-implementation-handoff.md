# Debian 13 local load-readiness source handoff

## Outcome and ownership

Implemented a separate, disabled local load-only adapter in
`/workspace/scratch/d0fb80ffd22f/models-lang-local-load`, branch
`feat/local-paired-load-20261229`, based on received models_lang commit
`f07555443d26459ffb6412c210e59b44034e4f63`. The six-path candidate is frozen and
accepted for source integration by independent reviewer `/root/consumer_d03`
after resolution of R1. This is an implementation report,
not an independent review or an execution approval.

The user identified a Debian 13 NAS, not an Ubuntu hosted runner. This candidate
uses a distinct `debian13_x86_64_cpu_three_profile_load_only` scope and
`local_owner_controlled_environment` identity. It observes the actual OS,
architecture, glibc, CPU affinity, memory/cgroup accounting and mapped libraries;
it does not fill them from a device name or a prospective inventory.

No native model process, model acquisition, saved-response task scoring,
GitHub write, Actions dispatch or device test was performed for this package.
No core package version or qualification record changed. The new execution
flag is false, the condition's execution field is false, and the activation is
null. Native return validation is held under the same condition.

## Frozen candidate and evidence

Exact bytes, Git blobs and SHA-256 digests are in
`agent-reports/local-load-publication-manifest.json`, whose SHA-256 is
`2b0b972ea2544af89cfd8c0738b5e7fc665c564ff68f696df13275edf3011136`.

| Path | Change | SHA-256 |
|---|---|---|
| `training/decision_models/paired_decoder_local_load.py` | New held condition controller and original-evidence validator | `a11f758573aa76ce918acfdda4eb03052a153c53363a29aa570d74adb3f0ae9b` |
| `training/decision_models/paired_decoder_local_load.json` | New Debian 13 condition, source-disabled | `4177c72ff6bbffea461d2c80a0807d1c813c90b2ce22a9049952823b832512bf` |
| `training/tests/test_paired_decoder_local_load.py` | New authored failure and compatibility tests | `7b40691582c0ccdc4c784da3b58d1c0efdc202c2d8d8a5018fa1b9dcf8772305` |
| `training/decision_models/device_evidence_intake.py` | Optional isolated local-load original-byte return profile | `f2d49ff155ef906aa59a95aac152aec0c79dfcd7ebea6aa2c733d7b4bc379c1c` |
| `training/tests/test_device_evidence_intake.py` | Authored failed-attempt return roundtrip and tampering check | `d374d0bdab8447e5bd6b12f59a881751e0ee1123e27e0b5e2ba53f83855534dc` |
| `docs/paired-decoder-local-load.md` | Exact scope, prerequisite, activation, owner command and return instructions | `81d16e6a9b9df717277bd4eb00c6d665f0f654a7c36016f4027ac523ef2502db` |

The manifest also records byte comparisons against f075 for twelve existing
hosted/native condition, runtime adapter, resource/ownership, inventory and
isolation source files. All are unchanged. Git status contains only these six
candidate paths, and the archive immutability/source guards passed.
Historical prepublication manifests are preserved as
`local-load-publication-before-aggregate.json` and
`local-load-publication-before-review-r1.json`; their earlier source identities
are not the final candidate.

## Reuse and scope

The adapter calls the existing fixed acquisition/reader implementation,
`paired_decoder_load_only.observe_validated_load`, `session.prepare_launch`,
the existing resource sampler and finalizer. It retains the original target,
DFlash2 and DSpark revisions, exact weight bytes, licences, runtime archive and
server digest, source reader Git blobs and wheel hashes. The original 4-CPU,
12-GiB initial memory, 4-GiB disk, 8-GiB live RSS, 2-GiB live headroom and timing
limits remain unchanged. It adds no third-party dependency.

The three planned profiles remain in the denominator. A failed profile or
prompt-witness disagreement stops later profiles. No completion endpoint is
called: the original load observer uses health/properties and eight frozen
apply-template/tokenize pairs. Return validation checks the original start,
launch, response-byte, properties/token, source/condition, reader, runtime,
resource and cleanup records; it does not calculate task scores. Bare success
claims, missing steps, invalid reader/runtime proofs or unconfirmed cleanup
cannot create a completed returned load result.

Returned load results are `completed` or `incomplete` observations within a
review-only bundle. All measurement/rights authentication, native qualification
and deployment flags remain false. This is not a portable paired text-decoding
qualification receipt. Its intake path cannot be mixed with portable paired
receipts in one collection; the existing inventory/paired paths retain their
original output shape and tests.

The source activation model reuses the existing retained-reference/Git-history
checks. A later actual reviewed activation must bind the received disabled
commit/tree, the retained original review, the preserved condition and all
unchanged helper bytes. Only the two source literals and the condition's
activation fields may differ. Local Git consistency is explicitly not proof
of a human review, protected receiving, authentic hardware or genuine native
measurements. These remain receiving responsibilities.

## Debian compatibility evidence and limitations

Read-only GitHub connector retrieval verified the exact upstream release
workflow and release API, without downloading a runtime/model. The release
workflow at llama.cpp `08c00f2becc85024ef5cb4d705e402bf9a65b0a0` uses Ubuntu
22.04 for this x64 CPU release; the archive name says Ubuntu x64. Its generic
current CPU workflow is a different build context. Original API/base64 bytes
and Git blob checks are retained in:

- `agent-reports/local-load-upstream-build-fetch.json`.
- `agent-reports/local-load-upstream-release-fetch.json`.

That evidence establishes the fixed upstream asset/build identity, not Debian
13 compatibility. The owner must actually satisfy the local condition and
retain the observed runtime version/help, attestation, library and readiness
proofs. The same upstream archive is attempted; no alternative binary or
weakened loader check is selected on failure.

CPython 3.12 with its existing pinned NumPy/PyYAML wheels is a real prerequisite.
The implementation does not assume Debian 13 ships that Python version, invent
an apt package source, install system packages or disable TLS. Missing Python,
attestation tooling, compatible wheel/loader, permission to read own process
and memory accounting, sufficient resources or permitted network access is a
precise remaining device-side blocker. Non-Debian/ARM/Windows/macOS/mobile/GPU
paths remain unsupported; inventory-only return remains useful for them.

## Test-first evidence and validation

The initial authored test failed because the new module was absent. The intake
test failed before its optional keyword existed. Subsequent fault tests exposed
missing successful-proof checks and a missing per-profile finalizer stop. Ten
further authored subcases failed before manifest, reader/wheel, metadata,
tokenizer, mapped-library and preparation-status return checks were added.
Three final regression subcases failed before preserving an explicit original
aggregate failed/unknown/not-attempted state, even when its authored per-profile
load records were complete. The derived wrapper now remains incomplete in
those cases and retains every original profile observation.
Independent review R1 then identified that an original declared commit/tree
was checked only for SHA shape. The two authored wrong-commit/wrong-tree cases
failed before the fix; intake now requires both to match actual local
`HEAD`/`HEAD^{tree}`, using the same helper as collection. Authentication flags
remain false. The failure test retained its no-native-process guard and passed
the already authored context tuple to that new Git helper.
The exact logs are retained outside the repository:

- `local-load-initial-red.log`.
- `local-load-intake-red.log`.
- `local-load-proof-red.log`.
- `local-load-preparation-red.log`.
- `local-load-aggregate-red.log`.
- `local-load-focused-green.log`.
- `local-load-offline-check.log`.
- `local-load-offline-check-after-aggregate.log`.
- `local-load-review-r1-red.log`.
- `local-load-review-r1-green.log` (initial fixture guard failure retained).
- `local-load-review-r1-final-green.log`.
- `local-load-offline-check-after-review-r1.log` (same fixture guard failure retained).
- `local-load-offline-check-final-r1.log`.

Final focused result: **59 tests and 132 subtests passed**. The cases include
an entirely authored complete readiness transcript, original byte retention,
missing/failed slots, invalid capacity/runtime/reader proof, cleanup/resource
failure, deterministic stop after prompt mismatch, and a real temporary Git
fixture proving source activation/drift checks. Temporary Git commits and review
text are explicitly fictional test material and confer no review or execution
authority.

Full existing offline command, run from the isolated worktree:

```sh
PYTHONDONTWRITEBYTECODE=1 \
  /workspace/scratch/d0fb80ffd22f/models_lang/.venv/bin/python \
  tools/check.py --base-ref f07555443d26459ffb6412c210e59b44034e4f63
```

Result: exit 0; source/archive/registry/intake/dataset validation passed;
**815 tests passed, 7 skipped, 1,317 subtests passed**; strict typing passed for
all eight package source files. One existing Starlette/httpx deprecation warning
was emitted. The full gate used only offline validators and authored fixtures,
not actual native scoring. The initial full gate (813 tests/1,312 subtests) is
retained separately from the 814-test aggregate-state correction and final
815-test rerun after R1.
The final gate covers the exact frozen source and documentation; `git diff
--check` also passed.

Independent review is complete in
`agent-reports/local-load-independent-review.md`, SHA-256
`403bdeb43e4e851fb4438f9ee11144015d48642b364ecda7ad13f665fff770dd`.
The reviewer independently reproduced the 59 tests/132 subtests and six further
authored end-to-end/failure tests, including all 18 non-completed status/slot
combinations. No unresolved substantive finding remains. That is source review,
not activation or actual device qualification.

## Integration and exact remaining actions

1. Independent source/reliability/scientific/docs review is closed on these
   exact candidate bytes. Root owns publication, applicable hosted checks,
   protected receiving and post-merge verification. Reconcile the six files onto
   the actual current main; do not overwrite concurrent intake changes. The
   reviewer checked that the existing two intake files do not conflict with
   current `35af8227bc62824fd2170e3965dbfaaa98e7fe7c`. Preserve that main's
   separately received RSS diagnostics helper. The old-base full gate is not
   the full current-main integration gate.
2. Update the existing QS-04/C2/C4 rows as **source preparation**, pending
   receiving/activation and owner receipts. Link this new doc from the current
   `docs/device-evidence-return.md` and revise its active blanket statement that
   no local native collector exists. Preserve historical archived handoff bytes.
   The new collector remains disabled, so the active instructions must not say
   the owner can already invoke an admitted native run.
3. After actual protected source receiving and independent review, prepare and
   review the narrow activation with real received commit/tree/review identities.
   Do not use placeholders or treat this implementation report as independent
   approval. Publish only through ordinary protections. No model/runtime or
   numeric resource parameter change is part of that activation.
4. Owner verifies prerequisites on the actual Debian 13 device, chooses four
   allowed CPU IDs and a fresh owned work directory, runs the activated command,
   and returns the entire original byte-bound bundle using the existing intake.
   If unsupported or failed, retain the three-slot denominator and originals.
5. Independently inspect and receive the actual device receipts. Only that can
   establish this bounded local load-readiness outcome. Text decoding fidelity,
   comparative performance, task qualification and deployment remain separate
   scientific and consumer gates.

No additional collection implementation is needed for this exact prospective
load-only condition once its reviewed source activation and device prerequisites
are satisfied. That statement does not extend to unsupported runtimes/devices
or to native decoding, benchmarking or task qualification.
