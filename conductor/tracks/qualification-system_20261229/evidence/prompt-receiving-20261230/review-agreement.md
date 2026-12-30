# Independent agreement-reporter review

## Decision and scope

**No blocking finding remains on the final reviewed source.** The reporter's nominal agreement calculations, complete-coverage checks and source bindings are sound within their descriptive scope. A semantic reporting gap for applicability was identified, repaired by the owning implementation agent, and independently rechecked during this review.

I inspected only `tools/prompt_reference_agreement.py`, its test source and `.github/workflows/offline-tests.yml`. The test file was read before execution to confirm that its data are constructed inert fixtures and temporary files. I did **not** open actual annotation files, adjudicator output or agreement-report output, and did not calculate actual pilot agreement or model performance locally. The forthcoming adjudicated dataset integration is outside this review.

## A1 — Medium / P2, resolved: applicability needed an auxiliary-task and P02 compatibility boundary

**Final locations:** `tools/prompt_reference_agreement.py:215–250`; `tests/test_prompt_reference_agreement.py`, auxiliary-task and frozen-rubric tests.

Initially, only completeness was renamed and described as auxiliary. Applicability remained a bare statistic without corresponding compatibility metadata. The frozen pilot rubric concerns the presence of a repository-maintenance request or question, whereas Repository Standards P02 asks whether one primary purpose is identifiable. Correct annotation-agreement arithmetic does not make those two targets interchangeable.

The repaired reporter now:

- names the statistic `auxiliary_applicability`;
- records a task identifier scoped to the frozen rubric ID and version;
- retains the original applicability definitions and identifies their rubric field;
- explicitly distinguishes maintenance-scope presence from P02 primary-purpose identifiability;
- retains `p02_primary_purpose_identifiability_mapping_admitted: false`.

The P02 description was also corrected to say “one primary purpose”, without an extra “maintenance” qualifier. That preserves the distinction for clearly promotional submissions as well as compound maintenance requests. No frozen rubric or input-byte change was needed. The added inert regression verifies the auxiliary designation, compatibility hold and unchanged rubric binding.

**Disposition:** resolved on the final hashes below. This repair changes report semantics, not the annotated target or the agreement arithmetic.

## Statistical assessment

### Agreement arithmetic

For each field, the code constructs the complete rater-A-by-rater-B confusion matrix over the frozen rubric's label space. It counts agreement on the diagonal, retains disagreement identifiers, and calculates nominal Cohen kappa from the empirical row and column marginals. In count notation its implementation is:

\[
\kappa = \frac{n A - \sum_j r_j c_j}{n^2 - \sum_j r_j c_j},
\]

where `n` is the number of observed pairs and `A` is the number agreeing. This is the standard nominal form, and integer arithmetic correctly identifies the degenerate denominator without a floating-point near-equality rule.

The implementation and tests handle the material edge cases appropriately:

- Perfect nonconstant agreement returns kappa 1; balanced opposing judgments can return −1.
- Different marginal label distributions are used in the chance-agreement term.
- When both raters use only the same constant label, raw agreement remains 100%, but kappa is null with `chance_agreement_is_one`.
- An empty candidate-pair population has null agreement and kappa with `no_observations`, rather than an invented perfect-ranking result.
- Legitimate `unknown`, `uncertain` and `not_applicable` values are categorical observations when admitted by the rubric. They are not silently dropped as missing.

Nominal treatment is appropriate for these declared label spaces. The four relation names do not constitute a validated numerical distance scale, so the absence of weighted kappa is not a defect.

### Denominators and missing judgments

The complete evidence is validated before any statistics are constructed. Both raters must cover exactly the frozen issue IDs, each required issue field, all ranking families and every candidate ID within its family. Extra identities/fields and incomplete annotations fail instead of changing the denominator. Required nonempty reasons are also checked.

Consequently `planned_observations` and `observed_pairs` legitimately coincide in a successful report. This is a complete-annotation contract, not a complete-case estimate that silently discards missing judgments. If coverage fails, the CLI does not create a report and its coverage error identifies missing/extra counts. Existing tests exercise those rejection paths.

Candidate identities are scoped by family in disagreement records, so the same candidate identifier in two different families is not conflated. Issue identities are required to be globally unique.

### Clustering and interpretation

The reported statistics pool the supplied issue presentations and candidate pairs. They are descriptive presentation/pair-weighted statistics, not family-weighted agreement or held-out model-performance estimates. Per-partition population counts are supplied, but the agreement statistics themselves are not partition-specific.

The report explicitly states that issue variants and candidate pairs are nested within declared families, does not promote their counts into independent sample sizes, provides no IID uncertainty interval, and keeps `independent_sampling_established: false`. Those limitations are appropriate. High annotation agreement would still not establish reference correctness, human task validity, task qualification or model benefit.

## Provenance and software behavior

The reporter binds the exact bytes of both raters, the source input and the rubric, including whitespace, and records the reporter's own source digest. Each rater must name the matching input/rubric digests and declare output blinding and independence from the author. The two rater IDs must differ.

The report correctly treats those as **self-reported process declarations**. It does not claim that distinct IDs authenticate separate execution, statistical independence or independence from shared model assumptions. Actual blind-bundle delivery and rater/adjudicator provenance remain external receiving evidence.

Duplicate JSON keys and nonfinite JSON constants are rejected. Rubric label definitions must be nonempty, and all annotation labels must belong to the bound rubric. The CLI protects source/annotation files and prior reports by rejecting source-path replacement and using exclusive creation for the output. Errors in the checked paths receive a bounded nonzero result rather than an apparently complete report.

## Actions integration

The workflow invokes the actual annotation reporter **after** the existing offline validation gate. It uses the same checked-out input/rubric/annotation paths and creates a new report beneath the runner temporary directory. Its artifact name contains the run ID and attempt; upload uses a pinned action and treats a missing file as an error. Repository contents permission remains read-only.

The new reporter is not invoked on actual annotations by `tools/check.py`. The test suite imports the module but supplies only inert data; its workflow test reads workflow text rather than running the annotation command. This preserves the local-versus-Actions boundary requested for empirical annotation scoring.

The workflow addition is source evidence only. This review did not dispatch it, inspect a hosted run, or establish that an actual agreement report has been generated or received. Preserve the resulting artifact and provider/source/run identities after an actual hosted execution; the configured 30-day artifact retention is not a durable receiving archive by itself.

## Verification

Executed on the final repaired source:

```sh
.venv/bin/python -m pytest tests/test_prompt_reference_agreement.py -q
```

Result: **55 inert-fixture tests passed**. The initial source also passed its original 54 tests before A1 was repaired. The final suite covers known agreement values, degenerate kappa, complete counts, valid uncertainty, exact-byte binding, incomplete/extra judgments, input/rubric validation, provenance declarations, auxiliary-task boundaries, deterministic CLI output, source preservation and workflow placement.

An additional independent eight-pair, three-category inert example with unequal marginals produced 5 agreements, expected chance agreement **22/64 = 0.34375**, and kappa **3/7 = 0.42857142857142855**, matching the analytical value. The first supplemental assertion used an incorrectly hand-entered marginal-product constant of 28; correcting that reviewer test expectation to 22 resolved the assertion without any source change. This was an inert test-oracle error, not a reporter defect.

No actual annotation metric was computed locally. No source repository files were edited by this reviewer; the owning implementation agent made the A1 repair.

## Exact final reviewed files

Paths are relative to `/workspace/scratch/68392748755f/models_lang`.

| File | SHA-256 |
| --- | --- |
| `tools/prompt_reference_agreement.py` | `2ea3fcecb8a16a510480538e898ee6ccd581c89e435920b0594f9aaebb55ee95` |
| `tests/test_prompt_reference_agreement.py` | `986e2e8d7e7e170ffad947178f7e1c95ddb7ba214040add0d31c4dcb96387efd` |
| `.github/workflows/offline-tests.yml` | `fa0fd54eec2145e93ff2a645917b5c7c70a2c4424a99ffa7709e5efb0ea86e0b` |

These conclusions apply to this final source snapshot. Actual annotation/adjudication contents and later dataset-integration changes remain unreviewed by this report.
