# Hosted inventory receipts — 2026-12-29

These are actual, model-free snapshots of GitHub-hosted runners. The archive contains ten validated inventory receipts across the original run and the receiving-main run, two original input rejections, and a status-only summary of the corrected PR run. It establishes collector execution on the six requested OS/architecture labels. Personal-device support, model fit, runtime compatibility and task utility remain unqualified.

## Run history

| Run | Observed outcome | Retained evidence |
| --- | --- | --- |
| [52463434807](https://github.com/edithatogo/models_lang/actions/runs/52463434807) — original PR candidate | Four successful inventories; two failures before collection | [Original manifest](run-52463434807/manifest.json), four inventories and bindings, two exact rejection payloads |
| [52463910476](https://github.com/edithatogo/models_lang/actions/runs/52463910476) — corrected PR candidate | All six jobs succeeded | [Status summary](pr-52463910476-summary.json); this intermediate run's inventory bytes are not archived here |
| [52464365369](https://github.com/edithatogo/models_lang/actions/runs/52464365369) — receiving main | All six jobs succeeded | [Receiving manifest](run-52464365369/manifest.json), six inventories and bindings |

The original run's API head was `6c789da671321b26fc72817812a99e7ff4b6025b`; all six checkout logs identify test-merge revision `550cd4167e17e73a53d089277672b4869cc44377`. The corrected PR API head was `187e616c33a9cbf88d07d27a3c5f360cae58aa14`; its Ubuntu job checkout log identifies `e8de1923bdc8b27f8d48652b175ebb7d3ec44af0`. That intermediate summary only observes the checkout of that one job. All six receiving-main checkout logs and inventory bindings identify received commit `93f09c241f881ee5226733136966b2cc3de833d4` from [PR #69](https://github.com/edithatogo/models_lang/pull/69).

The original Ubuntu x64 and ARM jobs rejected `inventory_device_id`: their aliases contained a dot. The correction replaced label dots with hyphens in the neutral alias while retaining the original requested label in the binding. Those two rejections are workflow input failures, with no hardware measurement or platform-support verdict. They remain preserved alongside the later successes.

## Receiving-main observations

Collected between 06:26:40 and 06:26:53 UTC. Memory values below are bytes. The requested label and observed architecture are separate fields; architecture comes from `platform.machine`, with translation unverified.

| Requested runner label | Observed OS/version and architecture | Logical CPUs | OS-visible RAM | Host-available RAM | Effective RAM snapshot |
| --- | --- | ---: | ---: | ---: | ---: |
| [ubuntu-24.04](run-52464365369/ubuntu-24.04.inventory.json) | linux 24.04 / x86_64 | 4 | 16,760,320,000 | 15,805,726,720 | 15,805,726,720 |
| [ubuntu-24.04-arm](run-52464365369/ubuntu-24.04-arm.inventory.json) | linux 24.04 / arm64 | 4 | 16,715,812,864 | 15,534,297,088 | 15,534,297,088 |
| [windows-2025](run-52464365369/windows-2025.inventory.json) | windows 10.0.26100 / x86_64 | 4 | 17,174,360,064 | 14,387,802,112 | unknown |
| [windows-11-arm](run-52464365369/windows-11-arm.inventory.json) | windows 10.0.26200 / arm64 | 4 | 17,169,387,520 | 13,868,630,016 | unknown |
| [macos-15](run-52464365369/macos-15.inventory.json) | macos 15.8.3 / arm64 | 3 | 7,516,192,768 | unknown | unknown |
| [macos-15-intel](run-52464365369/macos-15-intel.inventory.json) | macos 15.8.3 / x86_64 | 4 | 15,032,385,536 | unknown | unknown |

Both Ubuntu receipts report four CPUs in the affinity mask and complete three-level cgroup-v2 accounting with all observed limits unbounded; effective memory therefore equals the observed host availability at collection. This is a transient capacity observation, not reserved memory or a model-fit result. Windows and macOS process-level budgets remain unmeasured, so effective RAM is unknown. macOS host-available memory is also unknown.

The x64 Linux CPU is reported as AMD EPYC 7763, Windows x64 as AMD EPYC 9V74, macOS ARM as Apple M1 (Virtual), and macOS Intel as Core i7-8700B. The Linux ARM and Windows ARM CPU model probes remain unknown. The original Windows x64 receipt reported EPYC 7763: a shared runner label does not identify one persistent machine. The original four receipts also retain their own timestamps, memory, disk and OS observations; none was replaced with the later measurements.

The queried inference package/executable versions were not observed in these receipts. NVIDIA-only queries were unavailable on Linux/Windows and not applicable on macOS. Neither outcome establishes that every accelerator is absent; Metal, other accelerator backends, ISA capabilities on non-Linux hosts and memory sharing remain unmeasured. Disk totals and free bytes are recorded for the workspace volume, without exporting its path.

## Byte preservation and verification

Each inventory file is the exact base64-decoded `DEVICE_INVENTORY_BASE64` payload from its job log. Its SHA-256 matches the original `DEVICE_INVENTORY_BINDING.inventory_sha256`. Each binding/rejection file preserves the exact UTF-8 JSON text after the log marker or timestamp, excluding the timestamp, marker and line terminator; a separate original binding file was not supplied by the workflow. The manifests retain job URLs, checkout log lines, byte counts, hashes and validation results. Full raw job logs are not copied into this archive.

All ten inventories passed the existing strict JSON decoder and `training.decision_models.device_inventory` validator when received. Windows source-file hashes match LF-to-CRLF projections of the corresponding local source; Linux/macOS source-file hashes match LF bytes. Both hashes and the comparison are recorded. This explains a byte-level distinction without rewriting original receipts or claiming that Git's line-ending configuration was measured.

A receipt can be checked from the repository root with:

```bash
PYTHONPATH=src python -m training.decision_models.device_inventory validate conductor/tracks/qualification-system_20261229/evidence/device-inventory-20261229/run-52464365369/ubuntu-24.04.inventory.json
```

All receipts retain `model_execution_attempted=false`, `runtime_capability_verified=false`, `model_fit_verified=false` and `admission=none`. The binding's `maximum_spend_usd=0` is the workflow's declared bound, not an independently obtained billing attestation. Hash consistency binds the retained bytes; it does not authenticate a physical device or expand this hosted evidence to the user's personal devices. QS-04's native-runtime, decoder and task-evaluation work remains separately tracked.
