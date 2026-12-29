# Independent review: D03 RSS diagnostic projection

Reviewer: `/root/science_reconciliation`. Implementation author: `/root/consumer_d03`.

## Verdict

**No unresolved substantive findings.** The reviewed patch is suitable for the remaining integration checks and ordinary protected receiving. This is a source and authored-test review; it does not qualify a native execution, explain either original native failure, approve a retry, or confer task/deployment authority.

I reviewed the three frozen candidate files read-only in `/workspace/scratch/d0fb80ffd22f/models-lang-rss-diagnostics` against actual Git commit `f07555443d26459ffb6412c210e59b44034e4f63`, tree `e7389f6a13556aac6cf8d5bbd8e2aac60ca608d0`. No author-worktree source, test or documentation file was edited. Applicable CONTRIBUTING, README and existing QS/C Conductor instructions were read; no applicable filesystem `AGENTS.md` was found in the worktree or its searched parent chain. The engineering correctness review and Ponytail complexity pass found no required structural change or new dependency.

## Exact reviewed bytes

All three file lengths, SHA256 values and Git blob identities independently match `rss-diagnostics-publication-manifest.json`.

| File | Bytes | SHA256 | Git blob |
|---|---:|---|---|
| `training/decision_models/liquid_cpu_isolation.py` | 50,889 | `faf502410e331545bd8ee4936085bf6b88674047047351c939bbab1bcc0f7bb1` | `ab63d0b371d9815465fe3b2af4b7be6203cf66cf` |
| `training/tests/test_liquid_cpu_isolation.py` | 57,121 | `14134e41f3649408c286e47f1af8979ea2fae38aa98ff35280f9b4abcc9fe066` | `dbd61c131e906cab4b72c69336e8d08617e91111` |
| `conductor/tracks/qualification-system_20261229/evidence/d03-rss-diagnostics-20261229/implementation.md` | 8,297 | `9fc1d8c4af51f0d16423c4fd86e7fd5c6cbddb81a9a5ef356e9f7b0c7e63d566` | `a526ac533e312151750edbc1181892fb5f9d7015` |

The received baseline supervisor SHA256 is `256fafcbf7b5023da877f6b89f6b93e6a69825540a017c92aaaa82f3c35fb59f`.

## Implementation and reliability assessment

- **RSS reader, source lines 728–792:** added projection records a fixed reader stage/reason, bounded PID/role, known state code and capped field/task/child counts. It retains no raw status field, unrecognized state, numeric RSS text or exception message. Diagnostics reuse reads already required by RSS traversal. The split retired-task/children guard preserves the original short-circuit condition, exception class/message, traversal and read order. The optional keyword retains the existing single-PID caller interface.
- **Original failure receipt, lines 855–865:** the existing `stage`, timestamp and exception class remain in the RSS failure record. The new projection is copied into a separate `diagnostic` field before the same terminal-transition call. No projection field participates in qualification or success admission, and the original resource failure remains separate from the terminal-transition failure.
- **Present worker, lines 473–510:** the original required `stat()` still decides disappearance. A genuine missing PID returns without opening status; an unreadable required stat preserves its exception. A known-present PID still raises `terminal_transition_worker_still_present`, including a zombie or one that vanishes before the optional read. Only on this already-rejected path does the new reader request 4,097 bytes. It parses at most 4,096 bytes and uses the extra byte solely to detect oversize input. Its returned fields and exception categories are fixed; unknown exception classes become `unclassified`.
- **Diagnostic read errors:** missing/permission/decoding/other read failures and `KeyboardInterrupt` cannot replace the already-known present-PID rejection. Existing full-monitor regressions verify failed status and final cleanup when these reads fail. No raw exception text is persisted by this new path.
- **Admission, resources and deadlines:** independent AST comparison confirms `service_command`, `_service_memory_observation`, `_memory_within_limits`, `_disappearance_readback`, `_deadline_reason`, `_terminal_memory` and `_cleanup` are unchanged. Removing only the new diagnostic assignment, dictionary field and call keywords makes the candidate `monitor_service` and `_terminal_transition` ASTs equal to the base. The 2-second/9-observation transition limits, absolute execution deadlines, successful manager exit, prior live observation, unchanged completed receipt, terminal memory/OOM checks and cleanup reserve retain their predicates. No new polling, grace interval or exception-based admission was added.

As with any instrumentation, this review does not establish identical native timing or zero measurement overhead. The new optional status read is byte-capped; it is not a new native timing measurement. No source acceptance limit was relaxed.

## Independent verification

The pinned interpreter was `/workspace/scratch/d0fb80ffd22f/models_lang/.venv/bin/python`, CPython 3.12.16 with pytest 9.0.3. Tests were run from the author worktree with bytecode/cache writing disabled:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=src:. \
  /workspace/scratch/d0fb80ffd22f/models_lang/.venv/bin/python -B -m pytest \
  -q --tb=short -p no:cacheprovider \
  training/tests/test_liquid_cpu_isolation.py \
  training/tests/test_paired_decoder_native_condition.py \
  training/tests/test_liquid_cpu_canary.py \
  training/tests/test_d03_wave.py
```

Result: **86 passed, 217 subtests passed, 1 existing skip**, in 11.89 seconds. The skip requires the separately supplied frozen D03 consumer checkout. Log: `agent-reports/rss-diagnostics-independent-tests.log`.

I additionally authored and ran `agent-reports/rss-diagnostics-independent-checks.py`, which loads the exact base supervisor in a separate in-memory module and uses only authored proc fixtures. **243 differential RSS cases** preserved returned values or exception class/message and the complete status/task/children read order. They cover every recognized process state, absent/duplicate/unknown state, valid/invalid/duplicate RSS shape and numeric values, worker versus descendant, retired-task/child ambiguity, duplicate/cyclic/invalid child PIDs, and injected read errors. For the injected read failures, the original exception instance is preserved. Diagnostic projections remain small and omit the sentinel private strings.

**12 further optional-read/presence checks** verify the exact 4,097-byte read request, oversize/invalid UTF-8 projections, safe failure categories, unchanged present-PID rejection, genuine disappearance without an optional read, and preservation of a required-stat permission exception. These checks are authored source tests, not native process observations. Results: `agent-reports/rss-diagnostics-independent-checks.json`.

The exact-base repository source-only guard and `git diff --check` also passed. Existing thirty supervisor tests are unchanged in the diff; four new methods provide the new diagnostic checks. I inspected the author's retained baseline RED result (23 failed subcases), GREEN logs and source-verification record; my independent verification does not claim that those author-run logs were produced by me.

## Scientific interpretation and remaining gates

The implementation note correctly preserves run `52534037656` as failed, with rubric's original `ValueError` and later `terminal_memory_missing` treated as distinct observations. The original archive did not retain the failing inner RSS guard, PID or state. The new fields cannot be projected retrospectively into that run. Similarly, the rank worker's retained presence does not establish a zombie state, and a possible teardown explanation remains a hypothesis.

No original native archive, receipt, model/runtime identity, metric or denominator was modified. All failed rows remain diagnostics. This candidate improves the evidence available from a future separately authorised execution; it does not demonstrate functional success, task quality, ranking benefit, distributional fidelity or deployment approval.

The integrator still owns complete applicable offline checks for the combined candidate, hosted checks, exact receiving identity, ordinary protected merge and post-merge verification. A future native diagnostic run requires its existing authorised condition and a distinct immutable receipt. No native model was executed and no actual saved-response task evaluation was performed in this review.
