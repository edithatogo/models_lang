# Independent D03 saved-wave bridge review

Reviewer: `/root`; author: `/root/science_reconciliation`. Reviewed 29 December 2026. The reviewer read the four new files, existing `d03_wave.received` and logits interfaces, consumer envelope/evaluator and author's handoff. No native model or saved-native task analysis ran locally.

## Candidate

| File | SHA-256 |
| --- | --- |
| `training/decision_models/d03_wave_replay.py` | `3d2b5b631a67578a42879dbfef9396c81af3cd32ccfe5c9f566d051696caedfc` |
| `training/tests/test_d03_wave_replay.py` | `e16342f71e09064d7bfa35fdbf4bcfba87e946f6c2fa3368436981c7d2171a7c` |
| `.github/workflows/d03-wave-replay.yml` | `4b724610f4c164800f82f40f1cab4e121deffb8437ad63f6c3967b2f9942a433` |
| `docs/d03-wave-replay.md` | `a641a0ba328127ea32fe4d1f816a5800317c98194b832878557055e01325daab` |

## Outcome

No unresolved substantive finding in this bounded source/reliability/documentation scope. The separate consumer author also checked the interface. This review does not receive an evaluator, authenticate a new archive or establish task qualification.

Original ZIP/member bytes, bounded archives, complete manifests, change-between-validation-and-copy checks and retained unverified inputs were inspected. Explicit profiles bind source, first attempt, artifact IDs, digests, lengths and member inventories. Every missing/invalid execution keeps the 360 planned slots and original request order. Failed rank values remain diagnostic. Exact matched decision-receipt, checkpoint, weight/runtime, request/token and score-difference bindings are preserved. Replay does not retokenize or download weights.

Successful parts require the established producer receiver plus zero exit, original invocation, pre-exit snapshot, absolute service deadline, memory/OOM and cleanup evidence. Resource observations retain original meanings. No per-case peak or human-review measurement is invented.

Hosted analysis is public-main/first-attempt only, read-only and action-pinned. Original compiler and received evaluator use separate checkouts. Missing evaluator identity holds analysis. The consumer wrapper, raw evaluation, imports and complete output manifest are retained. No duplicate task scorer is introduced.

## Independent verification

Python 3.12.16 command: `PYTHONPATH=src .venv/bin/python -m pytest training/tests/test_d03_wave_replay.py training/tests/test_d03_wave.py training/tests/test_d03_saved_replay.py -q --tb=short`.

Observed **20 passed, 2 existing integration skips, 40 subtests passed**, in 0.19 seconds. One intentional duplicate-ZIP warning came from the invalid-archive fixture. Skipped integrations need external frozen checkouts/evidence and are not claimed passed. All four post-test hashes match above.

## Remaining gates

Populate `EVALUATOR` only with actual protected consumer receiving commit/tree/script digest. Append the new run only after acquiring and verifying original archives. Review those identity-only deltas, run integrated offline/hosted checks, receive normally and execute saved-result analysis in Actions. Receive wrappers/reports through the existing additive intake. Independent labels, holdout and deployment approval remain absent.
