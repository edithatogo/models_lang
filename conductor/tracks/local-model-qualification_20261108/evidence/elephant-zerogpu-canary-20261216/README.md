# Elephant hosted native functional canary — 16 December 2026

Four free calls completed against the existing [hugging-apps/elephant-1 Space](https://huggingface.co/spaces/hugging-apps/elephant-1), using two synthetic support-ticket states and three questions per state. Each state was repeated once. The maximum of four inference calls was reached; no retry, paid fallback or new Space was used.

This is a hosted functional observation. It is not a pinned checkpoint qualification result, performance benchmark, calibration study or downstream admission record. Catalogue defaults, trial execution gates and consumer decisions are unchanged.

## Provenance and frozen inputs

The Space source revision observed before inference was `a3e3a05f626e3bc2652a68c338ff8e1a40e18c68`. Its [app.py](https://huggingface.co/spaces/hugging-apps/elephant-1/blob/a3e3a05f626e3bc2652a68c338ff8e1a40e18c68/app.py) downloads `baselabs/elephant-1` without a checkpoint revision. Every response has an empty `model` field. The executed checkpoint is therefore unknown; the catalogue's reference SHA is not an execution attestation.

[protocol.json](protocol.json) was frozen locally at 2026-12-16T12:02:21.689Z, before the first call at 12:02:45.380Z. Its SHA-256 is `fbec1c5a10fd7db208c40b907c31659cbdd21aa5f3a5cd52d3b1c938017577d6`. The preserved file includes the original two trailing LF bytes. It contains both literal input states, the exact advertised MCP arguments, call order, reference labels kept out of requests, validation tolerances and stopping rules.

[raw-calls.json](raw-calls.json) preserves every exact invocation, complete returned MCP result including rendered text, start/end timestamps, latency and exception field. [summary.json](summary.json) retains extracted native answers and structural checks. [integrity.json](integrity.json) records file digests and the local storage interruption.

## Observed results

| Call | State / repetition | End-to-end seconds | App-reported native milliseconds |
| --- | --- | ---: | ---: |
| 01 | Service outage / 1 | 22.888 | 1525 |
| 02 | Invoice query / 1 | 6.080 | 2699 |
| 03 | Service outage / 2 | 6.866 | 785 |
| 04 | Invoice query / 2 | 6.777 | 888 |

All four returned native `choice`, `noul` and ordinal `score` answers. The outage state selected service operations with probability 0.999658, interruption probability 0.999552 and expected impact score 1.999926 on levels 0–2. The invoice state selected billing with probability 0.985339, interruption probability 0.001831 and expected impact score 0.010094. Both repeated answer dictionaries and usage counters matched exactly at returned precision.

Probability bounds and sums, selected-option argmax, native noul range, ordinal labels and expected score were checked against the frozen tolerances. No tool error, truncation, quota wall or authorization wall was returned. The two constructed cases do not estimate held-out accuracy or calibration. End-to-end times include service/queue/network overhead; app-reported times are rounded service measurements, not independent hardware measurements.

## Integration observations

- Every response reports `usage.output_tokens=3`. Preserve this native runtime counter. It does not establish prose generation, and it must not be silently rewritten to satisfy a different consumer's historical zero-output-token contract.
- Choice confidence differs from selected-option probability: for the invoice state they are 0.978009 and 0.985339. Neither is established here as probability of correctness.
- The Space supports at most three questions. These requests do not reproduce the separate four-question standards_check fixture.
- Only the existing hosted Elephant service was exercised. Mammoth and Nemotron were not executed by this canary.

## Evidence recovery and validation limits

The protocol, freeze receipt and a separate eligibility observation file were written before inference. The shared temporary filesystem filled after the first call; the attempted first call receipt was empty. A rescue write then failed when the executor disconnected. Complete results were retained in session state. These Git files recover those records without rerunning inference; the recovered protocol text was independently rehashed to the recorded pre-inference digest.

The recovery uses the current-main commit `04163426f60bf1843b3e16374708b9532e171ed1` as its parent on a separate evidence branch. JavaScript checks verified JSON serialization, input/schedule equality, the frozen digest and the recorded output constraints. Repository/Python tests were not run while the executor was offline. No private inputs, credentials, account permission records, model weights or runtime source are included.
