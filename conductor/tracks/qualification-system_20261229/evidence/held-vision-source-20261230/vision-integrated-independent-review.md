# Independent review: integrated held vision collector

Date: 30 December 2026. Reviewer: `/root/standards_privacy`, independent of source author `/root/preserve_d03`.

**Disposition: no substantive findings in the reviewed held source.** The candidate is suitable for ordinary source receiving after the parent completes its integration and hosted gates. This review grants no native execution, task qualification, deployment admission, or retrospective acceptance of earlier failed runs.

## Exact scope

| Item | Reviewed identity |
|---|---|
| Repository | `edithatogo/models_lang` |
| Commit | `b0bbc631a0226e30495fd6661a3bf5fa9e0365f5` |
| Tree | `94b85bf6a7c6498d2301cd68bdcd3fce6c42f4d6` |
| Base | `8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2` |
| Source author branch | `work/paired-vision-source-20261230` |
| Worktree | `/workspace/scratch/b7eff86470da/paired-vision` |
| Changed paths | 18; all inspected and independently rehashed |
| Collector bindings | 29; all independently matched to the actual files |
| Vision source plan SHA-256 | `08a41bcf42e4f5d10fb6f6f6b0b582550a674fa9b30c508f2bfb0d1397102748` |
| Vision condition SHA-256 | `4eec5f1ef0cff813c832aaffc5f97b41a65d8f302c28c99843a55176ae6546e2` |

The reviewed manifest is [models-lang-held-vision-integrated-review-manifest-20261230.json](sandbox:/workspace/scratch/b7eff86470da/evidence/models-lang-held-vision-integrated-review-manifest-20261230.json), SHA-256 `cfaec4e12bed4e1edd47fec9582574797f5ab558e88060453a5560c282bf702c`. The independent verification record includes every changed-file hash, all collector bindings, all upstream source hashes and all eight PNG hashes: [vision-independent-verification.json](sandbox:/workspace/scratch/b7eff86470da/reviews/vision-independent-verification.json), SHA-256 `993340c91edbb743b4ef302a746458b2d2f250dccca761b0dec92dd82f816a00`.

Repository status was clean before and after review. I made no repository edits, commits, remote mutations, model downloads, model loads, native model requests, or workflow dispatches. The additional C++ check described below compiled only a standalone arithmetic function in a temporary directory.

## Independent verification performed

The focused offline suite covered every `training/tests/test_paired_decoder*.py` module and `test_liquid_cpu_isolation.py`. It passed **308 tests and 773 subtests in 83.00 seconds**, with no skips or failures. This includes the shared text, sampled, vision admission, durable ledger, supervised worker, failure preservation and diagnostic cases, plus actual owned inert loopback fixtures. All model responses and resource values used by the inert vision tests are explicitly authored fixtures.

Command:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /workspace/scratch/b7eff86470da/models_lang/.venv/bin/python -m pytest -q -p no:cacheprovider training/tests/test_paired_decoder*.py training/tests/test_liquid_cpu_isolation.py
```

The [focused stdout](sandbox:/workspace/scratch/b7eff86470da/reviews/vision-independent-focused.stdout) has SHA-256 `b06bbcd2409f580483484d9b405b6d607defc850a6c6b03f57a96af461cef726`; stderr is empty. `tools/check.py --source-only --base-ref 8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2` and `git diff --check` also passed. The source guard confirms preservation of existing archived evidence and qualification history. An initial invocation used a nonexistent `tools/source_guards.py` path and failed before running a guard; the documented `tools/check.py --source-only` command above was then used successfully.

I independently checked the author's retained complete-gate log against its manifest hash. It records 930 passed tests, 7 skips, 1,474 passed subtests, 2 warnings and strict mypy success for 8 package modules. I did not rerun that entire gate or count its results as my own execution. The exact log is [vision-integrated-controller-offline.log](sandbox:/workspace/scratch/b7eff86470da/evidence/vision-integrated-controller-offline.log), SHA-256 `d3386df712ced55bf69b61b02fb65379b1a6491508643ae412f297842bbac3ed`. Earlier disk-full logs remain preserved and are not passing results.

The reproducible independent source/fixture verification is [verify_vision_independent.py](sandbox:/workspace/scratch/b7eff86470da/reviews/verify_vision_independent.py), SHA-256 `48827c29c4f121fba662a8404e7f48326d8480008d96ae49a36f441c4c624e9a`.

## Shared text, sampled and diagnostic preservation

The shared text collector retains its original four-step journal, properties validator, completion counting and no-op post-collection/post-cleanup behavior through default methods. The vision subclass adds its fifth route and its own witnesses through the new hooks. The worker still requires its owned listener, exact executable, four-CPU affinity, readiness, terminal resource acknowledgment and owned cleanup. A failed vision image witness changes the current record to failed while preserving its received response bytes.

The shared response scorer now accepts an explicit full prompt count. Text callers pass the length of their existing witnessed token sequence. The stopping, truncation, cache, output count, duration, draft count and exact JSON reference checks remain shared. I found no removed text acceptance predicate in the diff. The runtime/device identity extraction retains the original common checks and leaves text-specific asset and rights checks in its caller.

The pre-existing text `NATIVE_GREEDY_ENABLED = True` literal is unchanged from the base. This review does not claim that every repository execution switch is false. The **new vision collector and the held sampled collector are disabled**. The sampled condition changes only `sampled_source_plan_sha256`, with its controller's corresponding condition digest updated. Its 128 pairs, 256 slots, settings, budgets, unsupported DSpark slots and null activation remain unchanged. Historical activation cannot satisfy the newly bound source digest; the updated regression makes this explicit.

Both `liquid_cpu_isolation.py` and its tests are byte-identical to independently reviewed diagnostic commit `412543fcdc8e366d30bf4174d73d120287e16104`. Their SHA-256 values are respectively `88cd2f96ed9a6dbea6ae1c383baadd00b18771bee8791845b005f26346762932` and `50f6dc0a921169cf0410ff6046beefc3a62b25a8a7c7db03331dc0a44f00e7c8`. The bounded diagnostic reads occur after the existing multi-task retirement rejection is determined. They add no RSS acceptance, cleanup exception, retry or rejection relaxation. The prior independent review remains [retired-task-diagnostics-root-review.md](sandbox:/workspace/scratch/b7eff86470da/reviews/retired-task-diagnostics-root-review.md).

## Pinned runtime, count and encoder evidence

I independently rehashed all **13 cited upstream source files** at llama.cpp revision `08c00f2becc85024ef5cb4d705e402bf9a65b0a0` and matched their Git blob identities. Twelve files came from the author's preserved connector responses under `evidence/llama-08c00f2-reference`. The missing `tools/mtmd/mtmd-impl.h` was read independently through the official GitHub connector at that exact revision; its blob is `23c0b8820c72f5e0b48773a30ea02383c910d626`. Its exact local copy is [vision-upstream-mtmd-impl.h](sandbox:/workspace/scratch/b7eff86470da/reviews/vision-upstream-mtmd-impl.h), SHA-256 `9f6f771a46d771fc6770726d61741ba67e548f39532bd4d1f0e27f71ce9dfe77`.

The source checks support the following behavior:

- The template route creates a fresh 32-character alphanumeric media marker. The process marker can be pinned through `LLAMA_MEDIA_MARKER`. Replacing exactly one request marker in the rendered prompt is consistent with the pinned structured completion interface. The collector retains the original response bytes and records the normalization separately.
- `/chat/completions/input_tokens` performs multimodal placeholder tokenization. This yields a full image/text count without encoder execution. The collector rejects counts beyond the 2,048 context minus the 128 output allowance, and subsequently requires `tokens_evaluated` to equal that full count. Text-only token IDs remain a diagnostic witness; they are not used to infer image tokens.
- The source emits the three required encoder lines in order: batch encoding, copied image dimensions and post-compute embedding dimensions. The embedding-shape log follows the graph-success check. The collector requires these lines in the bounded log suffix after the captured pre-completion boundary and rejects missing, duplicate, reordered, inconsistent or explicitly failed encoding.
- The pinned argument implementation supports debug verbosity 5, disabled colors, disabled global prefixes and disabled timestamps. Metadata-only memory estimation suppresses its logs, so it does not supply a second projector witness. Normalization is RGB uint8 divided by 255, then channel mean subtraction and standard-deviation division. The LFM3 path uses the selected resize algorithm with no padding.

The image size calculation matches the pinned LFM3-to-Qwen3 call chain. That path uses one frame, temporal factor one and `std::nearbyint`. I compiled the **exact isolated upstream size function** with minimal type declarations and compared it with the Python function on nine vectors. All matched under the local default `FE_TONEAREST` rounding mode. The vectors include five half-tie/adjacent cases, the actual fixture dimensions under each relevant image-token cap, and a downscaling case. This is an arithmetic source check, with no model or llama.cpp runtime execution.

The preserved projector metadata has patch size 16, merge size 2, bicubic resizing, pixel bounds 65,536 and 16,777,216, and no optional input-pixel cap. Under the fixed runtime cap, the 192 × 112 fixtures predict **352 × 224 processed dimensions and 77 image tokens**. These remain source-derived expectations. A later native condition must observe the actual dimensions and successful embedding output; the source does not claim pixel-tensor replay.

Primary upstream references are the pinned [server request/count implementation](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-context.cpp), [multimodal request processing](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-common.cpp), [image geometry](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/mtmd/mtmd-image.cpp), [metadata/token limits](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/mtmd/mtmd-model.cpp) and [encoder output](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/mtmd/mtmd-subcontext.cpp). The verification JSON records exact local bytes and hashes for these and the remaining cited headers/logging sources.

## Actual fixture and reference inspection

I decoded/rehashed the frozen fixture bytes, verified the supplied PNG previews were identical, and visually inspected all eight. Both fixture and reference manifests remain byte-identical to the base.

| Contrast group | First image: visible answer | Second image: visible answer |
|---|---|---|
| Table lookup | `table_a`: row B is 7 | `table_b`: row B is 4 |
| Bar chart | `chart_a`: A is tallest | `chart_b`: C is tallest |
| Spatial relation | `spatial_a`: circle immediately left of square | `spatial_b`: triangle immediately left of square |
| Document header | `header_a`: QP-17, edition 3 | `header_b`: QP-42, edition 5 |

The visible contents agree with the exact authored JSON keys, values and types. The prompt is unchanged within each contrast pair; each pair changes the image and required answer. Expected answers are not inserted into the model request. Eight distinct PNGs and four underlying groups are preserved across two decoder methods and two repetitions, yielding **32 pairs and 64 ordered arm slots**.

This establishes fixture/reference consistency. The labels remain authored development references. The repeated slots and contrast summaries do not create independent samples, a held-out benchmark, independent adjudication, or evidence that a model actually used the pixels. **Independent task qualifications produced by this review: zero.**

## Source admission, rights, budgets and failure accounting

The new vision module literal is false, its condition execution flag is false, and `received_activation` is null. Plan observations are empty. The previously received load-only receipt is bound to its original bytes, run `52557389537`, source `35af8227bc62824fd2170e3965dbfaaa98e7fe7c`, three completed load observations and zero image-encoding/inference attempts. That receipt supplies load readiness only.

A future activation must preserve the condition, identify the received disabled commit/tree and exact helper hashes, retain the source/fixture review bytes, and permit only the two specified module literal edits. This is a local source/receipt consistency check; actual reviewer independence and GitHub receiving still require the parent's receiving process. The workflow additionally requires an explicit first-attempt manual dispatch from received main on the fixed public standard runner. PR/push paths run offline guards only.

The four vision assets and their individual licence bytes remain bound to the existing frozen acquisition policy and intended-use declaration. The source's purpose remains personal, noncommercial, synthetic development; it provides no broader rights grant. Exact assets, binary/archive attestation, reader source/wheels, fresh decoder metadata, projected metadata and rights receipts must be verified before collection. Synthetic PNGs contain simple table/chart/shape/header content; this review found no personal data in those fixtures.

The 4-CPU, zero-spend, minimum 12-GiB headroom, 4-GiB free disk, maximum observed 8-GiB RSS and minimum observed 2-GiB headroom conditions remain in place. Each arm allows 45 seconds for readiness, 90 for the task, 10 for cleanup and 2 for rest. Sixty-four arms total 9,408 phase seconds; preparation reserves 1,800 seconds and terminal work 300 within a 12,000-second condition, leaving 492 seconds of overhead. This calculation does not guarantee completion.

The canonical held plan is 740,340 bytes, below the 1-MiB per-JSON limit. Before a new arm, the controller checks the remaining time and export reserves. Diagnostic and JSON exports retain their finite 16-MiB and 32-MiB totals. A finite-bound stop preserves unattempted slots; it does not shrink the denominator. A started arm without terminal evidence remains unknown. A failed, timed-out, cancelled or unknown arm halts later attempts. The receiving binder replays original transaction bodies and requires matching source, manifest, image, terminal-resource, cleanup and rest evidence before producing observed portable receipts.

## Receiving limits

The review supports receiving the exact held source above. Subsequent integration must preserve/recompute its source bindings and run the applicable gates. Changed shared helpers have new source identities; earlier source-bound receipts are not evidence for the new bytes. New vision activation and any hosted result require their own explicit receiving steps.

No performance improvement, native image success, complete 64-slot execution, task qualification, paid-route permission or deployment readiness is established here. Historical failures, original D03 evidence and the existing resource rejection remain unchanged.
