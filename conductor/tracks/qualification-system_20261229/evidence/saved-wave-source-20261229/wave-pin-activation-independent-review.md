# Independent review: D03 consumer receiving-pin activation

## Outcome and independence

No unresolved substantive implementation, scientific-interpretation or reliability finding was identified in the receiving-pin activation delta. A non-blocking description inconsistency was reported and corrected: the schema top-level description now describes the actual received binding. Its final SHA256 is included below; the description correction changes no accepted property.

This review covers root's activation of actual received consumer identities in `wave-receiving-candidate`, plus the associated schema and authored acceptance/None-gate test delta. The reviewer authored earlier bridge implementation, so this is an independent review of root's later pin activation, not a claimed independent review of the reviewer's own bridge source. Earlier bridge implementation/integration has separate root/runtime reviews. No source files were edited during this review.

## Independently observed receiving identity

Fresh read-only GitHub connector responses establish:

- Repository Standards PR #785 is closed and merged; merge commit `a9eed3f1590bfe5a2cfa764921a13e310c1ba869`, base branch main and final PR head `30acb66595b75ca9dfa3b396cd856120b3158201`.
- The merge commit's actual tree is `1ad40762b231f25a52ed107e6358770a4d950918`, with parent `598ee311a32e246cb1b0c467cfc9e1a3276ba7a4`. GitHub reports its commit signature verified. This review observes the actual merged identity; these endpoints alone do not independently establish administrative protection settings.
- `scripts/issue_prompt_panel_evaluation.py` was fetched at that exact commit as original base64. Decoded length is 32,854 bytes. Independently calculated Git blob SHA1 is `5843324de82fcdb94c1e205f4cf88692c112485b`, equal to the fetched file identity. Independently calculated SHA256 is `7d3846430ab3050c64ce6bce7e937b8a94d6f5d4932714ef601eb5a44deca040`.

The bridge EVALUATOR, intake WAVE_CONSUMER, fixed WAVE_EVALUATOR_SHA256 and schema agree on repository/path/revision/tree/script bytes as applicable. The compiler remains separately pinned to `6df7e32428b66b90773524cce719e18b259fc566`.

Original fetch responses are preserved in `wave-pin-activation-independent-fetch.json`. Machine-readable recomputation and reviewed file identities are in `wave-pin-activation-independent-checks.json`.

## Implementation and scientific boundaries

Compared with the staged, previously reviewed source immediately before activation, normalising only the WAVE_CONSUMER assignment makes the entire intake Python AST identical. Normalising only EVALUATOR makes the entire bridge Python AST identical. Comments change to describe actual receiving. The staged intake baseline SHA256 was `010a77295da4215529119bface8362d346bb260fe22a3579267be47adba624f3`; the staged bridge baseline was `6f18b4d23a4a00f49867848855b7987a97f92803a8a1b4115f75cf8781b1a677`.

The final schema delta changes the previously false revision/tree slots to exact constants and updates two descriptions. Restoring those slots and descriptions reproduces the entire pre-activation schema. No arbitrary source declaration, runtime environment override or revised scientific criterion was introduced.

The bridge still verifies the consumer checkout's actual HEAD, tree, evaluator bytes and clean working state before analysis. The intake helper still requires exact equality between EVALUATOR and WAVE_CONSUMER. The intake still validates original report byte hashes and accounting, preserves the original wrapper, and returns review_only with execution_authorised, qualification_admitted and provenance_verified all false. The absent-pin branches continue to reject. Source activation does not turn a functional pass into task qualification, authenticate independent labels, admit a failed execution, change Brier scaling or approve deployment.

The source comparison establishes that scoring, archive admission, runtime/resource/deadline/cleanup gates and planned failure denominators are unchanged by this delta. No actual wave preparation or saved-response scoring was performed.

## Independent authored verification

Executed from the candidate checkout:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=src:. /workspace/scratch/d0fb80ffd22f/models_lang/.venv/bin/python -B -m pytest -q --tb=short -p no:cacheprovider tests/test_consumer_evaluation.py training/tests/test_d03_wave_replay.py
```

Observed result: **163 tests and 46 subtests passed**, exit 0, in 1.35 seconds. One warning is the existing intentional duplicate-ZIP-name fixture. Original final test output is preserved in `wave-pin-activation-independent-tests.log`.

The new acceptance test validates an authored wrapper through both the activated schema and Python intake using the actual received pin, then asserts review-only/no-admission/no-authority/no-provenance status. The old unreceived-pin test now explicitly monkeypatches WAVE_CONSUMER to None and retains its fail-closed CLI/assertions. Existing mismatch, wrapper-order, failure-denominator, archive and intake fixtures remain passing. The subsequent schema-description correction was independently checked to change no property; no redundant test rerun was needed. No native model execution or actual saved-response evaluation occurred.

## Exact reviewed files

| Path | SHA256 |
|---|---|
| `src/models_lang_decisions/consumer_evaluation.py` | `e20342f74f3bea34e78661fb2d1c39136b592644ffea07098b9277eddb34ec7c` |
| `training/decision_models/d03_wave_replay.py` | `c72c1477e95984f937c9e5933b1942a9f2a7baeeb374cfaba7a7cd16b9e38b26` |
| `contracts/consumer-evaluation-intake.schema.json` | `ad5a1c9b4a312658ca814cabdb4c2b0a67b0cab2d9528eb2a61d6c33afb9b392` |
| `tests/test_consumer_evaluation.py` | `9ba852fcba34e9604200c7181b75c2f2aebf43ca80e15992d035397e26a9b8ba` |

Root owns final integration, complete applicable hosted gates and protected receiving. This review does not certify task qualification or deployment.
