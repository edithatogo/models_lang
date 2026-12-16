---
title: Pinned elephant native canary
emoji: 🔎
colorFrom: blue
colorTo: gray
sdk: gradio
sdk_version: 6.30.0
app_file: app.py
python_version: "3.12"
startup_duration_timeout: 1h
models:
  - baselabs/elephant-1
tags:
  - mcp-server
---

# Pinned native decision functional canary

This public, synthetic-only development Space runs baselabs/elephant-1 at immutable checkpoint 2e80345f1e41b2c1eaff8ae2538c0ac657210c44 on free ZeroGPU. It accepts only four fixed call IDs, representing two support tickets repeated twice, with native choice, noul and score questions. No free-form or private input is accepted. No inference runs during startup.

Checkpoint files are checked against frozen Git metadata and actual Git/LFS content digests before loading. Source hashes and exact observed runtime package versions are checked before calls; the full resolved environment and CUDA hardware are retained. Provider-managed driver/scheduler identity is observational. The SQLite journal prevents a call ID from executing twice within one container lifetime; crashes/errors consume a slot. A rebuild or restart can clear ephemeral storage. The operator maintains a separate attempt ledger across boots, reads boot_id and receipts through get_evidence before each call, and stops after any uncertain restart. The external limit is four calls per model across this entire experiment, not four per restart. Never call the GPU endpoint for duplicate, invalid or blocked requests: use get_evidence for cached receipts. Stop at the first quota or authorization wall; no paid fallback is authorized. The SPACES_ZERO_GPU flag identifies the runtime and does not itself certify billing or available quota.

No qualification, calibrated-correctness, clinical/legal use or production admission is claimed. Native usage and confidence fields are retained without reinterpretation. Use the read-only evidence API to inspect startup state and receipts.

## Source and licences

The Apache-2.0 qev runtime is vendored from OmniJev/OneJev at 81ce62f1597c91e46767d4d02d6ac2e18534fe94 with the checkpoint's serving patch. Source bytes match hugging-apps/elephant-1 at a3e3a05f626e3bc2652a68c338ff8e1a40e18c68; its sole engine delta is the documented ZeroGPU .to("cuda") load. See qev/LICENSE and preserved source attributions. Model terms are MIT modifications AND Apache-2.0 base.

Model [LICENSE](https://huggingface.co/baselabs/elephant-1/blob/2e80345f1e41b2c1eaff8ae2538c0ac657210c44/LICENSE) and [NOTICE](https://huggingface.co/baselabs/elephant-1/blob/2e80345f1e41b2c1eaff8ae2538c0ac657210c44/NOTICE).
