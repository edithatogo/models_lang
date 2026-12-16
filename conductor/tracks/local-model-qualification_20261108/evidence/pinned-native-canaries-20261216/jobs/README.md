# Superseded A100 preparation — cancelled, no paid execution
**Current status, 16 December 2026:** the user instructed "Use only free public runners." This paid proposal is cancelled, not awaiting approval. Maximum paid jobs and spend are zero in [cost-control.json](cost-control.json). Do not submit any archived payload. The descriptions below preserve the historical preparation and review; they are not current execution instructions. See the [active free public runner policy](../../../../../../docs/free-public-decision-runners.md).

No paid job has been submitted. These files prepare a new experiment, `pinned-native-a100-comparison-20261216-v1`, with four new requests for each of Elephant, Nemotron and Mammoth. The earlier ZeroGPU experiment remains halted at three Elephant native responses and one quota-rejected dispatch. Its fourth repeat is not being completed on another GPU.

## Concrete route and resources

Each candidate has one `hf-job-payload.json` containing the exact arguments for the Hugging Face `hf_job_run` tool. Each uses `a100-large`: one A100 80GB, 12 vCPU, 142GB host RAM and 1TB ephemeral disk. The observed price was US$0.041667 per minute, approximately US$2.50/hour. Three 30-minute maxima estimate US$3.75 compute. The proposed aggregate approval cap is US$5; no paid volume or persistent service is configured. Current price and actual lifecycle billing must be checked before dispatch. [cost-control.json](cost-control.json) is an operator plan, not an account-wide spending limiter.

| Candidate | Checkpoint revision | Selected checkpoint bytes | New native calls |
| --- | --- | ---: | ---: |
| `baselabs/elephant-1` | `2e80345f1e41b2c1eaff8ae2538c0ac657210c44` | 18,839,727,524 | 4 |
| `nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16` | `23d5cfcfa6df559b92b1d4be81c7d980055f829e` | 16,996,500,214 | 4 |
| `baselabs/mammoth-1` | `858aab610d4d124315ebf72d2f36c5e7341f758f` | 54,733,725,301 | 4 |

Every payload pins `pytorch/pytorch@sha256:a7103283ea7113e10ae5d014bd2342acebda0bc53164b2f7b1dd6eb7a766bdb6`, the verified manifest digest of `2.8.0-cuda12.8-cudnn9-devel`. The public Docker manifest and config digests were verified without pulling image layers or executing the image. Torch 2.8.0 and CUDA 12.8 are checked in the running job; actual package versions, device identity and compute capability are retained. Provider-managed drivers and scheduling remain observed runtime properties.

Base Labs uses the reviewed qev source already preserved under `../elephant/qev/`, derived from OneJev `81ce62f1597c91e46767d4d02d6ac2e18534fe94` plus the pinned model patch and the reviewed CUDA placement adaptation. Mammoth's publisher patch was byte-identical to Elephant's. Native inference is explicitly batched, bf16 with float32 readout head, noncausal `slot_lm`, no calibration and a 4096-token input bound. NVIDIA uses the exact reviewed local custom code, bf16, SDPA and `state_sees_own_question`; the loaded class source digest must match its checkpoint asset.

## Source and dependency freeze

The payload command is Python source, not a shell string. Its immutable Git source commit is embedded together with every source/config/protocol/lock file's byte count and SHA-256. The runtime fetches only those small files from that commit, verifies them before use, and installs 43 exact wheel requirements with `--no-deps --only-binary=:all: --require-hashes`. Metadata was checked against the observed native environment for CPython 3.11/3.12 on Linux x86_64; actual wheel hashes and dependency requirements are retained per candidate. Torch, Triton and the NVIDIA CUDA packages are supplied by the pinned base image rather than being installed again. A full image/package installation has not been rehearsed locally.

Checkpoint download is restricted to the pinned revision and selected inventory. Each regular file is verified against its Git blob digest; each LFS file is checked against the immutable revision's LFS SHA-256 as well as size and frozen pointer-blob identity. No floating model, source or image tag is used for execution. Reference labels are outside the exact request and are never passed to the model.

`build_payloads.py` only writes JSON. It neither submits jobs nor changes an account. The source commit is made before the concrete payload files so their immutable source reference has no self-hash cycle.

## Execution and cost bounds

Every external job has `timeout=1800` seconds and `schedulingTimeoutSeconds=300`. A shorter 1680-second bootstrap-wide alarm starts before source downloads and installation. Wheel installation is separately limited to at most 600 seconds, followed by a bounded `python -m pip check` of at most 90 seconds. Dependency conflicts stop before model download or native inference; the native subprocess only receives the remaining internal budget. On timeout, the bootstrap kills the process group and retains a bounded failure receipt. The native runner atomically checkpoints all four planned rows before native entry and after every call. If termination interrupts a later call or final log emission, the bootstrap recovers the last checkpoint: completed responses remain intact, an in-progress outcome is marked unknown, and later rows remain unattempted. No call is repeated. The platform timeout remains the final limit if a process or CUDA operation does not respond.

There are no exposed ports, web servers, volumes, private inputs, secret arguments, or forwarded Hugging Face tokens. Public model downloads explicitly use `token=False`; implicit token lookup is disabled. Each model receives exactly the four scheduled new call IDs if all steps succeed. The first setup or native error stops the job, and there is no inference retry. Planned call IDs remain in the result even when later calls are missing. `inference_attempted`, native-method entry count, successful `inference_executed` and completed response count are separate fields.

The historical proposal would have required an explicit approval before any submission. It has now been cancelled; the operator must submit zero paid jobs. An uncertain submission must be reconciled using job status/listing rather than retried. No hardware substitution, additional experiment, timeout extension, or extra job is covered by this preparation. Starting and running charges count toward the aggregate cap; cancellation remains available to the operator. The approval status recorded in the preparation files does not itself grant spending permission.

## Retrieval and interpretation

Pip, downloads and model progress are captured in an ephemeral log file. Only a bounded diagnostic tail is emitted on error. The complete native result is compressed and split into checksum-bound JSON log chunks, totaling at most 60KB and fewer than 3900 characters per line, below the connector's 80KB/4000-character limits. Both producer and decoder enforce the same 1MB decoded bound. No persistent output upload or token is required.

After a job finishes, retrieve its logs with `hf_job_logs`, save the returned JSON, and run:

```sh
python3 jobs/recover_job_artifact.py saved-job-logs.json recovered-native-result.json
```

The decoder checks chunk count/order/uniqueness, encoding, decompression size and SHA-256 before exclusively creating the result file. Missing or corrupted chunks are errors. If no native artifact exists, preserve the bootstrap failure and job lifecycle record; do not invent a model response. A timeout can leave inference outcome uncertain after the method was entered, and that uncertainty is retained rather than treated as a successful result.

The saved native answer and usage fields remain unchanged. Empty provider model echoes are kept separate from loader identity. These receipts do not become shared-runner response ledgers merely because provenance is strong. Four synthetic requests per model cannot estimate held-out accuracy, calibration or operational fitness; every result remains unqualified.

## Verification already performed

Nine offline standard-library tests passed for complete evidence round-trip, artifact bounds, missing/duplicate/corrupt chunk rejection, fresh four-call schedules, concrete payload resource/token bounds, preserved deployed source/protocol hashes and the unchanged halted ZeroGPU ledger. Tests imported no ML runtime and performed no network or inference. GPU execution, image startup and hash-locked installation for these prospective jobs remain untested. Paid execution is cancelled under the current policy.

Primary documentation: [Hugging Face Jobs](https://huggingface.co/docs/hub/jobs), [Jobs pricing and hardware](https://huggingface.co/docs/hub/jobs-overview), and the pinned publisher model/source links in the parent report.
