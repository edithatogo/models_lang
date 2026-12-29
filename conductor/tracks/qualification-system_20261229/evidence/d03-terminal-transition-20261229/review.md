# Independent review: Liquid supervisor terminal transition

Reviewer: `/root/science_reconciliation`, 2026-12-29. This reviewer did not author or modify the supervisor patch. Review scope is the benign native-worker execution and evidence lifecycle; no native model, privileged service or remote action was run for this review.

## Candidate reviewed

Working branch: `qs/qualification-receiving-20261229`; local reconstructed baseline `95e9a8cd2ed63513550e2642c9c07c714261d7d0` (remote source baseline `8d3661f98bd821644538a2691ce97b222ee51e01`). Candidate was uncommitted at review.

| Path | Initial reviewed SHA256 |
|---|---|
| `training/decision_models/liquid_cpu_isolation.py` | `bec388f37a778bb0252a48d5e37b5430cfdbb5cf9b5ae4d70768e6212151e1b8` |
| `training/tests/test_liquid_cpu_isolation.py` | `8399793dd39326a0dd0aea520c044c4786c2f589cf2760ee96a321ef2bb83feb` |

## Initial disposition: changes requested

### R1 — reject positively adverse components of the failed resource readback

**Location:** `training/decision_models/liquid_cpu_isolation.py`, initial candidate lines 491–498 (`_terminal_transition`), together with component records emitted by `_service_memory_observation` at lines 268–295.

The new resource-readback transition admits a complete failed observation if `_memory_within_limits(failed)` returns true. That predicate checks memory caps/current/peak and OOM counters only. A complete readback can have those values while recording `process_containment.verified=False`, `manager_limits_verified=False`, `memory_oom_group=0`, or a positively observed network namespace equal to the parent or different from the previously verified worker. Those observations are materially different from a missing namespace after worker exit. They are currently ignored by this gate. Likewise, arbitrary incomplete accounting is accepted without checking its cause.

A previous verified sample, an immutable completed worker receipt, and a later empty process group establish other useful facts, but do not remove a contradictory observation already obtained. The repair therefore needs to restrict the transition to retirement-compatible missing observations and reject positively adverse component evidence. Preserve the original failed readback in the supervision report. Add regression cases for the named components and prove rejection before a terminal result can be accepted.

This is an evidence-integrity and acceptance-gate finding from source review. No exploitation, external-target activity, or fabricated native measurement was used. The implementer and root were notified directly and are responsible for any repair.

**Clarification from original failure evidence:** the retained rank supervision record for Actions run `52524294766` records `manager_limits_verified=true`, actual process containment verified, `memory_oom_group=1`, valid caps/current/peak and zero OOM counters; the missing fields are the network namespace and the hierarchy's namespace/mountinfo observations. Its hierarchy has `mountinfo_readable=false`, `namespace=null`, no observations, and `accounting_complete=false`. That specific disappearance-compatible missing-observation shape should not be confused with a positive contrary observation. A bounded transition may account for those documented missing fields while continuing to reject observed adverse evidence. The archived failed run remains failed.

## Verified safeguards in the initial candidate

- The exceptional path requires a previously verified running-memory observation and a verified pre-exit worker-memory sample.
- Worker completion requires completed status, the final phase, no active load or request, and an inference-completion timestamp.
- Prior/sample/manager identities are bound to the invocation, start timestamp, worker PID, declared unit/work path, and fixed service settings.
- A genuinely absent worker PID is required. An existing PID or permission-denied stat is rejected. The cgroup must be empty.
- The canonical completed receipt is fingerprinted and must remain unchanged through manager polling.
- The retry is bounded by two seconds, at most nine manager observations, and the original active-service deadline. The deadline is rechecked after manager observation and after final memory validation.
- A terminal manager result still needs actual main-process exit status zero, no control process, a valid exit timestamp, and final OOM/peak validation.
- The enclosing `finally` still invokes bounded cleanup. Failed or unconfirmed cleanup prevents a passing supervision result.

## Independent checks performed

Command:

```text
PYTHONPATH=src .venv/bin/python -m pytest training/tests/test_liquid_cpu_isolation.py -q --tb=short
```

Initial result: **29 passed, 112 subtests passed**, exit zero, 0.22 seconds of pytest time. Existing tests cover the positive retirement path, wrong identities and clocks, OOM/over-limit observations, permission failures, changing receipt, non-empty group, live PID, the two-second/original deadlines, slow manager reads, final-memory deadline crossing, and mandatory cleanup. They did not cover R1's non-memory component contradictions in the initial candidate.

These are offline orchestration tests with authored fixtures. They do not demonstrate a successful native rerun, systemd timing behavior on a hosted runner, model-quality improvement, or task qualification. Historical failed native evidence remains failed; a new successful run must have its own original receipts and protected receiving evidence.

## Follow-up: R1 resolved, source review accepted

The author repaired R1 and froze the two paths before follow-up review. The reviewer did not change source or tests. Final reviewed candidate:

| Path | Final reviewed SHA256 |
|---|---|
| `training/decision_models/liquid_cpu_isolation.py` | `256fafcbf7b5023da877f6b89f6b93e6a69825540a017c92aaaa82f3c35fb59f` |
| `training/tests/test_liquid_cpu_isolation.py` | `f55f9f1a9cc54d0fccf9aaae6e6e8b2b81f617d19f5f5ca053f2fb5949cea789` |

The new `_disappearance_readback` gate checks actual containment, manager verification, exact worker/group/parent identities, OOM-group semantics, valid memory counters and caps, and network identity. A full observation may omit process namespace/mount metadata only in the documented disappearance shape. A complete accounting record still needs integer effective available memory. A `FileNotFoundError` alternative is constrained to the exact minimal error record shape. The failed readback's manager properties are also bound to the initial owned invocation and fixed settings before any terminal result is accepted.

Ten additional negative subcases cover adverse manager, containment, OOM-group, observed network, arbitrary incomplete accounting, bad cgroup namespace, unavailable effective memory, and absent/invalid required max counters. A positive regression preserves the established meaning of a nonzero `memory.events.max`: it is not treated as an OOM by itself.

The independent rerun of the command above passed: **30 tests, 122 subtests**, exit zero, 0.20 seconds of pytest time. `git diff --check` for both paths also passed. This reviewer did not independently rerun the author's broader reported 158-test focused group; the numbers here state exactly the tests run by the reviewer.

A read-only invocation of the new gate against the retained original rank readback confirms compatibility with its documented missing-process-metadata shape. The archived supervision JSON still reports **failed**. This check did not replay the full supervisor, modify the archive, manufacture a prior live sample, or convert the failed execution to a success.

**Disposition:** no unresolved substantive finding remains in the assigned source review of the transition identity, completed receipt, resource admission, deadlines, and cleanup. The patch is suitable for the ordinary protected receiving process and a new authorised hosted native execution. This is source acceptance only. Hosted execution of the exact candidate, full repository validation, protected merge and post-merge checks remain the integrator's gates. Functional or comparative task qualification must use new original execution receipts and the unchanged scientific criteria.
