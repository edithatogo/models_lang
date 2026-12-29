# D03 bridge intake integration delta

Author: /root/science_reconciliation. This extends only the four assigned bridge files after the root's initial independent review. It has not yet received independent delta review.

## Change

The hosted workflow now invokes `receive-evaluation --output DIRECTORY` after retaining the consumer's untouched stdout wrapper and raw evaluation projection. The helper requires the existing intake's `WAVE_CONSUMER` to match the bridge's received evaluator repository, revision, tree, script path and SHA256. It writes the four-field `repository-standards-d03-prompt-wave-v1` intake envelope, hashes original wrapper bytes, calls the existing `consumer_evaluation.load_intake`, and stores the returned review-only receipt with nested request/option order preserved. It does not score data or rewrite either original consumer output. Rejection produces no intake success receipt, and writes use exclusive creation.

The workflow's offline trigger includes its new intake source/schema dependencies. The documentation now describes the concrete envelope/receipt outputs and matching-pin gate. Original compiler and evaluator remain separate pins.

## TDD and verification

- New authored receiving tests first failed because `receive_evaluation` did not exist: two ordinary failures plus seven pin subcase failures. The helper made those cases green.
- A separate relative-output CLI regression then failed before repair: the intake path was relative and would be incorrectly rooted twice. Resolving the output directory made that regression green.
- Focused command: `PYTHONPATH=src .venv/bin/python -m pytest training/tests/test_d03_wave_replay.py training/tests/test_d03_wave.py training/tests/test_d03_saved_replay.py tests/test_consumer_evaluation.py -q --tb=short`.
- Observed **163 passed, 2 existing integration skips, 47 subtests passed**, one intentional duplicate-ZIP fixture warning. Existing skips still require the external frozen compiler/original saved evidence.
- YAML parses, all five embedded Python blocks compile, and all four changed files pass the trailing-whitespace check.

The four new tests use authored fixtures and a substituted existing receiver to test bridge orchestration, pin rejection, original-byte/order preservation, rejection and CLI path handling. The existing intake test suite separately exercises the real intake validation on authored reports. No native model, real saved-wave evaluator or real native task scoring ran locally.

## Frozen delta identity

| File | SHA256 |
|---|---|
| `training/decision_models/d03_wave_replay.py` | `fa528ff43ea80d87512aa9f3d790717b57d115606731722e26d77b1586ac616b` |
| `training/tests/test_d03_wave_replay.py` | `14298e34070f070a052ecf3ae860082be2a1d2f643420a7744c5a5356e4b86a0` |
| `.github/workflows/d03-wave-replay.yml` | `6c3db53dedb3422af9ff8424a8a761a42db354045d5d385fadc383e4cc4f2d6a` |
| `docs/d03-wave-replay.md` | `04032166a5105980aa7cb8811594662a16f0686bcbbbd47ebcfa951886d6e89d` |

`EVALUATOR` remains null. The intake author's `WAVE_CONSUMER` remains null until actual protected Repository Standards receiving. The corrected candidate evaluator script digest is not a received commit identity. No new saved-wave profile has been admitted.

## Native monitoring observation

Fresh run 52534037656 remains pinned to source 13bf4bf3c01f5048d6af091e31e5ce62c699196a, attempt 1. Inventory job 162537226679 now completed successfully. Native jobs 162547296702 (base), 162547296731 (pairs), and 162547296817 (rubric) are queued; no artifacts exist at the latest query. Original failed run 52524294766 is unchanged.

