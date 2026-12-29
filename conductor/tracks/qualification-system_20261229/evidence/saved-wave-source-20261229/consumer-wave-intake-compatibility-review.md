# Independent saved-wave intake compatibility review

Reviewer: `/root/consumer_d03`; intake author: `/root/runtime_reconciliation`.
Date: 29 December 2026. Review is read-only for the four intake paths. No
actual saved native wave was evaluated and no native model was executed.

## Reviewed identities

| Path | SHA-256 |
| --- | --- |
| `src/models_lang_decisions/consumer_evaluation.py` | `bae27c84ac800a2476927c3aeb3ab2c9de3bbd9a9c2abe5ea390b926fdd3146b` |
| `contracts/consumer-evaluation-intake.schema.json` | `ca7316bbb5a241b46ecedc1ecc00816d7b0a205cb9af1ba66ec77271a141ace6` |
| `tests/test_consumer_evaluation.py` | `5c9f7292ecf1e1d3984447762a70b49e3bc5af7d942f378c272307830122fd62` |
| `docs/consumer-evaluation-intake.md` | `79f57232dc40fae1052b1ba6886a202269c0f877ccabb1d2525ed5cdc1112c7d` |

The source currently reserves the older evaluator digest `9e6018ee...`; its
production `WAVE_CONSUMER` is `None`, while the schema deliberately rejects all
revision/tree values. An authorized subsequent digest-only refresh and actual
protected receiving identities remain required. No production pin was fabricated.

## Findings and verification

Root's R2 finding is resolved: the new profile's CLI preserves nested insertion
order, while legacy profiles retain sorted output. The author supplied a
test-first repair. I independently reproduced **139 passing fixture tests** in
**1.17 seconds** using the available Python 3.12.16 interpreter.

The exact consumer `evaluate_wave` interface was exercised against its existing
authored `wave()` fixture with unchanged real frozen plans and component pins.
The first attempt exposed an independent consumer arithmetic defect: complete
lexical MRR bounds differed by one ULP and were inverted. The intake correctly
rejected this. The consumer author repaired the arithmetic separately, with a
failing regression and unchanged metric definition. This review does not
independently approve that author's own repair.

Using repaired consumer source SHA-256
`7d3846430ab3050c64ce6bce7e937b8a94d6f5d4932714ef601eb5a44deca040`,
the following authored scenarios passed the existing intake and CLI round trip:

- Complete fixture across all four parts.
- Failed rank part containing validated, not-attempted, missing, refused,
  attempted and invalid original rows, with zero scored rank observations.
- All parts missing, preserving every planned slot.
- An invalid Liquid response, retained in its denominator.

The test process injected only an explicitly authored revision/tree and the
repaired evaluator digest. The real plan/component constants were not patched.
The full wrapper, saved input, imports, resources, source declarations and all
denominators survived unchanged. Whole-input and every nested Liquid request
digest survived CLI serialization and re-intake. Each scenario separately
confirmed that production `WAVE_CONSUMER=None` rejects before test injection.

The checker retains the consumer's 0–2 Brier range, four no-match families,
twelve positive-family ranking denominator, original versus effective status
counts, full failed/missing denominators and explicit review-only authority.
It checks declared identity/accounting without recalculating scores or
uncertainty, executing a model, authenticating an archive or admitting a task.

**No remaining substantive interface finding in this bounded intake review**,
subject to the explicit candidate-digest refresh and later protected receiving
pin. The complete hosted policy suite, native-result evaluation, immutable
receiving evidence and task/deployment qualification remain separate gates.
