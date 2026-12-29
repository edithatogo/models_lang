# D03 bridge failed-execution classification correction

Author: /root/science_reconciliation. This is a source-only correction following the original fresh-wave evidence review. Independent delta review is pending.

## Minimal implementation

Liquid `server_cleanup.status == passed` moved from shared model identity verification into the successful-execution admission branch of `_part`.

An interrupted Liquid receipt with valid model/runtime/assets/source/request/token evidence now remains `failed`, with `execution_verified=false`, even when no terminal server-cleanup receipt or final manifest was emitted. A part claiming completion with passed supervision still needs passed server cleanup, the original manifest, terminal-resource/exit/cleanup verification and the existing producer receiving interface. Missing, malformed or failed cleanup cannot produce success.

All shared identity, request/response and token checks remain before the failed-execution branch. A bad identity or request/token binding still produces `invalid`. No native supervisor or resource gate changed. No actual saved-wave preparation, consumer task evaluation or native execution was run locally.

## Test-driven evidence

Three new authored regression methods cover:

- Interrupted 20-row Liquid fixture with no `server_cleanup`, worker terminal memory or manifest: preserves all raw rows and original bytes, classifies `failed`, and never calls successful receiving.
- Claimed success with missing, failed or passed server cleanup: the first two remain invalid; the positive control still passes existing terminal checks.
- Six independent source/model/runtime/asset/request/token faults in an interrupted part: each still fails at its actual identity/binding guard.

The initial run failed in the interrupted classification and three fault-reason subcases because the missing cleanup key stopped validation early: **4 failures**, with the existing success rejection controls passing. After the source change, the targeted suite passed **3 tests and 9 subtests**.

The broader focused command was:

`PYTHONPATH=src .venv/bin/python -m pytest training/tests/test_d03_wave_replay.py training/tests/test_d03_wave.py training/tests/test_d03_saved_replay.py tests/test_consumer_evaluation.py -q --tb=short`

Result: **166 passed, 2 existing integration skips, 56 subtests passed**. One intentional duplicate-ZIP warning remains. Both Python files compile and the four owned files pass the trailing-whitespace check. The pre-existing successful authored fixture now explicitly includes a passed cleanup observation, so it remains a valid claimed-success fixture under the moved gate.

## Frozen delta

Only the bridge module and its tests changed. Workflow and documentation bytes remain the previous reviewed versions. The exact patch against that frozen candidate is `agent-reports/d03-wave-failure-classification.patch`; pre-change bytes are retained in `agent-reports/bridge-before-failure-classification/`.

| File | SHA256 |
|---|---|
| `training/decision_models/d03_wave_replay.py` | `f2aa77264d761ade31089c8989a203119a3640e74e550d7ccc703925a5ead40d` |
| `training/tests/test_d03_wave_replay.py` | `78ac72500e3a708f222839237edb3fffebd1ee78b467fb7a9e6682322d6eee77` |
| `.github/workflows/d03-wave-replay.yml` | `6c3db53dedb3422af9ff8424a8a761a42db354045d5d385fadc383e4cc4f2d6a` |
| `docs/d03-wave-replay.md` | `04032166a5105980aa7cb8811594662a16f0686bcbbbd47ebcfa951886d6e89d` |

The shared source still has only the original saved-wave profile and `EVALUATOR=None`. The parent's isolated candidate owns the fresh profile/documentation additions; applying this logic/test patch preserves those independent identity-only edits. Original archives, receipts and failed native outcomes are unchanged.

