# Saved D03 wave replay

The [saved-wave bridge](../training/decision_models/d03_wave_replay.py) verifies
original execution archives and exports the versioned input for Repository
Standards `issue_prompt_panel_evaluation.evaluate_wave`. It does not score a
task, acquire weights, call a model, grant qualification or deploy a model.
The [hosted workflow](../.github/workflows/d03-wave-replay.yml) performs the
consumer's actual saved-result evaluation separately from native collection.

## Immutable profiles and receiving

The initial `d03-wave-52524294766-v1` profile preserves the original three
GitHub artifacts from producer commit `8d3661f98bd821644538a2691ce97b222ee51e01`:

| Archive | Artifact ID | SHA256 | Bytes |
|---|---|---|---:|
| base | 18146685573 | `a610fd9b0b38fbb7eba8cf9995d64741b29ccf7e3b12bd5fa41d17bd482d5baa` | 40,513 |
| rubric | 18145439739 | `72ef32605c52dbb907678612a4ca4f140256629bad6e0a76e2e5a9680453e5e5` | 46,064 |
| pairs and rank | 18146308153 | `d2ff5f2670334e066e4abc26ab83441243c3a5609420a724047801610c949b8d` | 85,163 |

The separate `d03-wave-52534037656-v1` profile preserves the next original
attempt at received producer `13bf4bf3c01f5048d6af091e31e5ce62c699196a`:

| Archive | Artifact ID | SHA256 | Bytes |
|---|---|---|---:|
| base | 18151687470 | `c3ad920e81d0dcf21583db224f07fe571f2252e82c06e1140979ea3e79c720a5` | 40,513 |
| rubric | 18151587972 | `dba8635840ebd5439c5bdb04ac581b0b1cefd103a77f506f76e72474c3f86033` | 44,878 |
| pairs and rank | 18152132270 | `5a1a72e8a161050dffc247edc3b2610da2a2e86983a9a14436d82f6005fa36c5` | 85,982 |

That rerun also failed overall. The base and paired Liquid workers have
successful terminal evidence for 20 and 64 slots respectively. The rubric
worker retained 20 responses but no terminal-memory proof; the Qwen worker
retained 256 responses but failed its process-exit readback. All 360 planned
slots remain. Their raw `validated` row labels do not override the failed
supervision. The absent rubric producer manifest is not reconstructed.

The additional `d03-wave-52557266059-v1` profile binds the first complete
360-slot native wave at received producer
`35af8227bc62824fd2170e3965dbfaaa98e7fe7c`, attempt 1:

| Archive | Artifact ID | SHA256 | Bytes |
|---|---|---|---:|
| base | 18161565296 | `19d82ded86301f09c009179b9200cd3839dcb5589ee18ed18c609e6987c50996` | 40,550 |
| rubric | 18158479251 | `58f1a3e7ec396c1c10a08eafac5e450a7200b189283a3640ec336fe91f648d6d` | 45,998 |
| pairs and rank | 18159423644 | `bdd83b8b66384fa73f969e6c320accefbe4b458e25dcf3b08d47525d3abd7201` | 86,338 |

All four original producer manifests, terminal-memory records and cleanup
receipts are present. The pairs archive includes the original rank manifest;
the earlier failed profiles keep their original inventories. The retained
[artifact identities and original ZIPs](../conductor/tracks/qualification-system_20261229/evidence/native-d03-52557266059/)
allow independent byte verification. This native success does not itself
establish category, ranking or task benefit. Its subsequent Actions replay
[52572931483](https://github.com/edithatogo/models_lang/actions/runs/52572931483)
completed on received main. The additive
[prompt receiving record](../conductor/tracks/qualification-system_20261229/prompt-receiving-20261230.md)
preserves its original report and review-only intake. It reports development
ranking benefit without independent task qualification or conditional-cascade
improvement.

The frozen collection compiler remains Repository Standards
`6df7e32428b66b90773524cce719e18b259fc566`, tree
`9bf588fd22b11fb0c480c93a3a52dee3ea57f8b4`. Its four ordered plan hashes are
checked using the existing producer. The separate consumer evaluator is pinned
to protected receiving commit `a9eed3f1590bfe5a2cfa764921a13e310c1ba869`, tree
`1ad40762b231f25a52ed107e6358770a4d950918`, and evaluator script SHA256
`7d3846430ab3050c64ce6bce7e937b8a94d6f5d4932714ef601eb5a44deca040`.
`EVALUATOR`, the existing intake's `WAVE_CONSUMER` and its schema bind that
same identity. Each new profile's evaluation requires its own hosted run. A missing
future evaluator pin preserves an `analysis-held.json` receipt; the workflow
never uses a floating branch. A missing or different intake pin stops receiving
without writing an intake success receipt.

A fresh native rerun requires a new explicit `PROFILES` entry after observing
its actual source revision, attempt, artifact IDs, lengths, digests and member
inventory. Append the profile through ordinary review. Preserve the earlier
profile and its failed execution. The bridge does not choose the newest run or
substitute a later archive for an earlier one.

## Evidence and denominators

ZIP identity and inventory are checked before members are read, with bounded
file and total expansion. The bridge copies original archive/member bytes,
checks original producer manifests where present, and binds the receipt's
source, condition, model/runtime, ordered plan, request, response and token
observations. Successful parts also pass the existing `d03_wave.received`
interface and terminal-exit, cleanup and resource checks. The original token
and weight-byte observations are retained; replay does not download weights
or claim to have independently retokenized them.

Every exported envelope has all **360 planned slots**: 20 base decisions,
20 rubric decisions, 64 paired Liquid decisions and 256 Qwen forwards. Missing
archives and invalid evidence retain these slots. A failed part can preserve
rows originally marked `validated` and their raw responses or logits, but its
`execution_verified` is false and the consumer must count every slot as failed
for admitted comparisons. A score's presence does not establish success.

The original rank supervisor in run `52524294766` failed. Its 256 scores remain
diagnostic, and its absent final producer manifest is not fabricated. The
matched `decision_receipt_sha256` still binds it to the original paired Liquid
worker. A successful rerun will supply separate original evidence.

Neither failed run supersedes the other. Select the explicit profile to obtain
its own original observations, missingness and failure accounting. They are not
pooled to manufacture a complete run or an independent replicate.

The consumer owns labels, probability normalization, policy simulation, metrics,
uncertainty and comparison. Its Brier score remains 0–2. Repeated prompt arms
do not create independent source families. The 12 proposed positive ranking
families and four no-relevant controls remain separate eligible denominators
within the complete 16-family population. Neither this bridge nor its output
adjudicates the development labels or establishes retrieval recall.

Resources preserve their original nested observations: per-call elapsed times,
aggregate inference clocks, hardware, sampled process-tree RSS, cgroup peak,
runtime/install identities and supervision. Missing measurements stay null or
absent. The bridge does not invent per-case peaks from a shared worker maximum.

## Use and outputs

Offline source checks use authored fixtures only:

```sh
PYTHONPATH=src python -B -m unittest training.tests.test_d03_wave_replay -v
```

Dispatch **D03 saved wave replay** on public `main`, first attempt, with an
allowlisted profile. This workflow has read-only repository/Actions permissions.
It downloads only the profile's fixed public evidence artifacts; the analysis
job runs no inference and does not change the native collection conditions.
Actual saved-result evaluation runs in GitHub Actions, through the separately
pinned consumer interface.

The retained artifact contains original archives and members, `saved-wave.json`,
`import-receipt.json`, the untouched consumer stdout wrapper, its raw evaluation
projection, evaluator identity, `consumer-evaluation-intake.json`,
`intake-receipt.json`, and a manifest binding all retained files.
Unavailable/expired artifacts have a download receipt and an explicit missing
denominator; they are never replaced by synthetic results. Bounded invalid
archives are retained under an `-unverified.zip` name without extracting them.

After the hosted consumer finishes, `receive-evaluation --output DIRECTORY`
calls the existing `consumer_evaluation.load_intake` using its distinct
`repository-standards-d03-prompt-wave-v1` profile. The intake envelope hashes
the original `consumer-wrapper.json` bytes; it does not rewrite that file or
the raw evaluation projection. The returned intake receipt preserves nested
request/option order. A rejected consumer report retains its original outputs
and envelope, and produces no intake success receipt. Existing output files
are never silently replaced.

The output remains review-only development evidence, separate from the
historical 14-case D03 report. Qualification, independent labels, holdout
validity and deployment approval require their separate acceptance evidence.
