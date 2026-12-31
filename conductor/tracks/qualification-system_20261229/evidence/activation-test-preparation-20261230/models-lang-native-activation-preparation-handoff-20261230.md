# Native activation preparation: held checkpoint

The fixture and test preparation is complete at commit
`3f9d7b31d13f4f97ef1a809be45721ecb8b80f3e`, tree
`52eb352f266399e875ef5e03c8f5908029393f2e`, on branch
`work/paired-native-activation-20261230`. The isolated worktree is
`/workspace/scratch/b7eff86470da/native-activation`, based on
`2e077ee80e064e746ba0317eb19d3dc032808b80`.

This is preparation for a later separate activation. Both real module switches
remain false, both condition execution flags remain false, and both activation
references remain null. No real activation receipt has been created. All runtime
source, conditions and common helpers are byte-identical to the base. No remote
write, workflow dispatch, asset acquisition or native model execution occurred.

## Changes

Only four repository paths changed: the two collector-specific test modules and
the local/vision activation guides. The tests now state held conditions explicitly
instead of assuming the current production stage is disabled. Existing negative
guards are retained. Vision hold coverage includes both source and condition
switches and missing activation; the local environment override test also checks
that a hosted context remains rejected.

The local authored Git fixture always creates a genuinely disabled first commit
with a condition digest derived from its own bytes. It then validates the exact
activated plan without acquisition or native processes and rejects inference,
qualification, extra fields and altered helper/module/review/condition bytes.

The new vision fixture creates real disabled and activated temporary Git commits,
copies all 29 bound source files and the exact readiness receipt, and relocates
only fixture paths. Git object, tree, ancestry, helper hashes, retained files,
condition projection and the two module-literal checks run unmocked. Tests reject
invalid committed scope/permission envelopes, nonexistent or unrelated source
commits, wrong trees, rehashed uncommitted reviews/activation, changed helpers,
extra module edits, changed budgets and a changed pair denominator.

The authored activation plan preserves 32 pairs, 64 slots, the complete resource
bounds, empty observations, no qualification and no admission. Its underlying
request plan remains prospective. The local plan preserves its three ordered
load profiles and zero inference attempts. Temporary fixture reviews explicitly
state that they provide no actual receiving or independent approval.

## Verification

| Run | Result |
| --- | --- |
| Original five stage-sensitive tests in an authored activated checkout | Expected red: four failures and one rejected disabled-source fixture |
| The same five tests after explicit held-fixture changes | Five passed |
| Committed activation fixtures | Six passed, including the existing local Git test |
| Both complete collector test modules in an authored activated checkout | 38 passed |
| Tightened committed-invalid-scope test | Passed |
| Final full offline gate on the frozen commit | 954 passed, seven skipped, 1,507 subtests; exit zero |
| Final strict package typing | Eight source modules passed |

The final full gate completed its pytest stage in 96.22 seconds. Its two warnings
are the existing Starlette/httpx deprecation and the deliberately duplicated ZIP
member in `Archives.test_duplicate_paths_and_expansion_limits_are_rejected`.
The original stage failures are retained with their test names and traces.

The temporary-copy harness initially lacked the catalogue, receipt schema and
historical asset preflight file. Those three setup-error logs are retained
separately and are not counted as test-first failures. Expanding the temporary
run to both complete modules then exposed a missing historical reader wheel-lock
file, producing 16 errors in the authored-return/source-identity/preparation
tests. That log, including every test and subtest name, is preserved. Copying the
actual bound lock resolved them; the complete expanded run then passed. A prior
full gate also passed before the invalid-scope fixture was tightened to commit
each invalid envelope; the final gate above covers that committed refinement.

## Pending actual receiving

The real activation receipts must wait for root's actual protected-main disabled
source SHA and tree. The current unreceived integration revision must not be used
as an assertion of protected receiving. The snapshot records the actual received
identity as null and confirms the 25 local and 27 vision helper identities.

Root has identified the future retained original vision/fixture review at
`conductor/tracks/qualification-system_20261229/evidence/held-vision-source-20261230/vision-integrated-independent-review.md`,
SHA-256 `5d125de43da7ca405f99e6746dfedff1af52ca0f76e1982dec79e9dacb4146f8`.
That path/hash was supplied by root and must be checked at the actual received
source before use. The original local review and additive shared-helper/source
receiving record must likewise be retained without rewriting historical reviews.

After that identity is available, rebase or merge the preparation onto the actual
received source, verify unchanged helper bytes, add two separate exact activation
receipts, and change only each condition's two activation fields and each module's
enable/condition-digest literals. Commit before invoking real plan validation.
Then add direct assertions for the actual committed activation, run the applicable
full gate and obtain the independent activation review. Publication, protected
receiving and any later execution remain root-owned. Local load-only execution
remains physically owner-run and permits no completion request.

No task qualification, independent label set, performance result or device
support claim is created by this preparation.
