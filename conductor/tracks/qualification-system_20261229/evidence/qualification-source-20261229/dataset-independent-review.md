# Independent scientific review: dataset preparation

Reviewer: `/root/science_reconciliation`, 2026-12-29. Read-only review of the dataset author's candidate; no model evaluation, annotation, source changes or remote actions were performed.

**Final disposition: no unresolved blocking finding for preparation.** The scientific boundaries reviewed below remain acceptable. Subsequent integration identified a copied-source byte discrepancy, which the author corrected and this reviewer independently verified as documented below. This is not independent label authentication, task qualification or deployment approval.

## Exact reviewed candidate

| File | SHA256 |
|---|---|
| `src/models_lang_decisions/dataset.py` | `3406cf1222544721a62f1c0930752ec8cd9dab1d5a3a3087f92b1f5f918179df` |
| `contracts/qualification-dataset.schema.json` | `426269f35fc6994476fca6283bb4f2095b559bcbc44f8e1258d9c1fe64ec8faf` |
| `tests/test_dataset.py` | `2791d48cd9c4af702e4d23624fecd23e370e7c1486dbe36a57ef733c6bb83a3f` |
| `docs/qualification-datasets.md` | `b196d0457117ad88b59aa5616badcff581ec1cd40ec1cc84961b7227f18f6df2` |
| `catalog/datasets/d03-development-20261229/manifest.json` | `383286caa554e6486120ec6f1048eb5e8a8e37e5390e480b4bbe0589af95b408` |
| `catalog/datasets/d03-multicandidate-development-20261229/manifest.json` | `52266327df78aa42d61898c5bd8332905514555c4fe1399cc4aa21432a026f12` |

The review also read both conversion scripts, their copied source material and the two adjudication procedures. The converters pin the original source and licence bytes; the D03 source is Repository Standards `f295b29315cc1763f73ed2d7b05212f6ed9cc52d`, and the separate pilot is `6df7e32428b66b90773524cce719e18b259fc566`. Copied upstream licences do not select a licence for the rest of `models_lang`.

## Scientific findings

- **Authored labels remain development data.** All 14 D03 cases are in development, preserving the original diagnostic designation in metadata. The 4 deterministic controls, 10 native residual requests and 111 planned answers remain separate accounting units. Neither answers nor candidate slots are counted as independent cases. Both manifests have zero calibration and holdout cases and no adjudication records.
- **The pilot preserves all controls.** Its 16 families contain 64 candidate slots: 12 proposed ranking-eligible cases and 4 explicit no-relevant controls. Only `same_outcome_same_scope` is projected to relevance one; all original relation labels and pending review status remain available. The projection is limited to that task definition. The four controls have a separate abstention endpoint, remain visible in the full 16-family population, and supply no ranking-benefit evidence.
- **Group and leakage checks are proportionate.** Source, family and related-example groups cannot cross partitions. Inputs and candidate text are checked for normalized exact and trigram near duplication. The pilot reports six same-partition duplicate pairs, rather than hiding them. Both preparations keep the complete authored source group together in development. Manual source/paraphrase/pretraining review remains explicitly required; changing group names cannot establish independence.
- **Freezing binds declared bytes and design.** The manifest binds cases, references, definitions, partition membership, criteria and source evidence. Export creates a new directory, verifies copied evidence and writes its manifest last without overwriting a prior destination. It is not claimed to prove physical immutability, power-loss durability, historical non-inspection of holdout, or Hugging Face publication. Final holdout cannot be an optimisation partition and requires a frozen configuration reference.
- **Sample-size claims are appropriately limited.** Current preparations claim zero independent holdout groups and make no comparative-power or rare-error claim. The future zero-failure binomial example gives the correct 59-independent-unit requirement for a one-sided 95% upper bound below 5%. The documentation distinguishes group-level events from per-case rates and precision planning from paired comparative power; discordance, meaningful difference, dependence and missingness still require a prespecified design.
- **Metric semantics are preserved.** The consumer's Brier score remains on its original 0–2 scale, with labelled-question counts and missingness shown alongside it. The validator rejects changing a `brier_0_2` metric to range 0–1. Existing consumer scoring remains authoritative. Proposed pilot ranking/abstention metrics are labelled as development proposals, and no second scorer or scores were introduced.
- **No automatic admission occurs.** Missing independent labels, partitions, tolerances, budgets, sample size and frozen configurations remain explicit blockers. Even a structurally complete declared-adjudication fixture returns only `prepared_for_external_review`, with rights/label authentication and task/deployment/execution authority all false. The module emits no qualification-registry record.

## Independent verification

`PYTHONPATH=src .venv/bin/python -m pytest tests/test_dataset.py -q --tb=short` passed **31 tests**. Both actual `validate` CLI commands returned `status: blocked`, exactly the expected 14/0/0 and 16/0/0 partitions, all authority/authentication flags false, and the manifest hashes above. Both converter `--check` commands reproduced their manifests byte for byte without model execution. Scoped `git diff --check` was clean; note that Git's diff check does not by itself audit untracked files, so source/schema/docs were read directly.

## Remaining acceptance requirements

The preparation is ready for ordinary repository receiving. Scientific completion still requires rights and identity review, genuinely independent blinded labels with retained annotations/adjudication, new group-disjoint calibration and holdout sources, a justified sample size, frozen consumer metrics/tolerances/budgets/configurations, and original authorised paired observations. The existing D03 and pilot examples cannot supply those missing requirements by being renamed or re-partitioned. No native observation or independent adjudication was created by this review.

## Subsequent integration finding: pilot copied-source newline discrepancy

While implementing the separate receipt bridge, the reviewer compared the received producer's exact pilot input pin with the copied dataset source. `training/decision_models/d03_wave.py` pins the original six-DF consumer input to SHA256 `a19ea31ecf8e5569cefbe341c5fc819030db4e23f75cc6b26c0db24c8b0d4eb2`. Both the local downloaded evidence and the new dataset copy currently have SHA256 `a8cffbf169d39f1b760c360eacdd2b9c3336938b388f366f0f42a840ba32242d` and 16,874 bytes, ending in two newline bytes. Removing exactly one terminal newline yields 16,873 bytes and the producer's expected `a19ea31...` identity.

The manifest/converter tests prove consistency with the copied bytes, but do not by themselves prove these are the original Git file bytes. Root and the dataset author were notified to verify raw Git blobs for both pilot inputs and draft references, and to repair their owned source copies, converter constants and manifests if needed. No content was edited by this reviewer. JSON semantic content is unchanged by the discrepancy, but the exact-source-byte claim must be resolved before receiving. The earlier hashes and tests remain an accurate record of the initial candidate reviewed.

### Resolution independently verified

The author retained the erroneous unreceived draft outside the repository, freshly fetched all six upstream source/licence files as base64 and checked their exact Git blob identities. This reviewer independently decoded all six retained tool responses in `agent-reports/dataset-exact-refetch.json`, recomputed each Git blob SHA, matched the API's returned `sha`, and compared the decoded bytes directly with the candidate files. All six matched. The two corrected pilot JSON files now have Git blobs `3c05977d9b5551d81fe9b405e05d7d7248ac715c` (inputs; 16,873 bytes) and `cd8564e4d53c53dba8027c23dbd8681c19684afa` (draft reference; 5,058 bytes). Their SHA256 values are respectively `a19ea31ecf8e5569cefbe341c5fc819030db4e23f75cc6b26c0db24c8b0d4eb2` and `3f5203fe7192b018d65df56a54a0ed3127f9fab707c17a112a356114215f1728`.

Both converters now additionally verify the pinned Git blob identities. Six new regression cases bind the copied sources to those original blobs. The independent rerun passed **37 dataset tests**, and both converter checks reproduced their manifests. The D03 manifest is unchanged; the corrected pilot manifest SHA256 is **`6628f43970552d3bd858f59b5cdc3e6ffa47f0fb0cf7816b6b9aae3436b65e41`**. The test file SHA256 is now `7d1c26f94d50d84769f80395d3db8b974edeab93f75238f5ed80e1817aa8c79f`; core module, schema and documentation hashes above are unchanged.

The finding is closed. No source bytes were inferred by trimming to an expected digest. Initial local-conversion checks alone did not establish original Git identity; this follow-up provides the missing raw-response/blob verification.
