# Liquid D03 producer execution candidate — 29 December 2026

QS-03: a separate, fixed authored synthetic diagnostic; not a task-quality qualification.

## Frozen provenance

Consumer repository-standards revision `f295b29315cc1763f73ed2d7b05212f6ed9cc52d`,
tree `c2d14012c43e011ab0019106e34a53124f8a9396`, with the original contract
0.2.0 at `195c374eb6cdc585dcfae538a4bd41f3bc308fe8`. The received archive
SHA-256 is `a4cc3af4f182f4f903e9d50fb96c36e6472fb73848b7d61e47f301f8847f8c73`.

Reconstruct the five exact preflight files from those source pins, verify the
collection, protocol and order-sensitive bundle bytes against their immutable
hashes, and permit only a fresh UTC preparation timestamp and the corresponding
preflight manifest binding to differ. Do not publish raw results to Git.

The condition is `liquid_d1_q4_cpu_d03_v1`. Ten requests and 111 questions are
retained; the four deterministic controls remain excluded. The historical
eight-request/100-answer condition and its resource limits remain unchanged.
Only the population and receipt capacity are adjusted. The existing user
approval is scoped to this frozen synthetic diagnostic. Neither arbitrary
input nor a paid fallback is admitted.

## Execution and receiving

The dedicated [workflow](../../../.github/workflows/liquid-d03-cpu-canary.yml)
runs frozen-input and source tests on PRs and pushes. Native execution requires
a received main revision, public standard hosted CPU runner, fresh first
manual dispatch with `execute_d03_cpu_canary=true`, enabled reviewed
condition, exact same-run preflight artifact, verified model/runtime and
complete tokenization under the existing budgets. Preserve every planned row
and observed raw response, including interruptions. Replaying partial evidence
never fills missing rows. Validate terminal exit, resource and cleanup receipts
before functional qualification.

The Qwen reranker functional run
[52462073969](https://github.com/edithatogo/repository-standards/actions/runs/52462073969)
passed its native and offline jobs on revision
`2507ec6f847e2bcc9f5dc44159b15a47c08c90c5`. Its archive SHA-256
`daf102475764a34ad29fd005c83e6683614afabe74e1929b3a69489925926f8f`
and all 14 manifest-listed members were independently checked. All three
forward passes completed with valid outputs; terminal supervision and cleanup
passed. That fixed authored functional fixture is not D03 and establishes no
ranking benefit or paired decision quality. D03 includes just one
candidate-bearing case; independent labels, additional multi-candidate cases
and held-out utility remain separate gates.

Status: candidate source; no D03 native result or task qualification inferred
from input checks, tests, or this document.
