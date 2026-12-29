# Native development evidence and receiving — 29 December 2026

This is an additive receiving record for the existing QS-01–QS-06 and C1–C7
programmes. It separates received source, native observations, development
analysis and outstanding qualification. The maintained
[programme status](programme-status-20261229.json) remains the completion and
dependency register. Nothing in this record admits independent task
qualification or a consumer deployment.

## Received source and dependency identities

[models_lang PR90](https://github.com/edithatogo/models_lang/pull/90) received
package **0.7.0** at `35af8227bc62824fd2170e3965dbfaaa98e7fe7c`, tree
`fcacd23ef826515fd994f9ad6a1e571b9b0a322f`. The received offline workflow passed
861 tests and 1,347 subtests, retained seven skips and checked eight package
modules with strict typing. Eight installed-package configurations passed
across Linux, Windows and macOS, including the stated ARM environments and
Python endpoints. These package/contract checks do not establish native model
compatibility on those platforms. Received checks comprise 23 successes and
six intentionally skipped native jobs.
[Original receiving record](evidence/receiving-35af-20261229/ml-pr90-receiving.json).

**models_lang main has no administrative branch protection or applicable
ruleset in the recorded observations.** Receiving was an ordinary checked PR
merge after independent review, with no administrative bypass or settings
change. It must not be described as an administratively protected merge.
Repository Standards has its separately observed active protected rule.
[Protection observation](evidence/protection-observation-20261229/receipt.json).

The consumer evaluator is pinned to Repository Standards
[PR785](https://github.com/edithatogo/repository-standards/pull/785), received
`a9eed3f1590bfe5a2cfa764921a13e310c1ba869`, tree
`1ad40762b231f25a52ed107e6358770a4d950918`, evaluator SHA-256
`7d3846430ab3050c64ce6bce7e937b8a94d6f5d4932714ef601eb5a44deca040`.
The distinct frozen request compiler remains
`6df7e32428b66b90773524cce719e18b259fc566`. The privacy action is pinned to
[PR788](https://github.com/edithatogo/repository-standards/pull/788), received
`b521d4c0e593a80c8f4cc02fe7a41d58d7c86033`; its seven reviewed blobs and
successful receiving checks are retained. The original privacy failure remains
historical evidence; fresh models_lang privacy run 52555353362 passed.
[Privacy receiving proof](evidence/receiving-35af-20261229/rs-pr788-receiving-proof-20261229.md).

The subsequent Repository Standards main observation is
`81ea2e3fbd8692ed684bc5a75aa20c36518d3a4c`, tree
`7ea2914284d47a428ca47d95d1ad00d900fbeb31`. Other agents' PR778/PR784 work is
preserved. This main movement does not silently update either pinned dependency.
[Concurrent-state observation](evidence/receiving-35af-20261229/current-repository-observation.json).

[standards_check PR226](https://github.com/edithatogo/standards_check/pull/226)
received `52e1e1d8dffc16b35d6b3102441ffaa1484953d2`, tree
`75a3a4e757347854a1bc65be606700bd75353d63`, with 30 successful candidate checks
and one skip; received checks show 33 successes and one skip. Its optional
preflight reuses the shared 0.6.0 selector pinned to `f075554…`, preserves the
original 36-request protocol and returns **no_match** because there are zero
matching task-qualified records. It performs no inference and promotes no
canonical pack. [Receiving proof](evidence/receiving-35af-20261229/standards-check-pr226-receiving.json).

## Two completed hosted development replays

The two successful first-attempt hosted replays at exact 35af retain separate
original native waves and the existing consumer evaluator. Original ZIPs,
collector wrappers, import receipts, raw reports and order-sensitive request
digests are preserved. An independent receiving review verified copied fields
and original-byte bindings without locally rerunning the evaluator.
[Review and artifact identities](evidence/hosted-wave-intake-20261229/hosted-wave-independent-evidence-review.md).

| Hosted replay | Original native wave | Base | Rubric | Pair decisions | Ranking scores | Terminal-eligible slots |
|---|---|---:|---:|---:|---:|---:|
| [52556989322](https://github.com/edithatogo/models_lang/actions/runs/52556989322) | 52524294766 | 20/20 | 20/20 | 64/64 | 0/256 | **104/360** |
| [52557143264](https://github.com/edithatogo/models_lang/actions/runs/52557143264) | 52534037656 | 20/20 | 0/20 | 64/64 | 0/256 | **84/360** |

Successful replay does not reverse either failed native workflow. Both rank
producers saved 256 raw validated rows, but failed terminal supervision excludes
all from scoring. The second rubric's 20 rows are likewise failed. Original
input statuses and effective scoring eligibility remain separate; every
planned slot stays in the denominator.

D03 remains 14 authored cases: four deterministic controls and ten native
residual cases, with 111 planned answers per full ten-request panel. The
separate multi-candidate pilot contains 16 families, four candidates each:
12 positive families and four deliberately without a relevant candidate. These
are development examples, distinct from the Liquid eight-request/100-answer
canary, Qwen three-candidate canary and any future independent holdout.

The reports preserve the consumer's **0–2 multiclass Brier definition**. In
the first wave, P00 category Brier is 0.1300668757412843 and P02 is
0.008719447244712823; the copied P02-minus-P00 difference is
−0.1213474284965715, with exploratory 95% interval
[−0.1939599946274445, −0.06653987953253557]. Category correctness is 10/10
for both, and the reported correct-disposition difference is zero. P01's worse
result remains visible. These intervals were specified **after collection**,
use seven declared development families whose independence is unverified, and
do not support a prespecified confirmatory or
multiplicity-adjusted selection claim. The second wave's unavailable P02/P03
comparisons remain null, with full missing-data bounds.
[Unchanged report projections](evidence/hosted-wave-intake-20261229/observed-report-summary.json).

All eight conditional comparisons have **zero eligible proposal families** and
zero eligible families with complete ranking. There is no observed conditional
reranking benefit. The lexical comparison is a within-pool title-token
baseline, not an estimate of retrieval recall. Native resources remain the
original measurements; absent human-review burden, cost and energy are not
estimated. Both intake outcomes are `review_only`.

## Complete new collection awaiting hosted evaluation

Native [run 52557266059](https://github.com/edithatogo/models_lang/actions/runs/52557266059)
completed at 35af, first attempt, with **360/360 terminal-accepted slots**:
base 20, rubric 20, pairs 64 and ranking 256. This is a separate observation;
it does not replace or pool the failed historical waves. Original artifacts
and run/job identities are retained, including ranking members inside the
pairs artifact. The candidate profile is `d03-wave-52557266059-v1`.
[Hosted identity](evidence/native-d03-52557266059/hosted-identity.json) and
[artifact receiving](evidence/native-d03-52557266059/artifact-receiving.json).

Consumer scoring remains pending exact-profile source receiving and a
separately bound hosted replay. No local score, uncertainty interval, ranking
benefit or task admission has been inferred from successful execution alone.

## Paired-decoder observations and the diagnostic hold

Vision [run 52557389537](https://github.com/edithatogo/models_lang/actions/runs/52557389537)
completed all **three load-only profiles**: standard, DFlash2 and DSpark, with
owned-process readiness and cleanup. Image encoding attempts and inference
attempts are both zero. This establishes the bounded loading observation, not
vision-language inference, preprocessing equivalence, draft activity or
decoding benefit. Exact LFM3-VL-2B target/projector and drafter revisions,
weight digests, licence receipts and source bindings are retained in the
[original receipt](evidence/paired-hosted-35af-20261229/vision-receipt.json).

Both paired runs used pinned llama.cpp `b13358`, source
`08c00f2becc85024ef5cb4d705e402bf9a65b0a0`, on GitHub-hosted Ubuntu 24.04,
Intel Xeon 6975P-C, with four logical CPUs in affinity. Vision sampled maximum
RSS was 2,593,685,504 / 3,068,932,096 / 3,033,305,088 bytes for the three
profiles. Those sampled maxima are not asserted to be unsampled peaks, and
different jobs do not authenticate the same physical host.
[Identity and resource verification](evidence/paired-hosted-35af-20261229/vision-receipt-verification.json).

Greedy [run 52557531045](https://github.com/edithatogo/models_lang/actions/runs/52557531045)
failed: all **64 arm slots / 32 pairs** remain, comprising 22 completed arms,
one failed arm and 41 unattempted arms. The hosted summary retains 11/16
complete DFlash2 pairs with matching tokens/stops, and 0/16 complete DSpark
pairs. Full fidelity and native qualification remain false. A required cleanup
RSS observation failed with `ValueError`; the original diagnostic does not
identify its underlying cause. A returned response and prior valid sample do
not repair the missing required proof. This distinct source/hardware
observation is not a completed same-source/same-device replication.
[Original receipt](evidence/paired-hosted-35af-20261229/greedy-receipt.json) and
[receiving handoff](evidence/paired-hosted-35af-20261229/paired-native-52557-receiving-handoff.md).

The separately frozen, independently reviewed diagnostic source candidate
forwards bounded details from existing RSS reads. It changes no accepted value,
resource gate, deadline, sampling schedule, cleanup rule or retry policy.
Authored tests and 144 baseline/candidate comparisons preserve behaviour after
diagnostics are projected away. Because the shared helper changes, the next
source tranche explicitly **holds vision loading**: both enable flags are false
and `received_activation` is null. The prior 35af activation and successful
receipt remain intact. Fresh activation must separately bind the actual
received disabled commit; old source hashes must not be refreshed to bypass
that review.

## Local preparation and remaining qualification boundaries

The independently reviewed [Debian 13 local-load source](../../../docs/paired-decoder-local-load.md)
is disabled preparation for QS-04/C2/C4. It reuses pinned acquisition, readers,
three load profiles and unchanged resource/ownership guards. `plan` is
available; execution and native intake require a separate received activation,
the owner's actual compatible device and original receipts. CPython 3.12,
Linux x86_64, actual affinity, memory accounting and runtime compatibility are
prerequisites. No local model was executed. Windows, macOS, ARM and mobile
remain outside this condition; inventory returns remain available. Documentation
and authored tests do not qualify a physical device.
[Source review](evidence/local-load-source-20261229/local-load-independent-review.md).

The receiving candidate contains **20 functional registry records: nine
passed, seven failed and four blocked; zero task-qualified records**. Five
additive records await this tranche's ordinary checked PR receiving; the
original 15 are preserved. A functional pass never supplies independent labels,
valid holdout evidence or consumer deployment approval. Remaining acceptance
requires the new hosted replay, independent adjudication and frozen holdout
criteria, applicable runtime/optimisation evidence, actual owner-device receipts
and consumer-specific acceptance. Negative results and all original evidence
remain part of that work. Registry selection, source receiving and archive
validation grant none of those approvals implicitly.

## Initial candidate receiving follow-through

[Draft PR91](https://github.com/edithatogo/models_lang/pull/91) publishes the
reviewed source at `9ee8170fe894ae5a2f21363f16d04560de5c098c`. Its initial hosted
offline gate passed 887 tests and 1,406 subtests with seven existing skips and
strict typing across eight modules. Six package configurations passed. Both
Windows configurations identified the same test-fixture error: fictional input
construction called the Debian collector's directory-sync helper, which requires
`os.O_DIRECTORY`. The repair uses an exclusive fictional writer only during
fixture setup and asserts that real portable intake/validation never calls that
native writer. The production collector and its durability requirements are
unchanged. The complete local gate passes again with the same counts; fresh
Windows execution remains required.

The initial privacy check retained two detections of one public source-file
checksum, at the introducing commit and its test merge. Independent verification
reproduces the checksum from the exact received public source. The original
verification receipt remains unchanged. A centrally reviewed exact finding and
explicit whole-file merge-copy binding, followed by a received consumer pin,
are still required. The scanner's rules, size bounds and identity comparisons
remain unchanged. A later squash identity requires its own actual-source review.

The [initial hosted check record](evidence/current-native-source-20261229/ml91-initial-hosted-checks.json)
preserves the failed gates. The maintained programme JSON records the current
receiving prerequisites. No candidate or local test result implies a received
commit, physical-device result, task qualification or deployment approval.
