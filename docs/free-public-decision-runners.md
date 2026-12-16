# Free public runners for the requested decision trials

**Effective 16 December 2026:** the user instructed, "Use only free public
runners." This is the current execution policy for Mammoth 27B, Elephant 9B
and Nemotron 3.5 Decision 8B. Maximum spend is **US$0**. The earlier three-job
A100 proposal is cancelled; no job was launched and no spending request remains.

## Implemented boundary

The active policy is `runner_policy` in
[catalog/decision-trials.json](../catalog/decision-trials.json). The planner
validates it before producing a trial plan. Missing policy, a positive or
ambiguous budget, a paid route, credit use, private-runner minutes, self-hosted
runners, identity rotation, or a paid fallback are rejected.

The [decision workflow](../.github/workflows/decision-trials.yml) uses the fixed
standard `ubuntu-24.04` label and checks public repository visibility before
allocating the job. Its planner then checks the GitHub-hosted runner and public
event context. It prints a small execution-context receipt, with zero inference,
to the job log. No model weights, paid service, new artifact upload or cache is
introduced. This check detects configuration drift; it is not an independent
provider billing attestation.

The policy governs this trial queue and its orchestration. The reusable native
contract, consumer source pins and frozen scientific inputs remain unchanged.
Consumer adapters continue to export bundles and score saved responses offline.
Generic local transport examples are library capabilities and are not an
authorized execution route for these three requested trials on private or
self-hosted hardware.

## Permitted routes and resource limits

| Route | Permitted work | Current limit |
| --- | --- | --- |
| Standard GitHub-hosted CPU runner in a public repository | Contract tests, frozen bundle export, preflight, saved-response evaluation and software verification | No qualified native CUDA execution for these BF16 models |
| Public Hugging Face ZeroGPU Space, anonymous caller | Bounded native synthetic canary after source, asset, capacity and free-quota checks | Defer when quota or capacity is unavailable or zero cost is unverified |

GitHub lists standard public runners as free. GPU and other larger runners are
billed even for public repositories. Standard Ubuntu runners have 16GB RAM,
14GB advertised SSD and no CUDA GPU. The pinned selected checkpoint assets are
18,839,727,524 bytes for Elephant, 16,996,500,214 for Nemotron and 54,733,725,301
for Mammoth, before runtime overhead. Their supported native runtimes require
CUDA; this implementation does not claim a free GitHub CPU inference path.

Hugging Face currently documents ZeroGPU `large` at 48GB VRAM and `xlarge` at
96GB with twice the quota cost. A 96GB allocation is a potential Mammoth route,
not a demonstrated load: actual free quota, host memory, disk, source/runtime
compatibility and model loading must also be checked. Do not substitute a
quantized model, attention layout, precision or floating checkpoint to claim a
result for one of the frozen candidates.

Only an established anonymous free route is currently allowed. Do not send
account credentials, consume prepaid credits, activate billing, launch paid
Jobs, switch identities or rotate runner/IP resources to bypass exhausted
quota. A quota reset must be established through the provider's normal
mechanism before another experiment is dispatched. No polling of GPU-decorated
endpoints merely to test availability, and no automatic retry after a quota or
uncertain-result error.

## Preserved observations and deferred execution

The original ZeroGPU ledger remains halted: three pinned Elephant responses,
followed by one quota rejection. Nemotron's asset/runtime preparation is retained
with zero completed native responses. Mammoth is prepared with zero download,
load or inference. The two temporary Spaces remain sealed. These facts are
recorded in the [pinned evidence](../conductor/tracks/local-model-qualification_20261108/evidence/pinned-native-canaries-20261216/README.md).

A future free experiment needs its own frozen protocol and external attempt
ledger. Preserve the original experiment and every failed or missing call.
Record candidate/checkpoint, actual runtime/source identities, public runner,
zero-cost evidence, quota state, all planned request identities and a concrete
deferral reason. Preflight/replay and a deferred admission report do not become
inference results or model-quality measurements. Qualification remains open.

The A100 payloads remain historical preparation for audit. Their current
[cost-control record](../conductor/tracks/local-model-qualification_20261108/evidence/pinned-native-canaries-20261216/jobs/cost-control.json)
sets maximum jobs and spend to zero. The old payload bytes and independent
review are retained without authorizing submission.

## Verification

Offline policy tests exercise paid/private/self-hosted context rejection,
quota-fallback rejection, zero-spend propagation to all three candidates, a
valid public CPU context, cancellation of the paid proposal and preservation
of the incomplete original ledger. Existing native contract tests still verify
the response semantics. No new inference is required by these checks.

## Primary sources

- [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
- [Standard GitHub-hosted runner specifications](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)
- [Hugging Face ZeroGPU, quota and GPU-size selection](https://huggingface.co/docs/hub/spaces-zerogpu)
- [Pinned checkpoint asset inventories and original preparation](../conductor/tracks/local-model-qualification_20261108/evidence/pinned-native-canaries-20261216/jobs/README.md)
