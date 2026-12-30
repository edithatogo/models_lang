# Independent software review — native prompt qualification stage

## Conclusion

**No open blocking software finding remains in the reviewed source.** Two P2 findings were reproduced, reported to the writer and integration owner, repaired by the writer, and independently rechecked. Native execution remains disabled. Protected receiving of the consumer pin, exact producer CI and the independent statistical review remain separate activation gates.

This review covers the working tree on Models Lang base `a26e1ec6d61d8f49b2dc889fc5777edf56ee8cc8`. The reviewed source identities appear below. The reviewer changed no repository source, evidence, permissions or benchmark files.

## Scope and source identities

Repository: `/workspace/scratch/68392748755f/models_lang`.

| Reviewed file | SHA-256 after repair |
| --- | --- |
| `training/prompt_qualification_stage.py` | `77e1e805b592aa8340c4257cd744aee48a8b6163ba6e6419946fe08edaa9a17e` |
| `training/tests/test_prompt_qualification_stage.py` | `8c58b6c4be3129ca4a42017e1c74a60f55c9c3846ee8c546e45ee5280690acf6` |
| `.github/workflows/prompt-qualification-stage.yml` | `9c6a91f3d701a88a2acf2fb0f11a63f624103df73da71d1b17f4ae67b2215aff` |
| `docs/prompt-qualification-stage.md` | `cc79ac0519ba4e2cd8805fd38e0bfa69cc6d4d22ba822602fcdcf50c09cb130f` |
| `training/decision_models/liquid_cpu_isolation.py` | `acf1ed08f01d5169c1b2b8e70b7881e050165d57254a5d54565eab1b4a72db38` |
| `training/tests/test_liquid_cpu_isolation.py` | `0f2af352b261adf611f9f7edbde732c08d58afb8edb00c6685ebf58cae54e7fa` |

Also inspected the reused `d03_wave.py`, `liquid_cpu_canary.py`, `liquid_issue_canary.py`, `liquid_prompt_tokens.py`, native contract, documented offline gate, and exact consumer compiler source. No applicable Models Lang `AGENTS.md` was present. The consumer's read-only reviewer and immutable-evidence instructions were followed.

The review covers functional collection and receiving; process ownership, resource and cleanup contracts; source/input/response identity; dispatch conditions; historical preservation; offline portability; and terminal invalid/missing behavior. Statistical-method assurance belongs to the independent statistics reviewer.

## Findings and closure evidence

### NS-SW1 — P2 — Unix-only import broke the documented Windows offline gate — CLOSED

**Location:** `training/prompt_qualification_stage.py`, initial module-level `import resource`; `training/tests/test_prompt_qualification_stage.py`, module import. The complete gate in `tools/check.py` discovers `training/tests`, and `README.md` and `CONTRIBUTING.md` document running it on Windows.

The `resource` module is used only for CPU accounting in the Linux worker's finalization. Its unconditional import made the inert planner and test module unavailable where that module is absent. The historical `d03_wave` import did not have this dependency.

**Independent reproduction:** an import hook raising `ModuleNotFoundError` only for `resource` allowed historical `d03_wave` to import, then made the new stage fail with `ModuleNotFoundError: No module named 'resource'`. No worker or model was started.

**Repair and recheck:** the import now occurs inside `worker`, after the execution hold. An inert regression tests offline module import with the dependency unavailable. I reran the original independent probe: both modules import successfully and execution remains held. No missing CPU observation is fabricated.

### NS-SW2 — P2 — failed HTTP responses discarded original bodies — CLOSED

**Location:** `training/prompt_qualification_stage.py`, `native_response`; the raw-evidence paragraph in `docs/prompt-qualification-stage.md`.

Initially, the response file was created only after `opener.open` and `response.read` returned. HTTP error status exceptions could carry a body but bypass the write path. Read exceptions also lost already available data. This contradicted the stated preservation of received bounded bodies and failed-arm data.

**Independent reproduction:** an inert HTTP 503 carrying 37 bytes was rejected but left zero response files and an empty record. Existing tests at that point covered malformed JSON retention, but not HTTP-error retention.

**Repair and recheck:** the reader reserves its response file before the POST, preventing an existing output from triggering a duplicate request. It retains bounded HTTP-error bodies, previously returned chunks and `IncompleteRead.partial` data before rejection. Length mismatches, interrupted reads and oversized bodies remain incomplete. Receipts include observed status, completeness, digest, length and bounded failure type. Receiving requires observed, complete HTTP 200 with no transport failure. Endpoint, proxy/redirect controls and deadlines remain fixed.

I reran the original 503 probe: the exact 37 bytes are retained and terminal rejection remains. A separate oversized inert fixture retains exactly the response bound plus one sentinel byte, marks incomplete and rejects. The new regression additionally passes HTTP 503, incomplete-read partial bytes, timeout, truncated Content-Length and duplicate-file behavior. Only data actually returned to the reader or supplied as exception partial bytes can be retained; bytes unavailable inside a failed transport are not represented as observed.

## Historical commands and plans

The supervisor diff adds the four reserved prompt-stage names and applies the existing wave resource/environment settings to the fixed new module. Historical command branches retain their behavior.

I loaded the supervisor from `HEAD` into an isolated module and compared its pure `service_command` values with the new implementation for ordinary CPU, D03 CPU and all four D03 wave forms. Every command list was exactly equal. JSON command hashes using fixed `/tmp` paths, `/usr/bin/python3`, UID 1001 and unit `liquid-test.service` were:

| Work name | Identical command SHA-256 |
| --- | --- |
| `liquid-cpu-777` | `ee4afe800535be74f08f3a8d03df587fc239deb933b8c09a3cb68043d32d756a` |
| `liquid-d03-cpu-777` | `19d0b5333811e0e1dd071f453fe8e28a469905e30c98a08892d4fad81a211d13` |
| `d03-wave-base-777` | `389ee9e93f373a910c9228104130e1442284310001d406cf979cc8e160ec583d` |
| `d03-wave-rubric-777` | `7995ece72342a9f15d2fdcf02acaae7f4d214371d5752d5c3651726455092cbc` |
| `d03-wave-pairs-777` | `672d677dcdc4afda64f7239c19465f33a00493dd48b6cdfcd02566111c2d50d4` |
| `d03-wave-rank-777` | `35ea634500710be701c585c6a63682d97b59ce5c4b235200c72875eb44905db1` |

`d03_wave.py`, `liquid_cpu_canary.py`, `liquid_issue_canary.py` and `liquid_prompt_tokens.py` remain byte-identical to `HEAD`; all historical `PLAN_HASHES` remain unchanged. The historical consumer construction test passed with the existing exact consumer checkout at `6df7e32428b66b90773524cce719e18b259fc566`, reproducing the 20/20/64/256 plan sizes and frozen hashes.

## Frozen source, input and response identities

The native entry point, worker and evaluator require clean producer/consumer checkouts. The consumer commit and tree are exact constants, and the producer commit is bound to the manual run's `GITHUB_SHA`. Compiler imports must resolve inside the pinned consumer scripts directory. Registry loading checks its implementation and historical-source digests.

The input SHA is `b8706e06d9f573cf60af30e1c20428888cc63440993e72ca051467dc22a4b9e9`. The separate adjudicated-reference SHA is `ddeb1a47b85a35b6286c264976bbb89294b4205c6f10c4630affeb3774d0f813`. Compilation selects development families before using their issue text and does not access reference labels. It creates 36 requests in 18 families, with empty candidates, the same ordering/state and eleven native questions across arms. P00 preserves historical question wording on the new inputs.

Every rendered request is checked against its exact `request_bytes` serialization and digest. Each arm must match a static whole-plan hash. There is no runtime hash replacement or retry. The worker regenerates the plan and compares it with its durable reservation before model loading. Receiving binds the saved plan, source identity, model/runtime, renderer, tokenizer inventory, response filename/length/digest, native normalization, timing, supervisor identity and successful cleanup.

I independently archived consumer commit `61739374c9e1ff8c5493fb5f4c3e940d99a755e8` from the existing Git object database into a temporary fixture directory. Its tree is `9ac7e1a36d879abbcfadfaf0abfc1ad584210d43`. The new exact-consumer construction test passed against that snapshot without changing source or plan-hash constants. All four fixed hashes matched. This establishes construction against those bytes; protected receiving of the candidate commit remains an external gate.

## Ownership, resource enforcement and cleanup

The reused supervisor binds the service name, transient status, description, non-root UID, work directory, fixed module/command and invocation ID. The new name branch accepts exactly four arms and positive decimal run IDs. Invalid reserved names and module/limit drift reject in inert tests.

The service retains a controlled empty environment, private network/devices, no new privileges, strict filesystem protection, writable reservation directory, read-only acquired assets, 6 GiB memory, zero swap, 300% CPU quota, three runtime CPU threads and a 128-task cap. The existing observer verifies actual cgroup membership, process containment, manager/kernel limits, network namespace separation, memory counters and OOM observations.

The 120-second load, 60-second request and 480-second aggregate clocks remain under the existing supervisor, within the existing 660-second worker and bounded cleanup allowance. Server cleanup targets its owned process group. The external supervisor runs after attempted service creation, verifies terminal state and confirms unit/cgroup cleanup. Unowned units are not signalled. Terminal success requires resource proof, successful worker exit and bound final memory evidence. Historical terminal-race, rejected-resource and cleanup-budget tests pass.

CPU accounting is collected only by the admitted Linux worker. The evaluator reports actual token, latency, CPU and memory observations when supplied by accepted receipts. Missing measurements and monetary billing remain unknown rather than being replaced by declared limits.

## Dispatch, model permissions and terminal accounting

Inventory is inert and may run for pull requests/pushes. Native collection and evaluation require the exact public repository ID, main ref, manual event, explicit true input and first run attempt. Runtime context additionally checks the exact workflow reference and hosted Linux/X64 runner identity. `EXECUTION_ENABLED` is false, and its check precedes source inspection, asset acquisition and service work on the native entry point.

The workflow retains read-only repository permission, pinned actions, standard Ubuntu runners, four arms with at most two concurrent jobs and an 18-minute timeout per native job. Permitted synthetic Liquid use retains pinned license, model, runtime and actual-tokenizer checks. Maximum permitted spend remains zero. Operational admission, task qualification, write, merge, policy-change and promotion flags remain false.

The evaluator accepts an arm only after all planned records and terminal receipt checks pass. Missing artifacts yield missing observations; present but unverified/failed artifacts yield invalid observations for the whole arm. Planned denominators remain complete. Probability metrics disclose their validated subset. Manifest mappings now validate type, contents and digest shape before file iteration, and unexpected file inventory rejects. The repaired reader preserves the original failed response evidence within its bounded observation capability.

## Verification and remaining limits

Final focused command:

```sh
PYTHONPATH=src .venv/bin/python -B -m unittest \
  training.tests.test_prompt_qualification_stage \
  training.tests.test_liquid_cpu_isolation \
  training.tests.test_d03_wave -v
```

Result: **56 tests run; 54 passed and two exact-consumer tests skipped by default.** Both skipped construction tests were separately run against the appropriate exact consumer bytes and passed. `git diff --check` passed. Independent import, HTTP-error, oversized-body and historical command-comparison probes also passed after repair.

Verification used authored fixtures, mocks, pure command/plan construction and temporary files. No native inference, model download, server/service launch, real annotation aggregation or actual native-response scoring was performed. No Actions run was dispatched by this reviewer. Live resource behavior, native model output, hosted artifact delivery and monetary usage require their own received evidence.

The remaining activation requirements are the protected-received consumer commit/tree, the final exact producer source/CI, independent statistical clearance and integration owner's receipt. Changing a pin must reproduce the fixed plans and receive the changed source; this report does not authorize bypassing those gates.
