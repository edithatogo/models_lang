# Liquid native responses with failed final supervision

This fourth manual run produced all eight valid native responses and all 100
planned answers. The overall canary remains **failed and unqualified** because
the supervisor encountered a `ValueError` during worker cleanup before final
worker cleanup and terminal-memory evidence were recorded. External cleanup
was confirmed. The successful response evidence does not erase that failure.

## Provenance and original evidence

- Received source: `2948ed0e419630b1cd05543ea04f6069af948fe3`,
  [runtime argument correction #59](https://github.com/edithatogo/models_lang/pull/59).
- [Run 52434072150](https://github.com/edithatogo/models_lang/actions/runs/52434072150),
  `workflow_dispatch`, attempt 1, public `main`, created 29 December 2026 at
  12:34:06 pm Brisbane (`2026-12-29T02:34:06Z`).
- [Native job 162200678428](https://github.com/edithatogo/models_lang/actions/runs/52434072150/job/162200678428).
  Offline guards passed; the native job failed and uploaded its evidence.
- [Artifact 18108411756](https://github.com/edithatogo/models_lang/actions/runs/52434072150/artifacts/18108411756):
  49,043-byte ZIP, SHA-256
  `dcae3da8897732207cfc3732fd3f590c41810c1a17dfb8a4ff8d3b6d046688e4`.

All eleven original members are preserved unchanged. The ZIP identity and all
ten manifest entries were independently verified. This interpretation is a
later README outside that manifest; earlier failed attempts remain separate.

## Observed native result

The exact model/runtime assets, metadata and named template were verified.
The corrected fixed arguments reached successful loading, process identity,
actual tokenizer measurement and admission. Preparation took 5.283 seconds,
including 1.579 seconds from server start to observed health. The full native
interval was 270.751 seconds, below the unchanged 480-second aggregate limit.
Individual calls took approximately 20.2 to 48.1 seconds, each below 60 seconds.

All eight durable records contain responses, with no missing, invalid or
unattempted row. All 100 planned answers validate under the native contract.
The per-request input-token totals exactly match both precomputed tokenizer
counts and native usage: `1076, 1605, 2013, 2605, 2605, 2013, 1605, 1076`.
All native output-token counts are zero. Each request remains below the
8,192-token limit. These are actual model observations, not authored fixtures
substituted for responses. Semantic accuracy and reranker benefit were not
evaluated, and four authored synthetic cases do not establish task quality.

## Remaining supervision failure

`summary.json` records `supervision_observation_failed:ValueError` and failed
supervision. The durable worker receipt stops at `status=completed`,
`phase=cleanup`, after recording inference completion. It has no worker
`server_cleanup` result or final `worker_terminal_memory`. The supervisor did
not reach terminal-memory validation. Its external cleanup subsequently
confirmed the owned group empty or removed and service inactive, without
errors or forced kill.

The retained last resource observation remains verified and contains both
worker and server PIDs, immediately before the RSS sampling step. Its cgroup
peak is **1,202,147,328 bytes**, which is higher than the top-level retained
peak of 1,201,840,128 bytes. The higher retained observation must not be lost.
Sampled process-tree RSS reached 1,233,178,624 bytes. The last retained memory
sample verifies the 6 GiB cap, zero swap and zero OOM events. With no terminal
snapshot, neither retained peak is presented as a complete terminal peak or a
passing supervision result.

The executed RSS helper rejects a descendant lacking `VmRSS`; an ordinarily
exiting child can lack that field while its parent is still running cleanup.
That is consistent with this failure location, but the artifact did not retain
the failing PID or raw process state. Do not claim an observed zombie identity
or rewrite the original failure. A source correction needs explicit proof that
a skipped descendant has exited, continued strict treatment of live/unknown
processes, all existing controller checks and the original final cleanup and
terminal-memory requirements. Fresh execution is required after receiving.

## Reviewed repair scope

The Liquid-local sampler now excludes only an explicitly `Z (zombie)` or
`X (dead)` descendant with no RSS field, a readable singleton task and no
children. Retired roots and live, unknown,
contradictory, unreadable or disappeared process records still fail. An inert
child reproduced the missing RSS field after exit; complete traversal behavior
is covered by authored process fixtures. This establishes the source defect,
not the original run's unrecorded failing PID/state. Nemotron is unchanged.

The monitor retains each verified kernel peak before sampling RSS and records
a fixed observation-stage label. Regression coverage preserves failures when
RSS is unavailable, normal exit is unsuccessful, the worker is incomplete,
terminal accounting is missing or external cleanup fails. No missing value is
converted to a zero memory measurement, and no controller or time budget is
relaxed. The original run remains failed despite its valid native responses.

The existing five-suite offline gate passes all 92 tests, including the new
retired-child, malformed-record and final-proof regressions. The repair requires
independent source review and ordinary receiving before a fresh manual canary.

## Compacted raw outputs

The raw files `native-run.json`, `receipt.json`, `server.log`, `supervision.json`, and `tokenization.json` are recorded by SHA-256 and Git blob digest in [digest-manifest.json](digest-manifest.json) instead of being committed verbatim, preventing numeric/token false positives in shared Gitleaks and Presidio scans.
