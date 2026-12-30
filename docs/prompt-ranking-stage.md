# Bounded Qwen prompt ranking development stage

Status: **implemented candidate; execution held**. Condition
`maintenance-prompt-ranking-stage-cpu-v1` is a separate QS-03 research
comparison. It uses no Liquid decision or eligibility gate and changes no
operational gate, admission, duplicate threshold or issue mutation authority.

## Frozen question and inputs

Does the registered R02 instruction improve ordering by equivalent requested
outcome and scope compared with R00 and a full-text lexical baseline?

The immutable maintenance pilot supplies **eight development ranking families**,
each with four competing candidates. The first issue presentation is the query,
matching the already frozen ranking-case definition. Related paraphrases remain
in their original family. No calibration/holdout inputs, reference labels,
model scores or prompt-dependent filters select pairs.

Source input SHA-256:
`b8706e06d9f573cf60af30e1c20428888cc63440993e72ca051467dc22a4b9e9`.
The independently declared AI-adjudicated v1.1.0 manifest is separately bound at
`ddeb1a47b85a35b6286c264976bbb89294b4205c6f10c4630affeb3774d0f813`.
Only matching development ranking references are read by evaluation, and query,
candidate order/text and source-family identities must match. Relevance is the
existing binary definition `same_outcome_same_scope`; related, parent/child and
other relations are not relabeled as equivalent.

| Arm | Registered P08 condition | Exact plan SHA-256 |
| --- | --- | --- |
| `r00` | R00: existing maintenance relevance instruction | `d34f9a5a807d5e47217cbcad3bfeea61403a64e852590b5776fecac782f81636` |
| `r02` | R02: same maintenance outcome/scope, distinguishing broader coordinating work and narrower subtasks | `6a994c9ebba5a94305034e9799e76a690f6d67b620fe3f7a026c76cc66ac5796` |

Each arm has 32 fixed pairs: **64 planned native forwards** in total. The
registry's validated P08 body format and instructions are rendered with the
existing native title/body serializer. Pair hashes match between arms; only
the instruction changes. No Liquid API envelope is needed to define ranking
inputs. The model's pinned native prefix/suffix and scoring tokens remain under
the existing Qwen renderer.

The consumer candidate is presently
`61739374c9e1ff8c5493fb5f4c3e940d99a755e8`, tree
`9ac7e1a36d879abbcfadfaf0abfc1ad584210d43`. This is an exact candidate pin, not a
protected receiving receipt. Execution remains false pending receiving and
independent review.

## Native implementation and resource bounds

The new controller calls the existing `d03_wave.rankings` implementation without
modifying it. That code owns model/tokenizer loading, verified assets, exact
runtime versions, untruncated three-segment tokenization, forward passes and
native final-position scoring. It uses `Qwen/Qwen3-Reranker-0.6B` revision
`e61197ed45024b0ed8a2d74b80b4d909f1255473`, CPU float32, and the existing frozen
Python 3.12.16 wheel lock. No new dependency or unverified runtime is introduced.

The score is the native float32 **yes-logit minus no-logit**. Exact emitted
numeric strings, both logits and the float32 difference are preserved in the
receipt. Before accepting a record, this stage requires all three strings to
match the native producer's canonical `repr(float32.item())` representation
and to represent float32 values exactly. Noncanonical or overprecision strings
are rejected without rewriting the original evidence or changing the historical
verifier. They are ordering scores, with no conversion to probabilities or
classification confidence. Tokenization receipts retain the complete prompt
and token-vector digests. Receiving requires the exact seven-field native
token record, positive integer prefix/body/suffix counts summing to the bounded
input count, the complete-prompt digest and a 64-character hexadecimal encoding
digest. It does not rerun tokenization or reconstruct token vectors. Original
installation report bytes, asset receipts, source/plan hashes and supervision
are retained alongside successful and failed records. Before an arm contributes
scores, its hashed artifact inventory must include `receipt.json`, `plan.json`,
`supervision.json`, `tokenization.json`, `install-report.json` and `assets.json`;
additional hashed diagnostic files are permitted.

There are two explicit `ranking-stage-r00/R02` worker reservations, at most two
workers concurrently. The supervisor dispatches only
`training.prompt_ranking_stage` for these names. Its existing 6 GiB memory,
zero swap, three-CPU quota, three model threads, private network, read-only
assets and process-containment checks apply unchanged. Load, per-forward and
aggregate scoring limits remain 120, 60 and 480 seconds; the existing 660-second
worker allowance includes cleanup. Inputs above 2,048 complete tokens refuse
without truncation. Installation is bounded at 240 seconds using the existing
hash-locked wheels, and asset acquisition at 180 seconds. The 22-minute job
ceiling includes those distinct preparation stages and artifact upload; it does
not extend any native worker deadline.

The workflow is public, manual/default false, exact repository/main-only and
attempt one. It has no schedule, retry or paid fallback. It is separate from
routine maintenance. The reviewed Liquid stage source/statistics/plan hashes
and historical D03 conditions remain unchanged.

## Prespecified evaluation

The deterministic baseline is token-set Jaccard over **both title and body**,
casefolded through the existing lexical tokenizer and stopword set. Scores use
exact fractions. All candidate titles are identical, so this avoids a
degenerate title-only comparator.

All systems sort descending by score and preserve frozen candidate order on
exact ties. Tie groups and a non-unique top result are reported explicitly.
There is no arbitrary unique-winner claim. Qwen comparisons use exact decimal
representations of the emitted native float32 score strings.

For pools containing at least one adjudicated equivalent, report reciprocal
rank of the **first** relevant candidate, Recall@1/2/4 and binary-gain nDCG@4.
The implementation supports multiple positives; nDCG's ideal ordering includes
all relevant candidates, and Recall@k divides by their count. These are fixed
candidate-pool measures. Candidate retrieval recall is unavailable.

No-match pools remain a separate control denominator with completion and
ranking details. Their MRR/nDCG/Recall values are not treated as perfect scores.
No abstention threshold is fitted or imported; therefore this experiment cannot
claim a no-match rejection rate or authorize a duplicate suggestion.

Successful terminal supervision, model/runtime/asset bindings, source/plan
identity, timing, tokenization and native logits are required before an arm
contributes scores. Missing artifacts retain 32 missing candidate observations;
unverified or terminally failed arms retain 32 invalid observations. Original
partial evidence remains available. A pool with any missing candidate score
has unavailable quality measures. Reports retain observed-only means, the
frozen protocol's all-planned failure-as-zero means, and bounded full-cohort
intervals for unknown quality. These different estimands remain named.

Preselected paired comparisons are R00 versus lexical, R02 versus lexical, and
R02 versus R00. The existing paired family bootstrap provides descriptive 95%
percentile intervals (2,000 replicates; seed 20261229), complete-pair counts,
missing bounds and improvements/regressions. The resampling unit is the source
pool/family. Eight development pools cannot establish general model selection;
the intervals are not simultaneous or backed by verified sampling independence.
AI-agent adjudication is not human-validated task truth.

Actual token, call latency, process CPU and memory observations are reported
when available. Monetary billing is unknown; the permitted spending ceiling is
zero. Standalone ranking gains would not by themselves demonstrate benefit for
the operational conditional cascade. No calibration, holdout, classification,
policy change or model admission is performed.

## Receiving and activation

Bind the protected-received consumer revision/tree in the module, all three
workflow checkouts and this record. Reproduce both plan hashes, obtain separate
software/runtime and statistical review, receive the producer source through
protected main/CI, then enable and manually dispatch this exact condition under
the user's existing permission. Preserve original native artifacts and the
paired report before seven-day retention expiry. Installation failures also
retain a separate original install report when one exists.

Offline checks use authored toy fixtures and input construction only:

```sh
PYTHONPATH=src .venv/bin/python -B -m unittest \
  training.tests.test_prompt_ranking_stage \
  training.tests.test_liquid_cpu_isolation -v
```

The workflow additionally checks the exact consumer compiler. Real model
execution, real lexical baseline scoring and empirical evaluation occur only
in the separately gated Actions jobs. All operational/task admission, write,
merge, policy, promotion and duplicate-suggestion authority stays false.
