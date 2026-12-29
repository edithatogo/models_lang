# Failed greedy repeat: run 52505309411

[Native job 162437474216](https://github.com/edithatogo/models_lang/actions/runs/52505309411/job/162437474216), manual attempt 1, executed source `a821010dd77dd107ccb457929ac8157a6c85b5dc` (tree `7fb4156cf0eb83aefd57731f028fcf3a65263b16`). The original result is **failed: 38 completed / 1 failed / 25 unattempted** of 64 arm slots. Export succeeded. All original outcomes remain unchanged.

| Outcome | DFlash2 | DSpark |
| --- | ---: | ---: |
| Complete pairs | 16/16 | 3/16 |
| Exact token and stop matches | 16/16 | 3/16 |
| Accelerated completed arms with draft activity | 16/16 | 3/16 |
| Reference correctness, each completed arm | 14/16 | 2/3 |
| Completed / failed / unattempted slots | 32 / 0 / 0 | 6 / 1 / 25 |

Arm 038 (DSpark accelerated, missing_value repetition 0) failed when live cleanup RSS was unavailable despite known headroom of 15,425,052,672 bytes. Its valid terminal observation/acknowledgement, response and later zero exits are retained. They do not repair the missing live observation. The original reader discarded the underlying exception, so no particular process/thread transition is established. The failed response is retained and unscored. There are 39 responses and zero unknown dispatches.

All 39 attempted arms have confirmed cleanup/rest and zero child exits; temporary assets were removed. The 703 retained samples have a largest recorded gap of 0.255346097 seconds, maximum observed RSS 2,541,703,168 bytes and minimum available memory 14,050,922,496 bytes. Samples are not true peaks; energy and temperature are unavailable.

## Repeated DFlash2 result and exact host distinction

The independent comparison with [run 52502286928](../run-52502286928/README.md) finds all 32 corresponding DFlash2 output token arrays, contents, stop types, prompt identities and scoring records identical. Both schedules have 16 complete pairs, positive draft activity in all accelerated arms and 14/16 correct responses per arm. The chronology error remains shared. Runtime archive/assets, frozen condition, prompts, configuration and schedule match; the source compatibility review binds the intervening peer changes.

The earlier host reported Xeon Platinum **8573C** with `libggml-cpu-sapphirerapids.so`; this host reports Xeon Platinum **8370C** with `libggml-cpu-icelake.so`. Both are public four-CPU Ubuntu 24.04 allocations. This supports repeated DFlash2 output under the declared host class, not identical-device/backend replication. DSpark and the complete 64-arm condition still have only one complete run. No task utility or general speedup follows.

## Complete archive and receiving subset

Complete archive: **`models-lang-qs04-greedy-52505309411.zip`**, **2,807,956 bytes**, SHA-256 **`7ba3407c5e8583bcd353a75a419033fe01756a4ed73bd3d29e05228c3cbba322`**. It is saved under that exact name in the owner's ChatGPT Library; its private locator stays in the session handoff. Public job logs retain the bounded exports.

The ZIP contains **563 original JSON documents / 1,846,193 bytes**, 88 complete diagnostics, the 8,192-byte excerpt of the declared 64,511-byte help file, the finalized job log, exact read-only verifier/reconstructor, source compatibility receipt and cross-run comparison. Of 647 producer-manifest identity links, 646 have complete-file byte verification. Missing help bytes remain unverified. No weights or runtime binaries are archived.

Only these five receiving files are committed. The receipt and rights review are exact originals; the manifest, review and README are derived. The registry verifies local file hashes and does not fetch or authenticate external bytes. Retrieve the named ZIP, verify its byte length/hash and follow `ARCHIVE-README.md`; never run the original finalizer against archived evidence.

The record retains `admission: none`, `native_qualification: false`, zero independently adjudicated task groups and the full denominator. The two earlier failures and complete third run are preserved. Personal devices remain user-owned local testing; sampled/vision execution and QS-03 task qualification are separate outstanding work.
