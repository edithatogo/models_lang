# Independent review: PAWS-Wiki source preparation

Date: 30 December 2026. Reviewer: `/root/standards_privacy`.

## Disposition

No unresolved substantive finding in the six reviewed paths. Acceptable as a
bounded source-preparation implementation for integration and ordinary hosted
validation. This review does not authenticate independent reference labels,
qualify a model or dataset for a consumer task, approve a deployment, or claim
that original PAWS archives were successfully acquired or executed.

I did not author or modify these six files. My separate Repository Standards
privacy work concerns another candidate and does not supply this dataset's
scientific acceptance. This is an independent agent review, not a human
annotation/adjudication record or GitHub approval.

## Source binding

- Base: `8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2`.
- Reviewed candidate: `ecc37eac0cfbf5d732771883f505b3d2a1fccf9d`.
- Reviewed tree: `1f7c6763c505f9d278ede06deefeaf26318833e7`.
- Worktree status remained clean before and after checks.
- `git diff --check` for the complete base-to-candidate diff passed.

The requested staged diff had already been committed when review began. I
therefore reviewed the full six-path commit diff against the exact base,
not an empty staged diff.

## Source, rights and implementation checks

I independently fetched the publisher's exact pinned `LICENSE`, `README.md`
and mapping README through GitHub, and then rehashed their original raw bytes.
All three match the source lock. The 320-byte local licence is byte-identical
to the pinned publisher licence. The exact TensorFlow Datasets checksum file
has the declared Git blob and the two declared URL/size/SHA-256 triples:
4,687,157 and 5,920,112 bytes, respectively. Those are expected identities,
not proof of download. The pinned upstream builder independently corroborates
the final/member layout, ordinary TSV parsing for the labelled rows and
QUOTE_NONE parsing for raw source mappings.

Primary references inspected:

- https://github.com/google-research-datasets/paws/tree/02b29f3af1143620d1b7f352247e65c0bdd2ec18
- https://github.com/google-research-datasets/paws/blob/02b29f3af1143620d1b7f352247e65c0bdd2ec18/LICENSE
- https://github.com/google-research-datasets/paws/blob/02b29f3af1143620d1b7f352247e65c0bdd2ec18/wiki_raw_and_mapping/README.md
- https://github.com/tensorflow/datasets/blob/252301af4a62f264bddf16491fd0bfe57db8140f/tensorflow_datasets/datasets/paws_wiki/checksums.tsv
- https://github.com/tensorflow/datasets/blob/252301af4a62f264bddf16491fd0bfe57db8140f/tensorflow_datasets/datasets/paws_wiki/paws_wiki_dataset_builder.py

Only PAWS-Wiki source URLs are selected. The restricted QQP reconstruction
path is not invoked. Publisher terms remain an original dataset notice and
are not presented as the root-code licence. The broad candidate table is
research triage: its other datasets are not acquired or rights-admitted by
this implementation or this review.

The preparer uses the standard library and existing dataset validation/freeze
logic. Downloads are explicit, fixed and exact-size/hash checked. Existing
output/acquisition directories are refused. Tar members are bounded and read
without filesystem extraction. Original IDs join labels and mappings; labels
must remain 0 or 1; missing/duplicate/unresolved relationships fail. The source
archives and notice are retained. Failed partial directories are documented
as requiring a separate fresh retry path. Actual acquisition and receiving
still need the original archive and runner evidence.

## Scientific and missing-outcome boundaries

The code copies published labels and keeps their original definition. It does
not turn them into Repository Standards duplicate/same-outcome labels or invent
agent annotations. Every selected case is development-only; calibration and
holdout are empty. Original dev/test archive members retain their original
names but are not admitted as local independent holdout. ID-hash selection
uses neither labels nor predictions.

All cases share one conservative source group because sentence mapping cannot
establish article-level independence. Source-ID and normalized-text overlaps
are descriptive checks; the complete source near-duplicate and pretraining
contamination audits remain open. The v1 authored-label state and empty
independent adjudication records deliberately keep qualification blocked.
This is compatible with the current validator and avoids fabricating rater
independence. Prespecified tolerances, adequate holdout groups, final model
configuration and resource ceilings also remain unfulfilled.

The proposed accuracy denominator is all planned cases. Missing, failed,
invalid and abstained responses are not counted correct. No score is computed;
no recall, ranking, no-match or end-to-end reranking claim is made. Public
reference labels alone do not establish clinical or operational validity.

## Independently executed engineering checks

Initial focused run: 19 PAWS fixture tests passed in 0.14 seconds. Combined
core-dataset and PAWS run: 56 tests passed in 0.24 seconds, no skips. The latter
contains the initial 19 tests; the counts must not be added. Command:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src \
  /workspace/scratch/b7eff86470da/models_lang/.venv/bin/python -m pytest -q \
  tests/test_dataset.py tests/test_paws_wiki.py
```

Fixtures contain invented software sentences and tiny inert archives. They
cover byte preservation, schema validation, unchanged labels, mapping/ID
integrity, conservative grouping, overlap reporting, immutable output,
deterministic label-blind selection, budget rejection and changed acquisition
bytes. These are source engineering checks, not model-quality observations.
No real-data scoring, model download or native inference was performed.

The author-reported Google Storage 403 is retained as an acquisition limitation;
I did not retry the original archives during this review. Hosted exact-byte
acquisition and independent artifact receiving remain prerequisites to calling
this a successfully acquired development dataset. Subsequent task qualification
still requires the existing scientific and consumer acceptance gates.

## Frozen file identities

| Path | Bytes | SHA-256 |
| --- | ---: | --- |
| `catalog/datasets/paws-wiki-development-20261230/adjudication.md` | 3296 | `f60765105e5e0a17b8846ea767041d48b1787ef05c3d1b114525a1b87f501fb6` |
| `catalog/datasets/paws-wiki-development-20261230/source-lock.json` | 1563 | `7b8eb8834afba8ab261d2300c9ec3187376f98909698c5fcb6486be207c4cc4d` |
| `catalog/datasets/paws-wiki-development-20261230/source/LICENSE` | 320 | `3f2d0f4e3fd88fa1bfeff353754da904c0060ec9d26c9266b8fda73ef98b8a25` |
| `docs/public-qualification-datasets.md` | 9358 | `c5cdbf1fe9ced6e12849dc0cde41a1d40e4bf536a6d0561407308570b70e7f8e` |
| `tests/test_paws_wiki.py` | 10513 | `ebb531694623d6ad9fbe81c3edb0e03cdfe489de453efc001e3e4c61a94508e2` |
| `tools/prepare_paws_wiki.py` | 13020 | `749dcb3ea874ccc4a31bb1aea44e60e7a091f1fbd6214edd64826ac91d507e2a` |
