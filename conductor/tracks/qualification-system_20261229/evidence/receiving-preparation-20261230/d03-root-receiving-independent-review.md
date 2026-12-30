# Independent D03 receiving and Apache 2.0 preparation review

**Disposition: no unresolved substantive findings within the requested receiving and source-licence preparation scope.**

Reviewer: `/root/standards_privacy`, 30 December 2026. The reviewer did not author or edit the reviewed files. The source checkout was `edithatogo/models_lang` at `33f36a36c690e4e836cdd16a1faf432214ef8b00`. This review binds the 16 working-tree file hashes below; all remained unchanged through the final verification. Other work in this shared checkout continued separately.

## Original evidence preservation

The received `original-workflow-artifact.zip` is byte-for-byte identical to the independently preserved local original for Actions artifact **18167346180**, replay run **52572931483**. Its 870,925 bytes hash to `dfdbf7ca804c4cd6b2a25ee4e517da0e8c2a97ebbb7dd7cf674ddbd916b1323e`.

The reviewer opened both the ZIP and extracted preserved originals and verified all seven copied JSON files directly against both sources. All 45 archive member names are unique. Every one of the analysis manifest's **40 file references** has the recorded byte count and SHA-256. The three nested native archives are identical to separately preserved artifacts 18161565296, 18158479251 and 18159423644. All **30 original native files** match those nested archives. All eight references in the new receiving manifest match the actual received files.

The new catalogue envelope has exactly one decoded field difference from the preserved original intake envelope: `/report/path`, now pointing to the repository copy of the entire unchanged consumer wrapper. The report checksum, evaluator revision, tree, evaluator path and evaluator checksum remain identical. No original wrapper, raw report, import receipt, original intake envelope or intake receipt was rewritten. The raw evaluation remains the wrapper's complete evaluation object, and the entire original ZIP retains the saved wave, source imports, native logs and receipts.

Calling the existing intake loader on the new catalogue entry returns the **same decoded original intake receipt, including object insertion order**. All 5 catalogue entries validate as `review_only`; execution, provenance and qualification admission flags are false. Source guards against the received `8284121…` baseline also pass, preserving the historical evidence boundary.

## Scientific and admission boundaries

The new documentation accurately summarizes the retained report: 20 base decisions, 20 rubric decisions, 64 pair observations and 256 rank observations, totaling 360. The reported family fields support 12/12 rank-one outcomes for each R00–R03 panel and 6/12 for the lexical comparator on the authored positive families. The four no-match families remain separate.

All eight confirmation combinations retain **zero eligible proposal families** at the frozen `0.95` threshold, and their operational-cascade flags are false. The original `multiclass_sum_squared_error_0_to_2` Brier definition remains intact. The report and documentation retain authored labels, no independent holdout, exploratory analysis specified after collection, unverified group independence, a fixed supplied candidate pool and no measured retrieval recall. The text does not present this received development result as task qualification or demonstrated cascade benefit.

These checks establish consistency of the received summaries with their preserved report, not independent ground truth or a new performance study. The reviewer made no model calls and did not rerun the consumer evaluator, calculate new performance scores, change labels, or alter qualification records.

## Source licence and package preparation

A fresh HTTPS retrieval from [Apache's canonical licence text](https://www.apache.org/licenses/LICENSE-2.0.txt) returned 11,358 bytes with SHA-256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`, exactly matching the new `LICENSE`.

The scope statement and contributor guide apply Apache 2.0 to original repository code and preserve applicable third-party source, model, runtime, dataset and evidence terms. They do not expand the recorded Liquid permission or select a new evidence publisher. The parent confirmed the owner's earlier Apache 2.0 choice; this review checks its implementation rather than independently granting rights. Package metadata and `__version__` consistently identify **0.7.1**, and no runtime dependency was added.

The reviewer made an isolated snapshot outside the repository and built a wheel and sdist using Python 3.12.16 and the already installed setuptools 84.2.1, without fetching build dependencies. Both contain the exact root licence. The wheel metadata reports `models-lang-decisions` 0.7.1 and its licence file; the 15-member wheel contains no catalogue, training or evidence tree. The build created review artifacts only and did not publish a release. Exact artifact paths and hashes are retained in the accompanying JSON and `d03-root-release-build-results.json`. The source-licence decision alone does not complete QS-06 publication or authorise another raw-evidence destination.

## Executed validation

| Check | Observed result |
| --- | --- |
| Consumer intake and offline-check regression suites | 150 passed, 0 skipped, 1.39 seconds |
| Independent ZIP/member/manifest/envelope/receipt checks | Passed |
| Source guards against `8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2` | Passed |
| `git diff --check` | Passed |
| Fresh canonical Apache text comparison | Exact byte match |
| Isolated wheel and source-distribution builds | Passed; exact licence included |
| Final check of all 16 reviewed file hashes | Unchanged |

Reproducible integrity-check script: `reviews/verify_d03_receiving.py` in the scratch workspace. Commands and full machine-readable findings are in `d03-root-receiving-independent-review.json`.

## Scope limits

Later uncommitted changes to `.github/workflows/package-compatibility.yml`, the PAWS workflow and public-dataset documentation were outside this review. This result also does not resolve the separate historical full-history privacy finding or replace the parent's complete staged privacy scan, complete offline gate, hosted checks, protected receiving or post-merge verification. Byte equality and declared identities alone do not independently authenticate execution or prove the semantic correctness of labels.

## Reviewed file identities

Paths are relative to `/workspace/scratch/b7eff86470da/models_lang`.

| Path | Bytes | SHA-256 |
| --- | ---: | --- |
| `catalog/evaluations/repository-standards-d03-wave-52572931483.json` | 666 | `8bbf87e69e90593b53d1df3bba02921a0ec24fc1b21fb5defac7ba76376e0c0e` |
| `docs/consumer-evaluation-intake.md` | 21641 | `8daff55ae649bc220820433225af02a939346be659ea4689b7a4764a02ab896b` |
| `LICENSE` | 11358 | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |
| `docs/licensing.md` | 1130 | `94cf11f0ca506ae3dace9a1b4723db89a3abb50790ea3c67b4a4b0bb6666fdde` |
| `CONTRIBUTING.md` | 5655 | `2d666bde7fe2ffc8722a6f79dd3e7e348563a709e3bddc4568efed5b657a3bbb` |
| `pyproject.toml` | 705 | `490e333cac23c4460329ac150a23ffc0c13300f093acb269fa779691db76d89f` |
| `src/models_lang_decisions/__init__.py` | 93 | `42c6b443fefdec7ee28180bb7fa2349323404da28aca087fb72fdd413772114f` |
| `conductor/tracks/qualification-system_20261229/evidence/hosted-wave-intake-20261230/run-52572931483/analysis-manifest.json` | 6000 | `d26b149193b6c7882aa3a3ed31f196814dd11d87fb88bfdf73e0fc20f1d08058` |
| `conductor/tracks/qualification-system_20261229/evidence/hosted-wave-intake-20261230/run-52572931483/consumer-evaluation-intake.json` | 501 | `e0a1696c722dfd81c9d8a3565d55676e47d64cd3a8a6e13255d7ca0e7f35c89d` |
| `conductor/tracks/qualification-system_20261229/evidence/hosted-wave-intake-20261230/run-52572931483/consumer-wrapper.json` | 930139 | `201cb81123058a151732d08627de825d7c1ebdae981578be7619061018273af4` |
| `conductor/tracks/qualification-system_20261229/evidence/hosted-wave-intake-20261230/run-52572931483/evaluator-identity.json` | 202 | `a4306736319ac3811b6210af9a5c25162f157acfc3291af5168b75319540f8c7` |
| `conductor/tracks/qualification-system_20261229/evidence/hosted-wave-intake-20261230/run-52572931483/import-receipt.json` | 6055 | `ed1c6cd04217976e1bda0e772a68c84506912c571dc0ed949fb0e1c2bb02d1b9` |
| `conductor/tracks/qualification-system_20261229/evidence/hosted-wave-intake-20261230/run-52572931483/intake-receipt.json` | 933401 | `14e5f3e3515ef146404b31b99a2c57020fe34bcba71baebed66f2c6d0a2ce374` |
| `conductor/tracks/qualification-system_20261229/evidence/hosted-wave-intake-20261230/run-52572931483/original-workflow-artifact.zip` | 870925 | `dfdbf7ca804c4cd6b2a25ee4e517da0e8c2a97ebbb7dd7cf674ddbd916b1323e` |
| `conductor/tracks/qualification-system_20261229/evidence/hosted-wave-intake-20261230/run-52572931483/raw-evaluation.json` | 302372 | `c4a3f9ab7f2f07441c66f2fa72f206c1dc2ca258e77183a9b832e23aba759aca` |
| `conductor/tracks/qualification-system_20261229/evidence/hosted-wave-intake-20261230/run-52572931483/receiving-manifest.json` | 2139 | `d3f3190e11bfb528b3ed37a7f84e70e6b3aae79e6c3a97a9b3b37561131b14ea` |
