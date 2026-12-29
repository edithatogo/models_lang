# mem0 LFM2-ColBERT Integration

This directory targets `LiquidAI/LFM2-ColBERT-350M` for mem0 retrieval. A model
identifier alone does not pin its weights or qualify retrieval performance.

LFM2-ColBERT-350M is a late-interaction retriever, not a conventional
single-vector embedding model. The mem0 integration should therefore use a
ColBERT adapter or sidecar for token-level document/query embeddings and MaxSim
scoring. Chroma can still hold memory records and metadata, but retrieval
scoring must run through the ColBERT index/adapter layer.

The pipeline has two fine-tuning stages:

1. `LiquidAI/lfm2.5-1.2b-instruct` LoRA fine-tuning for strict JSON fact
   extraction from dialogue.
2. `LiquidAI/LFM2-ColBERT-350M` retrieval fine-tuning on query, positive
   document, and negative document triples for mem0 search quality.

Generate the checked config with:

```powershell
python training\mem0\lfm2_colbert_config.py --output training\mem0\mem0_lfm2_colbert_config.json
```

Build the bootstrap mem0 datasets with:

```powershell
python training\mem0\build_mem0_datasets.py --output-dir training\mem0\datasets\bootstrap
```

This writes:

- `fact_extraction.jsonl`: LFM chat-template examples that map dialogue to strict JSON facts.
- `retrieval_triplets.jsonl`: query, positive memory, and negative memory triples for ColBERT.
- `sidecar_documents.jsonl`: memory records ready for `/documents/upsert`.
- `manifest.json`: counts and file names for verification.

Install and run the sidecar:

```powershell
pip install -r training\mem0\requirements-colbert-sidecar.txt
python training\mem0\lfm2_colbert_sidecar.py --host 127.0.0.1 --port 8766
```

By default the sidecar lazy-loads PyLate and `LiquidAI/LFM2-ColBERT-350M`.
This lets `/health` and `/mem0/config` come up immediately; the first
`/documents/upsert` or `/search` request loads the actual ColBERT model and
PLAID index. Use `--eager-load` only when you want startup to block until the
model is fully initialized.

The sidecar exposes:

- `GET /health`
- `GET /mem0/config`
- `POST /documents/upsert`
- `POST /documents/delete`
- `POST /search`
- `GET /documents/{document_id}`

`POST /documents/upsert` accepts memory records as:

```json
{
  "documents": [
    {
      "id": "mem0-memory-id",
      "text": "memory text to retrieve",
      "metadata": {
        "user_id": "user-123"
      }
    }
  ]
}
```

Runtime note for this Windows environment: installing `pylate` succeeds and the
sidecar starts, but PyLate currently installs a Torch 2.9-aligned FastPLAID
stack and pip reports version conflicts with the existing OpenVINO/NNCF smoke
environment. Keep the sidecar dependency set isolated if OpenVINO/NNCF
quantization work is running in parallel.

`POST /search` accepts:

```json
{
  "query": "what memory should I retrieve?",
  "k": 10
}
```

### Storage ownership, interruption and recovery

Run one sidecar process per **index folder and metadata file** on a local
filesystem. The adapter holds operating-system advisory locks for its lifetime
and serializes requests within that process. Another adapter or process using
either resource is refused, including resolved directory aliases. Locks release
on shutdown or process exit; the persistent lock files must not be deleted.
Use distinct folders and metadata files for separate services. Multiple Uvicorn
workers sharing storage, network filesystems, hard-linked metadata and a native
index directory that is a symlink are unsupported. The metadata file must not
sit inside the native index directory or replace a sidecar control file.

Before an operation can change PLAID, the sidecar writes and flushes
`.sidecar-dirty`. It commits JSONL metadata by atomic replacement, writes
`.sidecar-state.json` with the model/checkpoint, index/storage locations and
metadata digest, then clears the dirty marker. If index mutation, metadata
replacement or state recording fails, searches and further ordinary mutations
stop. Restart retains that condition. Metadata reads expose the last committed
JSONL records and do not assert that the index is usable.

To recover after inspecting the failure, send an explicit rebuild:

```json
POST /documents/upsert
{"documents": [], "rebuild": true}
```

This replaces the index using the committed metadata. An update that failed
before its metadata commit is absent; if metadata committed before a later
state-recording failure, the committed update is retained. Rebuild errors leave
the marker in place. Do not remove the marker to make the service appear ready.
Unavailable/recovery-required operations return HTTP 503. The default lazy
startup allows this recovery request; eager startup refuses an unverified store.

Supply `--model-revision` with the model's exact 40-character checkpoint commit
for a storage binding that can be checked on reopening. The value is forwarded
to the existing PyLate model loader. A changed model/revision, changed metadata,
missing native index directory, malformed/missing state, or a previously
unpinned model requires an explicit rebuild. Legacy storage without state may
also be deliberately rebuilt at first load with `--override-index`; that flag
does not silently repair a persisted interrupted transaction. An omitted revision
still permits exploratory first-use behavior, but cannot verify model identity
on a later reopen.

Updating an existing document ID rebuilds the retained/updated document set,
avoiding an assumption that the engine's append operation replaces old vectors.
Deletion uses the same rebuild boundary and is idempotent for unknown IDs:

```json
POST /documents/delete
{"document_ids": ["mem0-memory-id"]}
```

The response reports the retained `indexed_count`. Deleting the last document
commits an empty metadata store and index; subsequent search returns no results.
An index result with no matching metadata invalidates serving until rebuild.

These guarantees concern sidecar operation ordering and recovery on **process
interruption with cooperating local owners**. They do not make the opaque PLAID
files and JSONL one transactional database, verify every index byte, qualify
model weights, prove engine flush behavior under power loss, or establish native
retrieval quality. Directory flushes are used where Python exposes them; Windows
does not expose the same directory-fsync operation. The offline tests use fake
index/model objects and bounded subprocess interruption. Actual PyLate/runtime,
Windows/macOS and retrieval-quality qualification remain separate evidence gates.

Run the retrieval fine-tune stage with a Hugging Face triplet dataset:

```powershell
python training\mem0\lfm2_colbert_finetune.py --dataset-id sentence-transformers/msmarco-bm25 --dataset-name triplet --max-steps 100 --output-dir training\fine-tuning\lfm2-colbert-350m-mem0
```

For a reproducible training request, also supply `--model-revision` and
`--dataset-revision` with exact immutable commits. These flags are passed to the
PyLate model and Hugging Face dataset loaders. Omitted revisions preserve the
exploratory CLI behavior and do not supply qualification evidence. Keep the
resolved assets and runtime environment in the qualification receipt.

The trainer validates and normalizes every triplet, then assigns entire query
groups to training or validation with an explicit `--seed` (default `42`).
`--eval-ratio` counts distinct groups, so the resulting row fraction may differ.
Use `--group-field source_id` (or the appropriate family/source column) when that
is the unit that must stay independent. Group values must be non-empty strings;
the script rejects datasets with fewer than two groups and rejects identical
normalized queries that cross the training/validation boundary. This does not detect paraphrases or
establish independence of shared documents; the study owner must define and
audit the appropriate groups. Metadata columns are removed from training inputs.

The seed is applied before model construction and to the Trainer's model and
data seeds. A final validation evaluation runs after training and its metrics
are saved by the Trainer. The validation partition is development evidence, not
an independently adjudicated final test set. Base-versus-adapter comparisons,
retrieval recall/ranking metrics, runtime reproducibility and final holdout
qualification remain open. No model training or inference was run for the
offline configuration and regression checks.
