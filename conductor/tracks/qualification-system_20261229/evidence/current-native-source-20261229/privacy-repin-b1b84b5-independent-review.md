# Independent review — received RS791 privacy action pin

**Disposition: no unresolved substantive finding in the action-only repin.** This review binds the actual received source and leaves fresh models_lang receiving checks as their own gate.

## Exact candidate change

In models_lang checkout `native-receiving-candidate`, actual HEAD is `f3173b6ec830752fa5a4a6a0dcc8c291667e987d`. The only reviewed workflow change replaces `b521d4c0e593a80c8f4cc02fe7a41d58d7c86033` with received `b1b84b5fe892f0646165605695c799158357ba30` in `.github/workflows/privacy-secrets.yml`.

| Version | SHA-256 | Git blob |
|---|---|---|
| Original workflow | `e945207e2198fc26f2b15628c997e3193c95e2d14569edb29be6fe01107ca0d5` | `e4d74da9b4bb0176f039995f6950b2bfe98934c8` |
| Reviewed candidate | `e9343f00ad843947808a94bd605cd7a9781679536211a0ac49f3297017fce3d7` | `af5149fcad5f9db264585d77af4833e5a4476cda` |

Each pin occurs once. Applying the one replacement reproduces the complete candidate; reversing it reproduces the original bytes exactly. Consequently triggers, permissions, concurrency, checkout depth, profile/input behavior, runner, timeout and scanner gates remain unchanged. `git diff --check` passed. No source edit was made by the reviewer.

## Actual protected RS receiving

I independently read [PR791](https://github.com/edithatogo/repository-standards/pull/791), its original head check runs and the received Git commit. The PR is merged from head `0dbb85f94fac5a48a0e6303a452ef0cd56b8ec9e` into `b1b84b5fe892f0646165605695c799158357ba30`, tree `928a2a6d6982e86aaba464daa43c352a2feabd29`, with sole parent `81ea2e3fbd8692ed684bc5a75aa20c36518d3a4c`. GitHub reports its signature valid. I independently fetched the original head Git object and verified the received tree equals that head tree; all **eight received files were fetched as base64, independently Git-blob hashed and compared byte-for-byte with the six frozen implementation/data files plus the two original independent-review records**.

The head has **37 completed checks: 32 success and 5 skipped**, with no pending or failed check. Active default-branch ruleset `29688322` requires PR receiving, resolved threads, linear history, squash merging and strict `policy-gate`, `Analyze (actions)` and `Analyze (python)` checks from integration 15368. Those three checks succeeded. The ruleset lists no bypass actors and reports `current_user_can_bypass: never`. Classic branch-protection metadata is not used to negate the active ruleset. This describes Repository Standards; it does not claim administrative protection on models_lang main.

The original policy run is [52568067552](https://github.com/edithatogo/repository-standards/actions/runs/52568067552). The integrator separately reports its Python3.15.1 counts and is monitoring RS post-merge checks; I did not rerun or relabel those checks as my own tests.

## Transitive action behavior

The composite action itself is byte-identical at both pins, Git blob `d409f096125b6bd2edb882c5801ada18cfd08216`. I also fetched and independently compared the complete relevant 12-file runtime closure: the action, installer, build/runtime locks, wheel builder, Gitleaks installer, privacy guard, both scanners, Gitleaks configuration, Presidio licence input and reviewed Presidio findings.

All 12 are byte-identical at both revisions. Python **3.15.1**, uv **0.13.10**, Gitleaks **8.30.1**, checksum verification, full/incremental range selection, Presidio handling, scanner error/exit behavior and registry/preimage size limits therefore retain their existing implementation. No runtime installation, model execution or scanner rerun was needed to establish these byte identities.

Only two transitive runtime inputs differ: `privacy/reviewed-findings.json` and `privacy/reviewed-merge-copies.json`. Their received bytes exactly match the independently reviewed candidate: one observed original-commit checksum tuple and one explicit unchanged-whole-file two-parent merge binding, preserving all earlier records and unchanged caps. The eight actual-Gitleaks tests with zero skips and their negative controls remain bound to these same received data/test bytes. Unrelated conflict-workflow changes between the two RS pins are outside this action's runtime closure and were not imported as new qualification logic.

The models_lang D03 evaluator/compiler pin-bearing sources were separately compared with actual HEAD and remain byte-identical. The repin does not change their received evaluator or frozen compiler identities.

## Remaining boundaries

Fresh ML PR and receiving workflows must still demonstrate the new pin's actual behavior. This report does not mark an existing failure successful, close issue #780, admit staged/no-commit input, create a general checksum exemption or grant model/task/deployment approval.

A future ordinary ML receiving squash still requires its **own observed exact occurrence**, followed by the existing central review and receiving process. The whole-file merge binding does not admit such an ordinary commit. No bypass, cap change, permission change or fabricated future identity is introduced.

## Frozen evidence

- `privacy-repin-b1b84b5-independent-verification.json`: complete workflow, eight-file, runtime-closure and D03-pin identities.
- `privacy-repin-b1b84b5-independent-api.json`: actual PR, commit, complete comparisons and branch/ruleset inventory.
- `privacy-repin-b1b84b5-protection-checks.json`: active ruleset and all 37 original-head checks.
- `privacy-repin-b1b84b5-source-identities.json`: received original files and composite action identities.
- `privacy-repin-b1b84b5-independent-review-freeze.json`: report and evidence hashes.

Reviewer: `/root/consumer_d03`, independent of root's pin edit and the central registry author. No GitHub review approval is fabricated by this local review record.
