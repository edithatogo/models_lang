# QS-03: stronger historical ranking comparator and receiving follow-through

This 31 December 2026 Brisbane record extends the existing work package.
The [programme status](programme-status-20261229.json) remains the mutable
readiness record. The [30 December record](prompt-receiving-20261230.md),
original benchmarks, labels, responses, native receipts and failures are preserved.

## Implemented increment

The [historical full-text diagnostic](../../../docs/historical-ranking-fulltext.md)
adds a stronger lexical comparator using the same 256 original R00–R03 scores,
16 families and 64 candidate pairs. Exact input, draft-reference, archive,
saved-response, report and protected evaluator bindings are required. Original
title-only and native rankings, ties, metrics and denominators must reproduce
the historical report before the additive comparison can be accepted.

Full-title-and-body Jaccard uses the existing tokenizer. Native float32
yes-minus-no margins retain their native meaning. Metrics support multiple
relevant candidates and frozen-order ties; no-match families remain separate.
Paired comparisons retain family-level improvements, regressions, unchanged
and missing pairs. The existing seeded bootstrap supplies exploratory intervals.
The analysis was specified after collection and makes no independent-label,
holdout, multiplicity-adjusted, confirmatory or task-admission claim.

The existing read-only **Offline validation** workflow runs it in Actions and
preserves a separate versioned report and manifest. Invalid inputs hold the
analysis with the full planned denominator and no metrics. Diagnostic wall
time, process CPU and Linux process peak memory are separate from historical
native resources. Billing and model-token usage remain unmeasured. No model
call, native execution flag, calibration parameter or threshold is changed.

## Software assurance and execution boundary

The [independent review](evidence/prompt-receiving-20261231/review-historical-ranking-fulltext-software.md)
found no remaining actionable issue. It reproduced 47 inert tests: 45 passed
and two exact-consumer integrations explicitly skipped, and verified six exact
input bindings plus the original archive bytes.

The [complete local source gate](evidence/prompt-receiving-20261231/ml-fulltext-source-check.json)
passed 1,009 tests and 1,594 subtests, with ten skips, two warnings and strict
typing in eight modules. Tests took 85.10 seconds. This is software evidence;
later receipt/documentation additions still need final hosted validation.

The [local source-only refusal](evidence/prompt-receiving-20261231/historical-ranking-local-source-refusal.json)
retains the incomplete historical mirror checkout: 26 tracked files were
unavailable and the unchanged clean-source check refused it. No actual cohort
loader or scorer ran locally. Actions must establish the full import and
original-report parity. At preparation, no new comparison result was observed.

## Preserved hosted source evidence

The [a4e1f56 archive](evidence/prompt-receiving-20261231/hosted-a4e1f56/receipt.json)
binds the preceding Models Lang source to test merge
`fbce2357f947c0015fbc4b415a90bacc350ad781`, with identical complete tree
`a124b2107481f2a3f9df60e77de47e87ef4a0425`.

| Observation | Result | Boundary |
| --- | --- | --- |
| [Offline 52776750589](https://github.com/edithatogo/models_lang/actions/runs/52776750589/job/163355082596) | 998 tests, 1,571 subtests, nine skips, eight strictly typed modules | Precedes the full-text diagnostic |
| [Liquid plan 52776750739](https://github.com/edithatogo/models_lang/actions/runs/52776750739/job/163355084868) | 57 tests including one historical-source skip; exact new compiler passed | Native/evaluation jobs skipped |
| [Qwen plan 52776750767](https://github.com/edithatogo/models_lang/actions/runs/52776750767/job/163355083879) | 49 tests, zero skips | Native/evaluation jobs skipped |
| [Privacy 52776750663](https://github.com/edithatogo/models_lang/actions/runs/52776750663/job/163355083936) | Failed: 1,418 Gitleaks occurrences, zero reviewed; 2,548 Presidio advisories, zero blocking PII; 70 binary coverage gaps | Existing producer pin; not privacy-clean |

The repeated agreement report is byte-identical and adds no independent
judgments. Original ZIPs and decoded logs retain byte bindings. Previous
privacy counts remain attached to their original source revisions.

## Protected receiving and ownership

[RS source bindings](evidence/prompt-receiving-20261231/hosted-source-bindings.json)
preserve PR814 at `31537aca`: 5,209 tests including 155 skips, all 392 modules,
zero failures/errors/crashes/timeouts. PR819 at `329220f7` passed 5,198 tests
including 165 skips across 394 modules. Its exact-source canary passed 23 tests
without skips in 22.730 seconds. Actual test-merge trees equal their candidates;
overlapping discovery suites are not summed as independent tests.

PR814 then composed received `fa616623` at `6df8c915`. Its required policy run
was cancelled; no policy pass is claimed. After PR832 received, the next
independently reviewed composition at `224fee71` preserves all five new main
paths exactly and leaves all 31 prompt files unchanged. Its preflight passed
in 9.407 seconds. Fresh applicable hosted checks remain pending; old results
do not attest this new tree.

The [operational review](evidence/prompt-receiving-20261231/operational-review/component-receiving-operational-review-20261230.json)
attributes preserved failures to received CF-F evidence, seven stale enrolled
bindings, unchanged npm dependencies and a separately pinned Dapane image.
Aggregate-only attribution and coverage limitations remain explicit. A passing
focused canary does not replace a failed global canary.

The [policy review](evidence/prompt-receiving-20261231/review-receiving-policy-boundary.md)
distinguishes ordinary authorized component receiving from the stricter
automatic controllers. Required checks, applicable component acceptance,
resolved threads, current base and source-supported failure attribution remain
necessary. Unknown applicability remains unresolved; no control is bypassed.

The privacy owner continued PR805 in **PR831**, preserving its history. The
sequence is actual PR831 receiving, composition and qualification of PR819,
then adoption of the received privacy pin in the ML PR92/93 chain. PR822's
queue admissions received at `a7ae05f`. PR821/826 retain overlapping central
pin/review ownership; the old PR826 capacity defect is superseded. This package
does not duplicate their changes or weaken any failed verdict.

## Remaining scientific and operational gates

The 36-family pilot, 18/9/9 partitions, blind AI annotations and original
findings are unchanged. Both new native conditions remain disabled pending
their exact received renderer and producer. Nine calibration families remain
below fitting guards. No calibration benefit, threshold change, architecture
advantage, held-out result or new task admission is claimed.

Four natural maintenance dispatches do not establish sustained twice-daily
semantic service: model startup and the mini-swe loop skipped in the latest
observed run. Manual experiments cannot establish that cadence. No scheduled
inference workload was added.

The [manifest](evidence/prompt-receiving-20261231/manifest.json) binds this
additive evidence. Original v4 evidence and historical reports are unchanged.
