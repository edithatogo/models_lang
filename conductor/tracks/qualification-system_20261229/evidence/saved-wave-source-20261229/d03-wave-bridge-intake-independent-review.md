# Independent review: D03 bridge intake integration delta

Reviewer: `/root/runtime_reconciliation`. Bridge author: `/root/science_reconciliation`.

## Outcome and scope

**No unresolved substantive finding in the assigned integration delta.** This is an independent review of the bridge author's four frozen files, following the root agent's earlier review of the original bridge. The reviewer authored the separate intake interface and did not author or edit the bridge implementation. This record therefore addresses bridge integration independently; it does not represent an independent review of the reviewer's own intake implementation. That interface has a separate consumer-author compatibility review.

The source remains preparation only. `EVALUATOR` and `consumer_evaluation.WAVE_CONSUMER` are both `None`, so the production receiving path remains disabled. The candidate evaluator script digest is not a protected receiving identity. No actual native wave was evaluated, no model ran, and no source or remote data was changed during this review.

## Identities reviewed

All four SHA256 values matched the author's freeze before and after verification:

| File | SHA256 |
|---|---|
| `training/decision_models/d03_wave_replay.py` | `fa528ff43ea80d87512aa9f3d790717b57d115606731722e26d77b1586ac616b` |
| `training/tests/test_d03_wave_replay.py` | `14298e34070f070a052ecf3ae860082be2a1d2f643420a7744c5a5356e4b86a0` |
| `.github/workflows/d03-wave-replay.yml` | `6c3db53dedb3422af9ff8424a8a761a42db354045d5d385fadc383e4cc4f2d6a` |
| `docs/d03-wave-replay.md` | `04032166a5105980aa7cb8811594662a16f0686bcbbbd47ebcfa951886d6e89d` |

Review checkout: `/workspace/scratch/d0fb80ffd22f/models_lang`. Authored implementation evidence: `agent-reports/d03-wave-bridge-intake-integration.md`.

## Findings by acceptance concern

- **Pin matching:** `receive_evaluation` requires a valid bridge evaluator pin and an exact match with the intake's repository, revision, tree, evaluator path and script digest before writing an envelope. The workflow verifies the separate evaluator checkout's commit, tree, script bytes and cleanliness before invoking the evaluator. The original collection compiler remains a different fixed revision. Neither interface accepts a runtime/environment override for receiving identities.
- **Reuse and scientific boundaries:** The helper calls the existing `consumer_evaluation.load_intake`; it adds no scorer, probability transform, ranking method, statistical procedure or model call. The receipt's `review_only` status and false admission, execution-authorisation and provenance-verification fields come from that existing receiver. The workflow and documentation retain the original 360 planned slots, failed rank diagnostic status, 0–2 Brier definition, 12 positive ranking families and four no-match controls. No generic task qualification or deployment claim is introduced.
- **Original evidence and ordering:** The helper hashes the original `consumer-wrapper.json` bytes, leaving both wrapper and raw projection untouched. Envelope and returned receipt serialization use insertion order, avoiding the earlier recursive-sorting problem. The workflow derives the separate raw projection from the wrapper and retains both in the output manifest; the wrapper remains the intake's validated report object.
- **Exclusive outputs and rejection:** The helper uses exclusive file creation for its envelope and success receipt. The output directory is resolved before being passed to the intake, so a relative CLI path is not rooted twice. A rejected report leaves the original files and its attempted intake envelope for diagnosis and writes no success receipt. Repeated receiving refuses existing output files and preserves their bytes. Original workflow preparation creates a fresh output directory before the consumer stdout file is created.
- **Hosted boundary and documentation:** The new workflow step follows evaluation and precedes the existing always-run manifest/artifact steps. Read-only repository/Actions permissions, fixed repository/main/first-attempt restrictions, and the separate frozen compiler/evaluator checkout remain present. The offline trigger includes the new intake source/schema dependencies. Documentation distinguishes saved-result evaluation from native collection, pending receiving from acceptance, and development observations from independent qualification evidence.

## Independent verification

On the explicit project environment, Python **3.12.16**:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src .venv/bin/python -B -m pytest \
  training/tests/test_d03_wave_replay.py \
  training/tests/test_d03_wave.py \
  training/tests/test_d03_saved_replay.py \
  tests/test_consumer_evaluation.py -q --tb=short
```

Observed **163 passed, 2 existing integration skips, 47 subtests passed**. The sole warning is the intentional duplicate-ZIP authored fixture. The two skips still require the separate frozen compiler/original saved evidence and were not overridden.

A separate bounded authored integration check invoked the bridge's actual `main(['receive-evaluation', '--output', relative_path])` CLI entrypoint in process with the **real** intake receiver. It used only the intake suite's clearly authored software fixture and temporary in-memory fictional pin/plan/component injections; no real observation or evaluator was executed. It verified:

1. Review-only output and all admission/authorisation flags remaining false.
2. Original wrapper and raw-projection byte preservation, including unusual whitespace.
3. Matching original wrapper SHA256 and saved-wave insertion-order digest after receipt serialization.
4. Successful re-reading of the resulting envelope by the real receiver.
5. Repeat refusal without changing any output bytes.
6. Invalid authored-wrapper rejection with no `intake-receipt.json` and preservation of the attempted envelope and original files.

The workflow YAML parsed with the already available host PyYAML, and its five embedded Python blocks passed AST parsing. PyYAML is absent from the project virtual environment; no dependency was added. Production `evaluator_pin()` still reported `consumer_evaluator_not_received` after test patches were removed, and `WAVE_CONSUMER` remained `None`.

## Remaining receiving gate

After observing the actual protected Repository Standards receiving commit and tree, bind those facts consistently in the bridge and intake and retain the exact evaluator script SHA256. Review that identity-only delta, run applicable offline/hosted checks, and receive the producer integration through normal protections. Only the hosted saved-result workflow can then produce actual evaluation/intake artifacts. A fresh native collection run also needs its own separately reviewed immutable archive profile; it cannot replace the historical failed run's identity. This review provides no native execution, model benefit, independent-label, holdout, task-qualification or deployment evidence.
