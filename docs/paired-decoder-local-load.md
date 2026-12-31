# Local Debian 13 load-readiness preparation

This separate QS-04/C2/C4 adapter prepares an owner-run, CPU-only load check for
the identified Debian 13 device. It loads the existing target and two drafters
under the original numeric resource limits and records readiness, template and
tokenization observations. It sends **no completion request** and measures no
text-decoding speed, output equivalence, task accuracy or ranking benefit.

**The committed source is disabled.** `plan` is available now. `run` and native
receipt intake reject until a separately reviewed activation is retained in a
received source commit. This document is not an execution receipt or an
activation. No physical device has been qualified by these authored tests.

## Exact scope and prerequisites

The condition is
`lfm3-text-load-only-local-debian13-x64-20261229`, with return profile
`paired-decoder-local-load-v1`. The observed host must report Linux, Debian
`VERSION_ID=13`, `x86_64`, a glibc version, four available CPUs in its process
affinity and complete effective memory accounting. The alias `pleiadesnas`
identifies the owner's intended device; it supplies none of those measurements.
Use a neutral alias in returned evidence if preferred.

The existing pinned archive is named `llama-b13358-bin-ubuntu-x64.tar.gz`.
Its [exact upstream release workflow](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/.github/workflows/release.yml)
builds the x64 CPU release on Ubuntu 22.04. That build platform does not
establish compatibility with Debian 13. This prospective condition retains the
archive and binary pins, verifies the upstream attestation, executes the fixed
version/help checks, records actual mapped shared-library hashes, and requires
the existing owned-process readiness checks on the owner's device. An
incompatible loader, ISA, library or runtime leaves failed or incomplete
evidence. It does not trigger a replacement binary or a relaxed check.

The owner needs an already permitted **CPython 3.12** installation with `venv`
and `pip`, plus `git`, `curl`, `tar`, `gh` with attestation support, and `taskset`.
The source does not install system packages, require `sudo`, disable TLS or
introduce another asset provider. Debian's default Python version is not
assumed to be 3.12. If that exact Python environment or the pinned reader wheels
cannot run, the current path is blocked; do not substitute another reader or
change a package hash to make collection proceed. The original GitHub and
Hugging Face download endpoints must be reachable, as must the hash-locked
reader wheel URLs already present in the repository.

The process must be able to read its own Linux `/proc` state and the complete
applicable host/cgroup memory limits. Unknown or inconsistent accounting
rejects execution. Windows, macOS, ARM, mobile and GPU paths are unsupported by
this condition. Their inventory-only return commands remain available.

| Input | Fixed identity |
|---|---|
| Acquisition and reader condition | `paired_decoder_load_condition.json`, SHA-256 `71dc9978ba80e33bb6b320540fd43f38998fc1c1abed96652c860e3a112ab087` |
| Runtime | llama.cpp `08c00f2becc85024ef5cb4d705e402bf9a65b0a0`, release `b13358` |
| Runtime archive | 24,399,188 bytes; SHA-256 `ac97406113e0873a4d74eca2281ec3915c3055c3de03502e292db72653173821` |
| Server executable | SHA-256 `742960b859e995b141a47d3f6e41112aaad3077f3ed9f7708a99741e16e56f0f` |
| Reader | CPython 3.12; NumPy 2.5.5 and PyYAML 6.0.5; existing exact source Git blobs and wheel hashes |
| Target | `LiquidAI/LFM3-1.7B-GGUF`, revision `cd0c74c575b5c416f3011b5b4c298077f26ca8c2`, QAD-Q4_0; 1,049,615,680 bytes; SHA-256 `43a7d09a0e9cba91b63eb7052488b9564569bddfd65754d2e426465e572a7452` |
| DFlash2 drafter | Revision `d061c25fbbc1c516a1e0ff077e0195bf860d2277`; 231,948,000 bytes; SHA-256 `21f902addbb3c402f022a63fc2b06f94393eccc091de3c9da7f61451ddd63707` |
| DSpark drafter | Revision `b97c93b75ee67b3dc0d59aa81f30026581e99475`; 192,662,304 bytes; SHA-256 `808008c748bb4f50b29c455ea4320cab1de84a5bda283e0c16d3a415161a4710` |
| Model licence bytes | 10,574 bytes; SHA-256 `4d28ca14dedc0b3d0fcc2b3339f0e79931faa33874f3d24f522183a8fc70068c` |

`plan` prints the full existing asset identifiers and filenames. The condition
retains the original [intended-use confirmation](https://github.com/edithatogo/models_lang/pull/33#issuecomment-7997970112)
and `personal_noncommercial_synthetic_load_readiness` purpose. It adds no
commercial, clinical, deployment or inference permission.

| Resource or observation | Unchanged requirement |
|---|---|
| Initial capacity | Four-CPU affinity; at least 12 GiB effective available memory and 4 GiB free working disk |
| Overall deadline | 3,300 seconds; preparation reserves all three fixed load phases and 60 seconds for terminal handling |
| Per-profile limits | 45 seconds to readiness, 90 seconds for metadata requests, 10 seconds cleanup, 2 seconds rest, 0.25-second polling |
| Live memory | Observed process RSS at most 8 GiB; effective available memory at least 2 GiB; missing samples fail |
| Planned profiles | `standard`, `dflash2`, `dspark`, in that order; stop after any incomplete profile or prompt-witness disagreement |
| Metadata requests | Health and properties, then apply-template and tokenize for each of the eight frozen prompts; 18 successful steps per completed profile |
| Process ownership | Fresh process group; owned loopback listener, exact executable, actual affinity, mapped-library identity and confirmed cleanup |

The existing load observer, acquisition implementation, asset validation,
resource sampler and finalizer are reused. The hosted dispatch conditions and
their GitHub-specific environment checks remain unchanged.

## Source review and activation

First receive this disabled source through ordinary independent review and
protected merging. Retain the resulting exact commit/tree and independent
review under the existing qualification track. A separate reviewed activation
must bind:

- The received disabled commit and its tree, plus the original review path and
  SHA-256.
- The preserved local condition, exact unchanged helper/source hashes and
  `debian13_x86_64_cpu_three_profile_load_only` scope.
- `inference_authorised: false`, `native_qualification: false`, and
  `admission: none`.

Its profile is `paired-local-load-activation-v1` and decision is
`manual_local_load_admitted`. Activation changes only
`NATIVE_LOCAL_LOAD_ENABLED`, the module's condition digest, and the condition's
`execution_enabled`/`received_activation` fields. The validator requires the
actual disabled commit to be an ancestor, verifies its Git tree and all helper
bytes, and requires activation/review originals retained at the executing
`HEAD`. It rejects other source changes under that activation. No arbitrary
environment variable, command-line switch or external JSON file activates it.

Local Git consistency does not authenticate the human review, protected GitHub
receiving event, physical device or measurements. Those checks remain part of
repository receiving. The activation must contain actual received identities;
there is no example approval receipt to copy into production.

Commit the separate activation candidate before checking its read-only `plan`,
then run the offline gate against the actual received disabled commit. The tests
retain explicit held conditions and real temporary Git activation fixtures,
including rejection of inference permission. Those authored fixtures do not
establish protected receiving or observations from the owner's device.

## Inspect and run on the owner device

Use the exact clean, received activation checkout, including its Git history.
Keep virtual environments, execution files and return bundles outside that
checkout. Set the four CPU IDs from the device's **actual allowed affinity**;
`taskset -pc $$` can display the shell's current affinity. Do not assume that
CPUs 0–3 exist or are available. The adapter verifies the resulting count.

This command is available in the disabled source and performs no acquisition
or native process launch:

```sh
PYTHONPATH=src:. python3.12 -B -m training.decision_models.paired_decoder_local_load plan
```

After the separate activation is received, choose an existing parent directory
owned by the invoking account and a **fresh absolute work path** beneath it,
outside the checkout. Assign `deviceLoadCpus` to the four observed allowed CPU
IDs and `deviceLoadWork` to that new path. Then run from the repository root:

```sh
PYTHONPATH=src:. taskset --cpu-list "$deviceLoadCpus" \
  python3.12 -B -m training.decision_models.paired_decoder_local_load run \
  --work "$deviceLoadWork" --device-id nas-debian13
```

Do not create GitHub Actions environment variables. This adapter uses the
`local_owner_controlled_environment` device class and refuses a hosted Actions
context. Inventory is collected during this attempt; a previously saved
inventory cannot stand in for its current observations.

Exit 0 means all three load-readiness observations and cleanup proofs were
retained. Exit 1 means the attempt ended incomplete. Exit 2 means an entry or
validation error. Inspect the retained original files rather than inferring
success from an exit code alone. All three planned slots remain visible,
including failed, unknown and not-attempted slots. Never replace failed files
or silently restart in the same directory.

The adapter removes only its own `private` directory after an ordinary failure
or handled interruption. The `evidence` directory retains original logs,
runtime/reader/asset observations, inventory, requests, responses, mode receipts
and source identities. Severe interruption or filesystem failure can leave a
partial unsealed directory or temporary assets. Preserve it for diagnosis and
confirm any owned process has stopped before manually cleaning that attempt's
private files. Do not manufacture missing terminal receipts or declare cleanup
from the existence of partial responses. A new attempt needs a new path.

## Return the original evidence

Use the same exact activated checkout for packaging and validation. A different
source revision, condition, reader or activation may intentionally fail the
identity checks. The completed or ordinarily failed attempt contains
`evidence/evidence-manifest.json` and `evidence/local-load-receipt.json`. The
latter is written last and is reconstructed from the original files. It is not
a portable paired **decoding** qualification receipt.

Choose a fresh absolute `deviceLoadReturn` path. These existing intake commands
are offline and perform no model execution:

```sh
PYTHONPATH=src:. python3.12 -B -m training.decision_models.device_evidence_intake create \
  --root "$deviceLoadWork/evidence" --inventory device-inventory.json \
  --local-load local-load-receipt.json --evidence-manifest evidence-manifest.json \
  --output "$deviceLoadReturn"
PYTHONPATH=src:. python3.12 -B -m training.decision_models.device_evidence_intake validate \
  "$deviceLoadReturn"
```

Return the **entire** new directory and its printed return-manifest SHA-256.
Every declared original file, including failure logs, is required. Keep relative
paths and original bytes. The existing limits remain 4,096 selected files,
16 MiB per file and 128 MiB total; exceeding them leaves incomplete evidence
for review and does not justify truncating a log or altering a manifest.
Different collection profiles require separate bundles.

The return tool checks complete file bindings, source/condition consistency,
the original reader/runtime/rights records and each successful readiness
transcript. It reconstructs the three-slot denominator, checks the original
resource/cleanup evidence and preserves failures. Neither this derived wrapper
nor a successful return validation authenticates measurements, licence rights
or a physical host. All qualification, deployment and authentication flags
remain false. The tool uploads nothing; use an authorised destination for raw
logs that may contain local paths.

An inventory-only bundle remains possible when native preparation is blocked.
An unsealed or damaged attempt is partial evidence and cannot be converted to a
successful local-load wrapper. Return it separately with the error and original
bytes for investigation. See [device evidence return](device-evidence-return.md)
for the common packaging rules and protected receiving process.

## Acceptance boundary

Source completion requires authored failure tests, unchanged hosted guards,
the complete offline suite and independent review. Execution readiness further
requires the actual separate received activation and compatible local
prerequisites. Local load-readiness requires the owner's original receipts and
independent receiving of them. No source test establishes Debian compatibility,
task qualification, paired decoding fidelity, performance benefit or deployment
approval. Those remain separate QS-04/C2/C4 scientific and operational gates.
