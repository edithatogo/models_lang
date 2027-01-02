# SQuAD2 public answerability preparation

This source increment prepares a narrow binary **answerability given the
original question and paragraph** dataset under the unchanged qualification
dataset v1 contract. It does not implement extractive QA scoring. It does
not qualify a model, demonstrate calibrated abstention, establish retrieval
no-match coverage, or authorize deployment. The existing QS-03/C3/C5 criteria
and shared contracts are unchanged.

Only official metadata, publisher page source, checksum facts and licence
text were obtained while preparing this increment. **No SQuAD payload was
acquired or scored, and no model/tokenizer/native execution occurred.** The
tests use fictional QA records and inert in-memory download streams. A
future acquisition needs independent source review, ordinary protected-main
receiving and an explicit manual dispatch. This branch is not an execution
receipt or an independently labelled task qualification.

## Exact public edition and terms

The [publisher page](https://rajpurkar.github.io/SQuAD-explorer/) and
[Rajpurkar, Jia and Liang paper](https://aclanthology.org/P18-2124/) describe
crowdsourced answerable and deliberately unanswerable questions. Their
public references are external human labels; a model's agreement is not
independent ground truth. Individual annotator/adjudicator records and
blinding for this preparation are not supplied by the released QA format.

The [source lock](../catalog/datasets/squad2-answerability-20261230/source-lock.json)
pins publisher commit `eee5fdbf62f8613a7812b03419e6b29617b74fd1`, its tree,
the two original file Git blob identities and these expected bytes:

| Original file | Bytes | Expected SHA-256 |
| --- | ---: | --- |
| `train-v2.0.json` | 42,123,633 | `68dcfbb971bd3e96d5b46c7177b16c1a4e7d4bdef19fb204502738552dede002` |
| `dev-v2.0.json` | 4,370,528 | `80a5225e94905956a6446d296ca1093975c4d3b3260f1d6c8f68bc2ab77182d8` |

The SHA-256 values and byte counts are from the pinned
[TensorFlow Datasets checksum table](https://github.com/tensorflow/datasets/blob/252301af4a62f264bddf16491fd0bfe57db8140f/tensorflow_datasets/datasets/squad/checksums.tsv).
Publisher directory metadata independently supplies the Git blob identities.
Future acquisition verifies all three against the bytes it actually receives;
this increment does not claim that payload verification has happened.
The [official TFDS catalogue](https://www.tensorflow.org/datasets/catalog/squad#squadv20)
reports 130,319 training questions and 11,873 validation questions. These are
expected metadata counts, not locally observed payload counts. The official
public file called `dev` retains that upstream designation throughout this
preparation; hidden test labels are not requested.

The pinned [publisher page source](https://github.com/rajpurkar/SQuAD-explorer/blob/eee5fdbf62f8613a7812b03419e6b29617b74fd1/views/index.pug)
declares the dataset **CC BY-SA 4.0**. The public preparation now carries two
explicitly labelled deterministic derivatives instead of complete web-page
wrappers:

| Public derivative | Unchanged original span | Retained content |
| --- | --- | --- |
| [CC legal-code fragment](../catalog/datasets/squad2-answerability-20261230/source/CC-BY-SA-4.0-legalcode.html) | Original lines 172–404; zero-based bytes `[13647, 40797)` | Complete title, introductory disclaimers, sections 1–8, closing CC0/trademark/not-party notice and language links |
| [Publisher statement excerpt](../catalog/datasets/squad2-answerability-20261230/source/publisher-dataset-licence.txt) | Original lines 145–155; zero-based bytes `[5587, 6149)` | Exact dataset licence statement and explicit train/dev v2.0 download links |

Each file consists only of a declared UTF-8 label prefix followed by its exact
original byte span. No legal text is rewritten, and no suffix is added. The
source lock separately records the current derivative size/SHA-256/Git blob,
original whole-page identity and URL, source span, body hash and prefix length.
The CC closing notice after the original `Legalcode End` marker is retained.
The [publisher-code MIT notice](../catalog/datasets/squad2-answerability-20261230/source/publisher-code-LICENSE)
and TFDS checksum table remain byte-identical. For the original CC HTML,
`publisher_blob_compared` remains false: local span verification is not a new
remote publisher-blob comparison. The original publisher/TFDS comparisons remain
recorded separately from the derived local blobs.

Before replacing the public whole-page copies, their exact bytes and the original
source lock were verified against the existing private Library archive
`models-lang-squad2-source-preparation-20261230.zip`, SHA-256
`7880444c98cadc3268bb4c6c818c315481497c06f658b85d1491dd3633fd39f0`.
The unchanged original CC HTML is 44,855 bytes, SHA-256
`d48546c6161cd2698445d184a859363a2436a6a3bcda655564730e3861e74a9e`;
the publisher page source is 8,905 bytes, SHA-256
`f576095c38cb63a7d110442bdd17bc6877f46a51a96af6d8f06ec09d20ccd886`.
Original immutable upstream URLs/revisions and these original hashes remain in
the source lock. Private retention and historical Git originals are preserved;
the derivatives are not represented as original whole-page bytes.

This minimizes unnecessary public navigation/footer contacts in future prepared
bundles. The original [PR94 privacy failure](https://github.com/edithatogo/models_lang/actions/runs/52803959756/job/163448313541)
remains failed and privately retained in `models-lang-pr94-hosted-773a1b2-20261231.zip`,
SHA-256 `f1f06641dcb9b8a87701e571a63cd9013fa729c14e9ba6bcd77a9a520c46b8dc`.
No contact exemption, scanner-policy change or retrospective pass is introduced.
The numeric `original_split_counts` values remain unchanged and require their
separate exact-source review; this source edit does not admit that finding.

SQuAD 2.0 attribution to Pranav Rajpurkar, Robin Jia and Percy Liang, source
links, original terms and the description of this derived selection/grouping
must accompany the bundle. The data and derived selection/lineage retain
CC BY-SA 4.0 attribution and share-alike terms. The repository's MIT licence
for copied publisher source does not substitute for dataset rights. Receiving
review must still confirm the intended use and retained attribution/terms.

## Original references and conservative groups

The helper keeps both original payloads byte-identical and rejects changed
sizes, SHA-256 or Git blob identities. Parsing rejects duplicate JSON keys,
non-boolean `is_impossible`, duplicate question IDs, absent answerable
references, answers on impossible questions and mismatched answer or
plausible-answer spans. It never repairs offsets or fills missing labels.
It preserves context whitespace and Unicode; the
[official builder's release notes](https://github.com/tensorflow/datasets/blob/252301af4a62f264bddf16491fd0bfe57db8140f/tensorflow_datasets/datasets/squad/squad_dataset_builder.py)
record why stripping context whitespace can misalign original spans.

For selected cases, the v1 reference has just `answerability`, mapped from
the original boolean: false becomes `answerable`, true becomes `unanswerable`.
The entire original QA object remains in metadata, including every answer,
plausible answer, text, character offset and original question ID. The input
contains the original paragraph and question. Article title/index, paragraph
index, QA index and context digest bind the case to its original location.
The separate lineage inventory maps **all original questions**, including
unselected and quarantined ones, to their original articles and paragraphs.

Partition planning is deterministic and does not read labels or answers:

1. Normalize article titles with Unicode NFKC, case folding, underscore-to-space
   conversion and word normalization. Matching normalized titles form one
   component even across upstream splits.
2. Join components that contain identical normalized paragraph word sequences.
   This also joins transitively related articles with different titles.
3. Quarantine every component containing both original train and dev cases.
   Keep those originals and their complete question lineage, but select none
   of their cases for a proposed partition.
4. Assign train-only components to calibration when a fixed, domain-separated
   group digest is divisible by four, and to development otherwise. Assign
   dev-only components to prospective holdout. No original dev case moves
   into development or calibration.
5. Order eligible groups and question IDs by separate fixed SHA-256 domains.
   Select at most eight groups per partition and two cases per group in the
   hosted workflow: **at most 48 cases**. Selection does not balance classes
   using reference labels or retry after a validation failure.

The local preparation API bounds those options to 1–64 groups and 1–8 cases
per group, at most 1,536 selected cases within the existing 2,000-case contract
ceiling. The manifest and lineage inventory each have a 16 MiB ceiling. These are preparation limits, not
sample-size or power claims. Small or missing eligible partitions remain
visible and blocked; no synthetic substitute cases are inserted. If every
component is quarantined, preparation fails because there are no valid cases.

All three existing group fields bind the same conservative article component.
The core validator still rejects cross-partition exact/near-duplicate selected
inputs; failure is retained, without resampling to obtain a passing split.
This establishes disjointness only for the **observed title/normalized-exact
context relationships**. It does not eliminate unrecognized article aliases,
near duplicates, broader related sources, topics or benchmark/pretraining
contamination. The full-source near-duplicate audit remains explicitly false.

The `holdout` contract key denotes a prospective preparation partition from
the public upstream development file. It is not a claim that those public
examples are unexposed, newly independent or already suitable as a final test.
No partition is scored. `final_holdout_used` remains false and the sample-size
claim remains `development_only` with zero established holdout groups.

## Future hosted acquisition and retained evidence

The [manual workflow](../.github/workflows/squad2-answerability-preparation.yml)
defaults `acquire` to false. Pull requests run only inert offline tests.
The acquisition job additionally requires the exact public repository name
and ID, `refs/heads/main`, manual dispatch, explicit true input, first attempt
and a standard GitHub-hosted Ubuntu 24.04 runner. The helper repeats those
checks, requires a clean checkout, and matches its actual Git HEAD to both
`GITHUB_SHA` and `GITHUB_WORKFLOW_SHA`. Existing protected-main receiving is
the source-review boundary; a candidate branch cannot pass those checks.
Actions are pinned, credentials are not persisted and permissions are read-only.

After independent review and receiving, the fixed workflow command is:

```sh
PYTHONPATH=src python -B tools/prepare_squad2_answerability.py \
  --acquire --source-dir "$RUNNER_TEMP/squad2-evidence/originals" \
  --output "$RUNNER_TEMP/squad2-evidence/prepared" \
  --groups-per-partition 8 --cases-per-group 2
```

There are exactly two fixed immutable URLs, no redirects, no retry and no
model/tokenizer/wheel dependencies. Downloads are streamed with exact
byte-count ceilings, 30-second socket timeouts and a checked 180-second
acquisition deadline. A blocked read can last until its socket timeout before
the deadline failure is reported. The workflow limits the preparation process
to 480 seconds and the job to ten minutes, with maximum spend US$0 on the
existing public-runner policy. No paid fallback is present.

Successful source files and any failed `.partial` file are retained. An
acquisition failure writes a failure receipt and propagates the error;
preparation failures also propagate. The workflow's `always()` steps bind and
upload all available originals, partial files, stdout/stderr, execution receipt
and prepared files for seven days. Missing completion receipts are observable,
not reconstructed. A 64-file/128-MiB retained-evidence check reports excess as
failure while preserving the available originals for review. It does not
truncate original payloads to make the limit pass.

A successful preparation contains the v1 dataset manifest, exact original
payloads, unchanged legal terms in the labelled derivative, source metadata,
authored adjudication procedure, source
lock, full question lineage and a deterministic preparation receipt binding
every prepared file. The completion receipt is written last. A manifest
without that receipt is incomplete preparation. Keep the original workflow
artifact/log and run/source identities when receiving the result; the
seven-day Actions artifact is not a permanent evidence archive.

## Scientific holds and the future schema gap

The unchanged validator reports `blocked`. The authored procedure and empty
adjudication list deliberately avoid inventing independent per-case records.
Minimum acceptable performance, resource budgets, final scoring/abstention
rules, independent sample size, uncertainty and a frozen configuration are
not supplied. Article-alias/near-duplicate review, public benchmark exposure,
independent reference authentication, rights scope and transfer to the
consumer's intended task all remain unresolved. No receipt changes those
holds or any current programme status.

Extractive multi-reference evaluation needs a separately reviewed contract
that can represent alternative answer texts, their original spans, explicit
unanswerability and the scorer's normalization/aggregation semantics. V1's
flat string references do not express that structure. Serializing an answer
array into a string or selecting one answer would hide that gap. This
preparation does neither: it retains the originals as metadata and implements
only the approved binary answerability mapping. No future schema, upstream
scorer, threshold, model baseline or task acceptance is implemented here.

Offline verification uses the existing gate and requires no payload:

```sh
PYTHONPATH=src python -B -m pytest -q tests/test_squad2_answerability.py
python -B tools/check.py --base-ref 8970a154b99a5c8242c01d0346a13830d230220d
```
