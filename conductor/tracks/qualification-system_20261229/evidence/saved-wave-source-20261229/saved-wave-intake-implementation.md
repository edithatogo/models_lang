# Saved-wave consumer intake implementation

## Candidate and boundaries

The additive reserved profile `repository-standards-d03-prompt-wave-v1` uses the existing `consumer-evaluation-intake` CLI. It points to the whole original consumer wrapper and preserves its evaluation, saved wave, imports, resources and raw diagnostic records. No consumer evaluator or model was executed to implement this patch. No actual saved native wave was scored.

The implementation is frozen pending independent review and protected receiving. `WAVE_CONSUMER` remains `None`. Production input receives the bounded rejection `intake_consumer_evaluator_not_received`; the corresponding schema branch also rejects every revision and tree. No command-line or environment override exists. Authored unit fixtures explicitly inject synthetic pins, plans and component maps within the test process. They are not evidence.

The required new identity is the protected Repository Standards receiving commit and tree for `scripts/issue_prompt_panel_evaluation.py`, whose current independently reviewed source SHA-256 is `7d3846430ab3050c64ce6bce7e937b8a94d6f5d4932714ef601eb5a44deca040`. The native compiler `6df7e32428b66b90773524cce719e18b259fc566` is a distinct pin. Activation requires the same received evaluator identity in this module, schema and producer bridge.

## Changes

Only `src/models_lang_decisions/consumer_evaluation.py`, `contracts/consumer-evaluation-intake.schema.json`, `tests/test_consumer_evaluation.py` and `docs/consumer-evaluation-intake.md` were edited in this lane. The patch is relative to the frozen PR89 candidate file bytes preserved in `intake-wave-before/`, not an assumed current remote main. Parent integrator must reconcile remote concurrent receiving before publication. The original publication snapshot was not edited.

The three previously accepted profiles remain unchanged. New validation binds original report bytes, insertion-order saved-wave identity, exact plans/components, copied source/import/resource objects, original input statuses and effective scoring status counts. It retains D03 14/10/4 and pilot 16/12/4 populations, all planned requests/scores, full-cohort missing-outcome bounds, explicit four-candidate completeness and the fixed 0.95 confirmation threshold. Brier values remain 0–2. Exploratory paired uncertainty keeps its after-collection timing and observed-complete-pair scope. No metric, ranking or bootstrap is recalculated.

The existing paired-policy accounting validator is reused. Intakes return review-only receipts with no execution authorization, provenance authentication or qualification admission. Archive acquisition, original receipts and actual native execution verification remain the producer bridge's responsibility; source/label correctness and scoring remain the consumer's responsibility.

## Validation

On Python 3.12.16, the focused intake suite passes **139 tests: 103 unchanged existing tests and 36 new authored software cases**. Strict mypy passes the modified package source; `git diff --check` passes. The initial acceptance slice failed three tests before implementation. Added missing-bound, no-match and exploratory-uncertainty regressions subsequently failed five tests before their checks were added. All final focused cases pass.

The tests preserve an authored Brier value 1.7, distinguish raw-file from insertion-order object hashes, reject reordered plans despite a recomputed input hash, bind commit/tree/script identities separately, retain failed diagnostic values while counting zero admitted rank scores, reject reduced denominators and prohibit stronger qualification/holdout/independence claims. These checks do not replace hosted CI or native receiving.

## Deliverables

- `saved-wave-intake.patch`: increment from the frozen prior candidate.
- `saved-wave-intake-identities.json`: exact before/after file hashes and validation scope.
- The four owned candidate files, now frozen for independent review.

No remote writes, publication, model execution, actual wave scoring or qualification admission occurred in this implementation lane.

## Independent review repair R2

Root identified recursive CLI sorting that altered the new saved-wave object and nested request option order. The added authored round-trip regression failed before repair. Serialization now preserves insertion order for the new wave profile only; an exact legacy-output regression proves existing sorted serialization is unchanged. The round trip verifies both saved-wave and request hashes, nested question/option order, unchanged original file bytes and successful re-intake. The final 139-test gate and strict mypy pass; refreshed exact hashes appear in the identity manifest.

## Consumer compatibility and source refresh

The consumer author independently reproduced all 139 intake tests and exercised complete, failed-rank/mixed-status, all-missing and invalid-response authored fixtures using the real frozen plans/components. CLI round trips and re-intake preserve object and request hashes. This caught an upstream one-ULP inverted complete-data bound; the consumer was repaired without relaxing intake checks or changing metric definitions. Root authorized the candidate evaluator digest refresh recorded above. No actual native data was scored, and the missing receiving commit/tree still disable production intake. The independent report is `consumer-wave-intake-compatibility-review.md`.
