# Independent statistical review: Qwen ranking development stage

Reviewer: independent scientific/statistical agent panel member. Date:
30 December 2026, Australia/Brisbane. Source base: Models Lang
`a26e1ec6d61d8f49b2dc889fc5777edf56ee8cc8`, with the new ranking stage in
the separately owned working tree.

## Disposition

**R1 and the statistical follow-through on R2 are closed; no unresolved
statistical blocker remains for the bounded development experiment.** The
reviewer independently rechecked the original tie failure and the later
receiving-completeness changes. Execution remains held. This review is separate from
the previously closed Liquid category-stage review and supplies no native
performance, calibration or task-qualification claim.

| Reviewed file | SHA-256 |
| --- | --- |
| `training/prompt_ranking_stage.py` | `c6450cd2f47f9f4dbc7b9683408b6a5b235a8322be8468844ae5a2949be1a34d` |
| `training/tests/test_prompt_ranking_stage.py` | `dfc4f83cce832b712f22a01b1835841c8dff5b50d14ef8d11fa761f266e77fa2` |
| `.github/workflows/prompt-ranking-stage.yml` | `9c6b53688408452fec262b3cef72013f033b0f970a42af2c2cb04e41c4092dce` |
| `docs/prompt-ranking-stage.md` | `45faeb3f5d1efc2524525c8087669c1043bccfdb4cfa438c61678da62a019d85` |

These are the final receiving-closure identities. R1 was originally reproduced
at `e45563fb471002ea76d1a58b6ee84d1fafa0c2ea90c726b6be61ecb424554877` and
closed at `eb3dd91dab989952704cd5a31e4d043948a3f48c38ad526af471d17e93ee0f99`.
The pre-R2 version of this report is retained as
`review-native-ranking-statistics-pre-r2.md`, SHA-256
`ab83a15b933f2cf8f1c6adb2d15c92b2ad1e812f6f9c6989290b25e2d803408b`.

The contributing policy, active qualification track, consumer AGENTS guidance,
native serializer/tokenizer/readout, original logit verifier, lexical tokenizer
and existing paired-family helper were inspected. The reviewer changed no
implementation, tests, workflow or benchmark. Only review records were written.

## R1 — accepted score strings could disagree with native tie semantics — closed

The existing frozen `d03_wave.verify_logits` converts each emitted numeric
string to a Python float, checks finiteness, and verifies the float32
yes-minus-no difference. The new ranking stage subsequently uses
`Decimal(record['score'])` to preserve exact score ordering. Before the repair,
these two contracts accepted different numeric distinctions.

Both inert records below passed the existing verifier:

```python
first = {'yes_logit': '2.0', 'no_logit': '1.0', 'score': '1.0'}
second = {'yes_logit': '2.0', 'no_logit': '1.0',
          'score': '1.00000000000000000001'}
```

Both score strings become the native floating value 1.0. However, in a frozen
candidate order `[a, b, c, d]`, with `a` assigned the first score, `b` the
second, `c` zero, `d` minus one and only `a` relevant, the new ranking function
returned:

```text
ranking = [b, a, c, d]
top_tied = False
unique_winner = b
mrr = 0.5
```

The declared native values tie, so the frozen tie rule would keep `[a, b, c, d]`
and disclose a non-unique top result. The actual owned native producer currently
emits `repr(float32.item())`, which avoids this ambiguity. The finding is an
over-permissive receiving contract, not an observed native-model failure.

Requested repair: add a **new-stage-only** validation of the exact producer's
canonical emitted numeric representation and float32 representability for all
three fields, before converting accepted score strings to Decimal. Retain the
raw strings, existing native runtime and frozen historical verifier unchanged.
Reject noncanonical overprecision rather than silently rewriting evidence.

Required regression: the overprecision record above refuses before ranking;
canonical equal native `1.0` values remain tied, preserve input order, and
produce `unique_winner=None`. The check should also cover finite but
non-float32-representable logit values and reject them predictably. The author
and software/runtime reviewer have received the exact inert reproduction.

### Independent closure

The new `verify_native_logits` first applies the unchanged historical verifier,
then requires each original yes/no/score string to equal the canonical `repr`
of its float32 round-trip. Overflow and struct conversion failures become a
predictable refusal. No record is reformatted or rewritten. The receiver calls
this validation before the evaluator can use Decimal ordering.

Independent re-execution confirmed that the original overprecision record
still passes the historical verifier but refuses at the new-stage guard with
`ranking_stage_native_float32`. Canonical equal `1.0` values remain tied,
preserve `[a, b, c, d]`, return `unique_winner=None`, and give the expected
toy reciprocal rank of 1. Additional inert checks covered finite cancelling
logits beyond float32 range, subtraction overflow, underflow and canonical
double values that are not float32 values. They refuse with `ValueError`, and
the original dictionaries remain unchanged.

The regression suite additionally verifies unchanged receipt bytes on refusal
and acceptance of canonical fractional, subnormal, maximum-finite and signed
zero values. Inspection and `git diff --exit-code HEAD` confirm no changes to
the frozen D03 runtime/verifier, Liquid CPU canary or Liquid tokenizer source.
At the R1 closure, the separate Liquid stage remained at SHA-256
`77e1e805b592aa8340c4257cd744aee48a8b6163ba6e6419946fe08edaa9a17e`.
Both ranking plan hashes, consumer candidate pin, workflow identity and false
execution setting are unchanged. Replacing the candidate pin with a received
source remains a separate integration gate.

## R2 — statistical follow-through on complete receiving evidence — closed

The software reviewer found that a supplied artifact inventory could omit
original preparation receipts and that Qwen token records could omit the
producer's segment counts and token-vector digest. The final source requires
all six original files and the actual seven-field token record, including
integer segment counts, their bounded sum, the prompt binding and the recorded
encoding-digest shape. Optional hashed diagnostics remain permitted. This
strengthens receipt acceptance without creating or reconstructing evidence.

This reviewer independently repeated the narrow **in-memory reversal**: only
the added token-field/count checks and mandatory-file inventory were reversed,
and the resulting complete text reproduced the prior whole-file SHA-256
`eb3dd91dab989952704cd5a31e4d043948a3f48c38ad526af471d17e93ee0f99`.
There was no retained pre-R2 source file to read; this was a reconstruction of
the known receiving delta checked against the already recorded whole-file
identity. No implementation file was written. Function-source comparison
confirmed that only `received` and `verify_manifest` changed. The function
inventory, lexical baseline, ranking formulas, paired comparisons, evaluator,
input selection, source/plan pins and execution hold are unchanged.

An omitted required artifact or token declaration now raises a refusal inside
the existing evaluator's invalid-arm path. It therefore retains all 32 planned
candidates as invalid; an absent artifact remains 32 missing observations.
No incomplete pool contributes an accepted ranking, no no-match pool becomes
a perfect result, and no missing value is imputed into the observed-only or
paired metrics. These acceptance checks do not consult relevance labels or
observed score quality. The previous whole-arm rule and named estimands remain
appropriate for this bounded development stage.

The corresponding Liquid receiving change has a separate additive statistical
receipt, `review-native-liquid-receiving-statistics.md`; it does not rewrite
the original Liquid statistical review. The software review and its broader
test/plan-construction results are separately recorded in
`review-native-ranking-software.md` and
`review-native-stage-receiving-recheck.md`.

## Design and statistical assessment

The two arms use eight frozen development pools, four candidates per pool and
the same first issue presentation as query. They differ only in registered
R00 versus R02 instruction text; checkpoint, runtime, scoring positions,
candidate order and native prefix/suffix remain fixed. The 64 planned native
forwards are candidate scores, not 64 independent evaluation units. The pool
or source family is the comparison unit.

Selection reads the partition before candidate or issue text and excludes
calibration/holdout pools. It is independent of reference labels and model
outputs. Evaluation verifies exact development query text, candidate order and
text, family IDs and the byte-bound adjudicated reference manifest. Binary
relevance retains the existing same-outcome/same-scope projection. Related and
parent/child requests are not promoted to positives. No category/completeness
labels are used as ranking truth.

The lexical comparator uses title **and body**, casefolded through the existing
tokenizer and stopword set, with exact fractional Jaccard scores. This avoids
the known degeneracy of the pilot's identical candidate titles. It is a named
lexical baseline, not a claim to the strongest possible non-neural retriever.
The native readout remains a yes-minus-no logit margin; it is not treated as a
calibrated duplicate probability or classification confidence.

The inspected formulas correctly use the first positive's reciprocal rank,
Recall@k divided by the number of positives, and binary-gain nDCG with an ideal
ranking containing every positive. Multiple positives are supported. No-match
pools retain a separate completion denominator and unavailable ranking quality;
they never become perfect MRR/nDCG observations. No rejection threshold exists,
so a unique top score in a no-match pool does not establish an accepted duplicate.
Recall@4 is within the supplied four-candidate pool and is explicitly not
candidate-retrieval recall.

The prescribed stable candidate-order tie rule is disclosed, with tie groups
and no unique-winner claim. Ranking metrics remain conditional on that fixed
ordering. They must not later be interpreted as successful semantic ordering
when a system merely ties its top candidates. The R1 repair closes the boundary
between accepted native numeric representations and this rule.

Whole-arm verification precedes use of native scores. A failed or unverified
arm retains 32 invalid observations; a missing artifact retains 32 missing
observations. Any incomplete pool has unavailable ranking quality. Reports
separate observed-only means, all-planned failure-as-zero means, and bounded
unknown-outcome diagnostics. The latter are conservative bounds, not sampling
confidence intervals. Preserved partial artifacts remain diagnostic evidence.

Three prespecified paired comparisons use positive pools only: R00 versus
lexical, R02 versus lexical, and R02 versus R00. The unchanged helper pairs by
family ID, resamples source-family blocks, and retains complete/missing pair
denominators and full-cohort bounds. Its 2,000-replicate seeded percentile
intervals are explicitly descriptive, complete-pair only, unadjusted for
multiple comparisons, and unsupported by verified sampling independence.
The actual positive-pool denominator can be smaller than eight and must be
reported from the result. AI-agent adjudication is not human-reference validity.

The stage cannot establish broad model selection, no-match rejection,
conditional-cascade benefit, calibration or holdout qualification. It changes
no policy threshold or operational authority. Resource observations are
separate from ranking metrics; zero spend is a ceiling, with monetary billing
unobserved. Preparation/worker/collection failure must remain visible in the
hosted receiving record.

## Checks actually performed

- Initial candidate: `PYTHONPATH=src .venv/bin/python -B -m unittest
  training.tests.test_prompt_ranking_stage -v`: **nine tests; eight passed,
  one exact-consumer integration test skipped**, no failures/errors.
- Repaired candidate, same command: **ten tests; nine passed, one exact-consumer
  integration test skipped**, no failures/errors. These use authored inert
  fixtures only; the skip is not represented as a completed integration gate.
- Final R2 candidate: the two new-stage suites were run together with
  `PYTHONPATH=src .venv/bin/python -B -m unittest
  training.tests.test_prompt_ranking_stage
  training.tests.test_prompt_qualification_stage -v`: **26 tests; 24 passed,
  two exact-consumer integration tests skipped**, no failures/errors. This is
  the statistical reviewer's own focused run; the software reviewer's separate
  85-test run and two exact-plan passes are not counted as this run.
- Independently reproduced R1 with two inert numeric records and a four-item
  toy pool, as detailed above. Both original verifier calls succeeded and the
  pre-repair ranker returned the incorrect unique-order distinction.
- Independently rechecked the original R1 example after repair, canonical equal
  scores and additional underflow/overflow/non-float32 refusal cases. All closure
  assertions passed without changing source or evidence.
- Independently reproduced the prior Qwen and Liquid whole-file source hashes
  by reversing only their documented receiving changes in memory. Metric and
  evaluator function bodies were byte-identical. Exact Git comparison confirmed
  that the reused historical runtime, renderer and admission-helper source files
  remain unchanged from Models Lang HEAD.
- Inspected the multi-positive, no-match, missing-pool, partition-binding and
  full-text baseline implementations and corresponding fixtures. No actual
  pilot lexical score, native score or empirical comparison was computed.

No model was loaded, no inference endpoint was called, and no source or
historical evidence was modified. Protected receiving, exact consumer-pin
integration and runtime/software findings remain separately owned gates.
