---
title: Pinned nemotron native canary
emoji: 🔎
colorFrom: blue
colorTo: gray
sdk: gradio
sdk_version: 6.30.0
app_file: app.py
python_version: "3.12"
startup_duration_timeout: 1h
models:
  - nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16
tags:
  - mcp-server
---

# Pinned native decision functional canary

This public, synthetic-only development Space runs nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16 at immutable checkpoint 23d5cfcfa6df559b92b1d4be81c7d980055f829e on free ZeroGPU. It accepts only four fixed call IDs, representing two support tickets repeated twice, with native choice, noul and score questions. No free-form or private input is accepted. No inference runs during startup.

Checkpoint files are checked against frozen Git metadata and actual Git/LFS content digests before loading. Source hashes and exact observed runtime package versions are checked before calls; the full resolved environment and CUDA hardware are retained. Provider-managed driver/scheduler identity is observational. The SQLite journal prevents a call ID from executing twice within one container lifetime; crashes/errors consume a slot. A rebuild or restart can clear ephemeral storage. The operator maintains a separate attempt ledger across boots, reads boot_id and receipts through get_evidence before each call, and stops after any uncertain restart. The external limit is four calls per model across this entire experiment, not four per restart. Never call the GPU endpoint for duplicate, invalid or blocked requests: use get_evidence for cached receipts. Stop at the first quota or authorization wall; no paid fallback is authorized. The SPACES_ZERO_GPU flag identifies the runtime and does not itself certify billing or available quota.

No qualification, calibrated-correctness, clinical/legal use or production admission is claimed. Native usage and confidence fields are retained without reinterpretation. Use the read-only evidence API to inspect startup state and receipts.

## Source and licences

The three checkpoint-owned Python files were reviewed at the stated immutable revision. Local-only loading explicitly permits this code and verifies its bytes. Native system_one uses state_sees_own_question with SDPA. Model materials are OpenMDW-1.1; LICENSE and NOTICE are obtained from the pinned snapshot.

Model [LICENSE](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16/blob/23d5cfcfa6df559b92b1d4be81c7d980055f829e/LICENSE) and [NOTICE](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16/blob/23d5cfcfa6df559b92b1d4be81c7d980055f829e/NOTICE).
