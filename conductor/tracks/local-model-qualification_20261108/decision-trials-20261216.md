# Decision-model trial enrollment — 16 December 2026

The requested Mammoth 27B, Elephant 9B and Nemotron 3.5 Decision 8B models are enrolled in the pinned catalogue and native decision trial queue. Existing candidate qualifications and production selections are preserved.

| Candidate | Immutable checkpoint | Publisher runtime |
| --- | --- | --- |
| `baselabs/mammoth-1` | `858aab610d4d124315ebf72d2f36c5e7341f758f` | OneJev qev with checkpoint-specific serve.patch |
| `baselabs/elephant-1` | `2e80345f1e41b2c1eaff8ae2538c0ac657210c44` | OneJev qev with checkpoint-specific serve.patch |
| `nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16` | `23d5cfcfa6df559b92b1d4be81c7d980055f829e` | Native decision pipeline (Transformers, vLLM or SGLang) |

Publisher cards, licence texts, runtime versions and context limits are linked in each catalogue record. Base Labs requires MIT AND Apache-2.0; NVIDIA declares OpenMDW-1.1. These are identified terms, not completed workload-specific licence reviews.

## Reproducible queue

```bash
python3 training/decision_models/plan_trials.py
python3 training/decision_models/plan_trials.py --model baselabs/elephant-1
python3 -m unittest training.tests.test_decision_trial_plan -v
```

The planner resolves exact catalogue revisions and produces a digest-bound plan for the existing consumer task owners. It neither downloads assets nor calls an endpoint. It rejects floating revisions, unknown or duplicated identities, chat-protocol substitution, execution enablement and an excessive comparison context limit. Inference remains in the consumer's existing harness with its own asset, runtime, rights and task admission checks.

The first text comparison is capped at 4,096 complete input tokens and further limited by the serving configuration. Retain each consumer's frozen choice, noul or score primitive and identical state, questions, criteria and held-out cases across candidates. Retain the deterministic comparator and separately qualified Liquid d1/Joey/Bison baselines. The queue records task owners in repository-standards, standards_check, rcagent, Iatonoesis and hermes-training without duplicating their datasets, outcome definitions or runners.

## Invocation and interpretation

- Use native System One decisions. Ordinary causal chat generation does not preserve the decision readout or attention contract.
- Keep Base Labs' hosted latest aliases separate from local checkpoint revisions. A hosted response does not prove a pinned local SHA.
- Use NVIDIA's state_sees_own_question layout initially. Its throughput layout changes predictions and requires a separate condition. SGLang /v1/decisions has a different schema and cannot be substituted as a URL for a System One body.
- Review exact runtime code, serving patches and assets before enabling custom code. Check hardware capacity before inference.
- Preserve complete option probabilities, failures and abstention. Measure calibration, Brier/log loss, critical errors and risk/coverage on independent cases; confidence is not validated probability of correctness.
- Record latency, peak memory, hardware, precision and runtime. Publisher weight sizes alone are about 54.71 GB for Mammoth, 18.82 GB for Elephant and 17 GB for Nemotron BF16, before inference overhead.

NVFP4 is a separate optional future condition requiring compatible hardware and independent accuracy evidence; it is not substituted for the BF16 reference.

## Acceptance status

Source verification, queue enrollment and the shared native contract are implemented and received. [Free-public policy PR #21](https://github.com/edithatogo/models_lang/pull/21) merged at `564cf1a2cdca6b088361303ac1c873d61fe68dbd`; its [receiving decision workflow](https://github.com/edithatogo/models_lang/actions/runs/49812979237) passed, including 14 planner/policy tests, 24 native-contract tests and strict package typing. This supersedes the earlier interrupted local-validation status.

The separate [pinned historical experiment](evidence/pinned-native-canaries-20261216/summary.json) records three Elephant native responses from four dispatches, then a quota halt. Nemotron preparation produced zero native responses; Mammoth's inventory does not establish downloading or loading. These observations are not consumer qualification or a matched comparison cohort. Hardware qualification for a new run, held-out performance and consumer promotion remain open.

### 17 December 2026 — complete prospective preparation

The [free-native preparation command](../../../docs/free-public-decision-runners.md#prepare-a-separate-experiment-offline) exports all three existing frozen canaries and a separate 12-request ledger with zero dispatches. Its readiness report binds the inputs, reports current quota and capacity as unknown, and separates historical evidence from future requests. A valid report remains `deferred`, `unqualified` and non-authorizing. The free-public US$0 policy is unchanged. This implements C4 preparation only; live execution and C5–C7 qualification remain open.

### 17 December 2026 — prevent duplicate and post-error live dispatch

Recorder 0.1.1 reserves an exclusive output file before any callback and keeps
an incomplete marker after interruption. A failed or invalid live call halts
later dispatch while retaining every planned row; replay remains exhaustive.
These corrections address two independently reproduced issues that could waste
a free allocation. Existing frozen inputs, archived evidence and consumer
qualification gates are unchanged. Future live execution must use the reviewed
recorder revision and still satisfy the free-public admission requirements.
