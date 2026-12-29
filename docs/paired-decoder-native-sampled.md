# Bounded sampled text observation

The sampled collector has a separate execution condition from the greedy
canary. Its disabled source was received in [PR #84](https://github.com/edithatogo/models_lang/pull/84)
at `26c4a6df3feaadc7ccd5bdd2e6b7445e8feb875e`. The
[activation receipt](../conductor/tracks/qualification-system_20261229/evidence/native-sampled-activation-20261229/activation.json)
binds that actual revision and tree, the source review, unchanged helpers,
three-profile text load readiness and the original complete and failed greedy
receipts. [PR #85](https://github.com/edithatogo/models_lang/pull/85) received that
activation at `a519efb1c4577c150fe97a4e292cdf81faae2f89`. One manual first-attempt
observation, [run 52515117129](https://github.com/edithatogo/models_lang/actions/runs/52515117129),
failed with 70 completed / 1 failed / 121 unattempted / 64 unsupported slots.
It retains 35 complete DFlash2 pairs and 71 completion responses. The
[exact receiving bundle](../conductor/tracks/qualification-system_20261229/evidence/native-sampled-20261229/run-52515117129/README.md)
is prepared; its failure and full 256-slot denominator are preserved.
Vision load source received in #86 retired the current sampled gate because
its shared helper bytes changed: both switches are false and the current
activation reference is null. The original activation and dispatched source
are preserved in the [retirement record](../conductor/tracks/qualification-system_20261229/evidence/native-sampled-retirement-20261229/retirement.json).
This source disposition does not qualify a model or change any run outcome.

## Inspect the plan

The plan command reads source and retained receipts without acquiring or
running a model:

```sh
PYTHONPATH=src python3 -B -m training.decision_models.paired_decoder_sampled_native_condition plan
```

The full sampled text plan contains 128 pairs and 256 arm slots. This condition
can attempt the 64 DFlash2 pairs, or 128 arms. The exact DSpark condition retains
64 held baseline slots and 64 unsupported accelerated slots. Therefore a
completed DFlash2 collection still reports the full sampled plan as incomplete.
Each response retains its actual seed, order, configuration, tokens, timing,
draft-activity observation, resource samples and cleanup outcome. Sampled
outputs need not match token for token between arms.

## Hosted execution and limits

The [Paired decoder native sampled workflow](../.github/workflows/paired-decoder-native-sampled.yml)
remains available, with its current source gate retired. Any future observation
needs a separate reviewed activation binding its actual received source and
unchanged helpers. Only a fresh manual first attempt on the standard public
`ubuntu-24.04` runner is accepted by the original condition.
PR and push events perform offline checks. The controller verifies the actual
workflow ref, workflow revision, checked-out source and owned temporary path.
Personal-device testing is a separate local follow-up.

| Bound | Value |
| --- | --- |
| CPUs / initial effective available memory | 4 / at least 12 GiB |
| Observed process-tree RSS / minimum memory headroom | At most 8 GiB / at least 2 GiB |
| Overall / preparation / terminal reserve | 21,000 / 1,500 / 300 seconds |
| Readiness / task / cleanup / rest per arm | 45 / 90 / 10 / 2 seconds |
| JSON file / aggregate | 1 MiB / 32 MiB |
| Exact diagnostic file / aggregate | 4 MiB / 16 MiB |
| Reserve before another arm | 14 MiB JSON, 4 MiB terminal JSON and 8 MiB diagnostics |

Unknown required resource observations stop the condition. The limits are
finite stop rules, not completion guarantees or true peak-memory measurements.
Execution uses the existing public standard-runner route with a zero-dollar
budget, no paid fallback, cache or artifact upload. Temporary assets are
removed and cleanup is recorded. A new observation is not an automatic retry.

## Receiving a result

The terminal report preserves complete, failed, unsupported, unattempted and
unknown slots. Exact bounded JSON and diagnostic bytes are emitted as base64
chunks in the job log, with file sizes, hashes and completeness fields. An
excerpt cannot replace a required full diagnostic. The receiving review must
verify the original bytes and full manifest, reconstruct the source-bound
ledger and replay the existing binder without finalizing or rewriting the
original result.

The failed observation's exact receiving bundle is prepared. Arm `070`
retains unavailable cleanup RSS and known available memory; the diagnostic
identifies `process_tree_rss` / `ValueError`, with errno null and proc entry
unknown. The exact guard and process/thread transition remain unestablished.
Its response, terminal acknowledgement, zero exits and cleanup/rest do not
promote the failed arm. Source retirement does not change that outcome.
Direct probabilistic verifier tracing, distributional equivalence, general
speedup and independently assessed task utility remain separate questions.
The [QS-04 matrix](../conductor/tracks/qualification-system_20261229/qs04-devices-runtimes.md)
records the latest observed status and remaining work.
