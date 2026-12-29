# Independent D03 wave reliability review

Reviewer: `/root/consumer_d03`. Date: 29 December 2026. Scope: read-only
inspection of the original failed rubric and rank receipts, with exact received
supervisor/worker source. No repository source was edited, no model was run,
no saved responses were scored and no workflow retry was requested.

## Conclusion

**The rubric receipt proves an RSS-observation failure during post-inference
cleanup, but it does not identify the concrete failing process or validation
branch. A specific zombie, disappearing-child or absent-VmRSS cause cannot be
established from this archive.** The missing diagnostic is a concrete source
defect: several distinct reader failures collapse to the same persisted
`ValueError` record, then the terminal fallback reports the separate missing
terminal-memory proof.

The rank receipt is a distinct failure. It contains a verified worker terminal
sample, but the worker PID still existed at the required vanished-PID check.
No process-state observation was retained at that check. The original
vanished-PID gate correctly rejected the transition; a completed row inventory
cannot replace the absent successful terminal-state evidence.

Both original supervision results remain failed. The rubric's 20 raw rows and
ranker's 256 raw rows remain diagnostic, with their full planned denominators.

## Immutable evidence and source verification

The original rubric artifact is `18151587972`, **44,878 bytes**, SHA-256
`dba8635840ebd5439c5bdb04ac581b0b1cefd103a77f506f76e72474c3f86033`.
All seven extracted members were independently compared byte-for-byte with
the ZIP. The pairs/rank archive SHA-256 is
`5a1a72e8a161050dffc247edc3b2610da2a2e86983a9a14436d82f6005fa36c5`;
all thirteen extracted members were independently compared with that ZIP.

Original files are under `evidence/d03-wave-52534037656/`:

| File | SHA-256 |
| --- | --- |
| rubric `receipt.json` | `75d6fa0e57ec6bd90f88c1935797334176b984c400d78c75197a9734112592d5` |
| rubric `supervision.json` | `6c86701304e03255046bcc0acec128cfc7e97dc32d45670d1300f25c3441f2ac` |
| rank `receipt.json` | `0318aca742967e19dd4369d0f874cb96d36a69be1b30f01850669863714b486d` |
| rank `supervision.json` | `995486dbccc34b3c4ae5342bda8398ced2c1f9386977cb63b2974c3e4b6ddd55` |

`git show 13bf4bf3c01f5048d6af091e31e5ce62c699196a:<path>` independently
confirmed the source bytes used for tracing:

| Source | SHA-256 |
| --- | --- |
| `training/decision_models/liquid_cpu_isolation.py` | `256fafcbf7b5023da877f6b89f6b93e6a69825540a017c92aaaa82f3c35fb59f` |
| `training/decision_models/liquid_cpu_canary.py` | `6442ba0da5681f5f9b06769cffbf145165eade929ea57e094e6cafc09fb4c942` |
| `training/decision_models/d03_wave.py` | `2ea4ac657d373309a3e94ce1425be32bd09a171b175712717775784a729bf35b` |
| `training/tests/test_liquid_cpu_isolation.py` | `f55f9f1a9cc54d0fccf9aaae6e6e8b2b81f617d19f5f5ca053f2fb5949cea789` |

These four files are identical in the local received-main source inspected.

## Rubric: observed sequence and limits of inference

The final receipt records `status: reserved`, `phase: native`, all twenty
rows as validated and no active request. `inference_completed_monotonic` is
**314.367549616**. It has no persisted `server_cleanup` or
`worker_terminal_memory` field. The worker log contains zero bytes.

The last service-memory observation at **314.474090315** is verified. It
identifies main PID **2887** and descendant **2899**, the same owned invocation,
private network namespace and configured manager limits. Its cgroup peak is
**1,218,150,400 bytes**; OOM and OOM-kill counters are zero in that observation.
These measurements do not establish a later successful terminal state.

At **314.474235781**, the supervisor records:

```json
{"stage":"rss","error_type":"ValueError"}
```

The server log's final entry states that it is cleaning up before exit. The
source path is `d03_wave.collect` final checkpoint, followed by
`d03_wave.decisions`' `finally` block calling `liquid_cpu_canary.stop_server`.
Only after the decision function returns does `worker` collect terminal memory
and publish `phase: worker_complete`. A missing cleanup field therefore proves
there was no completed checkpoint; it does not locate the worker at a precise
instruction inside cleanup.

`monitor_service` catches the RSS reader's original `ValueError` and persists
only its type. `_terminal_transition` then rejects the missing verified
terminal-memory sample before reaching its RSS-error-kind gate. The final
`terminal_memory_missing` reason is this separate fallback prerequisite,
not the original RSS reader's reason. The parent subsequently confirms owned
service cleanup; its manager record before cleanup still has no successful
worker exit observation.

The reader can raise `ValueError` for unavailable/ambiguous state, missing or
malformed RSS, ambiguous retired-process state, non-singleton retired tasks,
retained children or invalid integer data. The original record does not say
which branch, PID or task caused this failure. The original error type also
does not support declaring it a `FileNotFoundError` disappearance race.

## Rank: terminal sample exists, disappearance proof does not

The rank receipt records `completed`/`worker_complete`, 256 raw validated rows
and no active request. Inference completed at **408.639305369**. The verified
worker terminal-memory sample at **408.758179939** binds PID **2858** and the
correct invocation, with cgroup peak **2,774,728,704 bytes** and zero OOM counters.

A later verified live observation exists at **409.379705874**. The failed
readback at **409.636376278** has missing process namespace/mount information,
while manager settings and containment remain verified. The bounded transition
validates the terminal receipt and prior identity, then calls
`_require_vanished_pid(2858)`. Its `Path('/proc/2858').stat()` succeeds and raises
`terminal_transition_worker_still_present`. No wait-loop observation is taken;
`eligible` remains false.

The archive does not preserve the state of PID 2858 at this instant. A zombie,
another teardown stage or a still-live process cannot be distinguished from
the saved stat-presence fact. Neither the successful earlier terminal sample
nor later supervisor-initiated service cleanup proves the missing natural exit-zero state.
Accepting a live or unclassified present PID would relax the reviewed gate.

## Proven diagnostic defect and minimal proposed change

An authored offline reproduction, reusing the existing test fixtures and exact
received supervisor, injected three distinct RSS `ValueError` messages. All
three produced the identical persisted `resource_observation_failure` and the
same `terminal_memory_missing` fallback reason. The machine-readable result is
`agent-reports/d03-rss-diagnostic-loss-authored.json`. This reproduction executes
only mocked unit-test observations; it makes no claim about which cause occurred
in the native run.

The smallest supported next work package is diagnostic-only in
`liquid_cpu_isolation.py` and its existing test module:

1. Preserve a fixed, bounded RSS-reader reason code, reader stage and failing
   PID/role. Retain validated state and field-shape counts when already observed,
   without copying raw process status or unbounded exception text. Retain the
   original exception type and the original failure timestamp.
2. Keep that original failure separate from terminal-transition rejection.
   If recording a present worker's process state for diagnosis, do not use it
   to admit the transition. Diagnostic read failures must not replace the
   original failure or prevent ordinary bounded cleanup.
3. Add a fail-first regression using the existing authored `proc_tree` and
   monitor fixtures: distinct invalid-state, missing-RSS and ambiguous-retired
   cases must preserve distinct diagnostics while all remain failed. Include
   worker versus descendant roles and missing/permission-error reads. Preserve
   the existing zero-RSS, live-PID, incomplete-terminal-proof, OOM, identity,
   deadline and successful-cleanup tests unchanged.

No acceptance relaxation, grace period for an unverified live worker, zero-RSS
substitution or retrospective admission is justified by these receipts.
Improved diagnostics need independent source review and protected receiving
before another explicitly approved hosted native attempt. That new attempt's
results must remain separate from both original failures.
