# Historical Qwen full-text comparator

Version `1.0.0` adds one saved-response diagnostic to QS-03. It compares the
**same** historical R00–R03 Qwen margins with Jaccard relevance over full titles
and bodies, alongside the original title-only baseline. The original cohort,
reports, native conditions, proposed labels and qualification registry remain
unchanged. No checkpoint, tokenizer, weights, model execution or threshold fit
is required.

## Bound evidence and execution

The diagnostic binds the preserved native run `52557266059`, profile
`d03-wave-52557266059-v1`, and saved-wave replay `52572931483`. Exact byte lengths
and digests identify the catalog's original pilot inputs and draft reference,
saved-wave envelope, historical report, analysis manifest and evaluator identity.
The original pairs/rank archive is verified through the existing archive helper;
its raw rank rows must reproduce the saved-wave observations exactly. Historical
passed/terminal-verified declarations remain historical evidence. This analysis
does not repeat native runtime, tokenizer or weight verification.

The population is 16 families with four supplied candidates each. R00–R03 contain
256 preserved scores; they do not create 256 independent families. Reference
metadata stays `author_proposed_not_independently_adjudicated`, development-only,
with independent adjudication and holdout validity false.

The existing **Offline validation** job runs the diagnostic on public PR, main
push and manual validation events. Its producer and historical consumer checkouts
are siblings. Consumer commit `a9eed3f1590bfe5a2cfa764921a13e310c1ba869`, tree
`1ad40762b231f25a52ed107e6358770a4d950918`, evaluator digest and imported module
locations are checked before helper use. Permissions remain `contents: read`;
the existing lightweight Python environment supplies all dependencies.

The separate `historical-ranking-fulltext-v1.0.0-RUN-ATTEMPT` artifact contains
`report.json` and its byte-binding `manifest.json`, retained for 30 days. Output
directories and files are created exclusively outside the source trees. Missing,
different, incomplete or invalid native evidence holds the complete analysis,
fails the step and preserves all planned denominators with no metric payload.
Zero usable scores in such a held receipt describes admission to this diagnostic,
not a claim that the historical model returned no responses.

Each attempt records the diagnostic's observed wall and process CPU time for
input verification and comparison. CPU time excludes child processes. On Linux,
stdlib `resource` supplies the Python process's lifetime peak RSS, converted
from KiB to bytes; that high-water mark includes startup/imports. Unavailable
peak memory stays null. These observations exclude checkout/dependency setup
and remain separate from historical inference receipts. Model token usage and
monetary cost are unmeasured here and remain null.

## Fixed comparison

The original title comparator retains `_terms(" ".join(title.casefold().split()))`
and exact fractional Jaccard. Full-text Jaccard uses title plus body, casefolded
through the same existing tokenizer and stopword set. Native ordering retains
canonical float32 yes-minus-no logit strings, validated before Decimal ordering.
Margins are not probabilities. No content, score or tie is rewritten.

All systems use descending scores and frozen candidate order for exact ties.
Reports disclose tie groups and omit a unique-winner claim for a top tie. Metrics
are conditional on that ordering. The original title and native per-family
rankings, ties, rank-one success, MRR, nDCG and denominator summaries must match
the preserved report before the additive result is accepted.

The reused ranking helper supports first-positive MRR, binary nDCG@4 and
Recall@1/2/4 with multiple positives. Rank-one success asks whether the first
candidate is relevant; Recall@1 divides by the number of relevant candidates.
No-match families retain separate completion counts and null relevance metrics.
There is no rejection/abstention threshold, retrieval-recall estimate or
conditional-cascade benefit claim.

Paired comparisons cover each native arm against both lexical baselines and
full-text against title-only lexical ranking. Each retains family-level values,
improvements, regressions, unchanged and missing pairs. The unchanged historical
helper supplies 2,000 seeded family-bootstrap replicates and descriptive 95%
intervals on complete pairs. The comparison is explicitly specified **after
collection**, unadjusted for multiplicity, and neither confirmatory nor evidence
of verified sampling independence. It cannot admit a model or prompt for tasks.

Local tests use authored toy fixtures only:

```sh
PYTHONPATH=src .venv/bin/python -B -m unittest training.tests.test_historical_ranking_fulltext -v
```

Actual historical-score evaluation runs only in GitHub Actions. An optional
`HISTORICAL_RANKING_CONSUMER` test points to the exact protected source checkout
and exercises its helper on two toy families; it never reads the real cohort.
