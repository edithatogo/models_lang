# Independent review: discover every catalogued consumer intake

**Disposition: accepted for source receiving. No unresolved substantive finding.**

Reviewer: `/root/consumer_d03`. Author/integrator: `/root`. Review scope is only
`tools/check.py` and `tests/test_offline_checks.py` in
`native-receiving-candidate`, based on received commit
`35af8227bc62824fd2170e3965dbfaaa98e7fe7c`. This review does not independently
admit or score the native observations in the accompanying evidence files.

## Exact source

| Path | SHA-256 |
|---|---|
| `tools/check.py` | `9808043ac5666a160ca2a436796f696c884cab1c28f16e084cd0dbf91001c284` |
| `tests/test_offline_checks.py` | `7459ac9152cd7c48a44d48384fbc18541e79b47ebad86177ddc0702db56d618e` |

The previous gate named only two fixed intake envelopes. The new gate discovers
every top-level `catalog/evaluations/*.json` in deterministic sorted order and
passes each to the existing `models_lang_decisions.consumer_evaluation` CLI
with `--summary`. Both original intake filenames remain mandatory. A missing
original stops before any validation subprocess. A failing new intake returns
its nonzero status immediately, before later dataset, pytest or typing checks.

The source guard, archived-evidence/history checks, `--source-only` behavior,
offline environment variables, package validation, dashboard check, both frozen
dataset validators, complete test discovery and strict typing are unchanged.
The change adds no scorer, model process, metric conversion, qualification
promotion or execution authority. Existing intake semantics continue to decide
whether saved consumer reports satisfy their versioned contract.

## Independent verification

The reviewer read the complete harness, its exact diff from 35af, the new
regressions and the author's retained red/green results. Four authored cases
failed against the previous gate: a newly catalogued intake was skipped, each
mandatory original could disappear, and an invalid new intake did not fail the
gate. Those same conditions now pass. The tests substitute a subprocess result
for this orchestration check; they do not call the consumer evaluator on real
saved responses or weaken the actual CLI.

Independently executed:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=src:. \
  /workspace/scratch/d0fb80ffd22f/models_lang/.venv/bin/python -B -m pytest \
  -q --tb=short -p no:cacheprovider tests/test_offline_checks.py
```

Result: **10 tests passed in 0.20 seconds**, exit 0, on CPython 3.12.16.
Both reviewed hashes remained unchanged before and after execution.
`git diff --check HEAD -- tools/check.py tests/test_offline_checks.py` passed.
The original independent log is `all-intakes-gate-independent-tests.log`,
SHA-256 `463ab729dff946035d45a5caf93b242c8a04f169983b028d6a4cae429efca324`.

The complete current offline suite, hosted source checks, exact receiving tree
and post-merge checks remain the integrator's receiving gates. Original artifact
byte verification and the scientific interpretation of the newly saved replay
reports require their separate evidence review. No remote write, model run,
actual saved-response scoring or author-source edit was performed by this
reviewer.
