# First native load-only run — failed validation, 2026-12-29

[Run 52465040043](https://github.com/edithatogo/models_lang/actions/runs/52465040043), [job 162302962886](https://github.com/edithatogo/models_lang/actions/runs/52465040043/job/162302962886), executed received source `8e97cce632df875a66a83bbdc16c18b534252f5f` on a standard public Ubuntu x64 runner. Preparation completed and the standard target loaded and answered `/health`. The collector then rejected `/props`. The overall run remains **failed**, with **zero completed load-only observations out of three planned conditions**, **zero inference attempts** and **no qualification admission**. Cleanup was confirmed and the temporary assets were removed. See the frozen [receipt](receipt.json) and [manifest](manifest.json).

## Observed scope

| Planned condition | Controller attempted | Health readiness | Completed load-only validation | Recorded outcome |
| --- | --- | --- | --- | --- |
| Standard | Yes | Yes | No | Failed at the template/slot/context check |
| DFlash2 | No | Unobserved | No | `not_attempted`; no invocation receipt |
| DSpark | No | Unobserved | No | `not_attempted`; no invocation receipt |

These denominators describe one standard launch and two unattempted conditions. A successful health response is a narrower observation than completing the load-only protocol. No `/apply-template` or `/tokenize` request was reached; `prompt_witnesses` remains empty. No completion/generation request was sent, and the original paired inference plan remained disabled.

The [plan](plan.json) retains condition `lfm3-text-load-only-public-cpu-20261229`, SHA-256 `71dc9978ba80e33bb6b320540fd43f38998fc1c1abed96652c860e3a112ab087`, the three exact model assets and the resource bounds. Preparation retained metadata observations for the [target](metadata-target.json), [DFlash2](metadata-dflash2.json) and [DSpark](metadata-dspark.json); preparing or reading a draft asset did not load that decoder. The target is `LiquidAI/LFM3-1.7B-GGUF` at revision `cd0c74c575b5c416f3011b5b4c298077f26ca8c2`, file `LFM3-1.7B-QAD-Q4_0.gguf`, whose recorded SHA-256 is `43a7d09a0e9cba91b63eb7052488b9564569bddfd65754d2e426465e572a7452`.

The [runtime receipt](runtime.json) records verified archive bytes and a passed attestation command for llama.cpp release `b13358`, revision `08c00f2becc85024ef5cb4d705e402bf9a65b0a0`. The [reader source receipt](reader-source.json) records thirteen pinned files, and the [reader wheel receipt](reader-wheels.json) records the fixed NumPy/PyYAML wheel hashes. The runtime version and server log are retained in [diagnostic excerpts](diagnostic-excerpts.json). These records establish the preparation and loaded-process observations within this run's scope; they do not establish inference fidelity or task utility.

## Exact validation failure

The [health response](standard/step-000.json) is `{"status":"ok"}`. The retained [props response](standard/step-001.json) reports one slot, context 2048 and the same target path as the [launch descriptor](standard-launch.json). The executed [collector check](https://github.com/edithatogo/models_lang/blob/8e97cce632df875a66a83bbdc16c18b534252f5f/training/decision_models/paired_decoder_load_only.py#L239-L253) compared the returned template's UTF-8 hash directly with the raw GGUF template hash. Those bytes differ:

| Template representation | UTF-8 bytes | SHA-256 |
| --- | ---: | --- |
| Raw GGUF template identity retained in metadata | 12,129 | `f45005c50cd2a97329722bf3a2dee9f16c04cdf825a589b280fb7e99e6827818` |
| Runtime `/props` template | 12,128 | `48ab0f7e16b7e5bf7751c5c1f9a011ff4b36bf1bbed0790a1cea2aec89295d3b` |

Appending exactly one LF byte to the retained `/props` template reproduces the raw GGUF hash above. This is a read-only comparison of retained evidence, not an alteration of either identity. The metadata's separate tokenizer field witness uses an encoded field representation and has a different length/hash; it must not be confused with the template string's UTF-8 identity.

The pinned runtime [chat constructor](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/chat.cpp#L1642-L1647) stores the lexer's returned source. Its [lexer](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/jinja/lexer.cpp#L45-L60) converts CRLF and CR to LF, then removes one trailing LF when the **original input** ends in LF. It preserves other whitespace. This source behavior explains the observed one-byte difference; arbitrary trimming or normalization would weaken the identity check. The original failure is retained rather than retrospectively promoted to a pass.

Source review also identified a subsequent collector assumption that this run did not reach: it expected `default_generation_settings.speculative` to be a boolean. That field is absent from the retained response. The [pinned props builder](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-context.cpp#L5690-L5727) creates fresh default task parameters and returns them under `default_generation_settings.params`; the observed nested `speculative.types` is `none`. That default value cannot independently attest an active draft decoder. The standard launch's explicit `--spec-type none` and exact asset binding are retained separately. A source correction must respect this schema without inventing evidence for the unattempted draft conditions.

## Resources, cleanup and retained gaps

The [capacity observation](capacity.json) records four CPUs in the affinity mask, 15,549,980,672 bytes effective available memory and 94,536,019,968 bytes free workspace disk at preparation. The [standard result](standard/result.json) records sampled peak process-tree RSS of 2,200,592,384 bytes, minimum observed available memory of 14,390,849,536 bytes, health readiness after approximately 0.518 seconds, child exit code 0 and `cleanup_confirmed=true`. These are bounded load-only measurements; they are neither sustained inference capacity nor throughput results. The outer receipt records `temporary_assets_removed=true` and `overall_reason=load_conditions_incomplete`.

The manifest preserves sixteen reconstructed JSON files, totalling 50,786 bytes, with their original hashes. Diagnostic excerpts distinguish complete excerpts from the truncated runtime-help excerpt. No model weight bytes or uploaded artifacts are included. The declared maximum spend is US$0; this record contains no independent billing attestation.

A later run under a reviewed collector correction must have its own source binding and receipts. It must still complete target identity, template/slot/context, prompt rendering/tokenization and cleanup checks for each planned condition. DFlash2/DSpark load readiness, positive draft activity during inference, output fidelity, speed, memory under generation and consumer task quality remain unobserved here. The failed run remains part of the evidence history.
