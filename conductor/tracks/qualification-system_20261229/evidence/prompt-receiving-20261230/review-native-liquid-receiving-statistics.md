# Independent statistical recheck: Liquid receiving completeness

Date: 30 December 2026, Australia/Brisbane. Scope: the final narrow receiving
change in the new Liquid prompt development stage. **No unresolved statistical
blocker was found in this change.** Execution, task qualification, calibration
and operational admission remain held.

## Source and relationship to earlier reviews

| File | Reviewed SHA-256 |
| --- | --- |
| `training/prompt_qualification_stage.py` | `ac099ad772f848c87381b487bd7e26da676c40efa704ce3203acb5c9bdc947a9` |
| `training/tests/test_prompt_qualification_stage.py` | `18445a05dcc8e14cdea712e727ee7351961c2cfa60eafa7dfe525836cd3c5017` |
| `docs/prompt-qualification-stage.md` | `aff2b672be303574f03c8cfcc35d19c2e776b5996887aecc4fa1f4ffada08a9c` |
| `.github/workflows/prompt-qualification-stage.yml` | `9c6a91f3d701a88a2acf2fb0f11a63f624103df73da71d1b17f4ae67b2215aff` |

This additive receipt preserves `review-native-stage-statistics.md`, whose
SHA-256 is `04f7009c14531fa7595827e5cbdec980934eb5f2a590932aba184af6ba622475`.
That earlier review and its tests remain bound to their original source;
they are not relabeled as validation of this revision. The separate software
receiving recheck is `review-native-stage-receiving-recheck.md`.

## Independently verified change scope

The receiver now requires the original receipt, plan, supervision, tokenization,
asset receipt, metadata and server log in the hashed artifact inventory. It
also reuses the unchanged `liquid_admission._tokenization` validator with the
exact planned request/answer counts and template identity, then checks the
renderer digest. These checks require the emitted tokenization envelope,
ordered question bindings, prompt/token-vector digests, typed token counts,
complete-token sum and consistency for repeated identical requests. They do
not reconstruct missing vectors, re-tokenize observations or alter raw responses.

I independently reversed only the added import and the two documented
receiving blocks **in memory**. The complete resulting text reproduced the
prior source SHA-256
`77e1e805b592aa8340c4257cd744aee48a8b6163ba6e6419946fe08edaa9a17e`.
No retained pre-change source file was available; this is a reconstruction of
the known delta checked against its previously recorded whole-file identity.
No implementation file was written. The function inventory was identical and
only `received` and `verify_manifest` had changed bodies.

Consequently the category metrics, numerical Brier treatment, paired helper
calls, evaluator, HTTP-byte handling, native collection, development selection,
source pins, four plan hashes and false execution setting are unchanged. For
future traceability, the unchanged function-source hashes are:

| Function | SHA-256 of inspected function source |
| --- | --- |
| `category_metrics` | `b9770d9f1d3a4908ab44f3ce08b88d84c3a2e6ff80f972bc717f59c9cbdb3078` |
| `paired_metrics` | `1a3499ca78767975b4a3148a838bca455a2189fff558b20a289086dde697eca3` |
| `evaluate` | `7bea18a2d05fd028f79bb67c8ef601de744ebdcfa79deb646ccd7f324a08e18a` |

## Statistical effect and checks

Incomplete evidence now refuses inside the same invalid-arm path. All 36
planned cases remain invalid for an unverified arm; absent artifacts remain
missing. No rejected case silently disappears from all-planned accuracy,
reference support or pair counts. Probability means still require validated
distributions and state their observed denominator. Complete-pair intervals
and full-cohort missing bounds retain their earlier distinct meanings.
Receipt acceptance is independent of category labels or observed accuracy;
the change does not add a performance-dependent exclusion rule.

The statistical reviewer's focused command was:

```text
PYTHONPATH=src .venv/bin/python -B -m unittest \
  training.tests.test_prompt_ranking_stage \
  training.tests.test_prompt_qualification_stage -v
```

It ran **26 tests: 24 passed, two exact-consumer integration tests skipped**,
with no failures or errors. The fixtures cover token/artifact omissions,
wrong identity/types/counts, repeated-token inconsistency, unchanged bytes on
refusal, missing/invalid metric denominators, ties and the numerical Brier
boundary. All fixtures are authored toy data. The software reviewer's broader
85-test run and separately passed exact-consumer construction checks are
recorded in its own receipts, not represented as this reviewer's execution.

An exact Git comparison also confirmed that the historical D03 runtime,
Liquid CPU canary, issue canary, native tokenizer and admission helper remain
unchanged from Models Lang HEAD. No actual benchmark, annotation or model
response was scored; no model was acquired, loaded or invoked. Protected
consumer/producer receiving, final pin integration and hosted execution
evidence remain separate gates.
