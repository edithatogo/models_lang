# Actual public CPU prerequisites

Reconciled on 20 December 2026. These files bind the actual public prerequisite
observations for `nemotron_bf16_cpu_offload_v1`; they do not contain a trained
Nemotron result or a consumer qualification.

| File | Bytes | SHA256 |
| --- | ---: | --- |
| `public-cpu-resource-preflight.json` | 5,393 | `8d0a0d365b2eee4fbe8c2046f96848db606781be3252198569667eef0d386045` |
| `nemotron-tiny-cpu-receipt.json` | 47,714 | `515deacb2a5b995e4f50773a43e69a18f0bdc9410ff107dd80effcdc1cd71984` |
| `nemotron-cpu-runtime-wheel-lock.json` | 13,458 | `1af6b68c25efb3e4919a4bc73b01523ca9cd11a415045166de1780884fd3c9d2` |

## Resource provenance

[Run 49922492259, job 153864524655](https://github.com/edithatogo/models_lang/actions/runs/49922492259/job/153864524655)
tested PR25 source `1ef3306e1e43454ef200a22bae14a103863c3b08` in synthetic
merge `d65c2ac96402ef0b87b7c75d775622584ca057e4`. The unchanged receipt is the
exact printed JSON line with its CI timestamp prefix removed and one terminal
newline. All 17 probe tests passed. Effective available memory was
15,838,965,760 bytes and free disk was 91,099,389,952 bytes, with complete
cgroup accounting. This records inventory and headroom, not full-model fit.

## Software provenance

[Run 49922400245, job 153889247717](https://github.com/edithatogo/models_lang/actions/runs/49922400245/job/153889247717),
attempt 1, tested PR26 head `9c5624ab072c7df77bd2c43f22080c42f45e2266` in
synthetic merge `993457cc9047e7d2d3a246647d8faea11841abda`. The run completed
on 17 December 2026 at 00:06:58 UTC. The preserved receipt is the exact final
JSON log line with its CI timestamp prefix removed and one terminal newline.
It is an extraction from the public CI log, not a download of the runner's
differently formatted original JSON file. No receipt field was added or edited.

The successful tiny condition records eight ordered responses, 24 attempted
and successful native forwards, twelve CPU BF16 block entries and twelve
meta exits. Every resident/offload comparison has maximum absolute error 0.0.
The receipt explicitly records random untrained weights, zero trained-checkpoint
calls, no accuracy evaluation and `qualification_status: unqualified`.
Its source, condition, protocol, fixtures and all twelve metadata assets were
independently checked against the immutable PR26 source.

## Observed wheel lock

The derived lock retains the actual archive URL, version and SHA256 for every
installed non-bootstrap distribution in the successful receipt: 42 wheels.
The complete 43-package installed inventory includes bootstrap pip, which is
excluded from the model-runtime lock. Torch 2.13.0+cpu, Transformers 5.25.0 and
Accelerate 1.15.0 match the reviewed direct versions. No GPU wheel is present.
The lock binds the exact software receipt hash above; it is derived evidence,
not an additional inference result. The full canary rechecks the complete
installed distribution set against it before constructing a model.

Both independent review and `condition_and_proofs(require_execution=False)`
validated these actual files. The runner must still establish fresh resources,
pass its separate same-runtime sharded-loader proof, verify every trained asset
and tensor, and produce its own complete four-request ledger. No historical
ZeroGPU result is copied into this new experiment.
