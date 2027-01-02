# Written receiving-policy boundary review

## Answer

**Conditional yes for the explicitly user-directed, ordinary protected receiving of an independently qualified producer component. No for bypassing the separately configured public auto-merge controllers. Actual readiness of a particular current PR remains unverified by this policy review.**

The written rules do not make every configured failing workflow a universal source-qualification gate for every isolated producer change. They require the applicable hosted checks, independent review, complete source qualification, preserved native/instruction-defined controls and ordinary protected receiving. They expressly separate producer qualification from later qualification of a consumer pinned to the received producer.

A demonstrated pre-existing or other-owner consumer/starter failure can therefore be recorded as a separate failed component or later-adoption gate. That is a scope determination, not a waiver: the failure stays failed, its owner and evidence remain visible, and no claim of qualified consumer operation follows from receiving the producer.

The stricter public auto-merge controllers have a different, explicit operational contract. Their write path requires a successful complete rollup and acceptable complete Actions suites; optional failures refuse that path too. A person manually dispatching either controller is still using that controller and is subject to its full rules. The user-directed single-component receiving described in the assignment is not automatically identical to manually dispatching those controllers.

**The earlier blanket interpretation was overbroad if it treated every red workflow as an applicable acceptance failure for this producer, or imported the unattended controllers' stricter eligibility into every ordinary component reception. It was correct when describing what those controllers themselves will permit.**

## Primary sources and provenance

I read the repository's actual AGENTS, normative documents and the implementing checks. I did not infer authority from past merges, another agent's disposition or GitHub's willingness to accept a mutation.

Policy baseline: received RS commit `f6d5b1e5b2a1ded6ceee43b96c2533550be27d99`. The local checkout was `31537aca6161f5b8e53b63eb6e53a490e1514bb1`; Git comparison confirmed that all cited policy files and the two examined enforcement implementations are identical to the received baseline. The references below are immutable source links.

| Source | Relevant rule and implication |
| --- | --- |
| [AGENTS.md, work-package delivery](https://github.com/edithatogo/repository-standards/blob/f6d5b1e5b2a1ded6ceee43b96c2533550be27d99/AGENTS.md#L9) | The unit is a coherent independently receivable package, and a producer that must be received before its consumer retains that integration boundary. This does not require unrelated consumer completion before producer reception. |
| [AGENTS.md, required evidence](https://github.com/edithatogo/repository-standards/blob/f6d5b1e5b2a1ded6ceee43b96c2533550be27d99/AGENTS.md#L29) | Run documented validation, retain failures and identify remaining release/data/credential/human-review gates. Public maintenance writes may not bypass checks; changed source requires applicable requalification. |
| [Agentic development, working loop](https://github.com/edithatogo/repository-standards/blob/f6d5b1e5b2a1ded6ceee43b96c2533550be27d99/docs/agentic-development.md#L30) | Receive the reviewed head after applicable hosted checks pass, then verify receiving main. A model recommendation cannot override a failed check or expand authority. |
| [Agentic development, public maintenance table](https://github.com/edithatogo/repository-standards/blob/f6d5b1e5b2a1ded6ceee43b96c2533550be27d99/docs/agentic-development.md#L55) | The conflict/help-merge row directs that assignment to the opt-in guard. The separate quality/safety/privacy/documentation row requires independent review and required checks, and prohibits replacing failures with waivers. The surrounding section describes maintainer-directed Git/GitHub work and an integrator publishing its reviewed source. It does not state that every such producer reception must be a sweep invocation. |
| [Admitted Python policy, authority](https://github.com/edithatogo/repository-standards/blob/f6d5b1e5b2a1ded6ceee43b96c2533550be27d99/docs/opengrep-admitted-policy.md#L11) | Candidate catalogue changes cannot alter a separately pinned producer. The candidate qualification job and received-producer enforcement job have different purposes. |
| [Admitted Python policy, receiving](https://github.com/edithatogo/repository-standards/blob/f6d5b1e5b2a1ded6ceee43b96c2533550be27d99/docs/opengrep-admitted-policy.md#L104) | Receive the producer after independent implementation/finding review, native qualification, complete policy checks and ordinary protected receiving. Then qualify a real consumer using that exact received commit before receiving its opt-in caller. Existing gates and required-check identities remain intact. |
| [Static-security standard, job versus branch status](https://github.com/edithatogo/repository-standards/blob/f6d5b1e5b2a1ded6ceee43b96c2533550be27d99/docs/security-static-standard.md#L172) | The enrolled job consumes the received action/catalogue and cannot use candidate catalogue edits. Job-level failure and branch-required status are explicitly distinct. |
| [Admitted Python policy, enrolled paths](https://github.com/edithatogo/repository-standards/blob/f6d5b1e5b2a1ded6ceee43b96c2533550be27d99/docs/opengrep-admitted-policy.md#L111) | Enrolled callers retain a strict exit-code gate. Provider protection readback is required before declaring a check branch-required; the workflow alone does not establish that status. This permits neither editing the verdict nor assuming that every job is a protected context. |
| [F02 enforcement standard](https://github.com/edithatogo/repository-standards/blob/f6d5b1e5b2a1ded6ceee43b96c2533550be27d99/docs/enforcement-policy-standard.md#L11) | Required checks are exact-head, successful and current-base; stronger local controls remain. Logical policy requirements and exact provider context mappings must also be preserved. The offline policy is not itself a live authorization. |
| [Privacy rollout standard](https://github.com/edithatogo/repository-standards/blob/f6d5b1e5b2a1ded6ceee43b96c2533550be27d99/docs/privacy-secrets-standard.md#L149) | Existing native/instruction-defined gates cannot be weakened. Its narrowly specified old baseline-only installation case does not waive a required check, review, security gate or privacy failure after execution. That historical exception is not a generic exemption for these PRs. |

## Why the sweep rule is not a universal ordinary-receiving rule

[The public merge-sweep section](https://github.com/edithatogo/repository-standards/blob/f6d5b1e5b2a1ded6ceee43b96c2533550be27d99/docs/automatic-pr-branch-updates.md#L200) identifies two specific scheduled workflows, the `ESTATE_PR_AUTOMERGE_MODE` switch, their manual input modes and their exact `automerge` label. Its later requirements refer to those workflows/controllers and their write paths. The statement about manual application in that section means manual application of the controllers; it is not a definition of all maintainer-directed GitHub reception.

The public-maintenance table's conflict/help-merge row uses imperative wording within that assignment. It should be followed when performing that guard-mediated conflict/merge-assistance workflow. It does not expressly replace the quality/privacy row or the more specific producer-first ordinary-receiving contract. In the present task, authorization concerns receiving the integrator's independently reviewed component, not commissioning an estate sweep or using a controller to override a hold. My conditional yes applies to that stated scope only.

This is an interpretation of the written scope, not a claim that a refused automatic operation can be retried through another mechanism. If the chosen operation is the documented controller path, its stricter rules remain binding.

The implementation confirms the distinction:

- [F02 effective-control evaluation](https://github.com/edithatogo/repository-standards/blob/f6d5b1e5b2a1ded6ceee43b96c2533550be27d99/scripts/f02_enforcement_policy.py#L1034) iterates the policy's required contexts. Each needs exactly one completed successful observation on the current head, with base freshness checked separately. It does not turn every supplied optional check into a required policy context.
- [The public guard's suite and rollup checks](https://github.com/edithatogo/repository-standards/blob/f6d5b1e5b2a1ded6ceee43b96c2533550be27d99/scripts/pr_automerge_guard.py#L472) require complete Actions suites and a successful rollup. Required checks accept only success; optional checks can also be neutral or skipped. Optional failure does not pass. Both auto-merge enrollment and direct squash within that guard re-read and enforce these conditions. There is no generic other-owner/pre-existing-failure exception in that path.

## Conditions for defensible separation in ordinary component receiving

The following are evidence obligations drawn from the cited scope and preservation rules, not a new approval workflow:

1. **The package is independently receivable.** Its accepted source boundary and rollback boundary are explicit. It does not claim that the failing downstream consumer, starter, image or operational feature is qualified or repaired.
2. **All required controls and applicable acceptance checks pass.** Current provider protections, explicit instruction-defined requirements, relevant native qualification, full policy validation, independent review and any package-specific canary must be satisfied for the exact reviewed source. Three green protected contexts alone do not prove this complete set.
3. **Separation has actual source evidence.** Identify the failed workflow/job, exact source and producer pin, observed failure and responsible owner. Show why it belongs to unchanged other-owner bytes or a later consumer-adoption boundary. An unchanged workflow file or old pin alone is insufficient: the same workflow may have detected a regression newly introduced by this PR.
4. **The failure remains a failure.** Retain its original receipt and unresolved gate. Do not edit conclusions, remove required checks, change severity, introduce broad suppressions, weaken scanner/refusal rules, or publish a false all-checks-green statement.
5. **Actual integration requirements remain.** Reconcile current base and overlapping changes; preserve active parent-producer ordering such as PR805 before a dependent PR819. Receive the true producer revision before a consumer adopts it. A passing old tree does not qualify a newly composed tree.
6. **Protected receiving is observed, not inferred.** The assigned authorized integrator must still satisfy the receiving repository's live controls and subsequently verify receiving main. A clean API response is not a substitute for source qualification or receipt evidence.

If a failure is required, explicitly part of this component's acceptance, caused by its changed bytes, or of unknown provenance, it cannot be separated on the mere assertion that another owner is working on it. Unknown applicability stays unresolved until the relevant evidence is established.

## Application to the described RS work

An unchanged received-pin consumer failure, an unchanged npm starter dependency failure, or a failure rooted in an already-received CF-F artifact is a **candidate for separate attribution**, not an automatic producer blocker and not an automatic exemption. The existing exact-source comparisons and failure receipts must demonstrate the attribution. This review does not newly diagnose those failures or inspect the latest PR826/805 head.

For an isolated producer whose own review, native qualification, source-policy tests and required checks all pass, the written producer-first contract permits ordinary protected receiving without claiming that a later pinned consumer has already passed. Requiring that consumer to adopt an unreceived candidate in order to let the producer receive would contradict the prescribed sequence.

Conversely, neither a parent dependency nor a privacy failure within the candidate's own applicable scope disappears because the change is called a producer. The ordinary-receiving conclusion does not qualify a composed tree containing later queue source, update any pin or dispose of active PR805/826 work.

**Decision for current PRs:** this review supports the conditional policy boundary; it does not independently certify a particular present head as ready to merge. That requires the current exact candidate/base/protection observations and a defensible check-applicability record. No merge, ruleset edit, workflow dispatch, rerun or bypass was requested or performed.
