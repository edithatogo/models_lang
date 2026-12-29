# Independent review: paired cleanup diagnostics and explicit vision hold

## Outcome

No unresolved substantive finding in the five-file candidate reviewed against received `35af8227bc62824fd2170e3965dbfaaa98e7fe7c`. This is approval of the bounded source change for ordinary integration and hosted checks. It is not receiving, a new execution authorisation, a native failure diagnosis, or model qualification.

The review was performed read-only in `/workspace/scratch/d0fb80ffd22f/paired-rss-diagnostic-35af`. No author source, historical receipt, activation, model asset or native result was changed. No native model execution or actual saved-response scoring was performed.

## Frozen identity

| Path | SHA-256 |
|---|---|
| `training/decision_models/paired_decoder_native_condition.py` | `8a9d584d60afc3c75a867ca3fa6c0b6971597c3ad61160b66bc75d72865a7b77` |
| `training/tests/test_paired_decoder_native_condition.py` | `fc233d66fe33f3989ad5dcc6c2c1b103573d0641c2a2b3a884e6751126e5aa02` |
| `training/decision_models/paired_decoder_vision_load_condition.py` | `3780542dfff05a284b2e8100109eab4e4754e5640a04a68334f705237a108f36` |
| `training/decision_models/paired_decoder_vision_load_condition.json` | `983c9a1b3e61b033755ea2a787eb28825b08d50c3d011985bc989bc67b0e9f79` |
| `training/tests/test_paired_decoder_vision_admission.py` | `a49a3d700192310f4c066ad9266185590fc617947e451ec52ad6e4712d2e2082` |

The fifth changed path is the admission test, not the unchanged `test_paired_decoder_vision_load_condition.py`. The final author handoff and this review use the observed path. Both vision test modules were independently executed.

## Implementation and reliability assessment

The paired sampler forwards its optional diagnostic dictionary to the already received Liquid process-tree RSS reader, and nests that context only after an exception in the existing caught classes. The reader itself, its process observations, retirement rules, return values, and failure conditions are unchanged. When diagnostics are absent the original call signature remains in use. Successful observations do not gain a diagnostic payload.

The additional context contains the existing fixed reader-stage/reason categories, bounded PID and PID role, fixed process-state codes, and capped field/task/child counts. It carries neither raw `/proc` contents nor raw exception text or filenames. The existing exception-class/errno/proc-entry projection remains present. A read error still produces the same unavailable RSS and preserved headroom; headroom exceptions keep the same type and arguments. No gate, deadline, sample interval, terminal proof, cleanup rule, retry or ledger admission was changed by the RSS delta.

Independent reproduction of the differential checker compared the exact two original definitions extracted from Git at 35af with the candidate across 72 authored cases in two diagnostic modes. All 144 comparisons preserved return values or exception types and arguments, process read order, capacity calls, and legacy diagnostics after removal of the additive context. Six comparisons raised and 138 returned. This supports unchanged orchestration semantics for the tested cases; it does not reproduce the historical native failure.

The owned inert-worker regression retains a failed row and its original response when cleanup RSS is unavailable, preserves all remaining planned slots, and requires cleanup/rest/terminal accounting. The supplied context may explain a future authorised observation more precisely. It does not establish which branch, process state or field caused the already retained native `ValueError`.

## Activation and scientific boundaries

Changing this helper invalidates the old vision activation's exact source binding. The patch addresses that incompatibility with an explicit hold: source and condition execution flags are false, the activation reference is null, and the condition digest matches its exact new bytes. A comparison of parsed conditions found only `execution_enabled` and `received_activation` changed. Every model, runtime, rights, workload and numeric resource field remains identical. An AST comparison of the vision module after removing its two activation assignments found no other code change.

The production-stage test requires a consistent held state, including `_require_enabled()` refusal before acquisition. Its active branch continues to invoke the real `load_activation` implementation and verify local source ancestry, retained commit/tree, helper hashes, condition preservation and load-only permissions. It does not replace those checks with a fixture. The authored positive/negative Git-history tests and wrapper test classes are AST-identical to 35af and passed independently. The old activation assertion and the successful vision observation on 35af are unchanged.

The changed source therefore deliberately cannot use the historical vision activation. Any future activation must be separately reviewed against an actual received disabled commit/tree. Receiving this diagnostic patch alone neither authorises another run nor changes any qualification status.

## Independently observed checks

Using `/workspace/scratch/d0fb80ffd22f/models_lang/.venv/bin/python` (CPython 3.12.16), with bytecode/cache writes disabled:

- Native-condition authored/inert tests: **30 passed; 57 subtests passed**.
- Vision load-condition and admission tests: **35 passed; 59 subtests passed**.
- Exact-baseline differential: **144 comparisons passed** over 72 authored cases.
- All five SHA-256 identities matched the final frozen handoff.
- Parsed condition projection and vision-source AST projection confirmed the limited hold change.
- Authored activation-history and wrapper test classes matched the original ASTs.

The author's final full offline result is **864 tests passed, 1,363 subtests passed, seven existing skips, two existing warnings, strict typing across eight source files**. That is recorded as author-run evidence, not an independently rerun full gate. The first failed full gate remains historical evidence of the stale-activation rejection. Ordinary hosted checks and protected receiving remain the integrator's responsibility.

## Evidence files

- `agent-reports/paired-rss-diagnostic-independent-identities.json`
- `agent-reports/paired-rss-diagnostic-independent-tests.log`
- `agent-reports/paired-rss-vision-hold-independent-tests.log`
- `agent-reports/paired-rss-diagnostic-independent-differential.json`
- Author context: `agent-reports/paired-rss-diagnostic-handoff.md` and `agent-reports/paired-rss-diagnostic-verification.json`

No changes or review blockers are requested for this frozen scope.
