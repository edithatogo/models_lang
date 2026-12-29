# QS-06 audit of the received native binary archive profile

Date: 29 December 2026. Reviewer: `/root/consumer_d03`. Scope: read-only
integration assessment of Repository Standards PR #783 at received commit
`598ee311a32e246cb1b0c467cfc9e1a3276ba7a4`, compared with the existing QS-06
release/archive handoff and the supplied original evidence archives.

## Disposition

**The received profile is useful source capability for native executable
releases, but it is not a compatible contract for these original receipt/log
archives. No valid native-profile descriptor can be prepared for this packet
without inventing a release/executable identity or changing its scope.**

The audit therefore creates no `native_binary_archive/v1` or
`native_archive_intake_candidate` contract and claims no successful full-profile
validation. It preserves the original archives, verifies their bytes, records
the exact schema mismatches and prepares a private owner-packet addendum. No
source candidate, original archive, shared Conductor record or Library object
was changed. No upload, publication, native execution or response scoring ran.

## Received source and authority

The exact received files were fetched as base64. All thirteen materialized
source/context files independently reproduce their provider Git blob IDs;
`qs06-profile-source-manifest-598ee311.json` records their SHA-256 values and
sizes. Root `AGENTS.md` and the owning F05 Conductor plan were read. Lookups
for subordinate instructions in `scripts`, `docs`, `schemas`, `tests` and
`conductor` returned 404 at this revision.

| Received file | SHA-256 |
| --- | --- |
| `docs/native-binary-release-profile.md` | `2c44aff40cf44eb85e058c1bdf4ba121c51697a38864a4af797d2f50d7c48887` |
| `schemas/native-binary-archive-v1.schema.json` | `6a14cdc5e6f5dc9c3a0dc8c70b27211af9e0002e14d79d49d21177663408d264` |
| `schemas/native-binary-archive-aggregate-v1.schema.json` | `d05c9b105435c7ccd2ae42ba0caba3181ca3aa925609133c034196337f9e9dfe` |
| `scripts/native_release_profile.py` | `8acc5659b3fd2f453f1413a4a3b47e2349ef0edd8f9492f4e97cb6539277e0a9` |
| `scripts/release_supply_chain.py` | `bdc8a0d623a8cd383bc81862e209349653b3cfb28d09c95cf644c4f4d17330a8` |
| `tests/test_native_release_profile.py` | `fcb515ffc259454d11f509767b2c8f5244e360114ca9c7d7a4375463abdd9626` |

The received commit's `release_supply_chain.py` delta adds a closed schema-name
selector and fixed local reference resolution, passes that selector through
verification, and forces native hosted-attestation state false. The default
six-kind F05 contract is retained. The seven-file receiving delta contains no
publisher or workflow change. The new native helper takes supplied bytes and
always returns held/false publication, write, provenance, licence-compliance,
inventory-completeness, independent-rebuild and support flags.

This audit establishes exact source and scoped compatibility findings. It does
not replace the received producer's own tests or hosted qualification. The full
F05 helper suite was not rerun here. The executed checks below use the existing
models_lang CPython 3.12.16 offline environment; they are not a claim of the
Repository Standards Python 3.15.1 policy gate.

## Exact format and scope mismatches

| Native profile requirement | Current original evidence | Consequence |
| --- | --- | --- |
| Exactly one executable member; remaining roles limited to executable, licence or documentation | These are original model-execution/evaluation receipts, observations and logs. No target-built executable release is established by their producer identities. | Do not label a JSON receipt, log or other member as an executable to satisfy the schema. |
| Flat regular-file names | All six wave ZIPs preserve nested original run directories: 57 member names fail the exact received name rule. The three earlier archives are flat. | Do not flatten or repackage originals merely to pass a different release contract. |
| Every member has at least one byte | Seven preserved original members are zero bytes, principally empty worker logs. | Empty original evidence must remain present; it must not be dropped or padded. |
| Actual release tag matching `refs/tags/<tag>`, target triple/ABI and a target-build inventory | These are workflow-run evidence archives. No release tag or target-built release identity is supplied. A known Linux runner is not a release target/build declaration. | Do not derive a tag from package version 0.6.0 or a target triple from hardware metadata. |
| Byte-bound target-build SBOM, licence-report, Grype report/database, toolchain, provenance, rebuild and other F05 sections | The packet contains scientific/runtime observations and their existing identities, not that release-evidence set. | Do not invent sidecars, use synthetic inventory as actual release evidence, or reinterpret model asset metadata as a complete build SBOM. |
| One source/run context and a unique exact platform-target set in the aggregate | Nine archives span two repositories and five runs; separate panels share a platform. | Archive names/panel names cannot stand in for platform target triples. The target aggregate is not an evidence-corpus aggregate. |
| Immutable native transport and publication remain unqualified | The helper does not fetch or authenticate GitHub artifacts, grant rights or upload evidence. | Successful source validation would not fill the existing QS-06 durable-public-archive or publisher gaps. |

The older `native_archive_intake.py` is also specifically source/tag/run/target
metadata, with mandatory release-tag context. Its unconditional held status
does not make an invented descriptor valid. The wheel-only SEC-21 transport
validator likewise remains inapplicable to multi-member receipt archives.

## Verification against original bytes

The audit reused the exact received `sec21_artifact_transport.read_bounded`
and `sha256` functions from source SHA-256
`13c98726c18c60d28a0ce9d81bdcf35c781a6a473080d815c6bce0bbe0502a38`.
Four original schemas passed JSON Schema schema checks. Their actual member-name
and member-size rules were applied with the installed `jsonschema` validator;
the rules were not rewritten. All archive/member bytes were read within the
existing 64-MiB bound. No file was extracted or executed.

| Original archive | Bytes | Members | Name-rule failures | Size-rule failures |
| --- | ---: | ---: | ---: | ---: |
| Qwen functional, run 52462073969 | 197,607 | 15 | 0 | 0 |
| D03 native, run 52467004338 | 87,356 | 16 | 0 | 1 |
| D03 consumer replay, run 52468582497 | 57,918 | 17 | 0 | 0 |
| First wave base, run 52524294766 | 40,513 | 8 | 8 | 1 |
| First wave rubric, run 52524294766 | 46,064 | 8 | 8 | 1 |
| First wave pairs/rank, run 52524294766 | 85,163 | 13 | 13 | 1 |
| Later wave base, run 52534037656 | 40,513 | 8 | 8 | 1 |
| Later wave pairs/rank, run 52534037656 | 85,982 | 13 | 13 | 1 |
| Later wave rubric, run 52534037656 | 44,878 | 7 | 7 | 1 |
| **Total** | **685,994** | **105** | **57** | **7** |

All nine ZIP hashes and sizes match the supplied original manifest/provider
records. All 105 member payloads match their ZIP sizes and have independently
recorded SHA-256 values. There were no duplicate names, directories, encrypted
entries or nonregular entry types in these supplied ZIPs. Each archive has fewer
than 256 members and fits the size bounds. Passing these applicable bounds does
not overcome the executable-release scope mismatch.

Reproduction:

```sh
PYTHONDONTWRITEBYTECODE=1 \
  /workspace/scratch/d0fb80ffd22f/models_lang/.venv/bin/python -B \
  /workspace/scratch/d0fb80ffd22f/agent-reports/audit_qs06_native_profile.py
```

The script verifies every copied source blob first and refuses to overwrite a
different existing report. Its output is an audit, not a replacement evaluator,
archive publisher or release-profile admission receipt.

## Reuse now and remaining ownership

**Private owner preservation is unblocked.** The existing six-original Library
packet can be versioned with the three separately identified archives from
run 52534037656. `qs06-private-archive-addendum-52534037656.json` provides their
actual artifact IDs, source/run/attempt, sizes, hashes and member counts. It
binds the prior manifest, preserves the first failed wave unchanged and leaves
future evaluation outputs empty until they actually exist. Neither failed wave
is reclassified as successful. This audit prepared the addendum but performed
no Library upload or other remote write.

For current original archives, retain the models_lang preservation manifest,
original bytes, provider metadata and member digests. The received byte-bound
read/digest primitives and explicit non-authorizing result conventions are
reusable. There is no need to introduce a platform-binary release contract into
the dependency-minimal qualification package for private preservation.

**Public archive receiving remains a separate, precise gate.** The existing
QS-06 handoff's pinned Hugging Face observations remain the relevant scope:
`hermes-training-artifacts` exists at
`dcc70629fe06c2f594f9ecac3fcf81c28b28d418`, but its README/rights status needs a
current exact-packet reconciliation; benchmark destinations are metadata-only
at the inspected revisions. The existing OIDC publisher is scoped to three
dataset-registry metadata files and its accepted proposal. This new binary
profile neither expands that grant nor implements a QS receipt uploader.

The integrator/archive owner must record artifact-specific rights and intended
public destination, exact allowed path set and parent revision, then use a
reviewed publisher that actually supports receipt/evidence archives. The
published immutable revision and independently verified readback bytes would
complete that storage-copy evidence. The owner's root-code licence and package
release mechanism remain separate decisions. No licence, rights or publisher
permission was inferred from public source access or generic held validation.

The received native profile can be adopted later for a genuine native executable
release once its actual required inputs exist. Its current source capability
does not close QS-06, functional/task qualification, or downstream deployment.

## Prepared artifacts

- `qs06-profile-source-manifest-598ee311.json`: exact received source/context
  identities, with original base64 fetch receipts alongside it.
- `qs06-native-profile-compatibility-598ee311.json`: machine-readable audit,
  original archive/member identities and precise non-admission status.
- `qs06-private-archive-addendum-52534037656.json`: three actual originals for
  the next private owner packet; no future analysis or publishing claim.
- `qs06-native-profile-validation.log`: the successful bounded inspection and
  the observed native-profile shape failures.

These artifacts supersede only the handoff's statement that native intake is
declaration-only: a received executable-specific byte-binding profile now
exists. Its scope does not fit the present receipt packet, so the earlier
rights/destination/publisher distinction remains accurate.
