"""Authored offline comparison with the exact received cleanup sampler."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from training.decision_models import paired_decoder_native_condition as native
from training.tests.test_liquid_cpu_isolation import proc_tree

BASE = "35af8227bc62824fd2170e3965dbfaaa98e7fe7c"
PATH = "training/decision_models/paired_decoder_native_condition.py"
original = subprocess.check_output(["git", "show", BASE + ":" + PATH])
functions = [n for n in ast.parse(original).body if isinstance(n, ast.FunctionDef)
             and n.name in {"sample_cleanup_resources", "_cleanup_reader_diagnostic"}]
assert len(functions) == 2
namespace = dict(vars(native))
exec(compile(ast.Module(body=functions, type_ignores=[]), "received35af_cleanup_sampler", "exec"), namespace)
legacy = namespace["sample_cleanup_resources"]
headroom = 13 * native.supervisor.GIB
live = "State:\tS (sleeping)\nVmRSS:\t100 kB\n"
statuses = [live, "State:\tS (sleeping)\n", "State:\tZ (zombie)\n",
            "State:\tX (dead)\n", "State:\tZ (zombie)\nVmRSS:\t1 kB\n",
            "State:\tprivate-shape\nVmRSS:\t1 kB\n", "VmRSS:\t1 kB\n",
            "State:\tS (sleeping)\nState:\tS (sleeping)\nVmRSS:\t1 kB\n",
            "State:\tS (sleeping)\nVmRSS:\t-1 kB\n", "State:\tS (sleeping)\nVmRSS:\t1 MB\n",
            "State:\tS (sleeping)\nVmRSS:\tprivate-number kB\n",
            "State:\tS (sleeping)\nVmRSS:\t1 kB\nVmRSS:\t2 kB\n"]
cases = []
for status in statuses:
    cases.append((11, {11: status}, {}, {}, headroom))
    cases.append((11, {11: live, 12: status}, {11: [12]}, {}, headroom))
for available in (None, False, -1, 0, native.supervisor.GIB, 2 * native.supervisor.GIB, headroom):
    for pid in (None, False, -1, 0, 11, 2**31):
        cases.append((pid, {11: live}, {}, {}, available))
for path, error in (("/proc/11/status", PermissionError(13, "private", "/proc/11/status")),
                    ("/proc/11/task", FileNotFoundError(2, "private", "/proc/11/task")),
                    ("/proc/11/task/11/children", ProcessLookupError(3, "private", "/proc/11/task/11/children"))):
    cases.append((11, {11: live}, {}, {path: error}, headroom))
for error in (PermissionError(13, "private", "/private/headroom"),
              ValueError("private-headroom"), RuntimeError("private-headroom")):
    cases.append((11, {11: live}, {}, {}, error))

results = Counter()
for index, (pid, status, children, errors, available) in enumerate(cases):
    for enabled in (False, True):
        runs = []
        for function in (legacy, native.sample_cleanup_resources):
            diagnostic = {} if enabled else None
            sampling = ({"side_effect": available} if isinstance(available, Exception) else
                        {"return_value": (None, available)})
            with proc_tree(status, children, errors=errors) as reads, \
                    patch.object(native.supervisor, "sample_resources", **sampling) as sample:
                try:
                    outcome = ("return", function(pid, diagnostic=diagnostic))
                except Exception as error:
                    outcome = ("raise", type(error), error.args)
                calls = (list(reads), list(sample.call_args_list))
            if diagnostic is not None:
                diagnostic.pop("process_tree", None)
            runs.append((outcome, calls, diagnostic))
        assert runs[0] == runs[1], (index, enabled)
        results[runs[0][0][0]] += 1

result = {
    "evidence_kind": "authored_cleanup_sampler_differential",
    "base_commit": BASE, "source_path": PATH,
    "base_source_sha256": hashlib.sha256(original).hexdigest(),
    "candidate_source_sha256": hashlib.sha256(Path(PATH).read_bytes()).hexdigest(),
    "python": sys.version.split()[0], "authored_cases": len(cases),
    "comparisons_including_diagnostic_modes": len(cases) * 2,
    "outcome_counts": dict(results),
    "identical_return_values_or_exception_types_and_args": True,
    "identical_proc_read_order_and_capacity_calls": True,
    "identical_legacy_diagnostics_after_new_context_removed": True,
    "new_native_execution": False, "actual_saved_native_scoring": False,
    "qualification_admission": "none",
}
print(json.dumps(result, indent=2, sort_keys=True))
