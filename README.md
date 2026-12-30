# models_lang

Task-specific local model qualification, reproducible evaluation, fine-tuning and optimisation experiments.

## Cross-platform model qualification

The [Conductor programme](conductor/index.md) coordinates the discovery-only [model candidate catalogue](catalog/candidates.json), [versioned result schema](contracts/qualification-result.schema.json), native execution evidence and consumer-owned evaluation. The [current implementation track](conductor/tracks/qualification-system_20261229/index.md) records the C1–C7 work queue and acceptance criteria. A catalogue entry, passing contract check or synthetic canary does not certify task quality. Existing Intel/OpenVINO and retrieval experiments remain part of the programme.

The [qualification registry and selection interface](docs/qualification-registry.md)
provides offline validation of exact evidence records and deterministic filtering
by task, hardware, rights and measured constraints. Its [generated status page](docs/qualification-status.md)
keeps passing and failed functional observations visible. The initial registry
contains no passing task qualification, so task selection returns an explicit
`no_match`; selecting evidence never authorises model execution.

The [consumer evaluation intake](docs/consumer-evaluation-intake.md) receives the
exact Repository Standards D03 diagnostic for review, preserving its existing
evaluator, report and metric definitions. Both the original empty-response
preparation and the later ten-response collector replay remain available.
Intake returns `review_only` and does not admit a task qualification or
authorise execution. [Dataset preparation](docs/qualification-datasets.md)
adds byte-bound manifests, leakage checks and immutable export. The authored
D03 and multi-candidate pilot remain development data; independent calibration
and holdout qualification are still blocked.

The [device inventory](docs/device-inventory.md) collects privacy-minimal OS,
memory, driver and installed-runtime observations with explicit unknown states.
Its hosted portability workflow covers Linux, Windows and macOS on x64 and ARM64.
Actual model support remains a separate measured condition in
[QS-04](conductor/tracks/qualification-system_20261229/qs04-devices-runtimes.md).
The [device evidence return command](docs/device-evidence-return.md) packages
unedited inventories and optional complete portable execution receipts for
review. It supplies an intake path; the local model execution condition and
collector remain separate work.

The [paired native load condition](docs/paired-decoder-load-only.md) observes
standard, DFlash2 and DSpark readiness without generation. The separate
[frozen greedy controller](docs/paired-decoder-native-greedy.md) preserves all
32 pairs and 64 arm slots, actual token and draft-activity evidence, resource
observations and cleanup. Its received greedy execution and failed repeat are
recorded separately in the current track; sampled and vision qualification
retain their own execution and receiving conditions.

The [decision trial queue](catalog/decision-trials.json) includes Base Labs Mammoth 27B and Elephant 9B, plus NVIDIA Nemotron 3.5 Decision 8B BF16. Run `python3 training/decision_models/plan_trials.py` to resolve the pinned models, baselines and consumer task owners without downloads or inference. See the [trial plan](conductor/tracks/local-model-qualification_20261108/decision-trials-20261216.md) for native protocols and qualification steps.

The [native trial package](docs/native-decision-trials.md) supplies typed response validation, order-preserving request bundles, explicit replay and a bounded loopback recorder. Its prospective synthetic canary is separate from consumer benchmarks. Offline CI and replay do not establish model quality.

The [Liquid issue-triage canary](docs/liquid-issue-triage-canary.md) prepares the
received Repository Standards question set with explicit native median-score
semantics and a separately bound serving alias. Its eight prospective requests
cover 100 question answers; preflight and saved-response replay remain offline.
Native execution uses a separate explicit condition; consumer qualification is open.

The separate [Liquid CPU execution condition](docs/liquid-cpu-canary.md) adds
complete pre-inference token accounting, actual asset/process checks, kernel
memory isolation, absolute deadlines and interruption receipts for that frozen
workload. Package 0.3.0 preserves the older admission routes. Its manual workflow
defaults off. The owner confirmed use-specific Liquid eligibility on 29 December
2026, enabling the separate condition for the bounded synthetic canary.
[Run 52437603316 and its exact consumer replay](conductor/tracks/local-model-qualification_20261108/liquid-cpu-functional-receipt-20261229.md)
completed all eight requests and 100 structurally valid answers, with verified
terminal memory and cleanup. Every replay row required maintainer review; zero
rows were eligible for reranking. Task quality and routine service admission
remain open, and future native runs retain their explicit execution conditions.

The three requested decision trials use the [free public runner policy](docs/free-public-decision-runners.md): US$0 maximum spend, standard public GitHub CPU validation and separately reviewed bounded inference conditions. The [Nemotron CPU/offload experiment](docs/nemotron-cpu-canary.md) verified and loaded the pinned trained checkpoint and returned three complete native responses; its fourth request was interrupted at the declared 300-second native deadline. The full four-request canary remains incomplete, and further trained execution is disabled pending a separate review. The [complete receipts](conductor/tracks/local-model-qualification_20261108/evidence/nemotron-cpu-50566021716/README.md) retain all four rows and both successful and interrupted outcomes. The earlier paid A100 proposal is cancelled; unavailable free quota or capacity defers execution. No candidate is qualified by these synthetic trials.

## Current work

The active [qualification-system track](conductor/tracks/qualification-system_20261229/index.md)
now advances QS-04 devices and runtimes after the received offline verification,
evidence-registry, reproducibility and bounded D03 consumer-intake foundation. The intake
source is received in [PR #67](https://github.com/edithatogo/models_lang/pull/67),
with an explicit compatibility profile for the received D03 collector. Consumer decision/reranker utility,
independent labels, actual-device tests and measured optimisation remain
separately evidenced acceptance items.

The [current owned increment](conductor/tracks/qualification-system_20261229/qualification-receiving-20261230.md)
receives the completed 360-observation D03 report, preserves a new failed greedy
attempt and adds exact-pinned public PAWS-Wiki preparation. The exploratory
ranking result and zero conditional proposal eligibility remain separate from
task qualification. The registry retains 22 functional records and no
task-qualified configuration. Package 0.7.1 preparation applies the owner's
Apache 2.0 decision within the [documented scope](docs/licensing.md).

Existing experimental artifacts include:

- LoRA training scaffold with native PyTorch BF16 defaults and optional legacy IPEX hooks: `training/fine-tuning/intel_lora_train.py`
- Hugging Face streaming dataset helpers and tests
- LFM metadata downloader and local preflight validation
- mem0 retrieval embedding contract pinned to `LiquidAI/LFM2-ColBERT-350M`
- Bootstrap mem0 fact-extraction and retrieval-triplet dataset builder
- LFM2-ColBERT contrastive triplet fine-tuning entrypoint and local sidecar for mem0 retrieval
- Synthetic 5-step LoRA smoke training
- ONNX export for the smoke model
- OpenVINO IR conversion for the exported ONNX model

## Verification Commands

After the lightweight [development environment setup](CONTRIBUTING.md#development-and-validation),
run the complete active offline gate:

```sh
.venv/bin/python tools/check.py
```

The [checker](tools/check.py) validates source guards, the registry and generated
status, both active test directories and strict package typing. On Windows use
`.venv\Scripts\python.exe`. The following focused tests and lane-specific
experiment commands use their documented runtime environments:

```powershell
python -m pytest training\tests\test_intel_lora_config.py
python -m pytest training\tests\test_lfm_base_download.py
python -m pytest training\tests\test_mem0_lfm2_colbert_config.py
python -m pytest training\tests\test_lfm2_colbert_finetune.py
python -m pytest training\tests\test_mem0_dataset_builder.py
python training\fine-tuning\download_lfm_base_metadata.py --output-dir C:\tmp\lfm2.5-1.2b-instruct-meta-script
python training\fine-tuning\intel_lora_train.py --preflight-only --metadata-dir C:\tmp\lfm2.5-1.2b-instruct-meta-script --model-id LiquidAI/lfm2.5-1.2b-instruct
python training\mem0\lfm2_colbert_config.py --output training\mem0\mem0_lfm2_colbert_config.json
python training\mem0\build_mem0_datasets.py --output-dir training\mem0\datasets\bootstrap
python training\mem0\lfm2_colbert_sidecar.py --host 127.0.0.1 --port 8766
python training\mem0\lfm2_colbert_finetune.py --dataset-id sentence-transformers/msmarco-bm25 --dataset-name triplet --max-steps 100
python training\fine-tuning\run_lora_smoke.py --steps 5 --output-dir training\fine-tuning\lfm2.5-1.2b-intel-lora-smoke
python training\fine-tuning\export_lora_smoke_onnx.py --checkpoint training\fine-tuning\lfm2.5-1.2b-intel-lora-smoke\adapter_smoke.pt --output training\fine-tuning\lfm2.5-1.2b-intel-lora-smoke\model.onnx
python training\fine-tuning\convert_onnx_to_openvino_ir.py --onnx training\fine-tuning\lfm2.5-1.2b-intel-lora-smoke\model.onnx --output-dir training\fine-tuning\lfm2.5-1.2b-intel-lora-smoke\openvino-ir --model-name model
```

## Known Environment Caveats

- IPEX is a deprecated optional accelerator for compatible Linux runtimes. It is blocked in the current Windows/Python/PyTorch environment, so the supported Windows path is native PyTorch plus OpenVINO/NNCF.
- OpenVINO telemetry emits access warnings under `AppData\Local\Intel Corporation`, but runtime conversion succeeds.
- PyLate/FastPLAID for the mem0 ColBERT sidecar installs a Torch 2.9-aligned stack and can conflict with the OpenVINO/NNCF smoke environment. Prefer an isolated sidecar environment when running both workflows.
- `voxcpm` has unresolved environment dependency conflicts unrelated to this smoke pipeline.
