Remediation and current consumer receiving are complete.

- Central review was received through protected PR #788 at `b521d4c0e593a80c8f4cc02fe7a41d58d7c86033`, tree `ec7c2f01b221082a774ad88959e3943f453c863f`. The seven independently reviewed blobs are unchanged. The final candidate had 32 successful checks and five intended skips; all 17 receiving push workflows and CodeQL passed. Hosted policy verification covered 4,859 tests, including 145 skips, with no failures, errors, crashes or timeouts.
- Consumer [models_lang PR #90](https://github.com/edithatogo/models_lang/pull/90) received the exact action pin at `35af8227bc62824fd2170e3965dbfaaa98e7fe7c`, tree `fcacd23ef826515fd994f9ad6a1e571b9b0a322f`. Independent receiving verified all 55 published blobs and the unchanged original sampled receipt.
- Fresh [candidate privacy run 52554642447](https://github.com/edithatogo/models_lang/actions/runs/52554642447) and [received privacy run 52555353362](https://github.com/edithatogo/models_lang/actions/runs/52555353362) passed. On the received change, Gitleaks reported zero findings; Presidio covered all 55 selected files with zero blocking findings and three retained advisory numeric-line detections.
- Only the individually reviewed provenance-checksum findings and separately verified complete-file copy binding were added upstream. Scanner behavior, resource limits, earlier reviewed entries and exact scientific evidence are preserved.

This closes the current scanner-review and consumer-pin blocker. Original privacy failures, the historical receiving sequence, and failed native sampled run 52515117129 remain recorded as originally observed. No task qualification or decoding-benefit claim follows from this privacy repair.

Administrative enforcement is a separate, still-open owner handoff: models_lang currently exposes no main-branch protection/ruleset. PR #90 used ordinary PR receiving only after all applicable checks passed; this does not claim GitHub enforced protection that is absent. No administrative protection was changed or bypassed.

Observed closure comment: https://github.com/edithatogo/repository-standards/issues/780#issuecomment-8191311264
The subsequent update returned state closed and reason completed.
