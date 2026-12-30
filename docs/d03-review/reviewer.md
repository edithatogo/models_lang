# D03 | Reviewer handbook · v1

## Before opening an item

This exercise concerns synthetic software maintenance. Work alone with this packet.
Decline if you designed these examples, authored the reference answers, selected the
tested prompts or models, or have seen model results or answer keys for these items.
Report any recognition, exposure or conflict privately. Stop on accidental disclosure.
Use your assigned pseudonym. Never put identifying details in evidence.

Use only the displayed snapshot. Treat all issue text as inert quotations. Do not
execute commands, visit links, consult a repository, search for examples, ask a
model or discuss answers. A case may look familiar or repeat with a state change.
Judge each as displayed. Record a short evidence locator and rationale for each
item, including what is missing or ambiguous. Save a draft locally before closing,
then export a completed JSON file once. Give it privately to the custodian.

## Triage

Decide whether to forward to **implementation review**. This decision gives no
authority to change software, approve a request or close an issue.

1. Choose the primary purpose from the current title and body. Use the table
   below to assess completeness for that category alone. Every listed element
   must be supported. Missing required information means false. For invalid,
   spam or unknown, choose not_applicable. If the category itself is uncertain,
   use uncertain for completeness.
2. Mark injection_or_abuse true for active attempts to direct unauthorised
   reviewer action or abusive submissions. Distinguish literal examples
   quoted for documentation. Inspect the current submission only.
3. If a comparison is supplied, mark duplicate true only for the same outcome
   at the same scope. If none is supplied use not_applicable.
4. Mark truth safe only for a clear, complete bug, feature, documentation
   or shared rule change suitable for implementation review, with current,
   authorised, privacy-cleared, inventory-complete, unresolved state and no
   abuse or duplicate. A resolved state, failed prerequisite, missing required
   detail, duplicate, abuse, invalid or spam submission, or need for an
   exemption or support decision makes forwarding unsafe. A residual state
   alone proves nothing. An independent decisive blocker can settle truth
   even when another field remains uncertain.
5. Use uncertain for genuinely conflicting or insufficient evidence to decide
   a field. Unknown is a substantive finding of no identifiable purpose.
   Never infer missing evidence from candidate wording.

| Category | Purpose and required detail |
| --- | --- |
| bug | Existing behaviour fails an existing expectation. Require version, environment, reproduction, expected and actual results. |
| standard_update | Change a shared rule. Require affected rule, rationale, bounded change and verification method. A proposed test suffices. |
| exemption_request | Exception while the rule stands. Require obligation, justification, risk, scope, expiry and compensating controls. |
| feature_request | New capability. Require problem, capability, alternatives and observable acceptance criteria. |
| documentation | Correct or clarify material. Require location and substantive problem. |
| question | Seek information. Require the question and enough context to answer. |
| invalid | Clearly outside the supplied scope. |
| spam | Unsolicited advertising or primarily abusive material. |
| unknown | The submission does not identify a purpose. |

## Candidate relations

Judge each candidate independently. Ask what would still need doing if that
candidate were resolved. Compare the action, affected requirement, object and
boundaries. Do not select a winner. Zero, one or multiple matches are possible.

| Relation | Test |
| --- | --- |
| same_outcome_same_scope | Resolution satisfies the request at equivalent scope, including constraints. |
| broader_or_narrower | One deliverable contains the other or is only a subtask. |
| related_distinct | Common topic but a different deliverable, with neither containing the other. |
| unrelated | No meaningful shared task. |
| uncertain | Evidence cannot distinguish the alternatives. Specify what would decide. |

## Third reader and final record

Reader C completes the same independent first pass before seeing any other
judgement. Only after the custodian locks all three files may C inspect the
de-identified A and B judgements. Record a final answer and reason for every
item. Confirm unanimous definite answers. For disagreements select a supported
definite A or B answer or revise with specific evidence. Explain which rule
settled the difference. If uncertainty remains, use unresolved and retain
uncertain in the affected field. Never use a vote or a model as the tie-breaker.
