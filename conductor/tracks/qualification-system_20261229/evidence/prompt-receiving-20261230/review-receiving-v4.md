# Independent v4 receiving evidence review

## Verdict

**No remaining content, preservation or evidence-binding blocker was found in the reviewed v4 candidate.** One low-severity serialization preservation issue was reported during review and independently confirmed fixed. The current claims distinguish successful source tests from failed receiving gates, skipped native execution, unreceived producers and future composition requirements.

This verdict covers the candidate files inspected through **2026-12-30 15:02:09 UTC**. The top-level `receiving-manifest-v4.json` is deliberately not yet created: the integrator will first include this review, then freeze the manifest and verify its complete inventory. Its absent link at this pre-freeze stage is an explicit outstanding construction step, not a claimed verified artifact.

No source file, historical receipt or shared repository file was edited by this reviewer. This report is outside the repository at `/workspace/scratch/68392748755f/v4-review.md`.

## Scope and exact identities

Repository: `/workspace/scratch/68392748755f/models_lang`.

Published implementation baseline: `1d74f54101d3c6c8df316f658bbd9689243eebb5`, tree `2df77f434287a89f2879ff1ae873a637a222fc8a`.

Reviewed metadata:

| File relative to the repository | Reviewed SHA-256 |
| --- | --- |
| `conductor/tracks/qualification-system_20261229/programme-status-20261229.json` | `ed68f4f98d09de7a5aa79aadd5e4e20f5d0272ce80d374c0b244814a3743a13f` |
| `conductor/tracks/qualification-system_20261229/prompt-receiving-20261230.md` | `4a78854f1478004147f774dbfba01bdb25aa520597b4193d0e17561660982542` |

Evidence root: `conductor/tracks/qualification-system_20261229/evidence/prompt-receiving-20261230/`.

The review covered new archives `hosted-1d74f541/`, `hosted-rs2367c1a/`, `privacy-producer-819/hosted-a8918c20/`, the current ML privacy and RS enrolled-security failure receipts and their original logs/ZIP, the source-publication receipt, the storage-verification receipt, and the final dependency snapshot. Earlier manifests and original annotation-report bytes were checked for preservation. No live check polling was performed during this review.

## Finding and closure

### V4-SW1 — incidental parent serialization change, P3, closed

The first programme diff changed the parent track's serialized `Retain0\u20132 Brier` to a literal en dash outside `snapshot.prompt_qualification_20261230`. The parsed value was equivalent, but this contradicted the exact prompt-only byte-preservation claim.

The integrator restored the original JSON escaping. Independent recheck located the prompt object with the JSON decoder and compared the raw prefix and suffix against the published baseline. Both are now exactly equal. The entire programme outside that object, including all 13 existing track objects, retains its original serialized bytes. No open follow-up remains for this finding.

## Preservation and scope checks

The only tracked paths changed from `1d74f541` are the programme status and prompt receiving document named above. Every untracked candidate file is under the authorized additive evidence root. Therefore code, workflows, benchmarks, labels, catalogue, registries, historical evidence and model permissions have no changes in this v4 candidate.

All **100 entries** in `native-stage-publication-1d74f541.json` were independently compared by length and SHA-256 with their actual `git show 1d74f541:<path>` bytes. No mismatch was found.

The raw programme comparison preserves all existing track and audit records relative to the published integrated source. A direct comparison with PR92 head `bfa080443d75666719fc586b7cc2e08e61aedd5d` also retains its ten unamended track objects exactly; the three earlier prompt amendments to QS-02, QS-03 and C5 are already documented in the prior merge review and are unchanged by v4. This review does not mislabel those historical amendments as new v4 changes.

All current local evidence references in the prompt status and Markdown document resolve, except the explicitly forthcoming top-level v4 manifest. New retained text files contain no trailing whitespace. The original pending ML receipt and README remain unchanged, with their former `.log` names resolved through the explicit storage map.

## Claims checked against original evidence

| Claim | Evidence result |
| --- | --- |
| ML hosted validation | Run `52769947906`, job `163331886248`: 998 passed, 9 skipped, 2 warnings, 1571 subtests; 93.67 seconds; strict mypy clean in 8 source files. The retained log and follow-up receipt agree. |
| Liquid exact-plan job | Run `52769947910`: 57 reported tests including one historical fixed-panel integration skip. The new exact compiler integration passed. Native and evaluate jobs explicitly skipped. |
| Qwen exact-plan job | Run `52769947838`: 49 tests, no skips; exact compiler integration passed. Native and evaluate jobs explicitly skipped. |
| RS814 policy | Original `policy-gate.json` ZIP member reports 5,198 tests including 155 skips across 392 modules; zero failures, errors, crashes or timeouts. The receipt copies this exact `test_summary`. |
| RS819 policy and source canary | Original policy member reports 5,187 tests including 165 skips across 394 modules. The separate original source-canary summary reports exactly 23 tests, zero skips/errors/failures; its log reports 14.688 seconds. The document correctly avoids adding overlapping suites as independent tests. |
| Current ML privacy failure | Original decoded log contains 1,418 detected Gitleaks findings, zero reviewed, truncated summary, 2,522 Presidio advisory findings, zero blocking findings and 51 binary skips. Producer `b1b84b5...` appears in that log. The result remains a failed gate. |
| Current RS819 enrolled-security failure | Original `reports.json` retains 743 selected/scanned files, four exec-rule occurrences, three reviewed, one inactive admission, scanner exit zero and policy verdict `fail`. The original metrics match the receipt. The sanitized report has no public finding paths, and the document qualifies its connection to the prior diagnosis accordingly. |

Candidate and actual checkout identities in the retained provider records have equal complete trees for ML `1d74f541`/`5ee29818`, RS814 `2367c1a`/`d7a9ea9`, and RS819 `a8918c20`/`1938030`. The distinction between these tested trees and a later receipt-only or current-main composition is explicit.

The repeated reference report was checked strictly by bytes: the three original ZIP members are each **11,164 bytes**, SHA-256 `a7d3d620770dd333ae6ff2796d1c7ac760f64af0afce33c65107d2d91f312daf`. The statement that the repeat supplies no new independent judgments is consistent with that identity. No annotation values or model metrics were recomputed.

## Nested archive and log integrity

| Integrity object | Independently verified entries |
| --- | ---: |
| Historical `receiving-manifest.json` | 75 |
| Historical `receiving-manifest-v2.json` | 84 |
| Historical `receiving-manifest-v3.json` | 172 |
| `hosted-1d74f541/manifest.json` | 26 |
| `hosted-rs2367c1a/manifest.json` | 11 |
| `privacy-producer-819/hosted-a8918c20/manifest.json` | 23 |
| `hosted-1d74f541/SHA256SUMS` | 27 |

All listed files exist and match their recorded lengths and SHA-256 values. Each new nested archive has complete coverage of its files after its declared self/index exclusions: 28 ML files, 12 RS814 files and 24 RS819 files, with no missing or uncovered file.

The original RS policy and canary ZIP digests match the provider-bound receipt identities. Their retained extracted members match the original member bytes. Both current failure logs decompress to their recorded exact decoded lengths and hashes. All six ML log mappings and the three RS hosted log bindings likewise verify, with gzip modification time zero. No newline or trailing-whitespace normalization was used. These are decoded connector logs, not a claim to original HTTP transport bytes.

The three historical manifest SHA-256 values remain `9c68cc0a...`, `d5e59fe0...` and `deecaa9a...`; all their referenced historical files still verify. `receiving-v4-storage-verification.json` agrees with these independent checks.

## Dependency and authority boundaries

The final snapshot `receiving-dependencies-v4-20261230-145845.json` matches SHA-256 `23eee63f83a7a338a58d84669002a726732550c555e5552a9906a26b3b6cf566`. Its bounded observations agree with the updated narrative:

- RS main is `f6d5b1e...` after PR820 and PR816; the enrolled-security pin remains `e95df800...`.
- RS814 reports 29 successful, nine skipped and three failed checks.
- RS819 reports 30 successful, six skipped and two failed checks; general image controls succeeded and Dapane failed.
- ML93 reports 23 successful, twelve skipped and one failed check.
- PR821's direct adoption source passed enrolled security, policy and required CodeQL on its earlier integration tree, but privacy failed and it remains unreceived. Its privacy cause is explicitly undiagnosed in this bounded snapshot.
- PR822's queue-source admission is a distinct unresolved requirement for a composition that includes received PR816. The snapshot does not claim refreshed current-head checks for PR822.

These counts describe check contexts, not additional model observations. The records preserve PR805/819 and ML92/93 ordering, fresh composed-source checks, protected receiving, exact received consumer pins and both native execution holds. They grant no qualification, calibration, threshold, deployment or model-use authority.

## Remaining freeze step and limits

The integrator must add this review, create the final top-level v4 manifest with the intended self-exclusion, and verify all its entries before publication. This report does not claim a hash for that future manifest or a check result for the future containing commit.

This was an evidence and metadata review. It did not rerun the software suite, scanner, native inference, benchmark scorer or annotation metrics; it did not fetch or load model assets, change protection settings, dispatch workflows, rerun or cancel jobs, or modify remote state. Existing source/runtime and statistical reviews remain separate evidence. Later main or branch changes require their own reconciliation and validation.
