# Local-model qualification programme

Current implementation: [Qualification system, 29 December 2026](tracks/qualification-system_20261229/index.md).
Current owned increment: [D03 receiving, dataset preparation and reliability](tracks/qualification-system_20261229/qualification-receiving-20261229.md).
Programme and experimental history: [Cross-platform qualification, C1–C7](tracks/local-model-qualification_20261108/index.md).

This repository owns the **model candidate catalogue, task benchmark definitions,
hardware/runtime qualification artefacts and evidence-based adaptation comparisons**.
Consumers own their records, consequential judgements and deployment approval.
Reuse existing training, retrieval and inference engines; a catalogue entry is
not device support or task fitness evidence.

## Current priorities

| Priority | Work | Owner / acceptance |
| --- | --- | --- |
| P0 | Consolidated evidence and comprehensive offline CI | `models_lang`, QS-01 |
| P0 | D03 evidence intake and useful decision/reranker evaluation | Phase 2 review-only intake; consumer-owned scorer, observations and labels, QS-03 |
| P1 | Versioned evidence registry and deterministic constrained selection | `models_lang`, QS-02 |
| P1 | Actual-device and paired-decoder qualification | Exact native evidence, QS-04 |
| P2 | Reproducible retrieval/training and measured-gap optimisation | `models_lang` plus task owners, QS-05 |
| P1–P2 | Releases, immutable archive and maintenance decisions | `models_lang` and authorised destination/admin owners, QS-06 |

The [current track](tracks/qualification-system_20261229/index.md) holds status,
acceptance criteria and remaining dependencies. The November ledger retains
historical observations. The successful Liquid CPU canary and exact replay
establish functional execution only; no candidate has acquired a task-quality
or product-admission claim from this consolidation.

The first source tranche is received in [PR #64](https://github.com/edithatogo/models_lang/pull/64).
The [current track receipt](tracks/qualification-system_20261229/index.md#received-source-and-hosted-evidence)
records its exact source, hosted checks and still-open qualification work.

## Current source and evidence increment

[Phase 2](tracks/qualification-system_20261229/index.md#phase-2--consumer-evaluation-intake)
adds [consumer evaluation intake](../docs/consumer-evaluation-intake.md) for the
exact Repository Standards D03 report. It preserves the existing evaluator,
case populations and metrics, and returns a review-only result. Initial source
is received in [PR #67](https://github.com/edithatogo/models_lang/pull/67); the
compatible collection-source profile preserves its exact newer revision.
The [current receiving increment](tracks/qualification-system_20261229/qualification-receiving-20261229.md)
records the resolved Qwen acquisition and completed original ten-response D03
native collection, its exact replay, and the separate newly failed prompt wave.
The later collector envelope preserves the original wrapper and raw report.
Independent labels, successful new paired development comparisons and utility
qualification remain open. No task qualification is created by intake.

The existing QS-03 status now records resolved Qwen acquisition and the
completed original D03 collection. PR #87 and #89 are received; their original
native failures remain visible. The [programme status](tracks/qualification-system_20261229/programme-status-20261229.json)
contains all thirteen QS/C acceptance criteria, owners, evidence and remaining
blockers, plus seven downstream compatibility findings. The saved-wave replay
uses the existing consumer evaluator and never promotes functional-only
records to task qualification.
