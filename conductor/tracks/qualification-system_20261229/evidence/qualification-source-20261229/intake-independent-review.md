# Independent D03 intake review

Reviewer: `/root/science_reconciliation`, independent of the intake implementation. Reviewed 29 December 2026. Read-only review; no intake source, test or evidence edits made.

## Outcome

**No blocking source, compatibility or scientific-accounting finding** in the reviewed increment. Current-state documentation needs to list the new supported profile and received replay; this is a documentation integration item, not missing native evidence or a reason to rerun a model.

Reviewed source SHA-256 bindings:

| File | SHA-256 |
| --- | --- |
| `src/models_lang_decisions/consumer_evaluation.py` | `7b09ab8a08b6dc735c8e607a82defad9d2d615f473de0a42234cce96b318ac06` |
| `contracts/consumer-evaluation-intake.schema.json` | `3ca7d15a89e420976b5215b2760d89f18529100fb44386d54f01c122e11d22ef` |
| `tests/test_consumer_evaluation.py` | `b288602af66a30dbbc54d383140e5609e98dc3801323e2b76f2d48db85b0574a` |

## Independently checked evidence

- Re-fetched GitHub artifact metadata for models_lang run `52468582497`: artifact `18123520109`, 57,918 bytes, SHA-256 `514227eaa4c7178621b77c725660286c1aaeb7c11f8446f295dbf4e4977e7269`. The local original ZIP matches that digest.
- Independently compared all **17 ZIP members** against the candidate evidence directory. Every original member is byte-identical, including the collector wrapper, import receipt/index, ten response files, native-run receipt, original collection and rerank plan. The archive has no separate original `manifest.json`; the new manifest is correctly derived material rather than an overwritten original.
- The derived `evaluation.json` equals the original wrapper's `evaluation` object. The wrapper SHA-256 is `7bb7d392d815d957ab6958e2055afde761bfc73f17179f8de53411a7233688fc`; the projection SHA-256 is `8a06d16c3113d8ba6b8402f132e61437d6af6eb8bea097fa405e3ae7e67a0452`. The projection is explicitly labeled as a derivation.
- Re-fetched the GitHub comparison from `c2295df0a283dbf154e36bab336cd1f1f6686db5` to `f295b29315cc1763f73ed2d7b05212f6ed9cc52d`. The three intervening commits do not change the evaluator or collection module. The changed acquisition canary and added producer-bundle module do not constitute a second evaluator.
- Fetched the evaluator at exact `f295...`; its Git blob `59472d0930afb3e940db8cb8f4c64a907bdc7196` matches the locally preserved source, whose SHA-256 is `69bde1ab1f31c53dbc3137f5925a890da5887dbfff7b8158a6268b03720ec13a`.
- The new profile pairs only `repository-standards-d03-bundle-v1` with exact `f295...`; tests reject every crossed source/profile pairing and retain both older profiles.
- The import index's canonical digest matches the original wrapper. It retains ten decision records and eleven verified response/receipt artifacts. The full cohort remains 14 cases, with four deterministic controls and ten residual cases.
- All ten residual decisions are valid, but nine abstain and only one has a non-abstaining correct disposition. Full-cohort correctness/coverage is 5/14 including four controls; residual correctness/coverage is 1/10. These are descriptive authored-cohort outcomes, not independent accuracy qualification.
- Conditional rerank eligibility remains zero. No reranker observations or ranking benefit are manufactured. Unmeasured paired resource deltas remain null.
- Brier values equal the original report, including category Brier `0.1300668757412843` on 10/10 observed eligible questions. Its definition remains the consumer's unscaled 0–2 squared-error sum. The intake does not insert it into a capped-ratio registry metric.
- Successful intake retains `review_only`, `qualification_admitted: false`, `execution_authorised: false`, and `provenance_verified: false`. The producer's native run and the evaluator's zero new calls remain separate facts. Independent labels and holdout/task admission remain absent.

## Validation

`PYTHONPATH=src .venv/bin/python -m pytest tests/test_consumer_evaluation.py -q --tb=short` passed **103 tests**. Running the new envelope through the actual intake CLI returned the expected review-only summary. An initial test invocation without `PYTHONPATH=src` failed import collection; using the repository's documented source path resolved that environment invocation error without any source change.

## Documentation follow-through

Update `docs/consumer-evaluation-intake.md` to add the third profile and its exact source, point to the new replay/envelope, distinguish the original empty-response report from the later collected observations, and reconcile the stale claim that Qwen acquisition remains pending. Preserve the historical acquisition failure and original empty report. Root/author have been notified; this reviewer did not take ownership of those paths.

This review authenticates the preserved replay archive through GitHub artifact metadata and checks the bounded intake increment. It does not independently re-execute models, certify ground truth, establish a holdout, authorize deployment or replace full hosted receiving.
