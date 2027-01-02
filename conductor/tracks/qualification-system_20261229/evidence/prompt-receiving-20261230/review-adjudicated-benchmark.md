# Independent source review: adjudicated benchmark integration

## Verdict

**No blocking finding in the reviewed construction, binding, preservation or CLI changes for the exact supplied version.** The adjudicated manifest matches the requested SHA-256 `ddeb1a47b85a35b6286c264976bbb89294b4205c6f10c4630affeb3774d0f813`. It remains blocked for exactly four qualification conditions and authorizes no execution or deployment.

This review is independent of the Actions-only annotation-agreement reporter review. It neither assesses annotation correctness nor computes agreement or model performance.

## Reviewed source identities

Paths below are relative to `/workspace/scratch/68392748755f/models_lang`.

| File | SHA-256 |
| --- | --- |
| `catalog/datasets/maintenance-prompt-qualification-20261230/build_dataset.py` | `9c216979394b35131dfb87c7f679c502360f86a2dc638fb31fa4fadf824668ae` |
| `catalog/datasets/maintenance-prompt-qualification-20261230/adjudication-v1.1.0.md` | `df5ec1d2154202c1fe4abe149d015b39919a74b7ef4690cbfa514c47d78e2549` |
| `catalog/datasets/maintenance-prompt-qualification-20261230/blind-bundle-freeze.json` | `7cb217300ba46fb8bc07ed75cf957d64925fded03993a3ea0e01ca3537d5164d` |
| `tests/test_maintenance_prompt_dataset.py` | `bd64e6e25806253eafc141e774cedabd0b94f238cc57a7276f6f0cdb3bf079db` |
| `tools/check.py` | `0b4977bab2511b37f665797d5600536ed67de62c14d99f36ed3d0dbfa60225bd` |

## Binding and coverage

The builder checks all frozen authored source digests before construction, checks that rebuilding the authored dataset yields its exact stored bytes, and verifies the external blind-freeze file against the named digest in `input-freeze.json`. The local envelope is not misrepresented as its own digest.

All three annotation files match the builder's hardcoded byte pins. Read-only identifier checks confirmed that each file has exactly the frozen issue IDs, ranking-family IDs and candidate IDs. These checks compared inventories only; no annotation-value summaries or agreement metrics were produced.

The builder binds annotation declarations to the frozen input/rubric digests and verifies distinct rater identities plus a separate adjudicator. All 88 generated adjudication records bind the full case, definition and final reference to the retained adjudication file. The existing dataset contract verifies those bindings and referenced evidence bytes. The supplied construction test rejects a changed reference without matching adjudication evidence.

The documentation accurately describes these as declared independent AI contexts and explicitly denies authenticated independence or human reference validation. Applicability and completeness remain auxiliary tasks with explicit incompatibility warnings for the historical/P02/P03 comparisons. Original relation metadata is preserved alongside the retrieval projection.

## Preservation and remaining holds

The authored manifest retains SHA-256 `973c07a6af158062b99e7b51c47539291ed2aebbea1bec07803fb174d55fa21f`. Its original procedure retains `3b7c125e533d35a9ad8813162d169f7c2a162519c691f0c625d405b8812607c6`.

Compared the authored and adjudicated structures directly, without scoring references:

- Original source entries are unchanged and precede the appended annotation sources.
- Case order, IDs, source IDs, text, input digests, definition IDs, grouping and candidate inventories are identical.
- Partition membership and the complete experimental protocol are identical.
- The authored manifest, original procedure, input-freeze file and all source files have identical hashes before and after the checks.

Existing validation reports five blockers for the authored version and exactly the following four for the adjudicated version:

1. `primary_tolerances_incomplete`
2. `resource_budgets_incomplete`
3. `independent_sample_size_not_established`
4. `configuration_not_frozen`

Only `labels_not_independently_adjudicated` is removed. Status remains `blocked`; `independent_labels_authenticated`, `task_qualified`, `execution_authorized` and `deployment_authorized` remain false. The unchanged protocol retains zero maximum spend and no final holdout use.

## Construction and CLI verification

Ran only the designated construction test module, with offline environment flags and pytest plugin autoload disabled:

```sh
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
.venv/bin/python -B -m pytest tests/test_maintenance_prompt_dataset.py -q
```

**Result: 9 tests passed.** Both builder invocations (`--check` and `--adjudicated --check`) exited zero and reproduced their exact stored manifest hashes. Each printed a blocked construction result and `model_executed: false`.

A bounded CLI check directed adjudicated output to an existing sentinel file in a temporary directory. The command refused it with `FileExistsError`, exited nonzero and left the sentinel bytes unchanged. Thus the default exclusive-create behavior does not overwrite an existing authored or adjudicated snapshot. Check mode only reads the destination.

The `tools/check.py` additions simply validate the two manifests through the existing dataset interface. They add no model execution, scoring, spending or qualification authority. Scoped `git diff --check` was clean.

## Limits

This is a review of the exact pinned annotation payloads and construction code, not a generalized importer audit for arbitrary newly re-pinned annotation schemas. No source, benchmark, annotation, evidence, workflow or permission was edited. Only this report was saved. No native inference, saved-response scoring, label-frequency report, confusion matrix, Cohen kappa, agreement calculation or model/label quality metric was run locally. The Actions-only reporter and its actual outputs remain with the separate reviewer.

The verdict does not authenticate the independence or substantive correctness of the raters, close the four remaining qualification holds, authorize model execution, or replace full repository and hosted receiving checks.
