# Physical-device preparation audit

Reviewer/author: `/root/runtime_reconciliation`. Scope: the existing QS-04 / C2 / C4 personal-device handoff, following the root agent's bounded assignment. No native execution, receipt manufacture, GitHub environment emulation, remote access or execution-enabling source change occurred.

## Finding

Inventory collection, inventory-only return and validation are implemented. The existing return tool can also receive a complete original portable paired receipt from a separately permitted collector. **A turnkey local native collector is not implemented.** The documentation addition does not close that gap.

The repository's observed paired-receipt producers bind a hosted device class, fixed source context, one Ubuntu x64 executable, Linux process/library identity, actual affinity, sampled effective memory and terminal cleanup. The session, adapter, ledger and receipt validator are reusable, but their inert/fixture paths do not issue observed receipts. A local condition needs its own reviewed source and OS-specific evidence methods; removing the hosted checks would bypass rather than complete that requirement.

The exact pinned upstream `tools/llama-bench/README.md` was inspected through the GitHub connector at llama.cpp revision `08c00f2becc85024ef5cb4d705e402bf9a65b0a0`, Git blob `3760072121150eab2c33e79a1a7be8b0fec71b57`. It describes throughput tests excluding tokenization and sampling. That output cannot supply the repository's absent paired task/token, complete-denominator, rights, process, resource and cleanup evidence. This is a bounded finding about the inspected code and tool, not a claim that every possible external collector was surveyed.

## Completed change

Updated only `docs/device-evidence-return.md` at the root agent's request. Frozen SHA256:

`7e39211204968d25be443526a6adacaf7b56527e8acb14d237b954181e78c181`

The addition links existing QS-04/C2/C4 tracking, names exact reusable source files and the frozen runtime build, provides local-condition prerequisite and acceptance tables, states the current condition's reference resource limits without authorising a local budget, separates Linux x64/ARM64, Windows, macOS and mobile gaps, and identifies owner inputs and the next implementation step. The existing inventory/create/validate commands were preserved.

Validation: all 12 relative Markdown links resolve, code fences are balanced, trailing whitespace check and scoped `git diff --check` pass. This documentation-only change adds no logic and needs no new unit test. Existing collector/return test results remain separate historical verification; they were not relabelled as local native tests.

## Exact remaining work

| Owner | Next action | Acceptance |
|---|---|---|
| Device owner | Return an unedited inventory plus file-byte digest and the intended benign task/model/runtime/backend; describe VM/container use and any preferred resource constraints separately | Valid inventory; actual OS/ISA/capacity observations and unknowns retained; no connection setup required |
| Implementation agent | Select the smallest relevant existing model/runtime condition and add a source-bound local collector using existing adapter/session/ledger/receipt contracts, with the selected OS's process/resource/cleanup evidence | Exact executable/model/licence identities; preserved resource gates and full schedule; inert-process fault and return-bundle tests; no GitHub-context emulation |
| Independent reviewers / protected receiving | Review implementation and measurement semantics, execute applicable offline/hosted checks and receive the local condition | Exact reviewed/received source identity; no inferred functional result from source-only checks |
| Device owner, after receiving | Run the received local condition and return its original complete evidence using the existing return tool | Original inventory, rights review, model/runtime and per-arm transaction/resource/cleanup evidence; failed/unattempted outcomes and full logs preserved |
| Receiving/scientific review | Validate returned bytes and condition evidence separately from task fitness | Functional status only where actually supported; task qualification and deployment remain separate |

No machine-readable parallel roadmap/specification was introduced, and the four frozen saved-wave intake implementation files were not edited.
