# PAWS-Wiki reference and preparation boundary

The reference values are the publisher's original PAWS-Wiki Labeled (Final)
binary labels: `0` means different meaning and `1` means paraphrase. The
preparer copies those values; it does not ask an agent to label examples or
replace their meanings with Repository Standards' same-outcome/same-scope
definition. This is a related-language task, not a repository-maintenance
qualification dataset.

Zhang, Baldridge and He (2019), sections 3–4, describe generated sentence
pairs, human fluency/paraphrase judgements, majority aggregation and a final
recombination stage. Published labels are a useful external reference, but
the released TSVs do not contain the per-rater judgements or adjudicator
identities required by the current independent-adjudication contract. The
v1 manifest therefore retains `origin: authored` (authored by the upstream
dataset creators) and empty independent records. Per-case metadata identifies
the published source explicitly. The preparation remains blocked for task
qualification; it does not manufacture distinct annotators or blinding.

Original train, dev and test TSVs and mappings remain in their exact archives.
Only the requested number of train IDs, ordered by SHA-256 of a fixed prefix
and the original ID, become development cases. Selection does not use labels,
model responses or performance. Dev and test are not reinterpreted as local
calibration and holdout. No models or scorers run during preparation. The
bounded subset is a reproducibility and reference-intake pilot, not a power
calculation or a representative sample for a consumer claim.

Mappings follow both direct swap and back-translation tags to original swap
IDs. The receipt reports shared source-sentence IDs across original splits.
The archives do not supply original Wikipedia article identifiers. Separate
swap IDs can refer to the same article, and near-duplicate sentences and
pretraining contamination remain possible. Consequently every prepared case
uses one conservative source group; lineage IDs are retained for further
review. Zero detected source-sentence overlap would not prove document,
author or training independence. Any future split needs a reviewed original
document/related-example mapping and connected-component treatment of links.

Before task qualification, the consumer must establish scope transfer,
independent label/adjudication evidence, label-blind grouped partitioning,
contamination limitations, claim-specific sample size, resource ceilings and
error tolerances, and a frozen model/prompt/runtime/scoring configuration.
Then run matched comparisons in GitHub Actions under separately received
execution conditions. Preserve all failures, abstentions and no-match cases;
binary pair labels alone do not create a meaningful candidate-ranking or
no-match retrieval benchmark.

Sources:

- <https://aclanthology.org/N19-1131/>
- <https://github.com/google-research-datasets/paws/tree/02b29f3af1143620d1b7f352247e65c0bdd2ec18>
- <https://github.com/google-research-datasets/paws/blob/02b29f3af1143620d1b7f352247e65c0bdd2ec18/wiki_raw_and_mapping/README.md>
- The original publisher dataset terms are preserved in `source/LICENSE`.
  They apply to this imported dataset, not to the repository's root code.
