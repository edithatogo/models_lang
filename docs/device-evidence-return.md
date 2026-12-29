# Return original device evidence

The offline return tool packages an inventory and, when available, original
portable paired-decoder receipts with their complete declared evidence files.
It validates the existing contracts and copies the original bytes into a new
directory. It does not run a model, install a runtime, download assets, publish
files, authenticate measurements or create a qualification record.

**Personal-device native execution remains separate.** The new
[Debian 13 load-only adapter](paired-decoder-local-load.md) supplies a distinct
x86-64/glibc CPU condition and a `--local-load` return route. Its source is
disabled pending receiving and a separate activation bound to the actual
received commit and independent review. It makes no completion request and
does not qualify decoding or task performance. The existing hosted controllers
retain their own conditions; do not emulate their GitHub environment locally.
Inventory and already permitted portable-receipt returns remain available now.

## Inventory-only return

Use a checked-out source revision and Python 3.11 or later. Run from the
repository root. Choose fresh input and output directories and a neutral device
alias. The [inventory guide](device-inventory.md) describes the observations,
their limitations and the platform-specific collection commands.

Linux or macOS:

```sh
mkdir /tmp/models-lang-device-input
PYTHONPATH=src python3 -m training.decision_models.device_inventory collect \
  --device-id workstation-a \
  --output /tmp/models-lang-device-input/inventory.json
PYTHONPATH=src python3 -m training.decision_models.device_evidence_intake create \
  --root /tmp/models-lang-device-input --inventory inventory.json \
  --output /tmp/models-lang-device-return
PYTHONPATH=src python3 -m training.decision_models.device_evidence_intake validate \
  /tmp/models-lang-device-return
```

Windows PowerShell:

```powershell
$env:PYTHONPATH = 'src'
$deviceEvidenceInput = Join-Path $env:TEMP 'models-lang-device-input'
$deviceEvidenceReturn = Join-Path $env:TEMP 'models-lang-device-return'
New-Item -ItemType Directory -Path $deviceEvidenceInput
python -m training.decision_models.device_inventory collect `
  --device-id workstation-a --output "$deviceEvidenceInput\inventory.json"
python -m training.decision_models.device_evidence_intake create `
  --root $deviceEvidenceInput --inventory inventory.json --output $deviceEvidenceReturn
python -m training.decision_models.device_evidence_intake validate $deviceEvidenceReturn
```

Success exits zero and reports `status: inventory_only` and `admission: none`.
Keep the original JSON and printed `return_manifest_sha256`. Repeated collection
uses a new directory; neither collection nor packaging overwrites an earlier
observation. Unknown memory or runtime observations remain unknown.

The generated `inventory.input_sha256` hashes the **original file bytes**.
`inventory.canonical_sha256` separately hashes the parsed inventory using the
existing compact, sorted UTF-8 JSON convention. Whitespace can make those two
hashes different. The existing observed paired-decoder producers bind original
inventory file bytes in `hardware.device_observation_sha256`. The return tool
requires that byte identity and never substitutes the canonical-object hash.

## Return already collected paired evidence

The existing [portable paired receipt](paired-decoder-qualification.md) remains
authoritative. Supply the original inventory, each observed receipt and the
original evidence manifest from one collection. No receipt is generated from
metadata, a model card, example output or an estimated resource budget.

```sh
PYTHONPATH=src python3 -m training.decision_models.device_evidence_intake create \
  --root /path/to/original-collection --inventory device-inventory.json \
  --paired dflash2-receipt.json --paired dspark-receipt.json \
  --evidence-manifest evidence-manifest.json \
  --output /path/to/new-device-return
PYTHONPATH=src python3 -m training.decision_models.device_evidence_intake validate \
  /path/to/new-device-return
```

On Windows use the same `python -m` arguments with `$env:PYTHONPATH = 'src'`.
Receipt and manifest arguments use forward-slash relative paths beneath
`--root`; the root and output arguments are ordinary local paths. Different
collection manifests require separate return bundles. Repeating `--paired`
retains separate comparison summaries; it does not pool devices or conditions.

The original manifest must have `admission: none`, an `evidence_kind` beginning
with `observed_`, and a nonempty `files` list. Each file entry has `path`, integer
`bytes` and lowercase SHA-256; optional `stable_bytes` must be true. These are
the existing native evidence manifest fields. File paths are relative to that
original manifest's directory. The complete inventory, rights-review file and
every non-null raw observation receipt digest must be present among those
declared files. The portable receipt must bind the exact original manifest and
inventory bytes. Observed OS, version, architecture and total memory must agree
with the inventory; unknown inventory observations are not filled in.

Every declared file is required, including failed-arm evidence and full logs.
A truncated diagnostic excerpt cannot replace the original log with a different
digest. Compact historical exports may therefore be insufficient for this
complete return route. Preserve them as partial evidence rather than rewriting
their manifests. A compatible original external manifest can use the same file
entry fields; another format requires a separately reviewed adapter.

The tool rejects missing or changed bytes, unstable files, duplicate receipts,
duplicate JSON keys, incomplete outcome denominators, nonfinite values,
symlinks, path escapes and filename aliases that differ only by case. It copies
only explicitly selected inventory/receipts/manifests and their declared files;
unrelated files in the input directory are not selected. Evidence bounds are
4,096 selected files, 16 MiB per file and 128 MiB total. These are return-package
bounds, not a model execution resource condition.

Success reports `status: review_only`, each receipt's original planned outcome
counts and `admission: none`. Failed, timed-out, unsupported, unknown and
unattempted outcomes stay visible. The tool does not score model outputs,
authenticate labels, verify weight bytes or runtime builds, or interpret
composite protocol/configuration digests as hashes of arbitrary files. Those
identities and claims require the original condition-specific evidence and
independent review. All qualification, execution and authentication flags in
the return summary remain false.

## Receive and review

Return the entire new directory, preserving relative paths, together with its
printed manifest SHA-256. Include the intended consumer task and any known
collection deviations separately; do not edit the evidence to add them. Keep
private raw evidence in an authorised private destination. The tool performs no
upload, issue creation or publication.

The receiving agent reruns `validate` on the returned directory. It checks every
file again and rejects unlisted additions or changed derived manifest content.
The original bytes, derived return manifest and later scientific/qualification
decisions remain separate. A zero exit code establishes package consistency,
not model fitness or deployment approval. Receiving proceeds through the
existing repository review and protected-merge process.

Creation uses a new directory and writes `return-manifest.json` last. A failure
or interruption can leave a partial directory; keep it for diagnosis and use a
fresh output path. Missing or invalid final manifests cannot validate. This
packaging implementation makes no filesystem power-loss durability claim.

## Local native preparation: the remaining QS-04 / C2 / C4 boundary

Inventory collection and return validation are ready to run using the commands
above. The held Debian 13 adapter completes source preparation for one
load-only condition; its separately reviewed activation and the owner's actual
receipts remain necessary. **Local native text-decoding and other OS/backend
conditions still need their own implementation and review.** This is the existing
[QS-04 device/runtime work](../conductor/tracks/qualification-system_20261229/qs04-devices-runtimes.md),
under [C2 hardware discovery and C4 reproducible runs](../conductor/tracks/local-model-qualification_20261108/index.md).
The following prerequisites do not create a separate programme or close that
implementation gap.

### Existing code to reuse

The [paired receipt validator](../training/decision_models/paired_decoder_receipt.py)
and [portable schema](../contracts/paired-decoder-qualification.schema.json)
already support distinct OS identities and complete planned outcome counts.
The [frozen canary builder](../training/decision_models/freeze_paired_decoder_canary.py)
defines the existing 32 greedy text pairs / 64 arm slots. The
[llama.cpp adapter](../training/decision_models/paired_decoder_llama_adapter.py)
checks exact asset bytes, template projection, returned tokens and configuration;
the [session helper](../training/decision_models/paired_decoder_llama_session.py)
prepares inert launch descriptors and retains ordered transactions. The
[ledger](../training/decision_models/paired_decoder_ledger.py) preserves failed
and unattempted slots. Their fixture paths do not issue observed receipts.

The observed-receipt implementation in
[paired_decoder_native_condition.py](../training/decision_models/paired_decoder_native_condition.py)
binds a hosted device class, source-bound GitHub context, Linux process/library
identity, actual affinity, resource samples and terminal cleanup. The separate
[load condition](../training/decision_models/paired_decoder_load_condition.json)
pins llama.cpp `08c00f2becc85024ef5cb4d705e402bf9a65b0a0`, release `b13358`,
archive `llama-b13358-bin-ubuntu-x64.tar.gz`, and server SHA-256
`742960b859e995b141a47d3f6e41112aaad3077f3ed9f7708a99741e16e56f0f`.
That executable identity does not cover a Windows, macOS or ARM build.
The current controller's hosted checks must remain intact; a local condition
needs its own source-bound entrypoint and actual device evidence.

An upstream performance report cannot fill missing receipt fields. For example,
the [llama-bench documentation at that exact runtime revision](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/llama-bench/README.md)
describes throughput timings that omit tokenization and sampling. Its output
does not supply this repository's complete paired schedule, original task/token
observations, rights review, owned-process cleanup and resource evidence.
Converting those timings into completed portable arm receipts would invent
evidence. An external collector is usable only when it retains the actual
required observations and original files described above.

### Inputs and implementation needed for one local condition

| Prerequisite | Exact input or reused source | Acceptance before local native execution |
| --- | --- | --- |
| Actual device and intended task | Original validated inventory JSON and its file-byte SHA-256; a neutral alias; intended benign task, model/checkpoint, runtime/backend and load-only or decoding scope stated separately | The condition names one actual OS/ISA/backend and binds the inventory. Unknown effective memory or runtime capability remains unknown. A hosted receipt cannot stand in for that device. |
| Runtime and asset identity | The existing load-condition manifest, adapter `ASSETS`, and original per-asset licence/rights evidence; exact local executable, libraries, model representation, tokenizer and template | Verify current file bytes, build/source provenance and the existing intended-use basis. A different build, model, representation or use receives its own review. No new root-code or model licence is selected by this guide. |
| Local execution and resource proof | Existing load/session/ledger logic and native controller's resource, terminal-handshake and cleanup invariants | Implement a local source-bound condition that can prove ownership of launched processes, observed effective capacity, runtime identity, deadlines and cleanup on the selected OS. No GitHub-variable emulation or bypass of the hosted condition. |
| Frozen experiment | Existing canary protocol, fixtures, references, arm order and receipt contract; separate sampled/vision conditions if actually required | Freeze the exact target configuration, bounds, tokenizer/stopping convention, clocks, reset protocol and full denominator before collection. Preserve failed, unsupported and unattempted arms; do not replace the existing canary with a throughput-only test. |
| Complete original return | This return tool, portable receipt validator, original evidence manifest and all referenced files | Emit original inventory, rights review, per-arm transaction/resource/cleanup evidence and full logs, then bind their exact bytes. `create` and `validate` must pass without rewriting receipts or inventing missing measurements. |
| Receiving | Existing independent agent-panel review and protected receiving route | Verify source and native collector behavior with inert-process fault tests and applicable hosted checks; receive the local condition before owner execution. Review actual returned evidence separately. Source completion does not establish functional or task qualification. |

The current hosted text condition's reference limits include four CPUs,
12 GiB minimum effective available memory before starting, 4 GiB free working
disk, 8 GiB maximum observed process-tree RSS, 2 GiB minimum observed available
memory, and a 3,300-second overall deadline. Its readiness/task/cleanup limits
are 45/90/10 seconds, with two seconds of rest and 0.25-second polling.
These are the existing condition's limits, not a claim that an inventoried
device fits or a newly authorised local budget. A local implementation must
preserve the applicable gates or receive a separately justified condition;
missing observations cannot be replaced by total installed RAM or estimates.

### OS-specific collector gaps

| Device route | Remaining source and evidence gap |
| --- | --- |
| Debian 13 x64/glibc CPU, including the intended Linux NAS | The [held load-only adapter](paired-decoder-local-load.md) reuses exact readers, acquisition, process and resource proof. Receive source and its separate activation, then obtain the owner's actual prerequisites and complete receipt bundle. No local decoding or hardware compatibility is inferred. |
| Other Linux x64 CPU | Review the actual OS/runtime condition and complete accounting before reusing the adapter. Hidden ancestor limits or an unobservable process tree cannot be treated as unlimited capacity. |
| Linux ARM64 | The same local condition and resource requirements apply; additionally verify an ARM64 runtime build and its libraries. The pinned Ubuntu x64 executable is not interchangeable. |
| Windows x64 or ARM64 | A matching native runtime/build and local collector are absent. Implement and test Windows process ownership, descendant cleanup, effective job/process memory limits, executable/library identity and timing/resource observations. The inventory's OS-visible RAM does not establish those limits. |
| macOS Intel or Apple Silicon | A matching build and local collector are absent. Bind actual process/library identity, cleanup, effective memory and clocks. CPU and Metal are separate backend conditions; total unified memory alone does not establish usable inference capacity or GPU peak usage. |
| Android or iOS | No native collection application/adapter or device resource method is supplied. A supported mobile runtime, exact model representation, app/build identity, lifecycle/termination handling and original task/resource export require a separately reviewed condition. Do not relabel a phone as a qualified Linux or macOS host. |

The owner can return the inventory now, together with the intended task and
runtime/backend, whether execution would be native or inside a VM/container,
and any preferred time/memory constraints. These are inputs for selecting the
smallest relevant condition, not instructions to run an unreviewed controller.
No remote connection or access to personal devices is required for this
handoff. The immediate implementation step for Debian 13 is actual source
receiving followed by the narrowly bound activation described in its guide.
Other selected local conditions still require their OS evidence adapter and
fault/return tests. The commands above collect and return inventory or already
permitted portable evidence; the separate local guide supplies the complete
load-only run/create/validate sequence after activation.
