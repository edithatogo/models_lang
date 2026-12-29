# Independent local-device handoff documentation review

Reviewer: /root/science_reconciliation; author: /root/runtime_reconciliation. Read-only review of `docs/device-evidence-return.md`, SHA256 `7e39211204968d25be443526a6adacaf7b56527e8acb14d237b954181e78c181`.

## Outcome

No unresolved substantive factual or scope finding in the additive “Local native preparation” section. No source edits, native execution or model scoring were performed for this review.

The section explicitly leaves the local collector unimplemented and keeps inventory-only, portable-return, functional qualification, task qualification and deployment separate. It preserves the existing QS-04/C2/C4 programme, states the actual owner inputs, and does not imply that hosted/package tests qualify the user's devices. Existing inventory commands and return semantics are unchanged. No hosted GitHub-environment emulation, model-use permission, new budget or licence selection is introduced.

## Evidence checked

- The frozen canary builder uses eight authored fixtures, two repetitions and two decoder methods: 32 planned greedy pairs / 64 arm slots. It emits a prospective plan without observations.
- The exact runtime revision/release/archive/server digest match `paired_decoder_load_condition.json`. Its bounds match the documented four CPUs, 12 GiB initial effective headroom, 4 GiB working disk, 8 GiB observed RSS cap, 2 GiB ongoing available-memory floor, 3,300-second deadline, 45/90/10-second readiness/task/cleanup bounds, two-second rest and 0.25-second polling. The native controller enforces the relevant memory/disk/cleanup limits.
- The linked adapter/session/ledger/native-controller paths exist and their documented roles match the source. The portable receipt/return tool requires original identity/evidence rather than generating observations from an inventory.
- The pinned upstream llama-bench README at `08c00f2becc85024ef5cb4d705e402bf9a65b0a0`, Git blob `3760072121150eab2c33e79a1a7be8b0fec71b57`, explicitly excludes tokenization and sampling time from its timing measurements. The documentation's explanation that this is insufficient to reconstruct this repository's paired receipts is supported.
- Every relative Markdown target in the file resolves locally. OS/ISA/backend gaps are stated as remaining source/evidence needs, not as qualified native routes.

No new tests were needed for this documentation-only change. The review does not close the local collector implementation gap or the user's physical-device evidence requirement.

