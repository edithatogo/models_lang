# Second native greedy observation: retained resource-monitor failure

Run: https://github.com/edithatogo/models_lang/actions/runs/52484516541

Native job: https://github.com/edithatogo/models_lang/actions/runs/52484516541/job/162367106144

Received source: `1ee2f67deb6798800cc19b01cc382649e2216b90`, manual attempt 1.

## Actual result

Preparation completed and six actual completion responses were retained. The original supervisor admitted five completed arms, failed arm 005, and left 58 arms unattempted. All 32 planned pairs / 64 arm slots remain present. DFlash2 has two complete pairs out of 16 planned: both agree on returned token IDs and stop type, and both completed accelerated arms report positive proposed and accepted draft counts. DSpark has no attempted arm. These observations do not establish complete decoder fidelity or task qualification.

The held mode echoes now match the pinned runtime: baseline `none,none` and DFlash2 `none,draft-dflash2` were actually observed. The first run and its collector rejection remain unchanged in their separate archive.

Arm 005 is the accelerated chronology case. Its worker recorded a completed response and acknowledged the parent's terminal resource measurement. The parent then recorded `ValueError: native resource observation unavailable` before the next worker-exit observation. Both processes exited with code zero and cleanup/rest were confirmed for all six started arms. Temporary assets were removed. The original parent outcome remains failed; the worker's completed status is not used to override it. The missing resource field, underlying exception and process snapshot were not retained, so a particular disappearing or retired process cannot be established from this archive.

The last terminal sample for arm 005 records 2,755,985,408 RSS bytes and 14,053,384,192 available bytes. RSS is a sampled process-tree sum, not a kernel peak; shared pages may be counted more than once. No energy measurement was available. One admitted baseline chronology answer was scored incorrect under the frozen reference. Its answer and scoring remain unchanged.

## Coverage and review

The complete bounded export contains 101 original JSON documents / 400,106 bytes. Every exported chunk, decoded file size and SHA-256 identity was independently reconstructed. Thirty raw HTTP response bodies (six health responses and four transaction responses for each started arm) were verified against their retained hashes. All 119 producer-manifest members are accounted for, and six collector source hashes match the actual received source. Both partial portable receipts validate and retain the failed/unattempted outcomes.

Twenty-two diagnostic files are complete and independently hash verified. `runtime-help.log` retains only the exported first 8,192 of 64,511 bytes and is explicitly saved as `diagnostics/runtime-help.log.excerpt.txt`. Its full-file hash cannot be independently recomputed from the excerpt. No model weights are included. This is the complete bounded export, not every unexported runtime byte.

`receipt.json`, `native-summary.json`, `evidence-manifest.json`, the portable receipts, arm observations and ledger are original producer bytes. `manifest.json` is the reconstruction/coverage manifest. Receiving and independent review documents are derived records. `export-records.json` preserves the parsed original export records, while `diagnostic-excerpts.json` preserves their diagnostic bodies and coverage flags.

The repository import is an explicitly identified accounting and terminal-evidence subset. The complete raw preparation, HTTP journal and diagnostic bytes are retained in the public job log and the separate Library checkpoint. A later correction or run must use a new observation; this failed receipt is never rewritten as a pass.

## Repository import and complete checkpoint

This directory imports 63 original JSON documents / 256,641 bytes, explicitly
listed in `manifest.json`. The complete bounded export and independent review
are saved in the user Library as `models-lang-qs04-greedy-52484516541.zip`
(359,802 bytes; SHA-256
`e97d778be419766163b2085a7b7907bfc18da075ded6ef9d7b7a52013ef657a9`).
All omitted raw preparation and other HTTP-journal bytes remain there and in
the public job log. This repository subset is not a complete Git archive.
