# First native greedy observation: retained collector failure

Run: https://github.com/edithatogo/models_lang/actions/runs/52481704035

Native job: https://github.com/edithatogo/models_lang/actions/runs/52481704035/job/162357738804

Received source: `b27062e4ade3345e4dae2ff3476274f6c6dbaea1`, manual attempt 1.

## Actual result

The native job failed after the first baseline completion returned 24 tokens and EOS. The collector rejected the echoed speculative type: it expected `none`, while the pinned runtime reported `none,none`. Independent comparison found exactly this one held-setting mismatch. The pinned runtime initializes the type vector with NONE and appends the explicit CLI type, then serializes the full vector. This is a collector compatibility defect; it does not establish a model quality or paired fidelity result.

All 32 planned pairs / 64 arm slots remain accounted for: zero completed, one failed baseline and 63 unattempted. No accelerated arm ran. Preparation completed, process cleanup and rest were confirmed, and temporary assets were removed. The original receipt retains `inference_executed: null`; the saved actual completion must not be described as zero inference. The failed arm lacks a terminal resource acknowledgement and validated whole-task latency. No retrospective reclassification of that arm is made.

## Coverage

This checkpoint preserves every emitted JSON document, byte-for-byte: 29 files / 183,506 bytes. Independent review verified those identities, all 37 producer-manifest members and six collector source hashes. Both partial portable receipts validate with the original failed/unattempted outcomes.

Twelve diagnostic files are complete and independently hash verified. `runtime-help.log` retains only the exported first 8,192 of 64,511 bytes, explicitly named `diagnostics/runtime-help.log.excerpt.txt`. Its complete-file hash cannot be independently recomputed from that excerpt. No model weights are included. This is the complete bounded export, not every unexported runtime byte.

`manifest.json` is the reconstruction manifest. `evidence-manifest.json`, `receipt.json`, both method receipts, the ledger and native summary are original producer bytes. `independent-review.json` and `portable-receipt-validation.json` are derived review records. `export-records.json` retains the original parsed export records; `diagnostic-excerpts.json` retains their diagnostic bodies and coverage flags.

The repository imports an explicitly listed first-arm transaction and terminal-accounting subset, plus its coverage manifest. The complete original export is also available in the public job log linked above.

## Repository import

The local manifest identifies the 18 original JSON files present here. The complete bounded export is saved in the user Library as `models-lang-qs04-greedy-52481704035.zip` (122884 bytes; SHA-256 `6e095e67ab6424157ff643f20c80aa08a6f6353736af0e0da2a32b68c05c284c`). All omitted raw preparation and portable-receipt bytes remain there and in the public job log; this subset is not claimed as a complete Git archive.
