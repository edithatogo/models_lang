# Independent review: Models Lang merge reconciliation

## Verdict

**No merge-resolution blocker found in the reviewed working copies.** They form the requested union, preserve both parents' evidence and rights, use the single stage-3 canonical D03 intake, and keep PR92 receiving plus combined-source CI explicitly pending.

This was a read-only pre-staging review. The index still exposed the original AA/UU stages when examined; the working copies contained no conflict markers. No files were staged or edited by this reviewer except this report.

## Parents and exact reviewed files

- Ours / HEAD: `8a66f716147604cb2480d91886b415f8c298e343`.
- Incoming / MERGE_HEAD / PR92: `bfa080443d75666719fc586b7cc2e08e61aedd5d`.
- Stage-1 registry contained 20 records; stage 2 contained 24; stage 3 contained 22.

Paths are relative to `/workspace/scratch/68392748755f/models_lang`.

| Reviewed working file | SHA-256 |
| --- | --- |
| `catalog/evaluations/repository-standards-d03-wave-52572931483.json` | `8bbf87e69e90593b53d1df3bba02921a0ec24fc1b21fb5defac7ba76376e0c0e` |
| `catalog/qualifications.json` | `4a97811cfda1ceb57fe66da1eee2165cfa9e2664bb329d3021d0f07e8d780500` |
| `conductor/tracks/qualification-system_20261229/programme-status-20261229.json` | `6c54878ad0deeaff3abd24ee3fae06cbe0b9825e1fb9008a688515a2a6d85e80` |
| `docs/consumer-evaluation-intake.md` | `da3e96a69d4ba1d06817a2d987028244ee2789d1d020e7669154844f98018db2` |
| `docs/qualification-status.md` | `8d14ccfb995281cae3b56231bc1d913003a1d36fa4846db55ffaeb491fd39459` |
| `conductor/tracks/qualification-system_20261229/prompt-receiving-20261230.md` | `59256183abe79172214dc8a32ae7cf3f7e82665b34a7b4ca68bb9fac21ecb2c5` |

## Registry union and historical preservation

Compared all three Git-stage registry objects with the resolved working copy. Its record-ID set is exactly the union of stages 2 and 3: **20 original + 2 incoming + 4 prompt records = 26**. Every record from stages 1, 2 and 3 is preserved as an equal JSON object, including its rights scope, evidence references, status and limitations. All prior invalidations are retained.

The incoming records are `lfm3-dflash2-greedy-cpu-52737469376` and `lfm3-dspark-greedy-cpu-52737469376`. The prompt additions remain the base, rubric, pairs and rank records from native wave 52557266059. No record was dropped, combined or relabelled.

The existing `qualification.load_registry` successfully validates all 26 records. The regenerated dashboard is exactly equal to `render_dashboard` output. Its 13 passed, eight failed and five blocked records remain functional evidence; the merge does not introduce task qualification.

Separately compared inherited evidence and rights files against each parent's Git blob identity: **595 files from HEAD and 554 files from MERGE_HEAD**, with no changed or missing bytes. These inventories include archived evidence, licence/copying files, rights-review files and `docs/licensing.md`; their overlap is not presented as additional independent files. Original noncommercial model-use limits and original-code licensing distinctions remain intact.

## One canonical D03 intake

The resolved envelope is **byte-for-byte identical to stage 3**. It points to:

`conductor/tracks/qualification-system_20261229/evidence/hosted-wave-intake-20261230/run-52572931483/consumer-wrapper.json`

The consumer source/evaluator binding is unchanged between both parents and the resolution. The canonical report's hash matches the envelope. The separately preserved prompt wrapper has exactly the same bytes. Only one catalogue envelope references that wave profile/report hash.

Existing `consumer_evaluation.load_intake` returns `review_only`, with `execution_authorised`, `qualification_admitted` and `provenance_verified` all false. The documentation explains that the independent preserved copy is provenance, not another observation or benchmark run. The historical-repeat envelope remains separate with its own reproduction purpose and zero new native calls.

## Programme and receiving boundaries

All incoming track IDs remain present. Relative to stage 3, only QS-02, QS-03 and C5 are amended to incorporate the prompt tranche; other incoming track objects, downstream audit and audit limitations are preserved exactly. The amendments retain package 0.7.1, PAWS preparation, greedy failure evidence, canonical intake and the parent branch's unresolved gates.

The PR92 dependency records the exact incoming commit `bfa080443d75666719fc586b7cc2e08e61aedd5d`. Both the current-source description and prompt receiving record keep parent receiving and fresh combined offline/hosted checks pending. The previous local gate and privacy observations are explicitly scoped to PR92 preparation. The hosted prompt gate is explicitly bound to source `8a66f716...`, with `covers_combined_merge_tree: false`; it is not misrepresented as a merge-tree pass.

The new hosted annotation report and ZIP match the hashes recorded in programme status, and the report bytes exactly match one original ZIP member. No annotation or model metrics were recomputed. The superseding review-cost receipt exists at its documented path; the prose distinguishes observed configuration from billing or lifetime guarantees and preserves the earlier observation as history.

Local Markdown links in the resolved intake documentation and updated prompt receiving record all resolve. All reviewed working files are free of merge markers.

## Scope and remaining work

This verdict concerns the merge resolutions and their preservation/claim boundaries. It does not re-review PR92's whole implementation, authenticate live GitHub branch protection or cost settings, authorize publication/merge, or replace combined CI. No full test suite, native model, annotation scorer or model evaluator was executed; the two existing read-only validators and deterministic dashboard renderer were used only for contract checks.

The separate native-profile/supervisor extension was deliberately excluded. Its writer and reviewer retain responsibility for that change. The integrator can stage these reviewed resolutions, then complete the explicitly pending dependency, fresh integrated checks and protected receiving procedure.
