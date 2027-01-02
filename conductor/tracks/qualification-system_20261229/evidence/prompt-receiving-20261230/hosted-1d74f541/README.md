# Current-head hosted evidence for Models PR 93

The three requested hosted workflows succeeded for published head `1d74f54101d3c6c8df316f658bbd9689243eebb5`. Both new native jobs and both new evaluation jobs were explicitly skipped. The latest status observation was **2026-12-30 14:43:38 UTC**, within the authorized additional five-minute observation window.

This directory contains a read-only collection of provider metadata, decoded job logs and original artifact ZIPs. It does not grant merge, rollout or model-use authority.

## Final target results

| Workflow | Run / job | Reported result | Native / evaluation |
| --- | --- | --- | --- |
| [Prompt qualification development stage](https://github.com/edithatogo/models_lang/actions/runs/52769947910) | Run `52769947910`; inventory `163331887113` | Success; 57 tests in 0.765 seconds, including 1 explicit skip. The new exact compiler integration passed. | Native `163340161752` skipped; evaluate `163340161538` skipped. |
| [Prompt ranking development stage](https://github.com/edithatogo/models_lang/actions/runs/52769947838) | Run `52769947838`; inventory `163331886607` | Success; 49 tests in 0.340 seconds, no skips. The new exact compiler integration passed. | Native `163340024011` skipped; evaluate `163340026349` skipped. |
| [Offline validation](https://github.com/edithatogo/models_lang/actions/runs/52769947906) | Run `52769947906`; job `163331886248` | Success; 998 passed, 9 skipped, 2 warnings and 1571 subtests passed in 93.67 seconds. Strict mypy reported no issues in 8 source files. Reference agreement reporting and upload steps succeeded. | No native model execution is reported by this offline job. |

All three were first-attempt pull-request runs. The qualification skip is the historical `training.tests.test_d03_wave.Wave.test_complete_fixed_panel`, which reports `frozen consumer checkout required`. The new qualification test `test_complete_frozen_development_plans_and_single_factor_arms` and new ranking test `test_exact_plans_are_paired_and_change_only_instruction` both passed against the pinned consumer checkout. The quiet Offline validation log does not enumerate reasons for all nine skips. Its two warnings are the Starlette/httpx deprecation and the duplicate ZIP member created by the archive-rejection fixture.

The independent local 998-test/1571-subtest result remains separate evidence. These hosted counts come from the retained hosted log.

## Exact source and execution hold

The three target logs show the actual checkout as GitHub's test merge `5ee298189ae1ad4a3207a66ec53f971da388f2f0`, with parents `8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2` and published head `1d74f54101d3c6c8df316f658bbd9689243eebb5`. Provider Git-data responses independently confirm that the published head and test merge share tree `2df77f434287a89f2879ff1ae873a637a222fc8a`; see [source-bindings.json](source-bindings.json).

Both new inventory logs show consumer revision `61739374c9e1ff8c5493fb5f4c3e940d99a755e8`. The committed stages pin consumer tree `9ac7e1a36d879abbcfadfaf0abfc1ad584210d43`, and both exact plan-construction tests passed. Static committed-source inspection imported no repository code and confirmed these source identities and holds:

| Committed module | SHA-256 | Execution enabled |
| --- | --- | --- |
| `training/prompt_qualification_stage.py` | `ac099ad772f848c87381b487bd7e26da676c40efa704ce3203acb5c9bdc947a9` | `false` |
| `training/prompt_ranking_stage.py` | `c6450cd2f47f9f4dbc7b9683408b6a5b235a8322be8468844ae5a2949be1a34d` | `false` |

[static-execution-holds.json](static-execution-holds.json) also retains the exact plan-hash constants. Explicit hosted job skip conclusions corroborate the execution hold.

## Original artifacts and logs

| Artifact | Provider ID | Archive bytes | Verified archive SHA-256 |
| --- | --- | --- | --- |
| [prompt-reference-agreement-52769947906-1.zip](prompt-reference-agreement-52769947906-1.zip) | `18249791892` | 2,473 | `cbb5f355d8ddd318fde8f76ccf22394c58f9b0f45ed92cf00ed3f21d63056d02` |
| [liquid-d03-preflight-52769947714-1.zip](liquid-d03-preflight-52769947714-1.zip) | `18249855264` | 12,672 | `777ad6d4875ee0d40cbda1da1ba9ae55f9bb1e7270226ea986d4b513cf366f86` |

The first ZIP contains the original hosted reference report; it was retained without local metric computation. The second comes from the successful historical D03 preflight observed in the initial window. Their provider metadata and member byte lengths/SHA-256 values are in [artifact-18249791892.json](artifact-18249791892.json) and [artifact-18249855264.json](artifact-18249855264.json). Both archive digests matched the provider's SHA-256. The successful new inventory workflows had no artifacts; their retained logs provide the compiler/test evidence.

Six decoded job logs are preserved, including all three requested target jobs and the initial Windows package, Nemotron offline and D03 preflight jobs. The connector's decoded strings were encoded as UTF-8 without normalization and stored losslessly in deterministic `.log.gz` files, with gzip modification time zero and no embedded filename. Decompression was verified against every original decoded byte before removing the uncompressed working copies. These logs are not represented as original HTTP transport bytes.

[decoded-log-storage.json](decoded-log-storage.json) records the original `.log` name, stored `.log.gz` path, both byte lengths and both SHA-256 values. It also resolves the earlier `.log` references in the unchanged pending receipt and README. No timestamp line or trailing whitespace was stripped. The original ZIP bytes were unchanged by this storage conversion.

## Preserved timeline and scope

The first observation window ran from **14:28:41 to 14:38:25 UTC**. Its time-bound pending result remains intact in [receipt-pending-143825.json](receipt-pending-143825.json) and [README-pending-143825.md](README-pending-143825.md). At that cutoff, the three requested workflows were still queued. No subsequent success was backdated into that receipt.

The authorized follow-up began at **14:40:52 UTC**, with a **14:45:52 UTC** deadline, and queried only the three requested workflows. [observation-extra-001.json](observation-extra-001.json) records both inventories completed at 14:42:09 UTC while Offline validation was still running. [observation-extra-002.json](observation-extra-002.json) records Offline validation completed successfully at 14:43:38 UTC. The additive [receipt-followup-144338.json](receipt-followup-144338.json) binds these results to the original pending receipt by SHA-256.

Other workflow statuses were not refreshed in the additional window; their initial status remains time-bound to 14:38:25 UTC. This collection therefore makes no claim that all PR required checks have passed. No model inference, model-asset download, local model/annotation metric calculation, workflow dispatch, rerun, cancellation, remote write or source edit was performed. Native model quality, measured runtime resource behavior and authorization for native execution remain separate gates.

## Integrity index

[manifest.json](manifest.json) records the byte length and SHA-256 of every evidence file other than itself and `SHA256SUMS`. [SHA256SUMS](SHA256SUMS) covers those files plus `manifest.json`; it excludes itself. The original pending files are included unchanged.
