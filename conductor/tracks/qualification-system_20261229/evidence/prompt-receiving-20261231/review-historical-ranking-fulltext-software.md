# Independent review: historical Qwen full-text comparator

Reviewed at 2026-12-30 16:04 UTC by `/root/review_software`.

## Disposition

**No actionable software finding remains in the frozen four-file increment.** It is suitable for publication as an additive, read-only Actions diagnostic, subject to ordinary applicable checks and protected receiving. This review does not certify a successful historical comparison: actual cohort evaluation, original-report parity and the complete protected-consumer import must still be observed in Actions.

The review used source inspection, immutable byte identities and authored inert fixtures. It did not invoke the real-data loader, score preserved model responses, aggregate actual labels, acquire a model, execute inference, change source or historical evidence, or perform a remote action.

## Frozen scope

Repository: `/workspace/scratch/68392748755f/models_lang`.
Base HEAD: `a4e1f56faa399cc5a27340169bf3a2fb307215df`.
All four working-tree files exactly matched their staged Git blobs at review close.

| Path | Bytes | SHA-256 |
| --- | ---: | --- |
| `training/historical_ranking_fulltext.py` | 19,950 | `072bbfe3aaed7857b822d36f946863148587b497cdb9cbe73d27b31b113182de` |
| `training/tests/test_historical_ranking_fulltext.py` | 15,927 | `c2bcea4448de2b6946ba190d470b5c5b252ca588ea5c149783e12a0464c5b08a` |
| `docs/historical-ranking-fulltext.md` | 5,087 | `37b8c6d2f3c39b56da4ca51e93e8f6cde355964ed6e0d9cc2c016e5e8b7cad2a` |
| `.github/workflows/offline-tests.yml` | 3,618 | `94da5e8f09da204436c77ae3b522021d572ea1e880078f2cddc9a3671f1f8bc4` |

Only these four paths were staged. The integrator's separate programme/evidence changes are outside this review. An independent `git diff --exit-code HEAD` check confirmed no change to the Liquid/Qwen stage modules and native workflows, historical wave/replay modules, isolation supervisor, qualification registry or original D03 multicandidate dataset.

## Source, case, label and output bindings

The new module's `read_bound`, `consumer_helpers`, `reference_targets` and `load_inputs` functions preserve a concrete chain of identities:

- The protected evaluator is fixed at RS commit `a9eed3f1590bfe5a2cfa764921a13e310c1ba869`, tree `1ad40762b231f25a52ed107e6358770a4d950918`, evaluator SHA-256 `7d3846430ab3050c64ce6bce7e937b8a94d6f5d4932714ef601eb5a44deca040`. The unchanged verifier checks revision, tree, evaluator bytes and clean checkout before import. Imported helper locations must belong to that consumer checkout; its `_references` additionally checks component and reference identities.
- Local case text and the original draft reference must match exact local bytes and the protected evaluator's source objects. Reference flags remain author-proposed, not independently adjudicated and not held out. Each family has four globally unique candidate IDs and an exact reference inventory.
- The saved wave must identify original native run `52557266059`, attempt 1, producer `35af8227bc62824fd2170e3965dbfaaa98e7fe7c` and its original consumer. The replay profile, original analysis run `52572931483`, attempt 1, evaluator identity and nested manifest must agree.
- The original pairs/rank ZIP passes the unchanged bounded archive verifier. Its rank member manifest and receipt bind saved-wave rows through `replay.saved_rows`. Historical completed/supervised declarations remain historical evidence; this diagnostic does not claim to reauthenticate native model bytes or resource enforcement.
- Native rows must cover every frozen family/candidate/panel slot in order, with the expected case-pair digest, validated status and bounded elapsed time. There is no silent row dropping. The unchanged canonical float32 verifier checks yes/no/score strings before Decimal ordering. Scores remain final-token yes-minus-no logit margins, not probabilities.

I independently checked all actual lengths and digests below, without evaluating the cohort:

| Bound object | Bytes | SHA-256 |
| --- | ---: | --- |
| Original inputs | 16,873 | `a19ea31ecf8e5569cefbe341c5fc819030db4e23f75cc6b26c0db24c8b0d4eb2` |
| Original draft reference | 5,058 | `3f5203fe7192b018d65df56a54a0ed3127f9fab707c17a112a356114215f1728` |
| Saved wave | 551,974 | `000507b518b8eabf64fcc937add57ef626dfbebde482daf4bc58cd99fc4e35a5` |
| Original raw evaluation | 302,372 | `c4a3f9ab7f2f07441c66f2fa72f206c1dc2ca258e77183a9b832e23aba759aca` |
| Original analysis manifest | 6,000 | `d26b149193b6c7882aa3a3ed31f196814dd11d87fb88bfdf73e0fc20f1d08058` |
| Original evaluator identity | 202 | `a4306736319ac3811b6210af9a5c25162f157acfc3291af5168b75319540f8c7` |
| Original pairs/rank archive | 86,338 | `bdd83b8b66384fa73f969e6c320accefbe4b458e25dcf3b08d47525d3abd7201` |

These are correspondence checks against preserved bytes, not fresh execution attestation or local comparison results.

## Ranking, missingness and interpretation

The title-only baseline retains its original normalization/tokenizer and exact fractional Jaccard. The full-text comparator reuses the existing title-plus-body lexical helper with the same tokenizer. Each native arm is paired with each lexical baseline, and the lexical baselines are paired with one another. The code does not select a best arm, fit a threshold or change labels after seeing results.

All systems use descending scores with frozen candidate order for exact ties. Reports disclose tie groups and withhold a unique winner for a top tie. `verify_historical_parity` requires the original title-only and R00–R03 per-family rankings, completion, ties, rank-one success, MRR and nDCG, planned/observed/missing summaries and no-match counts to match the preserved report. Aggregate agreement alone is insufficient.

Multiple positives are handled explicitly. Rank-one success is the relevance of the first candidate; Recall@1 divides that count by all relevant candidates. MRR uses the first relevant rank; nDCG@4 and Recall@1/2/4 use all positives. No-match families retain completion denominators and null relevance metrics. There is no rejection threshold, retrieval-recall estimate or cascade-benefit claim.

The population remains 16 families, 64 supplied candidates, four native panels and 256 planned native observations. Invalid or missing bound evidence holds the whole diagnostic: planned denominators remain, admitted/usable native scores are zero, analysis is null, parity is false and the reason is bounded. A failed import is not treated as an observed zero-quality model result. Authored partial-score fixtures also verify missing family/pair denominators and uncertainty bounds in the reused helpers.

Paired differences use positive-reference families as the unit. The unchanged protected helper retains 2,000 seeded family-bootstrap resamples, complete-pair interval scope and missing-outcome bounds. Family-level values and improvements/regressions/ties are explicit. The report and documentation describe retrospective development work, unadjusted for multiplicity, with independence, holdout validity, independent adjudication, confirmation and qualification claims false. This comparator cannot turn the historical cohort into new native qualification or held-out evidence.

## Operational and resource boundaries

The workflow retains one public-repository Ubuntu 24.04 job, a 10-minute timeout, `contents: read`, the existing lightweight dependency environment and immutable checkout/upload action pins. Both checkouts disable persisted credentials. The producer moves under `producer` and the job's run working directory changes consistently, retaining existing relative commands. The protected historical consumer is a sibling named `historical-ranking-consumer`, imported only after fixed identity checks.

The entry point refuses local execution before loading historical inputs. In Actions it binds the expected public repository, hosted Linux runner, Offline validation workflow, event/run/attempt identity and clean producer checkout at `GITHUB_SHA`. Existing public PR, main-push and manual validation routes are appropriate for this comparison of saved public evidence. No native inference is dispatched or enabled; native stage holds and permissions remain unchanged. Existing exact-consumer tests remain opt-in through their dedicated environment variables.

Output is created exclusively under runner temporary storage, outside the producer tree. The workflow's consumer checkout is also separate from that temporary output. Original reports and archives are never rewritten. Held comparisons fail the step, with no continue-on-error or successful fallback. A separate artifact contains the report and byte-binding manifest, with run/attempt-specific naming and 30-day retention. An attempted comparison uploads evidence on either success or failure.

The final resource addition was included in this review. `analysis_resources` reports wall and process CPU time for input verification/comparison, excluding child CPU and checkout/dependency setup. Linux `ru_maxrss` is explicitly converted from KiB to bytes and labeled as the whole Python process lifetime high-water mark, including startup/imports. Unsupported memory measurement stays null. Model-token usage and monetary cost stay null. These diagnostic observations remain separate from historical native resource identities and do not imply a new inference run or measured billing.

## Independent validation

Executed only the following authored-fixture suite, with optional consumer environment variables unset:

```sh
PYTHONPATH=src .venv/bin/python -B -m unittest \
  training.tests.test_historical_ranking_fulltext \
  training.tests.test_prompt_ranking_stage \
  training.tests.test_d03_wave_replay -v
```

Result: **47 tests, 45 passed, two explicit exact-source integration skips, zero failures/errors**, in 0.138 seconds. New tests cover public/local context refusal, native slot/order/pair/canonical-score validation, lexical ties, no-match separation, multiple positives, partial-family missingness, historical per-family parity refusal, reference identity, exact input bytes, held receipts, exclusive output and diagnostic resource labeling. Existing ranking/replay fixtures also passed.

Log: `/workspace/scratch/68392748755f/review-historical-ranking-fulltext-inert-tests.log`, 9,411 bytes, SHA-256 `bd9c055bc4f507827e56b0cd0a54ebc704330dda08a4ec1ee67aaf051c2991b9`.

The staged diff passes `git diff --cached --check`. An independent YAML parse confirmed the unchanged event set, public-only condition, read-only permissions, single job, runner, timeout and credential settings. Final file bytes match staged objects and the author's declared hashes.

## Remaining evidence boundary

The optional exact-consumer integrations were not counted as passes. No complete local checkout of the required protected historical consumer was available for this review. Its verifier was neither weakened nor mocked to claim integration success. The hosted pinned checkout must establish that import and actual original-report parity before the comparison is described as successful.

No real cohort metrics or substantive comparison conclusion are supplied here. The integrator must preserve the actual Actions artifact and conclusion, including a held result if one occurs. Separate programme/evidence changes, current hosted results and protected receiving readiness remain outside this four-file software verdict.
