# D03 RSS failure diagnostics — 29 December 2026

Status: **source candidate; independent review, protected receiving and hosted
verification pending**. Owner: `models_lang`, QS-03/QS-04 and C4. Implementation
author: `/root/consumer_d03`. This is a diagnostic change to the existing
supervisor, not a new execution condition or a qualification decision.

## Evidence motivating this change

[D03 wave 52534037656](https://github.com/edithatogo/models_lang/actions/runs/52534037656)
ran source `13bf4bf3c01f5048d6af091e31e5ce62c699196a`. Its rubric supervision
failed after twenty raw responses. The original RSS failure records only
`stage: rss` and `error_type: ValueError`; the separate terminal fallback
records `terminal_memory_missing`. There is no retained failing PID, state or
reader branch. The concrete native RSS failure cannot be inferred from this
archive. Its original rubric ZIP is artifact `18151587972`, 44,878 bytes,
SHA-256 `dba8635840ebd5439c5bdb04ac581b0b1cefd103a77f506f76e72474c3f86033`.

The same wave's rank receipt contains 256 raw responses and a worker terminal
sample, but supervision rejects `terminal_transition_worker_still_present`.
The successful PID-presence check has no saved process-state observation.
Its pairs/rank ZIP SHA-256 is
`5a1a72e8a161050dffc247edc3b2610da2a2e86983a9a14436d82f6005fa36c5`.
A zombie or other teardown state is a possible explanation, not an established
observation. Both supervision results remain failed. Their rows remain
diagnostic and their planned denominators remain intact.

## Exact source boundary

This isolated candidate starts from received commit
`f07555443d26459ffb6412c210e59b44034e4f63`. Its baseline supervisor is identical
to the source used in the failed wave.

| Path | Baseline SHA-256 | Candidate SHA-256 |
| --- | --- | --- |
| `training/decision_models/liquid_cpu_isolation.py` | `256fafcbf7b5023da877f6b89f6b93e6a69825540a017c92aaaa82f3c35fb59f` | `faf502410e331545bd8ee4936085bf6b88674047047351c939bbab1bcc0f7bb1` |
| `training/tests/test_liquid_cpu_isolation.py` | `f55f9f1a9cc54d0fccf9aaae6e6e8b2b81f617d19f5f5ca053f2fb5949cea789` | `14134e41f3649408c286e47f1af8979ea2fae38aa98ff35280f9b4abcc9fe066` |

No worker, workflow, model, data, resource limit, receipt history or scientific
metric is changed. The existing paired-decoder caller still uses the compatible
single-PID RSS-reader interface.

## Diagnostic contract

The RSS reader projects fields that its existing traversal already observes.
On a caught RSS error, `resource_observation_failure.diagnostic` retains a
fixed reader stage/reason, bounded PID and worker/descendant role, and a small
shape projection. The original failure timestamp and exception class remain
in the original failure record. Terminal fallback evidence stays separate.

| Field | Meaning and bound |
| --- | --- |
| `diagnostic_only` | Always `true`; no diagnostic field is consulted for admission. |
| `pid`, `pid_role` | Observed PID in 1–2,147,483,647, otherwise null; role is worker or descendant. This projection does not introduce a PID acceptance rule. |
| `reader_stage`, `reason` | Fixed source-defined strings distinguishing state, RSS shape/integer, retired-process, task-list, child-list and child-PID failures. |
| `state` | A recognized existing state code (`R`, `S`, `D`, `T`, `t`, `X`, `Z`, `P`, `I`), otherwise null. No unknown state text is copied. |
| `state_fields`, `rss_fields` | Counts capped at two; two means two or more. Null means not observed. |
| `rss_columns` | Count capped at four when exactly one RSS field exists; four means four or more. |
| `rss_kib` | Whether the single, three-column RSS field uses the existing `kB` unit; otherwise null. |
| `task_count`, `child_count` | Counts from an already completed relevant read, capped at 129; 129 means 129 or more. A lazy task iteration is not materialized to obtain a count. |

If the existing vanished-PID check finds a still-present worker, the supervisor
continues to reject that transition. Before raising the same rejection it
records `terminal_transition.present_worker`, a diagnostic-only status
projection. This optional read takes at most 4,097 bytes: up to 4,096 bytes for
parsing plus one oversize sentinel. `status_bytes` is the bytes read, not an
assertion of the complete file size. Oversize input has `status_too_large` and
is not parsed. It stores no raw status, command line, process name, environment,
exception message or RSS value.

Missing, permission, decoding or unexpected diagnostic-read failures retain
only a fixed exception category and cannot replace the original present-PID
rejection. A diagnostic `KeyboardInterrupt` also preserves that already-known
failure and allows cleanup. A PID that disappears between the required stat
and this optional read still fails the original check. No polling or additional
transition grace is added.

## Preserved acceptance and cleanup

The existing RSS validation predicates, traversal order, retirement conditions
and exception messages are retained. The original short-circuit retired-task
check is expressed as two steps only to distinguish an invalid task inventory
from a retained child; the same child read occurs under the same condition.

All thirty existing supervisor tests and their helpers are unchanged, as
confirmed by parsed-source comparison. The service command, resource-observation
validation, memory limits, absolute deadlines, terminal-memory proof and cleanup
functions are unchanged. A present PID still fails immediately, regardless of
its diagnostic state. Successful natural exit, identity, empty cgroup,
unchanged completed receipt, final memory proof and cleanup remain required.
Diagnostic read errors are tested through the complete monitor failure path.

## Test-first verification

Four new test methods were added before implementation. Their initial run
failed because the reader had no diagnostic interface and the original
supervision records omitted RSS details and present-PID state. A subsequent
replay of the final authored tests against the exact unchanged baseline source
also fails as expected: pytest exit 1, **23 failed subcases, 4 parent tests
passed, 30 deselected**. This replay replaces the module only in a test process;
it does not alter the received source or run a model.

The implementation passes on CPython 3.12.16 with pytest 9.0.3:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=src:. \
  .venv/bin/python -B -m pytest -q --tb=short -p no:cacheprovider \
  training/tests/test_liquid_cpu_isolation.py
```

Result: **34 tests and 145 subtests passed**. The new cases distinguish invalid
state, absent RSS, ambiguous retired tasks/children, invalid numeric RSS and
capped duplicate fields; preserve missing/permission errors and PID roles;
retain present live/zombie/unknown/oversize observations without admitting any;
and preserve rejection plus cleanup if the optional status read fails.

The same command extended with `test_paired_decoder_native_condition.py`,
`test_liquid_cpu_canary.py` and `test_d03_wave.py` passes **86 tests and 217
subtests**, with one existing skip: the D03 compiler integration requires the
external frozen consumer checkout through `WAVE_CONSUMER`. This scoped run does
not replace the complete repository gate or that separate consumer integration
test. All executed tests use authored fixtures and existing inert local
processes; no native model, substantive saved-response scoring or hosted retry
was performed.

`git diff --check` and the repository source-only guard against the exact
`f0755544` baseline pass. Existing archived evidence was not changed.

## Receiving and next evidence

The integrator must independently review these exact source/test identities,
run the complete applicable offline and hosted checks, and use ordinary
protected receiving. A separately authorized hosted diagnostic attempt must
keep the existing producer condition and retain a new, independent archive.
Its detailed original failure, successful terminal evidence if any, and cleanup
must be reviewed before deciding whether another implementation change is
supported. This candidate does not retrospectively repair either failed wave,
establish functional qualification or confer task/deployment authority.
