# Draft: exact DFlash2 sampled text condition

29 December 2026. **Design preparation only: no sampled execution, source
activation, workflow change or qualification admission.** This document proposes
the missing complete settings for one condition in the existing frozen extension
plan. It does not amend that plan or replace the current greedy work. Its
settings choices and evidence requirements still need independent review.
Implementation and activation remain separately tracked; this document is
neither an execution condition nor a receiving receipt.

## Scope and fixed denominator

The [frozen extension protocol](../../../training/decision_models/paired_decoder_extensions/protocol.json)
specifies temperature `0.7`, top-p `0.95`, top-k `50`, repeat penalty `1`,
context 2,048, output limit 128, batch size one and eight repetitions of the eight
authored text fixtures. The [existing planner and descriptive summarizer](../../../training/decision_models/freeze_paired_decoder_extensions.py)
remain the owners of scheduling and sampled outcome aggregation.

| Condition | Planned pairs | Planned arm slots | Present sampled evidence |
| --- | ---: | ---: | --- |
| Text DFlash2 | 64 | 128 | None; source-supported path, native behavior unverified |
| Text DSpark | 64 | 128 | None; exact frozen probabilistic path classified unsupported |
| Entire sampled text plan | 128 | 256 | No sampled completion observations |

The [received DSpark compatibility review](evidence/native-compatibility-20261229/README.md)
binds the observed effective `has_markov_context=false` to the pinned source.
It preserves all 64 DSpark pairs / 128 arm slots. Raw GGUF field presence is
unknown; a missing field and an explicit false value are not distinguished by
the retained tokenizer manifest. An unsupported accelerated condition does not
create baseline executions or authorize a substitute verification algorithm.
The separate vision heads remain unverified; their 32 greedy and 128 sampled
pairs remain outside this proposed text condition. The complete extension plan
still contains 288 pairs / 576 arm slots.

Local read-only recomputation at received models_lang source
`1ee2f67deb6798800cc19b01cc382649e2216b90` produced these bindings:

| Input | Exact SHA-256 |
| --- | --- |
| Extension protocol, raw file bytes | `a798a909ab6d7cc53d7c1aa22777b9a64912e7d026cb529597ea97728f253bbc` |
| Extension planner, raw file bytes | `977167b550826a668d8be5317c5646cba0532c59f7ade48f4cd597b64884a15c` |
| Text fixtures, raw file bytes | `c5dede804b2b2e6b3edc0573ed3a32de48b7e0f26bea9e879c091f123f0f722f` |
| Text references, raw file bytes | `53507f2605eadbfb22fadbe66f4763ba2298da15682d8e4cab9594992db63d4e` |
| Complete sampled-text plan, existing planner's canonical JSON digest | `a415ee947b39375a9bb8a28083c55bbded37ecb5c8415d48c124ad572a388c18` |

These are preparation checks, not model observations. The frozen protocol's
disabled execution and admission fields remain unchanged.

## Exact runtime and upstream source facts

The only runtime considered here is llama.cpp revision
`08c00f2becc85024ef5cb4d705e402bf9a65b0a0`, the existing `b13358` release
binary whose observed version is `1.1.1-dev`. Its server SHA-256 is
`742960b859e995b141a47d3f6e41112aaad3077f3ed9f7708a99741e16e56f0f`.
Reuse the exact target and DFlash2 revision, file, size and SHA bindings in the
[existing adapter](../../../training/decision_models/paired_decoder_llama_adapter.py)
and [received three-profile load receipt](evidence/native-load-20261229/run-52479507213/README.md).
That receipt observed readiness, matching prompts and tokenization, with zero
inference. The subsequent greedy responses are evidence of that other sampling
condition, not observations of the proposed sampled path.

The following source files were read at this exact revision through the GitHub
connector. The links are primary sources; the blob identities bind their bytes.

| Source | Git blob |
| --- | --- |
| [common/arg.cpp](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/arg.cpp) | `84c413878fa306855e5e4dcc774c18443322bb5d` |
| [common/common.h](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/common.h) | `84b507d8d7e4c71c74e80492b8c1f35058dc61d9` |
| [common/speculative.cpp](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/speculative.cpp) | `6c3536279086c754786af717a98d83a2ce1ca1ff` |
| [common/sampling.cpp](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/sampling.cpp) | `078bfd984f424573199841633a7fb419ea5d5591` |
| [src/llama-sampler.cpp](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-sampler.cpp) | `d8cd441a55838e9b5b53ecf23a0f2be901787504` |
| [tools/server/server-schema.h](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-schema.h) | `542136a97534367d599681537ac2451d98011df2` |
| [tools/server/server-schema.cpp](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-schema.cpp) | `e111e983de6f86e8d1053b0d8b7d132828b559f4` |
| [tools/server/server-context.cpp](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-context.cpp) | `5fddbbf48eae3efc10135ff545a0d01578a783d7` |
| [tools/server/server-task.cpp](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-task.cpp) | `34963a62c4486bfe26040a7c30c758dc0ba87bfd` |
| [tools/server/server-common.cpp](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-common.cpp) | `70af684ced49af59ddf39b7c6afeafbc0585d9db` |

### DFlash2 drafting and verification

The [CLI parser](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/arg.cpp#L4324-L4338)
sets the draft's probabilistic flag only for
`--spec-draft-sampling probabilistic`. This is a process argument, not an
invented request field: per-request speculative adjustments are compiled out
in [the request schema](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-schema.cpp#L196-L230).

[DFlash2](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/speculative.cpp#L1672-L1831)
uses its selector lattice, with backend draft sampling explicitly disabled in
its initializer. With the probabilistic flag and a distribution-output pointer,
it samples selector candidates at the target temperature and supplies a draft
distribution `q` for each proposed token. Its selector top-k comes from the
drafter model; it is not the request's target top-k of 50. The retained tokenizer
manifest and startup log do not expose that selector's numeric top-k, so this
draft does not invent a value. The exact model bytes and source identify how it
is obtained. The target top-p/top-k filters are not copied into this selector
distribution; the verifier compares that `q` with the target's actual `p`.

The server [enables rejection for positive target temperature](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-context.cpp#L591-L598),
[clears stale distributions and passes temperature and seed to fresh drafting](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-context.cpp#L3889-L3926),
then [selects rejection when the fresh distribution is present](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-context.cpp#L4936-L4958).
The [implemented rejection routine](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/sampling.cpp#L741-L847)
uses the filtered target candidate probabilities, an acceptance ratio and a
positive-residual fallback distribution. This identifies the implemented
algorithm; reading it does not establish numerical distributional equivalence
on this quantized model or platform.

Synthetic acceptance can supersede verification. The complete process argument
and controlled environment receipt must therefore establish that the existing
synthetic acceptance options are inactive. Normal recurrent-state checkpoint
replay is a distinct internal path following a prior decision; it must not be
misreported as a fresh rejection draw. The [branch order and replay handling](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-context.cpp#L4941-L5014)
make these distinctions explicit.

## Proposed complete settings: review required

The frozen protocol fixes four target sampling numbers, but does not specify
sampler order or every inactive setting. **The choices in this section are a
proposed completion of that contract, not previously frozen or observed sampled
settings.** Both arms must use the same target settings and the pair's seed.

Propose `samplers = ["top_k", "top_p", "temperature"]`. This preserves the
relative order of these stages in the pinned default list while excluding
other transforms. The server [accepts an ordered array](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-schema.cpp#L473-L482),
and the [sampler constructor](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/sampling.cpp#L352-L428)
adds those stages in order and a seeded distribution sampler afterward. Top-p
therefore selects its nucleus after top-k and before temperature scaling. A
different order defines a different distribution and must not be accepted as
the same condition.

| Request setting group | Proposed explicit values |
| --- | --- |
| Frozen target values | `temperature: 0.7`, `top_p: 0.95`, `top_k: 50`, `repeat_penalty: 1` |
| Active order | `samplers: ["top_k", "top_p", "temperature"]` |
| Dynamic temperature | `dynatemp_range: 0`, `dynatemp_exponent: 1` |
| Other truncation transforms | `min_p: 0`, `typical_p: 1`, `top_n_sigma: -1`, `min_keep: 0` |
| XTC | `xtc_probability: 0`, `xtc_threshold: 0.1` |
| Repetition | `repeat_last_n: 64`, `presence_penalty: 0`, `frequency_penalty: 0` |
| DRY | `dry_multiplier: 0`, `dry_base: 1.75`, `dry_allowed_length: 2`, `dry_penalty_last_n: 64`, `dry_sequence_breakers: ["\n", ":", "\"", "*"]` |
| Mirostat | `mirostat: 0`, `mirostat_tau: 5`, `mirostat_eta: 0.1` |
| Adaptive sampling | `adaptive_target: -1`, `adaptive_decay: 0.9`; no adaptive sampler in the chain |
| Probability/implementation controls | `n_probs: 0`, `post_sampling_probs: false`, `backend_sampling: false` |
| Constraints and adapters | `grammar: ""`, `grammar_lazy: false`, `grammar_triggers: []`, `preserved_tokens: []`, `logit_bias: []`, `lora: []` |
| Output/stop bounds | `n_predict: 128`, `n_cmpl: 1`, `n_keep: 0`, `n_discard: 0`, `n_indent: 0`, `ignore_eos: false`, `stop: []` |
| Transport and cache | `stream: false`, `return_tokens: true`, `return_progress: false`, `cache_prompt: false`, `n_cache_reuse: 0`, `timings_per_token: false`, `response_fields: []` |
| Reasoning controls | `reasoning_format: "deepseek"`, `reasoning_budget_tokens: -1`, `reasoning_control: false` |
| Runtime time limit | `t_max_predict_ms: -1`; the independently bound parent wall-time/resource limits remain active |
| Seed | Exact integer from the frozen pair schedule, shared by that pair's two arms |

The [pinned defaults](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/common.h#L235-L309)
and [request parser](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-schema.cpp#L91-L194)
explain each sampling field. Explicit values avoid inheriting a model/server
default such as active min-p. Disabled stages' numeric values are pinned for
configuration reproducibility; they do not activate stages absent from the
ordered chain. Empty user logit bias does not remove model-defined suppression:
the [constructor adds model suppress tokens separately](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/sampling.cpp#L337-L349),
which is another reason to preserve exact target bytes. Empty `stop` also falls
back to CLI stop defaults in the [parser](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-schema.cpp#L455-L470);
the bound process configuration must contain no additional stop strings.

Reuse the existing CPU, four-thread, context, cache, template, endpoint and
process-reset settings. Keep baseline `--spec-type none`; the accelerated arm
uses `--spec-type draft-dflash2`, draft maximum 15, minimum zero, p-min zero,
and **`--spec-draft-sampling probabilistic`**. Preserve the existing exact
target/drafter paths, f16 KV settings and owned-process isolation. Do not mutate
the greedy adapter's constants to create this condition.

The existing `--reasoning off` [sets the template's thinking option](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/arg.cpp#L3771-L3839);
it does not imply an echoed `reasoning_format` of `none`. The actual greedy
responses from [run 52484516541](evidence/native-greedy-20261229/run-52484516541/README.md)
reported `reasoning_format: "deepseek"`, `chat_format: "Content-only"`,
`generation_prompt: ""` and `reasoning_in_content: false`. The proposed values
preserve that behavior. Continue to bind the original fixture request,
`/apply-template` output and `/tokenize` IDs; do not change the prompt to obtain
a preferred echo. The default reasoning-preservation warning does not by
itself show that thinking was enabled for these requests.

### Exact float32 echo projection

Sampling fields are C++ `float` members. The [numeric parser](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-schema.cpp#L622-L641)
converts the request to the member's type, and [response serialization](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-task.cpp#L95-L145)
reports those effective values. Compare each parsed JSON number against the
exact promoted binary32 value, not against the decimal request with a tolerance.

| Decimal input | IEEE-754 binary32 bits | Expected promoted value in parsed JSON |
| --- | --- | --- |
| `0.7` | `0x3f333333` | `0.699999988079071` |
| `0.95` | `0x3f733333` | `0.949999988079071` |
| `0.1` | `0x3dcccccd` | `0.10000000149011612` |
| `0.9` | `0x3f666666` | `0.8999999761581421` |

The remaining proposed float values `-1`, `0`, `1`, `1.75` and `5` are exactly
representable. These projections were checked with stdlib binary32 pack/unpack,
without running the model. The saved greedy responses already exhibit the
listed `0.95`, `0.1` and `0.9` projections; no sampled temperature echo has been
observed. Preserve original response bytes and hash them. Equivalent JSON
number spellings may parse to the same exact value; strings, booleans,
non-finite values, a missing field or a nearby different number must not pass.
Integer and Boolean fields need their own strict type checks.

Check every setting actually serialized by `task_params::to_json`, including
the exact ordered `samplers`, both `max_tokens` and `n_predict`, and derived
chat/output fields. For this runtime the exact speculative-type echoes are
`none,none` and `none,draft-dflash2`; preserve their order and duplication.
The [serializer joins the vector as stored](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/speculative.cpp#L2953-L2962).
Do not invent echoes for omitted fields such as draft sampling mode,
`return_tokens`, `n_cmpl`, cache controls or reasoning budget. Bind their
requests/process arguments and the available behavioral witnesses instead.

## Seeds, RNG streams and observations

The frozen planner derives each seed from the first four bytes of SHA-256 of
`20261223:<pair_id>`, interpreted big-endian and masked with `0x7fffffff`.
It checks collisions across the sampled schedules. DFlash2's first pair is
`sampled-text:dflash2:literal_fields:0`, seed `1789583978`, baseline first;
its last is `sampled-text:dflash2:literal_fields:7`, seed `999238817`,
accelerated first. All 64 DFlash2 seeds are distinct. Fixture direction reverses
on odd repetitions; first-arm order alternates by fixture index plus repetition.

The same pair seed does not imply identical generated tokens in the two arms:

- The [target distribution sampler](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-sampler.cpp#L1125-L1238)
  uses a per-sampler `std::mt19937`; initialization uses the explicit request
  seed. The active implementation draws a double uniform value and walks
  cumulative probabilities. It is not the inactive alternative implementation
  below the compile-time branch.
- [DFlash2](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/speculative.cpp#L1696-L1702)
  resets its seed marker per request. Its [probabilistic draft stream](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/speculative.cpp#L1759-L1819)
  uses the request seed XOR `0x85ebca6b`, double uniform draws and token-ID
  ordering of selector candidates. It does not reseed on each draft round.
- The [rejection stream](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/sampling.cpp#L442-L452)
  is another `std::mt19937`, initialized from the target chain seed XOR
  `0x9e3779b9`, with float uniform draws in the rejection routine. The server
  [constructs a new sampler for the request](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-context.cpp#L2063-L2088).

The explicit schedule avoids the runtime's random-seed sentinel and its
system-dependent fallback. Preserve fresh processes for each arm and the
existing reset witnesses. Different draws, verifier decisions and checkpoint
replay change stream advancement; exact seedwise output equality is not this
sampled protocol's endpoint. Neither fixed seeds nor XOR-separated streams
prove statistical independence. The 64 pairs are repetitions of eight authored
cases, not 64 independently sourced cases. Do not promise reproduction across
different standard libraries, binaries or hardware from a seed alone.

For each attempted arm retain the existing four-step raw HTTP journal, exact
launch/configuration, resource supervision, terminal acknowledgements and
cleanup/rest evidence. Crediting accelerated draft activity requires actual
integer `timings.draft_n > 0` and integer
`0 <= draft_n_accepted <= draft_n`; zero accepted tokens can be a real
observation. The [server counters](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/tools/server/server-common.cpp#L148-L168)
measure activity, not task quality. A baseline must have no draft counters.
Keep response completion and activity as separate fields: a completed response
with zero or unknown draft activity does not establish accelerated execution.

The pinned source, verified binary/assets, observed probabilistic argv,
positive-temperature echo and actual fresh-draft counts can support a
**source-inferred rejection-path witness**. Neither the mode echo nor the
current HTTP counters directly identifies the verifier branch. If the receiving
criteria require a direct branch trace, that evidence remains missing; do not
relabel an inference as an observed trace. No such sampled witness exists yet.

## Smallest next implementation and acceptance boundary

1. Before native sampled activation, receive and verify the narrow greedy
   lifecycle correction and satisfy the parent native prerequisites, preserving
   both historical failed native observations. Disabled source preparation can
   proceed separately. The current negative receipt is not converted to success
   by later source repair.
2. Independently review the complete settings and source interpretation above.
   Implement a disabled, exact DFlash2 sampled condition by reusing the current
   journal/worker/supervisor and extension planner. Add only the required sampled
   request/echo validation and observed receipt bridge; do not add another
   backend, scheduler or statistical engine. Tests should distinguish exact
   float32 echoes from nearby values, enforce frozen seeds/order and preserve
   incomplete denominators. Existing greedy fixtures must remain unchanged.
3. Before activation, bind the received source and full 64-pair schedule to the
   exact runtime/assets/reader/rights, fresh device inventory and bounded US$0
   hosted route. Reuse the existing resource/cleanup contract and explicitly
   account for the larger 128-arm workload; the greedy run's budget is not an
   observed sampled runtime estimate. Complete existing independent receiving
   and manual-condition requirements; this draft is not that activation.
4. Preserve all 128 DFlash2 slots, original outcomes and dispatch accounting in
   any eventual run. Keep DSpark's separate 64/128 unsupported/unexecuted
   denominator. Reuse strict JSON/reference and token/stop conventions, and
   `summarize_sampled` for completion, JSON success, reference success and
   normalized output length. Incomplete arms keep null final score fields in
   that summary; preserve any raw response that exists without overriding the
   original terminal outcome. The full length contrast remains unavailable if
   any pair is incomplete. Timing summaries must identify their completed-pair
   denominator.
5. Independently receive the original raw observations before describing native
   sampled behavior. Report draft activity and verifier evidence separately
   from descriptive output projections and task utility. The existing larger
   confirmatory design remains unscheduled and unadmitted; this 64-pair canary
   cannot establish distributional equivalence or a task-qualified deployment.

Personal-device testing remains the user's local follow-up. Hosted evidence,
this source review and the distinct vision conditions do not qualify those
devices or complete QS-04.
