# Current session executor inventory — 29 December 2026

The [exact inventory](inventory.json) was collected at
`2026-12-29T06:28:33.685160+00:00` and passed the received collector's strict
validation. Its SHA-256 is
`7faa80e982ee8f96c1d4129d827948aa1410512df4246197c41fabcec1ad534e`.
The [binding](binding.json) records that all three collector/helper source
hashes match received commit `93f09c241f881ee5226733136966b2cc3de833d4`.
The checkout also contained uncommitted next-phase files; this is not a clean
checkout attestation or authenticated hardware identity.

| Actual observation | Value |
| --- | --- |
| OS / kernel | Debian 13 / Linux 6.18.64 |
| Reported architecture / CPU | x86_64 / AMD EPYC 9V45 96-Core Processor |
| Logical / affinity CPUs | 9 / 9 |
| Python | CPython 3.12.16, 64-bit |
| OS-visible RAM | 10,451,402,752 bytes |
| Host-available memory | 3,369,127,936 bytes at collection |
| Controller-effective available memory | Unknown: cgroup ancestry is incomplete |
| Working filesystem free space | 13,041,848,320 bytes at collection |
| NVIDIA management query | Executable unavailable; accelerator absence is not inferred |

This is the current session's executor. It is not a GitHub runner or any of the
user's Windows, Mac, NAS or mobile devices. There were no model calls. Installed
package/version metadata does not establish runtime support, model fit or task
quality. The incomplete effective-memory observation is retained rather than
substituting host-available memory.
