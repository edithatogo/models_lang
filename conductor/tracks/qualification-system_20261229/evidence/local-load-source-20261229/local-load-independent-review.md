# Independent review: held Debian 13 local load adapter

## Disposition

**Accepted for source integration after resolution of R1.** No unresolved
substantive implementation, scientific-boundary, reliability or documentation
finding remains in the six reviewed paths. This is an independent source
review by `/root/consumer_d03` of `/root/science_reconciliation`'s implementation.
It does not activate execution, authenticate a device or admit qualification.

The reviewed checkout is `models-lang-local-load`, based on received commit
`f07555443d26459ffb6412c210e59b44034e4f63`. The intended integration target is the
actual subsequent main, `35af8227bc62824fd2170e3965dbfaaa98e7fe7c`. The two modified
existing intake files are byte-identical between those baselines; the four new
paths are absent from both. No source-file conflict was found. The parent must
integrate these six paths onto current main and run the current complete gate.
The author's full offline result on the older base is not the full 0.7.0 gate.

## Exact reviewed files

| Path | SHA-256 |
|---|---|
| `training/decision_models/paired_decoder_local_load.py` | `a11f758573aa76ce918acfdda4eb03052a153c53363a29aa570d74adb3f0ae9b` |
| `training/decision_models/paired_decoder_local_load.json` | `4177c72ff6bbffea461d2c80a0807d1c813c90b2ce22a9049952823b832512bf` |
| `training/tests/test_paired_decoder_local_load.py` | `7b40691582c0ccdc4c784da3b58d1c0efdc202c2d8d8a5018fa1b9dcf8772305` |
| `training/decision_models/device_evidence_intake.py` | `f2d49ff155ef906aa59a95aac152aec0c79dfcd7ebea6aa2c733d7b4bc379c1c` |
| `training/tests/test_device_evidence_intake.py` | `d374d0bdab8447e5bd6b12f59a881751e0ee1123e27e0b5e2ba53f83855534dc` |
| `docs/paired-decoder-local-load.md` | `81d16e6a9b9df717277bd4eb00c6d665f0f654a7c36016f4027ac523ef2502db` |

Full byte lengths, Git blobs, unchanged-helper comparisons, upstream source
checks and validation details are retained in
`local-load-independent-checks.json`. The review read the existing contributor
guide, README and both Conductor tracks. No applicable `AGENTS.md` was present
in the tracked repository or inspected parent directories. Existing source,
archive immutability, provenance and separate native-execution policies apply.

## Finding and resolution

**R1 — original checkout identity consistency, resolved.** At the earlier
module digest `2a9bee614936662f6a0282e9b9c86cb897186e774c3c8f5d5c8d3e4e4b8ae9c2`,
return validation accepted any nonzero, correctly formatted commit and tree.
The supplied authored transcript used nonexistent illustrative identities.
This conflicted with the actual collector's recorded clean `HEAD`/tree and the
documented requirement to use the same activated checkout for intake.

The author added one `_source_identity()` helper, reused by collection and
intake. Intake now requires both original identities to equal actual local
`HEAD` and `HEAD^{tree}`. The original red test contains two failing mismatch
subcases; the repaired cases pass. The reviewer independently checked both
mismatches again. No remote receiving, human review, hardware or measurement
authentication is inferred; those flags remain false. The native-process guard
in the authored failure test remains present; its already fictional context
tuple is supplied to the new local Git helper.

The author's separate aggregate-state correction was also reviewed. An
original aggregate `failed`, `unknown` or `not_attempted` state cannot become
completed merely because all three per-mode transcripts are complete. Original
mode observations remain available as diagnostic evidence.

## Implementation and scientific scope

The adapter reuses the existing pinned acquisition/reader path, runtime launch
builder, owned-process load observer, resource sampler and three-slot finalizer.
It does not add a completion endpoint, scoring algorithm or runtime dependency.
The source literal is false, the condition execution flag is false, and the
retained activation reference is null. Actual `plan` remains inert, while both
native collection and native return validation reject the held condition.

The separate local scope is Debian 13, Linux x86-64, glibc and CPU only. Host
facts come from the actual inventory and libc observation; a device alias cannot
fill missing hardware evidence. Initial four-CPU, 12-GiB effective-memory and
4-GiB disk requirements, live 8-GiB RSS/2-GiB headroom bounds, original phase
deadlines and cleanup semantics are retained. Hosted environment checks and
execution switches were not modified.

The exact target/drafter revisions, weights, licence, runtime archive/server,
reader Git blobs and wheel identities remain inherited from the original
condition. The reviewer independently decoded and rehashed the saved upstream
release workflow bodies against their Git blobs and checked the release API
asset identity. The Ubuntu-named archive and Ubuntu 22.04 build context establish
upstream identity only. They do not establish Debian 13 loader, ISA or library
compatibility. No runtime or model archive was downloaded by this reviewer.

The return profile remains review-only and distinct from portable paired
decoding qualification. It admits no task fitness, decoding equivalence,
distributional fidelity, acceleration, model ranking or deployment claim. Eight
frozen template/tokenization witnesses are metadata observations, not inference
answers or independent evaluation cases. The three planned modes remain in the
denominator, including failed, timed-out, cancelled, unsupported, unattempted
and unknown states.

## Reliability and original evidence

The reviewer traced collection, finalization, sealing and common intake. Source
activation binds the actual retained disabled commit/tree, original review,
condition projection and unchanged helper bytes. It accepts only the two
declared module-literal changes and condition activation fields. Local Git
consistency remains explicitly separate from authenticating the review or a
protected receiving event.

Intake verifies original manifest members, file lengths and digests before
creating output. Completed readiness requires original launch/start, response
bytes, fixed requests, runtime properties, token witnesses, host/capacity,
runtime/reader/asset and cleanup proofs. A new manifest cannot make changed
response bytes or a missing successful step valid. The output is reconstructed
from originals, preserves their bytes and rejects replacement of an existing
bundle. The common inventory and portable-paired paths retain their earlier
shape; mixed collection profiles reject.

The review did not add a new elapsed-time tolerance. The unchanged observer
enforces live readiness/task deadlines and cleanup. Aggregate elapsed time also
includes sampling, cleanup and rest, and is retained as an observation. A
review-only wrapper does not independently authenticate actual timing, hardware,
rights or measurements.

The documentation states required CPython 3.12 and pinned-reader prerequisites,
fresh owner-controlled work/output paths, unsupported devices, original-file
return, no overwriting, ordinary failures and severe-interruption limitations.
The relative device-return link resolves. Unsealed or damaged evidence is
returned as partial evidence, never manufactured into a completed receipt.

## Independent validation

The reviewer made no edits to author-owned source. Using CPython 3.12.16 and
pytest 9.0.3, with bytecode and pytest caching disabled:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=src:. \
  /workspace/scratch/d0fb80ffd22f/models_lang/.venv/bin/python -B -m pytest \
  -q --tb=short -p no:cacheprovider \
  training/tests/test_paired_decoder_local_load.py \
  training/tests/test_device_evidence_intake.py \
  training/tests/test_paired_decoder_load_condition.py
```

Result: **59 tests and 132 subtests passed in 1.31 seconds**, with the three
changed R1 source/test hashes unchanged before and after execution. The original
log is `local-load-independent-focused-final.log`.

The reviewer also inspected the author's final full-gate log,
`local-load-offline-check-final-r1.log`: **815 tests, 1,317 subtests, 7 skips and
one existing dependency warning**, followed by strict typing success in eight
package files. That is the author's complete offline run on the f075-based
candidate, not an independently repeated full run or the later 0.7.0 integration
gate. The earlier failed full run caused by the new Git identity helper meeting
the fixture's Popen guard remains preserved; the guard itself was retained.

Six additional authored-fixture tests in
`local_load_independent_checks.py` passed in 0.975 seconds. They exercised a full
common-intake roundtrip, every original byte, held-source rejection, prevention
of overwriting, changed manifest-member bytes, four original-step faults, both
checkout-identity mismatches and all 18 non-completed status/slot combinations.
All original slot statuses survived and no authority flag became true. These
fixtures are explicitly fictional; no actual saved native response was scored.
The original result is `local-load-independent-fixtures.log`.

`git diff --check` passed. Twelve existing hosted/resource helpers match the
author's f075 base. One of those helpers, `liquid_cpu_isolation.py`, has since
changed on 35af through the separately received diagnostics repair. It must be
retained from current main; the future activation must bind the actual new
receiving source rather than copying the old helper hash.

## Receiving and remaining gates

The integrator must run the current complete offline and hosted gates after
applying these six paths to current main. Update the active common device-return
documentation and existing QS-04/C2/C4 status to link this **disabled source
preparation**; preserve historical handoff bytes. Existing current documentation
that says no local collector exists needs that integration update.

Source receiving, a separately reviewed activation with real identities,
compatible owner-device prerequisites, actual original device receipts and
independent receiving of those receipts are distinct remaining steps. The
observed absence of administrative protection on models_lang main remains an
owner/admin issue; this review supplies no protection setting, bypass or proof
of protected merging. It does not select a root licence or authorise publication
of private device logs.

No native model execution, acquisition, Actions dispatch, remote write,
actual-response scoring, source activation or qualification admission was
performed in this review.
