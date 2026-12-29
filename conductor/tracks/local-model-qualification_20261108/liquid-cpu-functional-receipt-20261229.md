# Liquid CPU canary: passing functional execution

The fifth manual Liquid canary completed all eight native requests and all 100
planned answers, with successful worker exit, verified terminal-memory evidence
and confirmed owned-service cleanup. This is a passing functional execution of
the frozen synthetic workload. Task accuracy, calibration, reranker benefit and
routine service admission remain unqualified.

## Source and run binding

| Field | Verified value |
| --- | --- |
| Received repair | [models_lang #61](https://github.com/edithatogo/models_lang/pull/61) |
| Source commit | `960c5b3d8d21398532200169c6c5bc6f0944687e` |
| Received and independently reviewed tree | `9dac947dc014662563e94ed53e61848535c94cce` |
| Run | [52437603316](https://github.com/edithatogo/models_lang/actions/runs/52437603316) |
| Native job | [162212506261](https://github.com/edithatogo/models_lang/actions/runs/52437603316/job/162212506261) |
| Trigger | `workflow_dispatch`, public `main`, attempt 1 |
| Created | 29 December 2026, 1:01:04 pm Brisbane (`2026-12-29T03:01:04Z`) |
| Artifact | [18109603877](https://github.com/edithatogo/models_lang/actions/runs/52437603316/artifacts/18109603877) |
| Original ZIP | `liquid-cpu-evidence-52437603316-1.zip`, 51,188 bytes |
| ZIP content identifier | `sha256:7af9c83cf2fc2833b9fb15a6cd6219aead4afa345ee2cadd12898c922da97e85` |

All eleven original archive members and all ten manifest entries were verified.
The original ZIP is also preserved as an unchanged private saved-file checkpoint.
This document records the review; it does not modify or replace the original
receipt or its manifest. The raw evidence is not imported by this documentation
change. The separate [#60 evidence receiving failure](https://github.com/edithatogo/models_lang/pull/60)
remains recorded below.

The source repair passed 92 hosted Liquid tests in 1.919 seconds and all six
applicable checks. The native job intentionally skipped during PR validation.
The GitHub test-merge tree and received tree matched the independent review.
All four post-merge push workflows passed. No required check was bypassed.

## Actual execution and resource evidence

| Measurement | Observed | Existing bound |
| --- | ---: | ---: |
| Native requests | 8 valid / 8 attempted | 8 |
| Native answers | 100 valid / 100 planned | 100 |
| Preparation, including token measurement | 4.183 seconds | 120 seconds |
| Server start to healthy model | 1.173 seconds | Within preparation |
| Native interval | 156.946 seconds | 480 seconds |
| Longest native request | 27.875 seconds | 60 seconds |
| Supervisor interval | 161.384 seconds | 640 active seconds plus 20 cleanup seconds |
| Largest complete request input | 2,605 tokens | 8,192 tokens |
| Verified cgroup memory peak | 1,202,970,624 bytes | 6,442,450,944 bytes (6 GiB) |
| Worker cgroup swap limit | 0 bytes | 0 bytes |
| Retained kernel OOM events | 0 | None allowed |

The actual per-request inputs were `1076, 1605, 2013, 2605, 2605, 2013, 1605,
1076`, totaling 14,598. Each native usage receipt exactly matches the preceding
complete tokenizer measurement. Native output-token counts are zero under this
decision endpoint's contract. The eight response denominators remain
`11, 12, 13, 14, 14, 13, 12, 11`.

| Frozen row | Native seconds | Valid answers |
| --- | ---: | ---: |
| `candidates_0:repeat_1` | 11.870 | 11 |
| `candidates_1:repeat_1` | 17.251 | 12 |
| `candidates_2:repeat_1` | 21.633 | 13 |
| `candidates_3:repeat_1` | 27.875 | 14 |
| `candidates_3:repeat_2` | 27.738 | 14 |
| `candidates_2:repeat_2` | 21.579 | 13 |
| `candidates_1:repeat_2` | 17.184 | 12 |
| `candidates_0:repeat_2` | 11.811 | 11 |

The model/runtime assets, named template, tokenizer, actual process arguments,
mapped dependencies and native admission were verified. The received condition,
four authored cases, forward/reverse repetitions, three CPU threads, zero GPU
layers, private network, 6 GiB limit, zero swap and zero-spend ceiling are unchanged.
This run uses the already recorded use-specific approval.

The worker reached `status=completed`, `phase=worker_complete`, and exited with
status zero. Its server cleanup confirms the owned process group and listener
gone in 0.115 seconds. Its final pre-exit snapshot independently records the
verified cgroup peak and zero OOM events. The supervisor validated that snapshot
after the kernel pruned the exited worker's cgroup, using the existing reviewed
terminal-accounting rule. It then confirmed its owned service inactive and
cgroup empty or removed in 0.013 seconds, with no errors or forced kill.

The supervisor result is `passed`, its final observation stage is
`terminal_memory`, and its stop reason is null. Sampled process-tree RSS reached
1,234,427,904 bytes; this is a distinct sampled measure that can double-count
shared pages. The verified cgroup peak above is the kernel accounting result.
The original fourth run remains failed and is not retrospectively repaired.

## Exact consumer replay

The saved responses were passed through the existing consumer adapter and
conditional reranker preparation in
[repository-standards at d351a76](https://github.com/edithatogo/repository-standards/commit/d351a76c1964af2f12f6fb899951c5ebd890611e),
using Python 3.15.1 and its received `models-lang-decisions` 0.2.0 dependency
from source `195c374eb6cdc585dcfae538a4bd41f3bc308fe8`. This replay performs no
new model inference.

The existing typed adapter adds the explicit `liquid_lfm3_median` profile to
the consumer identity. The original four-field identity and its digest remain
recorded separately from that explicit five-field projection. All original
request, snapshot and policy bindings remain unchanged; raw native distributions,
emitted medians, confidence and usage are preserved.

| Consumer outcome | Observed rows |
| --- | ---: |
| Exact saved-response replay | 8 / 8 |
| Preserved validated answers | 100 |
| `maintainer_review` / `uncertain_or_sensitive_category` | 8 |
| Rerank `not_applicable` / `decision_not_duplicate` | 8 |
| Eligible or prepared rerank requests | 0 |
| Actual reranker observations | 0 |

The replay report's content identifier is
`sha256:79cbe7ab2909e3049c88fabf915751a29f3bb68019356dd507cf0a9566e0bfbe`.
Its temporary verification script is bound by
`sha256:60d7cd19992760138b5fe66eb2ab10f227707b5bd5d891f53cf9c1826fc4e37b`.
The actual outputs exercised the existing maintainer-review route. They supplied
no eligible duplicate decision and therefore no reranker call or ranking result.

This is the canary's exact eight-row replay. It is not D03's different ten-request
residual cohort. No independent label, accuracy estimate, calibration result,
ranking benefit, model promotion or issue-write authority is inferred.

## Separate evidence receiving and next implementation

The original combined [#60](https://github.com/edithatogo/models_lang/pull/60)
retains its failed privacy check: 304 reported `generic-api-key` findings, with
a truncated public list. Bounded source review identifies 300 copies of integer
tokenizer-vector digests and four copies of the pinned model-file digest across
the three original fourth-run receipt files, matching that count. Their field
roles are noncredential provenance. This source review does not clear the actual
scanner finding or grant an admission. Original bytes, the failed check and the
unreceived candidate remain intact. No scanner rule, pin or registry is changed.

The next technical increment remains the existing Qwen reranker's pinned native
scorer and receipt collection under F03/F06 SM03/SM08: verify complete asset bytes,
runtime identity, tokenization and bounded resource/cleanup behavior. A separate
frozen D03 collection can then supply actual paired observations. Reranker
benefit additionally requires independently adjudicated multi-candidate cases,
grouped development/calibration/evaluation splits and measured retrieval recall.
The present four authored cases and their repeated outputs cannot establish it.

The consumer maintenance workflow remains active with `43 0,12 * * *`, or
10:43 am and 10:43 pm Brisbane daily. At 1:03:27 pm Brisbane, the latest observed
natural run was [52404089585](https://github.com/edithatogo/repository-standards/actions/runs/52404089585),
which succeeded. No later matching receipt appeared in the complete bounded
schedule collection. Twice-daily configuration is verified; sustained twice-daily
execution is not yet demonstrated. No provider cause or cron-slot assignment is
inferred, and no substitute scheduler is introduced.
