# Minimal separate activation: owner Debian 13 load-only condition

This is a source-activation design, **not an activation receipt or approval**.
No source flag has been enabled and no receiving identity is fabricated here.
It follows the independently reviewed six-path implementation, currently frozen
under `local-load-publication-manifest.json` SHA-256
`2b0b972ea2544af89cfd8c0738b5e7fc665c564ff68f696df13275edf3011136`.
The separate activation must be reviewed against the actual received disabled
source and ordinary repository receiving requirements.

## Outcome and prerequisites

After the disabled source is received, this narrow activation makes the
existing `plan`, `run --work ... --device-id ...`, and `device_evidence_intake
--local-load` route available for the owner's actual Debian 13 x86-64/glibc CPU
environment. It adds no controller, evaluator, model, data, runtime provider,
completion endpoint, hosted workflow or resource allowance.

Before preparing the activation, root must have the actual received disabled
commit and tree, the original independent source-review bytes, current-main
integration/hosted results and any required receiving evidence. Do not use
f075 as the new disabled-source revision: it predates the new module. Do not
substitute a PR head for the actual received merge identity. If required
administrative protections or receiving conditions are unavailable, retain the
held source and record that precise blocker rather than describing an ordinary
merge as protected.

The current reviewed module SHA-256 is
`a11f758573aa76ce918acfdda4eb03052a153c53363a29aa570d74adb3f0ae9b`.
The current held condition SHA-256 is
`4177c72ff6bbffea461d2c80a0807d1c813c90b2ce22a9049952823b832512bf`.
The preserved condition projection, which excludes only `execution_enabled`
and `received_activation`, is
`2d97ca0bf6e468b452aea72ef138d9514372706c8111e97171c0f08529621562`.
Those are observed source identities, not a future received commit or an
activation decision.

## Exact activation object

Use one new JSON receipt beneath the existing track, for example
`conductor/tracks/qualification-system_20261229/evidence/local-debian13-load-activation-20261229/activation.json`.
Its object has **exactly** these fields:

| Field | Required value or source |
|---|---|
| `schema_version` | Integer `1` |
| `profile` | `paired-local-load-activation-v1` |
| `decision` | `manual_local_load_admitted` |
| `execution_scope` | `debian13_x86_64_cpu_three_profile_load_only` |
| `preserved_condition_sha256` | `2d97ca0bf6e468b452aea72ef138d9514372706c8111e97171c0f08529621562`, rechecked from the actually received disabled condition |
| `reviewed_disabled_source` | Exactly the five-field object below |
| `reviewed_unchanged_helper_sha256` | Path-to-SHA-256 mapping from the actually received checkout's `source_bindings()`, excluding only the local module and local condition paths; currently 25 helper/input files |
| `inference_authorised` | Boolean `false` |
| `native_qualification` | Boolean `false` |
| `admission` | `none` |

`reviewed_disabled_source` has exactly:

| Field | Required value or source |
|---|---|
| `repository` | `edithatogo/models_lang` |
| `revision` | Actual received disabled commit, not yet assigned here |
| `tree` | Actual Git tree of that exact received commit, not yet assigned here |
| `review_path` | Repository-relative retained original independent review, or the genuine reviewed receiving record binding that review and exact source; reuse existing retained evidence where available |
| `review_sha256` | SHA-256 of the exact original bytes at `review_path` |

Retain the actual independent source review and receiving evidence unchanged.
The existing independent source report is
`local-load-independent-review.md`, SHA-256
`403bdeb43e4e851fb4438f9ee11144015d48642b364ecda7ad13f665fff770dd`.
It reviews the six paths and identifies the necessary current-main integration;
it is not itself proof that the future source was received. Do not manufacture
a new independent approval or overwrite the original review to add a merge SHA.
Use an additive actual receiving record when needed.

Compute helper hashes from the actual newly received source. In particular,
keep current main's separately received RSS diagnostic helper. Do not transplant
the older f075 helper digest. An activation is invalid if a helper changes
between the bound disabled source and the activation candidate.

## Minimal changed paths

1. Add the new activation JSON and, only if not already retained in the track,
   copies of original review/actual receiving evidence. Preserve their bytes.
2. In `paired_decoder_local_load.json`, change only `execution_enabled` to true
   and `received_activation` to `{path, sha256}` for the original new JSON bytes.
   Do not change another condition field or numeric limit.
3. In `paired_decoder_local_load.py`, change only
   `NATIVE_LOCAL_LOAD_ENABLED = False` to true and `CONDITION_SHA256` to the
   exact hash of the changed condition file. `_projection` verifies those two
   literals are the only module changes relative to the received disabled
   source. No other runtime/controller/helper change belongs in this activation.
4. Adjust only stage-dependent authored tests described below. Add an inert
   activated-plan/source-identity assertion. Keep every failure and resource
   regression.
5. Update the active local guide, common device-return guide and existing
   QS-04/C2/C4 status from "disabled source preparation" to "owner load-only
   execution condition activated; no device observation yet". Preserve archived
   historical handoffs. No qualification registry entry is created.

The activation object does not bind its own hash. The condition binds that
object; the module then binds the condition. Helper bindings exclude those two
changing local files, avoiding a circular digest. All remaining helper bytes
are compared against the actual received disabled Git commit.

## Authored tests that must remain meaningful after activation

Some tests intentionally describe the held source stage. Their assertions
should be made explicit fixtures during the activation PR rather than deleted:

| Existing test | Minimal stage-compatible adjustment |
|---|---|
| `test_disabled_plan_reuses_exact_assets_runtime_scope_and_numeric_bounds` | Explicitly patch the source flag false and supply a copied condition with execution false/activation null. Keep the no-acquisition/no-process guards and all exact asset/bound assertions. |
| `test_condition_change_is_not_an_environment_or_command_line_override` | Retain the byte-drift rejection and explicitly patch the source hold for its environment-variable override assertion. The real active source must still reject a hosted context through `local_context`. |
| `test_activation_binds_real_authored_git_history_and_only_two_source_literals` | Build its initial temporary Git fixture as disabled by setting the copied condition hold fields and the copied module's two matching literals before its first commit. Derive both the disabled and activated fixture literal digests from their own condition bytes rather than the production global constant. Keep the genuine temporary Git history, projection and helper/review drift checks. Do not treat this fictional review as an actual approval. |

The remaining tests already use test-only activation overrides or pure authored
proofs. Keep the original commit/tree mismatch checks, all missing/failed slots,
wrong manifest/reader/runtime/source proofs, resource/cleanup rejection,
aggregate-failure preservation and complete original-byte intake tests.

Add a read-only test of the actual committed activation: `plan()` must report
`execution_enabled: true`, `activation_received: true`, the same exact three
planned modes and bounds, empty observations, `inference_attempts: 0`,
`native_qualification: false`, and `admission: none`. This test may read local Git
and retained files; it must not call `run`, acquisition or launch a native model.
Protect against accidental native calls without blocking the Git subprocess
that the provenance check legitimately needs.

## Receiving and validation sequence

Prepare this as a separate candidate on the actual received disabled source.
Commit the candidate locally before invoking its real activation validator:
activation and review bytes must already exist at candidate `HEAD`. A clean
working tree containing uncommitted activation files intentionally cannot meet
that invariant. Root retains ownership of the publication and receiving steps.

Run only inert `plan` and the full applicable offline gate. Verify that the
received disabled commit is a real ancestor, its tree matches, all 25 helper
bindings match, its condition is disabled, and the module/condition changes
are confined to the declared activation fields. Have an independent reviewer
check this exact candidate plus the actual received source, source-receiving
evidence and no-inference/no-qualification scope. Run ordinary hosted source
checks, receive the PR through the applicable protections, verify the exact
received activation commit/tree and post-merge results, then give the owner
that immutable checkout identity.

Do not invoke native collection as part of this activation review or its
offline test suite. The user runs the physical device attempt using the exact
received activation checkout with history. They must still have CPython 3.12,
the original attestation/acquisition tools, four actually allowed CPUs, the
original memory/disk capacity and complete process/cgroup visibility. Their
Debian runtime/library compatibility remains unobserved until that attempt.

After collection, use that **same exact activated checkout** for return
packaging and validation. R1 now binds the original receipt's commit/tree to
actual local `HEAD` and `HEAD^{tree}`. A later unrelated main commit is not a
substitute; checkout the original received activation revision when returning
its evidence. All original files and failed slots remain required.

## Acceptance boundary

An accepted activation means this one manual owner load-only condition is
available under its original rights and resource limits. It does not establish
that the owner's host is supported, that a runtime loaded, that any drafter
decoded text, that speculation improved performance, or that any model is task
qualified or deployment authorised. Those outcomes require their own actual
receipts and reviews. Hosted conditions remain unchanged throughout.
