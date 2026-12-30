# Public reference datasets and the first source-bound preparation

The manual [PAWS public source preparation workflow](../.github/workflows/paws-wiki-preparation.yml)
acquires only the two locked original archives, prepares 64 training cases and
retains the original bytes, execution identity and preparation manifest in a
seven-day artifact. Run it on received `main`, attempt 1, with `acquire=true`.
Its offline job uses inert fixtures; no model is downloaded or scored. A
successful acquisition still needs artifact receiving and durable preservation,
and does not establish independent labels or task qualification. The local
acquisition attempt returned HTTP 403; no successful hosted acquisition is
claimed by the source implementation.

Public reference labels can reduce dependence on newly authored examples.
They do not automatically establish applicability to a consumer task,
independent adjudication, contamination freedom or deployment acceptance.
This assessment was checked against the primary sources on 30 December 2026.
It does not change the existing QS-03/C3/C5 acceptance criteria.

## Candidate assessment

| Dataset and primary sources | Useful task and available references | Rights and independence boundary | Decision |
| --- | --- | --- | --- |
| [PAWS-Wiki](https://github.com/google-research-datasets/paws/tree/02b29f3af1143620d1b7f352247e65c0bdd2ec18), [paper](https://aclanthology.org/N19-1131/) | Paraphrase/non-paraphrase pair classification; published labels grounded in human judgements; original sentence mappings connect swap and back-translation derivatives. | Publisher dataset terms permit use; retain the original licence. Final-pair construction includes recombination. No individual rating records or Wikipedia article identifiers are provided in the released mapping format. Public benchmark pretraining exposure is unresolved. | Implement exact-byte train-only intake first. Preserve references and lineage; no task qualification or D03 duplicate-label substitution. |
| [SQuAD 2.0](https://rajpurkar.github.io/SQuAD-explorer/), [paper](https://aclanthology.org/P18-2124/) | Extractive question answering and abstention on unanswerable questions; source articles and contexts support document grouping. | Dataset CC BY-SA 4.0; retain attribution and adaptation terms. Crowdsourced references predate this evaluation, but source relationships, public benchmark exposure and the intended extraction task still need review. Official hidden test labels are not publicly released. | Strong next candidate for a narrowly defined extraction/abstention consumer; use original article lineage and the upstream scorer, with a frozen protocol. |
| [CLINC150](https://github.com/clinc/oos-eval), [licence](https://github.com/clinc/oos-eval/blob/master/LICENSE) | Intent classification with explicit out-of-scope examples. The publisher describes crowdsourced paraphrases of seed phrases and scenario-based requests. | CC BY 3.0. Intent labels are external references, but shared seed/contributor lineage is not established by the simple released text-label pairs. A random resplit cannot establish independent source groups. | Useful selective-prediction candidate after lineage, scope and contamination review; no data imported in this increment. |
| [NLBSE 2023 issue classification](https://github.com/nlbse2023/issue-report-classification) | Direct maintenance relevance: issue labels for bug, feature, question and documentation; synonyms are mapped and multilabel issues removed. | The repository exposes AGPL-3.0, which does not itself settle the rights of every extracted issue text. Repository-assigned labels and excluded multilabel cases are not an independent semantic adjudication. Original random partitions need repository/family/related-issue review. | Retain as a domain candidate. Obtain exact data-rights evidence and independent reference review before intake or task claims. |
| [NLBSE code comments](https://github.com/nlbse2025/code-comment-classification), [competition](https://nlbse2025.github.io/tools/) | Documentation classification with sentence, class and project lineage; published reference categories and existing conventional baselines. | Verify the exact dataset edition, upstream project licences and annotation protocol. Sentences from a shared class/project must not be treated as independent examples across partitions. | Useful domain-specific alternative; preserve source/project linkage and review the annotation evidence before importing. |
| [SciFact](https://github.com/allenai/scifact), [primary terms](https://github.com/allenai/scifact/blob/master/LICENSE.md), [publisher Hub card](https://huggingface.co/datasets/allenai/scifact) | Scientific claim/evidence retrieval and entailment with expert references and document identities. | Primary terms distinguish CC BY 4.0 claim/evidence annotations and ODC-By 1.0 corpus material; the Hub card still states CC BY-NC 2.0. Pin and reconcile the exact source edition and terms before acquisition. This is research information processing, not clinical validation. | A retrieval candidate after edition-specific rights reconciliation; no dataset or medical-task admission in this increment. |

The PAWS scope is deliberately narrow. A paraphrase label is not automatically
the same as a duplicate maintenance outcome. Pair classification also does not
measure retrieval recall, rank a genuine candidate pool or supply no-match
retrieval cases. Those require a separate task-owned dataset and protocol.

## Implemented acquisition and preparation

[The source lock](../catalog/datasets/paws-wiki-development-20261230/source-lock.json)
records the publisher commit, original dataset licence and exact expected
archive sizes/hashes from the pinned [TensorFlow Datasets checksum file](https://github.com/tensorflow/datasets/blob/252301af4a62f264bddf16491fd0bfe57db8140f/tensorflow_datasets/datasets/paws_wiki/checksums.tsv).
The lock is expected provenance, not evidence that acquisition has happened.

The dependency-free [preparer](../tools/prepare_paws_wiki.py) fetches only two
fixed public archives when explicitly given `--acquire`. It rejects changed
sizes or digests, reads bounded regular tar members without extracting their
paths, verifies the original split counts and labels, joins mapping rows by
their original IDs and resolves back-translation links to source swap IDs.
It reuses the existing v1 validator and immutable freeze implementation.

For standard public Linux GitHub Actions, use Python 3.12 and a ten-minute job
limit. No package installation, weights, accelerator or paid runner is needed:

```sh
PYTHONPATH=src python tools/prepare_paws_wiki.py \
  --acquire \
  --archive-dir "$RUNNER_TEMP/paws-originals" \
  --output "$RUNNER_TEMP/paws-prepared" \
  --limit 64
```

Upload both directories with the original runner log and source commit/tree
identity. The two downloads total 10,607,269 expected bytes; each connection
has a 60-second timeout and an exact read bound. Existing output/acquisition
directories are refused. Preserve any failed partial directory and use a new
path for a separately identified retry.

For already acquired original bytes, omit `--acquire` and pass their directory.
The same exact digest verification still applies. The preparation contains:

- Both original archives, preserving every original train/dev/test member.
- The original publisher licence and the exact source lock.
- A v1 manifest with at most the requested 2,000 train cases, selected by a
  stable hash of IDs without using labels or predictions; the default is 64.
- A deterministic receipt with original split counts, source-ID overlap,
  normalized exact source-text overlap and explicit unresolved audit flags.
- The [reference/adjudication procedure](../catalog/datasets/paws-wiki-development-20261230/adjudication.md).

Only selected original **train** cases become development cases. Calibration
and holdout remain empty. Original dev/test names are preserved in the
archives, not relabelled as a locally independent holdout. Source mappings
can reveal repeated source sentences; they cannot establish article-level
independence. The full-source near-duplicate audit remains incomplete.
The existing bounded manifest duplicate screen runs on the selected cases.

All cases retain one conservative source group. The manifest records external
published label origin in each case; its v1 `authored` adjudication state
means upstream-authored references, with no invented independent rating
records. Validation must remain `blocked`; `task_qualified`,
`deployment_authorized` and model execution remain false.

## Executed verification and remaining scientific work

The local tests use fictional software sentences and tiny inert archives.
They verify hashing, byte preservation, exact mapping joins, original labels,
deterministic selection, source overlap reporting, schema compatibility and
failure handling. These are engineering tests. The actual Google Storage
download returned HTTP 403 in the preparation workspace; no successful
original-data acquisition is inferred from the pinned checksum file.
An actual Actions acquisition and independent artifact review remain required.

After receipt, investigate original article identifiers or another dataset
with adequate source lineage, independently review label meanings and
disagreements, and specify a consumer claim. Prespecify group-level sample
size, missingness/abstention treatment, critical-error tolerances, budgets and
paired uncertainty before a final model configuration and holdout are frozen.
Optimisation belongs to development/calibration only. The existing D03
0.95 threshold and all original negative results remain unchanged.

No observation or development subset in this increment yields a task-qualified
selection profile. The next qualification decision still needs independently
acceptable labels, the intended consumer task, actual matched native execution
and the existing evidence receiving process.
