# D03 saved-wave bridge implementation handoff

Author: `/root/science_reconciliation`, 2026-12-29. This author cannot supply the independent review of this patch. Only the four assigned new repository files were created.

## Frozen candidate

| Path | SHA256 |
|---|---|
| `training/decision_models/d03_wave_replay.py` | `3d2b5b631a67578a42879dbfef9396c81af3cd32ccfe5c9f566d051696caedfc` |
| `training/tests/test_d03_wave_replay.py` | `e16342f71e09064d7bfa35fdbf4bcfba87e946f6c2fa3368436981c7d2171a7c` |
| `.github/workflows/d03-wave-replay.yml` | `4b724610f4c164800f82f40f1cab4e121deffb8437ad63f6c3967b2f9942a433` |
| `docs/d03-wave-replay.md` | `a641a0ba328127ea32fe4d1f816a5800317c98194b832878557055e01325daab` |

The bridge and consumer author agreed the version-1 interface recorded in `agent-reports/consumer-wave-interface-v1.json`. Consumer entry points are `evaluate_wave(envelope)` and `scripts/issue_prompt_panel_evaluation.py --wave FILE`. The bridge produces the exact agreed top-level/part fields, with all request/body plan fields and all nullable observation fields. Insertion order is retained because native request hashes bind question/option order.

## Behavior

The original run `52524294766` has one explicit immutable profile, binding three original artifact IDs, archive SHA256/lengths and complete ZIP member inventories. New runs must be appended as new reviewed profiles with actual observed identities. The freshly dispatched run `52534037656` has **not** been admitted: its artifact identities have not yet been provided.

Archive verification bounds compressed input and expansion, rejects invalid inventories/paths/duplicates, and copies original archive/member bytes. Changed files between verification and copy are rejected. Bounded invalid archives are retained separately as unverified. Original per-part manifests are verified where present; a successful part requires its original manifest.

Part binding checks original context/source/condition, exact frozen plan, receipt/model/runtime/weight evidence, request/response/token relationships and the rank worker's matched decision receipt. The existing `d03_wave.received` path is reused for successful parts. Terminal success also requires actual exit status zero, a matching pre-exit snapshot/invocation, original absolute service timing, final OOM/peak observations and confirmed bounded cleanup. No new scorer was implemented.

Every output retains 20 base, 20 rubric, 64 pair and 256 rank slots, including unavailable, invalid and failed evidence. The original rank worker's 256 raw scores remain diagnostic with their original row statuses and `execution_verified=false`; the original failed supervision is not promoted. Resources retain their original nested semantics without invented case-level peaks.

The manual hosted replay workflow uses read-only permissions, first-attempt public-main dispatch and pinned actions. It separates the immutable `6df7e3...` collection compiler from the future received evaluator checkout. It preserves downloads, originals, imports, the untouched consumer wrapper, its evaluation projection and an output manifest. `EVALUATOR=None` currently returns an explicit `consumer_evaluator_not_received` hold; no revision was invented. Actual evaluation is only invoked in the GitHub Actions workflow.

## TDD and verification

Initial tests failed to import the absent module. Additional meaningful RED/GREEN cases exposed and repaired:

- Failure to preserve bounded invalid archive bytes.
- Recursive JSON key sorting changing order-sensitive request identity.
- Missing terminal snapshot/invocation/cleanup and original service-deadline bindings (five failing subcases).
- Missing renderer, server-argument and executable-byte binding (three failing subcases).
- An archive changed after verification being copied as if verified.

Final focused command:

```text
PYTHONPATH=src .venv/bin/python -m pytest training/tests/test_d03_wave_replay.py training/tests/test_d03_wave.py training/tests/test_d03_saved_replay.py -q --tb=short
```

Result: **20 passed, 2 existing integration skips, 40 subtests passed**. The new file contains 16 tests. One intentional duplicate-ZIP-name warning comes from the invalid-archive fixture. The two skips require the frozen compiler checkout and historical D03 archive; they are not claimed as passing integration tests.

The workflow YAML parsed successfully using the available primary-runtime PyYAML, and all five embedded Python blocks compiled. The pinned project virtual environment does not include PyYAML; no repository dependency was added. No actual native model or saved-result evaluation was run locally. The real consumer evaluator was not invoked, no GitHub action was dispatched, and no remote repository write was performed by this author.

## Required receiving steps

1. Independent root/consumer review of the four source files and the frozen input/output interface; repair substantive findings in these owned paths.
2. Receive the consumer evaluator through its ordinary protected PR, then set its actual commit, tree and script SHA256 in `EVALUATOR`.
3. Obtain and verify the fresh native archives before appending a new profile; preserve the original failed profile.
4. Run the complete integrated offline suite and hosted workflow checks, then receive the bridge normally.
5. Dispatch the saved analysis in Actions, retain the original consumer wrapper/import receipts and raw report, and receive it through a distinct exact-source profile in the existing consumer-evaluation intake. Do not reuse the historical 14-case intake shape for this panel report.

Source preparation is not functional or task qualification. Independent labels, holdout evidence and deployment authorization remain separate.

## Consumer interface cross-check

The separate consumer author performed a read-only comparison of the bridge's emitted header, part and row fields against the evaluator validation and reported no interface mismatch; insertion order is preserved on both sides. The evaluator separately reports original input status counts and effective scoring eligibility, so diagnostic validated rows from a failed part cannot be mistaken for admitted observations. This is an interface cross-check, not the full independent reliability review of the bridge. The evolving evaluator candidate is still unreceived and is not pinned into this bridge.

## Final intake integration delta

The four bridge files now include the authored-tested existing-intake handoff. Current hashes, RED/GREEN evidence and limitations are in `d03-wave-bridge-intake-integration.md`; the earlier hashes above remain the independently reviewed initial candidate. EVALUATOR remains null and no new native profile is admitted.

## Interrupted Liquid classification correction

The source-only logic/test delta is now frozen in `d03-wave-failure-classification-handoff.md`, with an exact patch against the preceding reviewed bridge. Targeted RED/GREEN regressions preserve interrupted parts as failed while retaining all identity checks and the successful cleanup gate. The fresh saved-wave profile remains absent from shared source.
