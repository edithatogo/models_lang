# Independent review: paired job-log transport receiver

Reviewer: `/root/science_reconciliation`, independent of helper author
`/root/runtime_reconciliation`. Scope: read-only review and authored transport
tests. No source edits, native model execution, original native-response
scoring, report/finalize invocation or remote mutation was performed.

## Outcome

**No unresolved substantive finding in the bounded transport-only scope.** The
reviewed helper may reconstruct the declared byte payloads in separately
verified original job logs. This conclusion grants no native, scientific,
resource, model-rights, source-receiving or deployment admission. Authentic run
and job identity and the complete intended file inventory remain separate
receiving checks.

| Reviewed file | SHA-256 |
|---|---|
| `agent-reports/paired_job_log_receive.py` | `99eaacc42266ac961fd64d9fbe9cf36333f28d6e3bea3e0c87a1f48b04dcebd6` |
| `agent-reports/test_paired_job_log_receive.py` | `49bb12bc0a94f2388a8f3a3f3977eb5e0a84bc0ca1177566cff263b45a66d4a9` |
| `agent-reports/paired-job-log-receiving.md` | `fbc0ae10da5787614240091d3e72eeb38db84a759edff94e6f0178eec066d6f0` |

The compatibility source was independently checked at
`/workspace/scratch/d0fb80ffd22f/received-main-science-f0755544`: actual HEAD is
`f07555443d26459ffb6412c210e59b44034e4f63`, and
`training/decision_models/paired_decoder_load_condition.py` has SHA-256
`7696b0f627c9eb2c8e88ab96096ac6fc6c0b38cc487ac24fd65b550f7f298c49`.
I read the original `emit_evidence` implementation to compare declaration,
chunk, summary and excerpt semantics. Compatibility with another actual
producer revision still requires checking that producer's original source.

## Findings and verification

The receiver is stdlib-only and invokes no model, network client, evaluator,
report generator or finalizer. JSON payload files are copied as opaque original
bytes rather than interpreted as scientific observations. Scientific statuses
within those files are not recomputed.

For declared full files, validation requires the exact size-derived chunk
schedule, unique complete indices, consistent declarations, canonical base64,
reconstructed original length and SHA-256. Duplicate JSON header keys,
nonfinite header constants, malformed records, incompatible types and
contradictory summary fields fail before the destination is created. Relevant
limits apply to the original log, each record, record/file counts, each full
payload, aggregate JSON/diagnostic payloads and excerpt text. Omitted payload
sizes remain bounded metadata and are never allocated as files.

Declared partial and empty exports remain partial/empty; summary flags are
retained. Exact diagnostics and UTF-8 excerpts remain distinct. A diagnostic
excerpt never becomes a purported original `.log` file, including when the
producer calls it untruncated. This is necessary because invalid UTF-8 may
already have been replaced by the exporter. Full diagnostics and complete JSON
are reported separately.

The path checks reject absolute/traversing/noncanonical names, path-case
aliases, file/directory collisions, unsupported suffixes, Windows reserved
names and ambiguous trailing-dot forms. Inputs must be bounded regular files
with consistent identity/size across reading. Destination creation is exclusive
and private; output symlinks/existing directories are refused. Reconstructed
files use exclusive writes. The original job log is preserved byte-for-byte,
with its own digest, and `reconstruction.json` is written last. A filesystem
failure after destination creation can leave partial output; the documentation
states that clearly and does not claim transactional or power-loss durability.

Every emitted receipt retains `native_qualification: false`,
`task_qualification: false`, `deployment_authorized: false`, and `admission:
none`. Transport consistency is not authenticity: it cannot detect a wholly
absent undeclared file from a self-consistent log. The documentation requires
separate review of the intended inventory, exact run/job/source/condition and
scientific/raw-receipt bindings. No stronger completeness claim is admitted by
this review.

## Independently reproduced authored tests

Command, from `/workspace/scratch/d0fb80ffd22f`:

```sh
PYTHONDONTWRITEBYTECODE=1 \
MODELS_LANG_SOURCE=/workspace/scratch/d0fb80ffd22f/received-main-science-f0755544 \
/workspace/scratch/d0fb80ffd22f/models_lang/.venv/bin/python -B -m unittest \
  discover -s agent-reports -p test_paired_job_log_receive.py -v
```

Result: **22 tests passed, zero skips**. This included actual received exporter
code used only on authored temporary JSON/diagnostic files in both export
modes. The saved output is
`agent-reports/paired-job-log-independent-tests.log`.

I additionally exercised the real CLI with four authored malformed records:
1,100-level and 2,000-level nested JSON headers, a 6,000-digit integer, and an
invalid-UTF-8 header. All four exited 2, created no destination and left their
original input bytes unchanged. Details are in
`agent-reports/paired-job-log-independent-negative-cases.json`. These fixtures
are explicitly authored validation inputs, not actual native observations.

The actual vision/greedy job logs and their native outcomes were not decoded,
modified, scored or independently validated as part of this helper review.
The receiving owner may now use these exact helper bytes for the authorized
transport step, preserving original failures and keeping scientific review
separate.
