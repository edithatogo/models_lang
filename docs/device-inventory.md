# Device and runtime inventory

The QS-04 collector records what the current machine exposes without loading a
model. It uses the Python standard library and the existing conservative Linux
memory readers. No inference package is imported, installed or downloaded.
An inventory is evidence for a particular host and time, not a model support
certificate or execution permission.

## Collect an actual device receipt

Run from this repository with Python 3.11 or later. Choose a neutral alias such
as `workstation-a`; do not use a person's name, address, hostname or serial.
The alias identifies the observation for your own records. It does not
authenticate physical hardware.

Linux and macOS:

```sh
PYTHONPATH=src python3 -m training.decision_models.device_inventory collect \
  --device-id workstation-a --output /tmp/models-lang-device.json
PYTHONPATH=src python3 -m training.decision_models.device_inventory validate \
  /tmp/models-lang-device.json
```

Windows PowerShell:

```powershell
$env:PYTHONPATH = 'src'
python -m training.decision_models.device_inventory collect `
  --device-id workstation-a --output "$env:TEMP\models-lang-device.json"
python -m training.decision_models.device_inventory validate "$env:TEMP\models-lang-device.json"
```

The output must be a new file; a second observation needs another filename.
Keep the exact bytes and the printed SHA-256 together. A paired-decoder receipt
can bind these bytes using its existing
`hardware.device_observation_sha256` field. Do not edit a receipt to change a
device identity or turn an unknown measurement into an observed one.

The collector projects only allowlisted facts. It omits raw command output,
usernames, hostnames, addresses, serials, filesystem paths and environment
contents. Review your chosen alias before sharing the receipt. Source hashes
identify the collector and its reused helpers; they do not prove who ran it.

## Interpretation

| Observation | Meaning and limit |
| --- | --- |
| OS, architecture, CPU and logical/affinity counts | Values exposed to the running process. A virtual machine or translated interpreter may differ from the underlying physical host. |
| OS-visible total RAM | Memory reported by the OS. This is distinct from currently available memory and the process's effective limit. |
| Linux effective available memory | Conservative host availability and all observable cgroup-v2 ancestor limits. Incomplete or hidden accounting leaves it unknown. |
| Windows RAM | Native OS memory values. Unobserved job/process constraints leave the effective budget unknown. |
| macOS RAM | The OS-reported total from `sysctl`. Total unified memory does not establish free application or GPU capacity. |
| NVIDIA device and driver values | Fixed `nvidia-smi` management-query results, when available. GPU memory is a separate pool and is never added to system RAM. |
| Workspace disk total/free | Current filesystem capacity from `shutil.disk_usage`, without exporting its path. This does not establish that a complete model, cache and runtime will fit. |
| Python framework versions | Installed distribution metadata, read without importing the frameworks. This does not establish a functioning CPU/CUDA/Metal/NPU backend. |
| llama.cpp executable version and digest | An available binary's fixed version query and file identity. Neither option presence nor a reported revision proves native model compatibility. |
| Unknown or unavailable | Missing evidence is retained. An absent management command is not proof that an accelerator is absent or unsupported. |

Android and iOS require their own actual device/task receipt. The collector
does not relabel a mobile environment as a qualified Linux or macOS host.
Bandwidth, energy, temperature, throughput, model memory fit and task quality
remain unmeasured. A capacity comparison can reject an insufficient declared
bound; it cannot certify that a model loads or performs usefully.

## Personal-device handoff

Use the collection and validation commands above on each device. Validation
should report `"status": "valid"` and the same `receipt_sha256` as collection.
Return the unedited JSON file and its printed SHA-256 together. State the
intended model, runtime and task separately from the receipt; keep unavailable
measurements unknown.

Use the [device evidence return command](device-evidence-return.md) to export a
self-contained, non-overwriting bundle. Inventory-only returns are accepted
without model execution. If you already have a complete original portable
paired receipt, the same intake verifies its inventory and evidence-file
bindings while leaving measurement authentication and qualification to review.

The repository does not yet implement a local runtime condition or collector
for the paired model runs. The existing paired [load-only](paired-decoder-load-only.md)
and [greedy](paired-decoder-native-greedy.md) execution interfaces run only
within their received hosted workflows. Do not recreate GitHub environment
variables to run those controllers locally.

Runtime qualification on a personal device requires a separately reviewed
local condition and collector, with actual load, tokenizer/template, resource,
outcome and cleanup evidence. The inventory and installed runtime versions
remain inventory observations until that evidence is collected and reviewed.

## Hosted portability checks

The [inventory workflow](../.github/workflows/device-inventory.yml) runs focused
offline tests and actual collection on six fixed standard public runner labels:
Ubuntu x64/ARM64, Windows x64/ARM64, and macOS Intel/ARM64. It records the actual
OS/interpreter observations separately from the requested label and binds the
receipt bytes to the checked-out source and workflow run.

[GitHub's runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)
lists these labels as standard runners, free for public repositories. The job
checks public visibility before allocation and records the hosted context.
It does not select larger or self-hosted runners. Receipts stay in the job logs;
there is no dependency cache, artifact upload, model download or model call.
This workflow is separate from the existing decision-trial execution policy.
It does not widen any trained-model execution condition.

A passing inventory job establishes collector portability and an actual hosted
snapshot. It does not qualify the user's Windows workstation, Mac, NAS or phone,
nor does it turn an untested inference runtime into a supported one. Preserve
the original run and failures; subsequent runs are new observations.

## Runtime work and remaining acceptance

The [QS-04 status and evidence matrix](../conductor/tracks/qualification-system_20261229/qs04-devices-runtimes.md)
tracks inventory, native load readiness, greedy decoding, sampled/vision
extensions and independent task evaluation separately. The existing paired
controller retains its terminal evidence and owned-process cleanup. Its
readiness polling distinguishes a short HTTP probe timeout from the complete
startup deadline, and HTTP protocol errors produce a durable failed result.
Deleted mapped libraries invalidate the library witness.

Native readiness requires the exact source-bound execution condition and a
separate manual run on received main. Actual decoder activity, token fidelity,
task utility and support on another device require their own observations.
