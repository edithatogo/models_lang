# Independent review: retired-task diagnostic witnesses

Date: 30 December 2026. Reviewer: `/root`, independent of the author.

Candidate `412543fcdc8e366d30bf4174d73d120287e16104`, tree
`fa2c450a66081a24af55a1deb29310e9553f9a9c`, base
`8284121a5d3799e1cb4a7e7744a7d2eb3fa71fe2`.

I reviewed the complete two-file diff and independently executed all 40
`training.tests.test_liquid_cpu_isolation` methods. All passed in 0.127 seconds.
The author separately ran the complete canonical offline gate. This is source
validation, not new evidence about the original missing task states.

The only new resource-reader behavior occurs after the existing rejection
predicate is already true and only when diagnostics were requested. It records
at most 128 task witnesses, 128 child identifiers per task and 4,097 bytes per
status/children read (the final byte detects the 4,096-byte limit). It uses the
existing sanitized state/RSS projection and numeric PID bounds. Raw process
names, status content and exception messages are not retained. Invalid IDs,
oversized reads and errors remain visible as unavailable diagnostic fields.

The original multi-task retirement exception remains unconditional. Optional
diagnostic exceptions and KeyboardInterrupt cannot replace it. The successful
singleton-retirement and ordinary live-resource paths retain their predicates.
No timeout, budget, RSS acceptance, terminal-resource acknowledgment, cleanup,
native admission or execution setting changes. Witnesses are sequential and
are not an atomic/stable task-enumeration proof.

Disposition: acceptable as a diagnostic-only source increment after integration
checks and actual shared-source rebinding. It cannot retrospectively pass run
52737469376 or justify treating all multi-task zombies as zero RSS. A behavior
change would need independently reviewed task/identity/address-space evidence.
