# Independent source review — Models Lang PR93 privacy findings

## Current disposition

The 545 exact original prompt-evidence identities have sufficient immutable source-role evidence for narrow noncredential review. Four manifest checksums were independently recomputed from retained files. The 540 token-vector identities and one model-asset identity are supported by original producer code, exact field mapping and original archive bindings; the unavailable token vectors and model bytes were **not** independently rehashed.

This distinction must remain explicit in the review reasons and supporting proof. It does not establish native execution fidelity, scientific validity or complete preservation of original checksum inputs. It supports only these exact stored values in their demonstrated metadata roles.

**Final bounded review: no open substantive source or behavioral finding remains.** Source classification, additive registries, complete-file bindings, parent preservation, measured capacity changes and refusal behavior have been independently checked. The independent focused replay passed 23 tests without skips; an additional five-test control-transition recheck passed. The writer's repaired 125-test affected suite passed with 24 explicit optional-source skips. Full producer validation, PR805 reconciliation/receiving and separate consumer receiving remain gates.

## Scope and immutable source

The task is read-only defensive review of the 545 prompt-related identities introduced at Models Lang commit `8a66f716147604cb2480d91886b415f8c298e343`, present unchanged at integration commit `a26e1ec6d61d8f49b2dc889fc5777edf56ee8cc8` and actual PR test merge `2b69ac7f8336a6fdbb1a9fa78b25329c2bd85b2e`. The scan base is `8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2`.

The supplied actual-scan inventory is `/workspace/scratch/68392748755f/privacy-investigation/exact-pr93-detection-identities.json`. It records 1,418 occurrences and 1,114 distinct full identities under the existing pinned producer `b1b84b5fe892f0646165605695c799158357ba30`. The binary identity is verified Gitleaks 8.30.1, SHA-256 `88f91962aa2f93ac6ab281d553b9e125f5197bbbce38f9f2437f7299c32e5509`.

The separate PR92 population belongs to PR805. The reviewed prompt population contributes 688 occurrences at the original commit and the same 688 at the test merge, totaling 1,376. The remaining 42 occurrences belong to the independent PR805 receiving work. That population is not reclassified or copied into this proposal.

All prompt findings are `generic-api-key` detections on line 1. Their shared path prefix is:

`conductor/tracks/qualification-system_20261229/evidence/prompt-receiving-20261230/`

| File beneath that prefix | Original identities | Original occurrences | Demonstrated role |
| --- | ---: | ---: | --- |
| `run-52572931483/original/d03-wave-base-52557266059/manifest.json` | 1 | 1 | Retained tokenization file checksum |
| `run-52572931483/original/d03-wave-base-52557266059/tokenization.json` | 121 | 222 | Recorded token-vector checksums |
| `run-52572931483/original/d03-wave-pairs-52557266059/manifest.json` | 1 | 1 | Retained tokenization file checksum |
| `run-52572931483/original/d03-wave-pairs-52557266059/tokenization.json` | 128 | 128 | Recorded token-vector checksums |
| `run-52572931483/original/d03-wave-rank-52557266059/manifest.json` | 1 | 1 | Retained tokenization file checksum |
| `run-52572931483/original/d03-wave-rubric-52557266059/manifest.json` | 1 | 1 | Retained tokenization file checksum |
| `run-52572931483/original/d03-wave-rubric-52557266059/tokenization.json` | 180 | 221 | Recorded token-vector checksums |
| `run-52736793503/native-run.json` | 112 | 113 | 111 vector identities and one model-asset identity |
| **Total** | **545** | **688** | **4 file checksums, 540 vector identities, 1 model identity** |

The 545 coordinate-bound identities contain 323 distinct matched-value digests. Repeated occurrences and repeated values do not justify reducing the full coordinate inventory or widening its scope.

## Independent source inspection

### Exact field mapping and original bytes

I independently read each original Git blob, parsed its JSON, hashed the UTF-8 bytes of its string fields and matched all 545 supplied finding fingerprints. Each finding's exact start line contains its associated value. The identities map exclusively to the demonstrated fields:

- `/files/tokenization.json` in the four manifests;
- `/records/*/questions/*/token_vector_sha256` in the three tokenizer receipts;
- `/admission/tokenization/records/*/questions/*/token_vector_sha256` in the historical native run;
- four repeated model-asset checksum locations in that native run, sharing one coordinate-bound identity.

All eight full source blobs and their SHA-256 values independently match their corresponding members of the four supplied original ZIP archives. Every file is byte-identical at the actual test merge. The largest reviewed source file is 103,800 bytes, well below the existing 1 MiB whole-source limit.

The reviewed source-binding proof is `/workspace/scratch/68392748755f/privacy-investigation/pr93-original-source-bindings.json`, SHA-256 `7e52c1d869a3db15d14e8502f4a243099391b0c0ca55cf5dd45cef9fa9c53147`. Its field mapping is in the separate `pr93-source-fields.json`. The proof correctly distinguishes recomputed checksum inputs from source-role provenance and marks no model execution or retokenization.

### Four manifest checksums

For each manifest, I loaded the sibling `tokenization.json` from the same immutable Git source, computed its SHA-256, checked equality with the exact manifest field and checked that hashing the field's UTF-8 text reproduced the scanner's matched-value fingerprint. This establishes the value from original retained bytes, independently of its field name or hex format.

### Recorded token-vector checksums

The exact original producers are:

| Producer revision | File and function | Complete source SHA-256 |
| --- | --- | --- |
| `35af8227bc62824fd2170e3965dbfaaa98e7fe7c` | `training/decision_models/liquid_cpu_canary.py`, `count_prompt_tokens` | `6442ba0da5681f5f9b06769cffbf145165eade929ea57e094e6cafc09fb4c942` |
| `5283a57a15b4ccd49cf71257a57f9d15f67b8011` | Same file, `tokenize_bundle` | `7f3191ffc5fba2f81f57cfbac0b8eaa2847039c2f06a42ebccdafeaee79c5450` |

I independently inspected both immutable functions. Each obtains the tokenizer's `tokens` list, requires a nonempty bounded list of integer vocabulary IDs, and directly assigns `hashlib.sha256(request_bytes({'tokens': tokens})).hexdigest()` to the retained vector-checksum field. It retains the prompt digest and token count beside that checksum. It does not retain the complete token arrays.

This is source-level evidence of checksum generation and storage role, beyond a token-like name or a hash-shaped value. The original artifact and source bindings support exact noncredential classification. They do not permit the stronger claim that this review independently reproduced all 540 recorded checksum values from their original arrays. There are 318 distinct vector-checksum values; their original arrays remain unavailable in the inspected archives.

### One model-asset checksum

The four corresponding native-run fields share the exact immutable `RUNTIME_REFERENCE['model_asset']['sha256']` declaration in `training/decision_models/liquid_issue_canary.py` at the bound historical producer revision. I independently parsed that literal declaration and reproduced the matched-value fingerprint without executing the module. The source SHA-256 is `6bbeda352d68604bd4a85c4163ed8cf46e130da0b32c184dcbe0545f8b1cdcae`; the declaration names a 1,049,617,728-byte model asset.

The value serves the declared model-download/integrity identity. The underlying model bytes are not present in these archives, so this review does not claim an independent model-file digest recomputation or load.

## Contract assessment

Repository Standards `docs/privacy-secrets-standard.md` permits individually verified false positives with exact source coordinates. `privacy/reviewed-findings.md`, under “Exact identity and review” and “Change process,” requires immutable evidence, a substantive noncredential explanation and exact commit/path/rule/line/value-fingerprint binding. It explicitly rejects admission based on public visibility alone.

The contract does not require independent recovery or recomputation of every unavailable checksum input. Existing source-generated fixture-identifier reviews establish noncredential purpose from immutable generator context. Earlier token-checksum reviews did have supplied arrays and correctly claimed stronger recomputation evidence; this proposal must preserve the distinction.

The present classification relies on actual original artifact bytes, their exact JSON locations, original producer expressions, the public asset declaration and whole-file/archive identity. Neither field names, hexadecimal shape nor public accessibility is sufficient by itself. No missing token input is invented, inferred by model execution or recovered through cryptanalysis.

## Minimal binding structure

The existing mechanism requires **545 exact original finding records and 545 whole-file merge-copy records**. Each original record binds the observed original commit, path, rule, line and matched-value digest. Each copy binds that specific reviewed identity, a proved source commit, complete Git blob, complete SHA-256 and exact source line.

The existing matcher additionally requires a real two-parent descendant merge, complete ancestry, mode `100644`, the unchanged complete source blob and the scanner's exact matched region. I independently verified complete Git history, source ancestry, the actual merge's two parents and unchanged regular-file blobs across the original, integration and test-merge commits.

The structural proof `/workspace/scratch/68392748755f/privacy-investigation/pr93-merge-copy-preflight.json` has SHA-256 `f1c5d6820f73b447733b1eedba0a6e302cc8947c6b31a501dc089e0eab822fd9`. It is a provenance preflight, not an admission record by itself.

The minimal proposal does not need a rule/path/pattern exclusion, raw-source alteration, additional test-merge identity, unobserved squash admission or a broader source-body limit. Staged input, ordinary commits, changed whole-file bytes, missing ancestry and unrelated findings must retain their existing rejection behavior.

## Parent preservation and capacity baseline

The exact proposed parent is PR805 candidate `15c2c1fee15c66cac73c5aab825b5b53503042b3`. I independently measured its immutable registry bytes:

| Registry | Parent records | Parent bytes | Existing cap | Canonical parent-record digest |
| --- | ---: | ---: | ---: | --- |
| `privacy/reviewed-findings.json` | 460 | 317,955 | 327,680 bytes (320 KiB) | `3500a8ec1526f0bf69e0602888363616d139718ac07c0a2c19d772d19e4f80d0` |
| `privacy/reviewed-merge-copies.json` | 23 | 25,012 | 32,768 bytes (32 KiB) | `2a9dbcd0e39ffbd22a86bc76290bd2ff7204c3c7c0dd04c2f89f436bed91dc4b` |

The scratch candidate has exactly 1,005 findings and 568 copy bindings. I independently verified equality of all 460/23 parent objects and their order. It also preserves the literal parent byte prefixes before their final closing brackets: 317,950 bytes for findings and 25,007 bytes for copies. No original record value, reason or evidence URL changes.

The appended finding set equals the 545 exact source identities, with no extra identities. The appended copy-origin set equals the same 545 identities. Every copy's commit, blob, whole-file SHA-256 and source line matches the independently verified source proof.

| Registry | Exact serialized bytes / absolute minimum bound | Smallest whole-KiB bound | Smallest existing 16-KiB-step bound | Headroom at proposed bound |
| --- | ---: | ---: | ---: | ---: |
| Findings | 745,969 | 729 KiB = 746,496 bytes | 736 KiB = 753,664 bytes | 7,695 bytes |
| Merge copies | 571,394 | 559 KiB = 572,416 bytes | 560 KiB = 573,440 bytes | 2,046 bytes |

Thus 736 KiB and 560 KiB are the minimum capacities **on the existing 16 KiB allocation convention**, not the absolute byte-minimum capacities. The source-body cap remains 1,048,576 bytes because the largest reviewed file is only 103,800 bytes. Schema, detector rules and matching logic need no change.

The reviewed scratch candidate files are under `/workspace/scratch/68392748755f/privacy-investigation/candidate/`:

- `reviewed-findings.json`: SHA-256 `c085889dd432f5d56dbb3af1a524d406403584ffdb890f996115b75234de764a`.
- `reviewed-merge-copies.json`: SHA-256 `a778446234e5566784a7aa23418ca2610ee7c99dd42b9202c801be6aac60370a`.

The three substantive reason texts accurately describe the four rehashed manifests, 540 source-provenance vector identities and one fixed public model-asset declaration. They explicitly decline independent vector/model-file recomputation claims.

## Final implementation and behavioral review

Reviewed worktree: `/workspace/scratch/68392748755f/rs-prompt-privacy`, based on exact PR805 candidate `15c2c1fee15c66cac73c5aab825b5b53503042b3`.

An independent byte comparison confirms that `scripts/secrets_scan.py` differs from the parent only in the two documented capacity literals. Detector configuration, privacy guard and personal-identifier registry remain byte-identical. Existing test updates change the corresponding fixed cap expectations; identity, malformed-input, preservation and refusal assertions remain. The additional control-transition test change is described below.

The new source test verifies the eight committed original ZIP members, four recomputed manifest values, original writer AST expressions, model constant, all 545 identities and complete-file copy bindings, exact historical prefixes, and retained missing-input limitations. The latest preservation assertion allows future append-only records while fixing both canonical and literal byte prefixes of the reviewed records.

### Control identity transition — repaired and closed

The first writer-run affected gate reported two failed subtests because the existing GLKVM current-control receipt still pointed to the parent scanner and copy-registry hashes. That failed 125-test result is retained in `privacy-investigation/prompt-privacy-affected.log`; it was not treated as a passing gate.

The repair adds a second explicit transition in the new prompt-source proof. It binds the complete prior PR805 review record, requires the same two changed control paths, chains each prior current identity to the new identity, and supplies substantive reasons. The test still checks every unchanged historical control and final exact file bytes. Both the original GLKVM record and the PR805 greedy review record remain byte-identical to the parent. The assertion was extended through the new reviewed transition, not removed or weakened.

I independently ran the repaired historical-control method and all four new registry tests: **five tests passed in 0.271 seconds**. Log: `/workspace/scratch/68392748755f/privacy-investigation/prompt-privacy-independent-transition.log`, SHA-256 `ab22f634ecb024a05284c58b124962438ea24ec1dda6aef6ffaa23d8085795d1`.

### Independent actual-source scanner replay

I independently verified the executable SHA-256 before running:

```sh
env PYTHONPATH=scripts:tests \
  GITLEAKS_BINARY=/workspace/scratch/68392748755f/privacy-tools/gitleaks \
  MODELS_LANG_PROMPT_REVIEW_SOURCE=/workspace/scratch/68392748755f/models_lang \
  /workspace/scratch/68392748755f/repository-standards/.venv/bin/python -B -m unittest \
  test_secrets_models_lang_prompt_source_review test_secrets_merge_copies -v
```

Result: **23 tests passed in 25.132 seconds, zero skips**. Original and actual merge populations were asserted in full:

| Scope and disposition | Detected | Reviewed | Blocking |
| --- | ---: | ---: | ---: |
| Original source, new reviews withheld | 688 | 0 | 688 |
| Original source, candidate | 688 | 688 | 0 |
| Actual merge, new copy bindings withheld | 1,418 | 730 | 688 |
| Actual merge, candidate | 1,418 | 1,418 | 0 |

The same run verifies rejection of changed coordinates, wrong source/blob/digest/line, changed whole-file bytes or modes, unrelated/missing ancestry, ordinary or staged occurrences, oversized source objects, malformed registries and an unreviewed neighboring finding. Both registry loaders accept exactly their declared finite bounds and reject one additional byte. Native scanner detections remain present; only the disposition of exact proved cases changes.

Independent replay log: `/workspace/scratch/68392748755f/privacy-investigation/prompt-privacy-independent-review.log`, SHA-256 `2dbac69341a18aeee994db9b0f5b06c1bd524e67b58db5c9764b319da7318187`.

The writer reran all 12 affected modules on the repaired source: **125 tests passed in 68.419 seconds, with 24 explicit optional-source skips and no failures/errors**. I inspected the completed result in `/workspace/scratch/68392748755f/privacy-investigation/prompt-privacy-affected-repaired.log`, SHA-256 `dae849548de0597158264ca1c4554340bd35aaf0167d5c58bc4eaa252533e372`. This broader run is author evidence, distinct from the independent 23- and five-test runs. `git diff --check` passed.

### Stable reviewed implementation identities

| File | SHA-256 |
| --- | --- |
| `scripts/secrets_scan.py` | `f8180c51858fce762caab095f2471827319cbd660382a57ab4be533f5e40d4d7` |
| `privacy/reviewed-findings.json` | `c085889dd432f5d56dbb3af1a524d406403584ffdb890f996115b75234de764a` |
| `privacy/reviewed-merge-copies.json` | `a778446234e5566784a7aa23418ca2610ee7c99dd42b9202c801be6aac60370a` |
| `tests/test_secrets_models_lang_prompt_source_review.py` | `905293a4dbf75a4a9f5803cb353078fe1e9a3a1f4da2c818eb2add48c057e979` |
| `tests/test_secrets_glkvm_source_review.py` | `bd9b411b6c114a3f77d1d37939d01bc4aa68a8f62545ad5c87961940c9f37494` |

## Remaining receiving gates and limits

Reconcile the candidate normally after PR805's protected receiving, preserve every parent decision, and run the full applicable producer gates on the final exact tree. Complete offline discovery was restarted after the control-binding repair; this review does not claim its pending result. Hosted checks, protected producer receiving, adoption of the actual immutable consumer pin and a fresh consumer privacy check remain required. Recheck record contents, capacity measurements and bindings if reconciliation changes the serialized registries or implementation.

This review covers the specified submitted range. It does not clear all reachable history, unknown receiving/squash identities or unrelated values with the same appearance. Original source/artifact files and failed receipts remain unchanged. Noncredential metadata classification supplies no model permission, runtime fidelity, benchmark quality, scientific qualification or operational authority.

No registry or scanner change was made by this reviewer. No model inference, real benchmark scoring, token-vector reconstruction or cryptanalytic work was performed.
