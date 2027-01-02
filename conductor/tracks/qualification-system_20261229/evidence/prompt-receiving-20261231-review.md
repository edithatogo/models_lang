# Independent final metadata/evidence review

## Disposition

**No publication blocker remains in the reviewed metadata/evidence increment.** One manifest-closure defect was identified and corrected by the integrator. This is an evidence-integrity and claim-boundary review, not approval to bypass required checks or protected receiving.

Repository: `/workspace/scratch/68392748755f/models_lang`, against published HEAD `a4e1f56faa399cc5a27340169bf3a2fb307215df`. The review used immutable source objects, archived original artifacts/logs and metadata reads. No source mutation, model inference, real historical-cohort scoring, annotation metric recomputation, scanner execution, remote action or full test rerun occurred.

## R1 — missing nested-manifest binding — closed

The initial parent manifest, SHA-256 `0d0d7609f5a9512cb50983b33689620ab54654c8710508eed22dd759eb7c5ee5`, listed 85 files but omitted `hosted-a4e1f56/manifest.json`. Its child's 24 members verified, but the child manifest itself was outside the parent binding.

The integrator corrected the inventory. The final manifest has **86 entries**, SHA-256 **`c23718287da04f931824b80f76cbcd55ba814c1851a21ee423e62f3bda21ae96`**. Every entry matches its actual length/digest, and the inventory equals all files below the new directory except the top-level manifest itself. The nested manifest is now included. No other unresolved finding remains.

## Preservation and storage verification

- All **247 original v4 members** match their declared lengths/digests and complete published `a4e1f56` Git blob bytes. The original v4 manifest also matches HEAD. Earlier reports, receipts, ZIPs, failures and compressed logs remain unchanged.
- The new manifest is complete. Its hosted child verifies **24 members** and the operational-review child verifies **five members**.
- All **17 new gzip logs** decode successfully with deterministic zero timestamps. Sidecar/intake/receipt maps bind stored and decoded bytes where supplied. The three later composition preflight logs additionally decompress byte-for-byte to the original scratch logs; their decoded identities are retained in the independent verification record.
- The five RS policy/coverage/source-canary ZIPs match their archived GitHub artifact digests and lengths. Both policy JSON summaries and the 23-test source-canary summary are exact original ZIP members.
- The repeated Models annotation report is an exact member of its original hosted ZIP and byte-identical to the prior historical report. It adds no independent judgments; no values were recomputed locally.
- The enrolled-security ZIPs remain bound by retained artifact digests and the operational-review manifest. The operational review preserves failed status and aggregate/source-attribution limitations.
- Changed-document links and programme evidence references resolve. Each old document contains exactly four added pointer lines and no removed original lines.

## Programme and implementation scope

Only `snapshot.prompt_qualification_20261230` and `snapshot.prompt_receiving_observed_on` differ in the programme object. Restoring those fields reproduces every prior parsed object and the entire prior serialized JSON byte stream. Current JSON also roundtrips through the same serialization exactly. All non-prompt and parent PR92 programme objects therefore remain preserved, including their serialization. The retained prior prompt snapshot equals the published prior object.

The four reviewed diagnostic source/workflow/doc/test files still match their frozen identities in `ml-fulltext-source-check.json` and the independent software review. Native workers, execution holds, historical helpers, native workflows, registry, benchmark sources and original evidence remain outside the increment. The actual historical comparison result remains null; qualification and deployment authority remain false.

Reviewed mutable-document identities, under `conductor/tracks/qualification-system_20261229/`:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `programme-status-20261229.json` | 115,539 | `71854c1d22650fdb2fec67bd81cea7a25af14f3b866de036556eaf00422f362c` |
| `prompt-receiving-20261231.md` | 7,435 | `e108ac03bc09f2427ad8e5f03a4a2e93a009df048abb14b06b91e51be62960fa` |
| `prompt-receiving-20261230.md` | 30,085 | `7707ac65f4dc655880f50da3b28ab8b50a7f57e6049c5901b73b825e34d77946` |
| `qs03-prompt-panel-comparison-20261229.md` | 11,915 | `426132bc358ad9f3025151752cf847b3919c4c8b5bf73cafc39cc34bb4965351` |

## Actual result and source boundaries

The archived Models raw check/run metadata, receipt and logs agree: Offline validation on exact source `a4e1f56` / test merge `fbce2357` passed 998 tests and 1,571 subtests, with nine skips, two warnings and strict typing in eight modules. The exact-plan jobs passed their reported 57/49 tests, with one/zero skips. All four associated native/evaluation jobs are **skipped**. These results precede the new diagnostic and are not attributed to its later source.

The same source's privacy check remains **failed**. Its original log supports 1,418 Gitleaks occurrences, zero reviewed occurrences, 2,548 Presidio advisories, zero blocking PII findings and 70 binary coverage gaps. Truncated-summary and incomplete-coverage limitations remain visible. No privacy-clean claim is introduced.

RS source `31537aca` has the retained 5,209-test / 155-skip policy pass across 392 modules. Source `329220f7` has the retained 5,198-test / 165-skip pass across 394 modules and exact-source 23-test, zero-skip canary pass. Original ZIP summaries and decoded logs agree. Overlapping software suites are not summed as independent observations. The focused canary pass does not replace the separately failed global canary or privacy checks.

The dated document distinguishes the cancelled required policy run on intermediate source `6df8c915` from later `224fee71`, composed with received `97f1709`. The latter's source-specific hosted checks remain pending. Earlier dependency snapshots and ancestor passes remain time-bound observations, with the later publication recorded separately. No ancestor pass certifies the new tree. PR831/819 and ML92/93 receiving dependencies remain explicit and unresolved.

The local common source gate is correctly described as software evidence. Its retained log contains **1,009 passed, 1,594 subtests passed, ten skips, two warnings, 85.10 seconds**, followed by strict typing success in eight modules. Its receipt binds the four reviewed files. No later metadata or historical-comparison result is inferred from that gate.

The diagnostic's actual comparison and protected-source integration remain unobserved, with the local incomplete-checkout refusal retained. No new native result, calibration fit, threshold change, held-out finding, task admission or sustained semantic-service cadence is claimed.

## Verification record and limits

The machine-readable record is `/workspace/scratch/68392748755f/review-prompt-receiving-20261231-verification.json`, 7,678 bytes, SHA-256 `7dd62de111e81e726ca7b045b73ad2877ce9030e293703e33f7e74e2fcce8966`. It retains manifest identities/counts, all 17 stored/decoded gzip identities, document identities and preservation checks.

This review covers the frozen archive and metadata identities above. Later hosted outcomes, source changes or added observer/diagnostic evidence require their own dated intake. It does not attest current external readiness beyond the archived observations.
