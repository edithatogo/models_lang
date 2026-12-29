# Independent review: device evidence return

Reviewer: `/root`, 29 December 2026; did not implement the return module or its
tests. Read the complete module and guide and inspected its regression cases.

No blocking defect found for the documented offline intake scope. Existing
inventory and portable paired-receipt validators are reused. The original
inventory-file digest is distinguished from the canonical parsed-object digest;
paired receipts bind the former. Known OS, version, architecture and memory
facts must agree. Original manifest members, rights-review bytes and non-null
raw outcome references must be supplied and hash-match. Missing and failed
outcomes remain in the inherited planned denominator.

Selected files are copied without rewriting their contents. Input files outside
the declared selection are excluded; changed/missing/unstable/nonportable files
are rejected. Returned directories reject unlisted additions and altered derived
manifests. New directories and a final manifest prevent silent replacement of
an earlier return. The code does not claim power-loss atomicity.

All admission, measurement-authentication, rights-authentication and execution
flags remain false. Inventory-only and paired review-only outcomes are separate.
The documentation correctly discloses that no local native condition or model
collector is supplied, and that compact exports missing original full logs
cannot pass this complete return route. This is useful intake infrastructure,
not physical-device or runtime qualification.

Independent installed-package command:

`/workspace/scratch/d0fb80ffd22f/package-venv/bin/python -m unittest training.tests.test_device_evidence_intake -q`

Result: **15 tests passed**. This uses the separately installed 0.6.0 wheel
instead of a source-path override. The older native contract suite also passed
**46 tests** in that same installed environment. No device/model benchmark,
network request or actual native result analysis was performed.

Reviewed source SHA256:
`00122c9000a7cf40f86215cc0f083d93cf60e96df8cc066f952c5d3826dda6a9`.
Reviewed test SHA256:
`4705de6cf25e2cedf91ebd43bbc35e910ebfc0f972c4db053b299f41a9354470`.
Reviewed guide SHA256:
`088367f240cef13c6d00ca64708d8114605928363509874c46a32bbc2c061107`.
