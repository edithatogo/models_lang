# Return original device evidence

The offline return tool packages an inventory and, when available, original
portable paired-decoder receipts with their complete declared evidence files.
It validates the existing contracts and copies the original bytes into a new
directory. It does not run a model, install a runtime, download assets, publish
files, authenticate measurements or create a qualification record.

**Personal-device native execution remains separate.** The repository's paired
load and decoding controllers run only under their received hosted conditions.
A local native condition and collector are not implemented by this return tool.
Do not recreate GitHub environment variables to invoke the hosted controllers,
or relabel fictional test fixtures as observed receipts. You can return an
inventory now, or portable receipts produced by a separately permitted external
collector. This is not a turnkey local native-model test command.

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
