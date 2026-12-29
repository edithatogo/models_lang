# Paired cleanup RSS diagnostics and explicit vision hold

## Evidence and purpose

Actual greedy run `52557531045` at received `35af8227bc62824fd2170e3965dbfaaa98e7fe7c` failed at ordinal 22 during a required cleanup RSS observation. Its preserved supervisor reports `process_tree_rss` / `ValueError` but no PID role, process state or field shape. The cause remains unknown; no inferred missing-field explanation is substituted for that receipt.

The existing `liquid_cpu_isolation._process_tree_rss` reader already records bounded optional diagnostics from the same reads. The paired cleanup caller discarded them. The seven-line source delta forwards that existing dict and retains it as `reader_diagnostic.process_tree` only when the reader fails. It introduces no new reader, process read, accepted value, failure predicate, sample schedule, deadline, cleanup rule, terminal proof or retry.

The added object contains the existing bounded PID/PID-role, reader stage, fixed process-state code, capped field/task/child counts and fixed reason categories. The existing exception class/errno/proc-entry projection remains unchanged. No raw proc path, exception text or proc content is added. Successful samples retain the previous empty diagnostic output.

## Source change invalidates the prior vision activation

The paired module is an explicit dependency of the received vision load activation. The first complete offline check correctly rejected that changed helper: 863 tests passed and one production activation test failed. That rejection was retained and reported; the old activation digest was not refreshed.

The parent then authorized an explicit source hold. Both `NATIVE_VISION_LOAD_ENABLED` and condition `execution_enabled` are now false, and `received_activation` is null. The condition digest is recomputed as `983c9a1b3e61b033755ea2a787eb28825b08d50c3d011985bc989bc67b0e9f79`. Every other condition field—including all numeric bounds, rights, models, assets, runtime and workload scope—is unchanged.

All original activation and execution evidence remains unchanged. The successful vision run at 35af remains evidence of that exact source. **Future vision dispatch on this changed source is deliberately held** until a separately reviewed activation binds its actual received disabled commit and tree. This patch does not create or claim that activation.

Only the production-stage assertion was updated to accept two strictly consistent states. Held source requires both holds, a null activation, a disabled plan and `_require_enabled` refusal before acquisition. Enabled source still invokes the full existing activation/source/Git verifier and requires the load-only permissions and exact source assertions; expected disabled revision/tree come from the retained activation rather than a permanently hardcoded historical commit. All authored positive and negative activation-history tests and wrapper tests are unchanged, verified by AST comparison.

## Isolated source and exact scope

Worktree: `/workspace/scratch/d0fb80ffd22f/paired-rss-diagnostic-35af`, detached at exact received 35af. Only five repository paths changed:

| Path | SHA-256 |
|---|---|
| `training/decision_models/paired_decoder_native_condition.py` | `8a9d584d60afc3c75a867ca3fa6c0b6971597c3ad61160b66bc75d72865a7b77` |
| `training/tests/test_paired_decoder_native_condition.py` | `fc233d66fe33f3989ad5dcc6c2c1b103573d0641c2a2b3a884e6751126e5aa02` |
| `training/decision_models/paired_decoder_vision_load_condition.py` | `3780542dfff05a284b2e8100109eab4e4754e5640a04a68334f705237a108f36` |
| `training/decision_models/paired_decoder_vision_load_condition.json` | `983c9a1b3e61b033755ea2a787eb28825b08d50c3d011985bc989bc67b0e9f79` |
| `training/tests/test_paired_decoder_vision_admission.py` | `a49a3d700192310f4c066ad9266185590fc617947e451ec52ad6e4712d2e2082` |

The exact delta is `agent-reports/paired-rss-diagnostic.patch`. File identities and observed validation are recorded in `agent-reports/paired-rss-diagnostic-verification.json`. Root's receiving candidate was not edited.

## Actual validation

- Three newly authored RSS tests failed before implementation with the missing `process_tree` field. They cover bounded missing/invalid field classification, unchanged reads/outcomes, and propagation through an owned inert worker while preserving the failed response and all remaining slots.
- All 30 focused native-condition tests passed on CPython 3.12.16, including existing terminal/cleanup/exit boundary cases.
- `paired-rss-diagnostic-differential.py` extracts the exact two original sampler/diagnostic definitions from Git commit 35af. Across 72 authored cases and both optional-diagnostic modes, all 144 baseline/candidate comparisons preserved return values or exception types/arguments, exact proc read order, headroom calls and legacy diagnostics after removing the new context. These are authored software fixtures, not native fault reproduction or model execution.
- The new production hold/state test failed before the hold change with `True is not False`. After implementation, all 35 focused vision tests passed, including the unchanged activation-history cases.
- Final complete offline gate: **864 tests passed, seven existing skips, 1,363 subtests passed**, two existing warnings, 62.14 seconds. Source/evidence guards, registry/dashboard, historical intake and dataset validation all passed. Strict typing passed across eight package source files.
- `git diff --check` passed. No archived evidence changed.

The source is frozen for the science agent's independent review. Hosted checks and ordinary receiving remain the integrator's next steps. This delta authorizes no rerun and admits no qualification. The native failure's cause remains unconfirmed; the new diagnostics can describe a future independently authorized observation more precisely.

## Reproduction

From the isolated worktree:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src \
  /workspace/scratch/d0fb80ffd22f/models_lang/.venv/bin/python -B \
  -m unittest training.tests.test_paired_decoder_native_condition -v

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:src \
  /workspace/scratch/d0fb80ffd22f/models_lang/.venv/bin/python -B \
  /workspace/scratch/d0fb80ffd22f/agent-reports/paired-rss-diagnostic-differential.py

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src \
  /workspace/scratch/d0fb80ffd22f/models_lang/.venv/bin/python -B tools/check.py \
  --base-ref 35af8227bc62824fd2170e3965dbfaaa98e7fe7c
```

All local verification uses authored/inert fixtures and source/byte validation. No actual saved-native scoring or actual-evidence report/finalize invocation, model execution, retry or remote mutation occurred in this implementation lane.
