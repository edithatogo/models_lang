# Independent review: portable device-intake Windows fixture repair

**Disposition: no unresolved substantive finding in this one-file test repair.** Reviewer `/root/consumer_d03` independently inspected root's diff against actual ML PR91 introducing commit `9ee8170fe894ae5a2f21363f16d04560de5c098c` and reproduced the relevant authored tests. No author file was edited.

## Defect and scope

The portable intake test constructs a fictional local-load return bundle. Its original setup called the Debian collector's real exclusive checkpoint writer, which requires `os.O_DIRECTORY` for directory fsync. Windows lacks that capability. Root reported this exact failure in run52565710081, jobs162644276853/162644276855; I independently reproduced the same `AttributeError` from the original committed test with that attribute absent.

Only `training/tests/test_device_evidence_intake.py` differs from 9ee. No production collector, intake, source activation, resource gate, permission, deadline, cleanup, schema or runtime implementation changes.

The repair scopes a fictional exclusive checkpoint writer to setup only. It requires `exclusive=True`, opens the fixture path with `xb`, and writes its authored JSON. The test then replaces that native checkpoint entry point with an assertion failure throughout real intake creation/validation, the duplicate-seal rejection and the tamper rejection. The real portable intake file operations are not mocked. A final `assert_not_called` confirms the native writer was never reached in that phase.

All ten original `self.assert*` calls in the affected test remain present as identical AST calls; the candidate has twelve, plus the explicit mock-writer non-use assertion. All prior content-preservation, three-slot missingness, false admission/authentication, no-overwrite and tamper checks remain. The purpose is portable fixture construction, not making the Debian native collector executable on Windows or claiming native-device qualification.

## Independent validation

| Check | Observed result |
| --- | --- |
| Actual committed 9ee fixture with `os.O_DIRECTORY` absent | One expected `AttributeError`, reproduced before exercising the repair |
| Candidate complete device-intake suite with the attribute absent | 16 tests passed |
| Candidate device-intake plus existing local-load collector suites under normal Linux capabilities | 33 tests and 82 subtests passed |
| Scope comparison against 9ee | Exactly one modified test file; production files unchanged |
| Original assertions comparison | All ten original assertions retained |
| `git diff --check` for the changed path | Exit 0 |

The normal run used CPython3.12.16 with pytest plugin autoload/cache disabled. The missing-capability run used unittest and restored the OS attribute afterward. These are authored fixture tests; no native model, original saved-response scoring, network acquisition or remote mutation ran.

This verifies the specific missing-capability defect and preserves existing collector tests. It does not claim a new successful Windows hosted run. Root still needs the complete applicable offline gate and fresh hosted checks on the actual updated PR head.

## Frozen source identity

- Path: `training/tests/test_device_evidence_intake.py`
- Candidate bytes: 19,684
- Candidate SHA-256: `44047cdfdb2037c6ba5195dd93feb3d8bfa3925583d0175944c05654f0c87348`
- Candidate Git blob: `00d0c17a78ce50e76bddce5a601cd1b2dfe9e301`
- Original 9ee SHA-256: `d374d0bdab8447e5bd6b12f59a881751e0ee1123e27e0b5e2ba53f83855534dc`

Original independent RED/GREEN logs and the exact file hash are bound in the companion freeze. The existing source/condition holds and prior failed hosted observations remain unchanged.
