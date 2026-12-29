# D03 collector source compatibility — 29 December 2026

The [receipt](receipt.json) compares the initial evaluator source
`3008994c03eb57472baa63f842b61853dad8ae0f` with the received collection source
`c2295df0a283dbf154e36bab336cd1f1f6686db5` in `edithatogo/repository-standards`.
All 27 compared files have identical Git blobs, bytes and SHA-256 values:
25 consumer Python modules, the model-profile file and the Apache-2.0 licence.
The added collection module and both sources' native-contract pins are recorded
separately. The evaluator, raw D03 report and fixture are unchanged.

This is static source inspection. No collector, evaluator or model ran during
this comparison, and the receipt grants no execution or qualification authority.
The earlier [empty-evidence preparation](../d03-readiness-20261229/) retains its
original source identity and report bytes. Nothing in that evidence is relabeled.

Package source 0.5.1 adds `repository-standards-d03-collection-v1` for the exact
new revision, alongside the original `repository-standards-d03-native-v1`
profile. Crossed source/profile pairs and unknown revisions are rejected.
The new collector's original wrapper and import receipts must be preserved;
only its deliberately exported raw `evaluation` is passed to this intake.
See the [guide](../../../../../docs/consumer-evaluation-intake.md#receive-a-collected-replay)
for the extraction and report-byte binding procedure.

The receipt's SHA-256 is
`6a0a66ae7e145fd92174c4d713549380f6f486de915d943497a360bae0dd33c6`.
Matching source or report bytes do not authenticate model execution, label
independence, use rights or scientific usefulness.
