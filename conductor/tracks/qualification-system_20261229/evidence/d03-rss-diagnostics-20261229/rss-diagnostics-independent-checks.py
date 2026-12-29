"""Independent authored differential checks; no models or saved-response scoring."""
import ast
import copy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import types
from unittest.mock import patch

ROOT = Path('/workspace/scratch/d0fb80ffd22f')
REPO = ROOT / 'models-lang-rss-diagnostics'
BASE = 'f07555443d26459ffb6412c210e59b44034e4f63'
SOURCE = 'training/decision_models/liquid_cpu_isolation.py'
sys.path.insert(0, str(REPO))
from training.decision_models import liquid_cpu_isolation as candidate
from training.tests.test_liquid_cpu_isolation import proc_tree

base_bytes = subprocess.check_output(['git', 'show', BASE + ':' + SOURCE], cwd=REPO)
baseline = types.ModuleType('training.decision_models._review_baseline_isolation')
baseline.__package__, baseline.__file__ = 'training.decision_models', str(REPO / SOURCE)
exec(compile(base_bytes, BASE + ':' + SOURCE, 'exec'), baseline.__dict__)


def observe(module, status, *, descendant=True, threads=None, children=None, errors=None):
    statuses = {11: 'State:\tS (sleeping)\nVmRSS:\t100 kB\n', 12: status} if descendant else {11: status}
    children = {11: [12], **(children or {})} if descendant else children or {}
    trace, detail = [], {}
    with proc_tree(statuses, children, threads=threads, errors=errors):
        read, iterate = Path.read_text, Path.iterdir

        def capture_read(path, *args, **kwargs):
            trace.append(('read', str(path)))
            return read(path, *args, **kwargs)

        def capture_list(path):
            trace.append(('list', str(path)))
            return iterate(path)

        with patch.object(Path, 'read_text', capture_read), patch.object(Path, 'iterdir', capture_list):
            try:
                value = module._process_tree_rss(11, diagnostic=detail) if module is candidate else module._process_tree_rss(11)
                outcome, exception = ('return', value), None
            except Exception as error:
                outcome, exception = ('raise', type(error).__name__, str(error)), error
    return outcome, trace, detail, exception


cases = []
states = ['R (running)', 'S (sleeping)', 'D (disk sleep)', 'T (stopped)', 't (tracing stop)',
          'X (dead)', 'Z (zombie)', 'P (parked)', 'I (idle)', 'PRIVATE_STATE', None, 'duplicate']
rss_fields = ['', 'VmRSS:\t40 kB\n', 'VmRSS:\t0 kB\n', 'VmRSS:\t-1 kB\n',
              'VmRSS:\tPRIVATE_INTEGER kB\n', 'VmRSS:\t40 MB\n', 'VmRSS:\t40 kB extra\n',
              'VmRSS:\t40 kB\nVmRSS:\t41 kB\n']
for state in states:
    for rss in rss_fields:
        status = ('' if state is None else 'State:\tS (sleeping)\n' * 2 if state == 'duplicate' else f'State:\t{state}\n') + rss
        cases.extend((status, {'descendant': descendant}) for descendant in (False, True))
for state in ('Z (zombie)', 'X (dead)'):
    for tids in ([], [12], [12, 13], list(range(12, 150))):
        for child_ids in ([], [13], [13] * 150):
            cases.append((f'State:\t{state}\n', {'threads': {12: tids}, 'children': {12: child_ids}}))
for child_ids in (['PRIVATE_PID'], [-1], [0], [11], [12], [12, 12], [2147483648]):
    cases.append(('State:\tS (sleeping)\nVmRSS:\t40 kB\n', {'children': {12: child_ids}}))
for path in ('/proc/11/status', '/proc/12/status', '/proc/12/task', '/proc/12/task/12/children'):
    for error_type in (FileNotFoundError, PermissionError, OSError, ValueError, RuntimeError):
        cases.append(('State:\tS (sleeping)\nVmRSS:\t40 kB\n', {'errors': {path: error_type('PRIVATE_EXCEPTION')}}))
for status, kwargs in cases:
    old, new = observe(baseline, status, **kwargs), observe(candidate, status, **kwargs)
    assert old[:2] == new[:2], (status, kwargs, old[:2], new[:2])
    assert 'PRIVATE_' not in json.dumps(new[2]), new[2]
    assert len(json.dumps(new[2])) < 450, new[2]
    if kwargs.get('errors'):
        assert old[3] is new[3], 'The original read exception instance changed'

optional_read_cases = 0
for payload in (b'State:\tZ (zombie)\nPRIVATE_FIELD\n', b'State:\tS (sleeping)\n', b'\xff', b'PRIVATE_FIELD' * 1000):
    requests = []

    class LimitedRead(io.BytesIO):
        def read(self, size=-1):
            requests.append(size)
            return super().read(size)

    detail = {}
    with patch.object(Path, 'stat', return_value=object()), patch.object(Path, 'open', return_value=LimitedRead(payload)):
        try:
            candidate._require_vanished_pid(11, diagnostics=detail)
            raise AssertionError('A present PID was admitted')
        except ValueError as error:
            assert str(error) == 'terminal_transition_worker_still_present'
    assert requests == [4097], requests
    assert 'PRIVATE_' not in json.dumps(detail) and len(json.dumps(detail)) < 450
    optional_read_cases += 1
for error in (FileNotFoundError('PRIVATE_EXCEPTION'), PermissionError('PRIVATE_EXCEPTION'),
              UnicodeError('PRIVATE_EXCEPTION'), OSError('PRIVATE_EXCEPTION'), RuntimeError('PRIVATE_EXCEPTION'), KeyboardInterrupt()):
    detail = {}
    with patch.object(Path, 'stat', return_value=object()), patch.object(Path, 'open', side_effect=error):
        try:
            candidate._require_vanished_pid(11, diagnostics=detail)
            raise AssertionError('A present PID was admitted after a read error')
        except ValueError as actual:
            assert str(actual) == 'terminal_transition_worker_still_present'
    assert 'PRIVATE_' not in json.dumps(detail)
    optional_read_cases += 1
for stat_error in (FileNotFoundError('PRIVATE_STAT'), PermissionError('PRIVATE_STAT')):
    with patch.object(Path, 'stat', side_effect=stat_error), patch.object(Path, 'open') as opened:
        if isinstance(stat_error, FileNotFoundError):
            candidate._require_vanished_pid(11, diagnostics={})
        else:
            try:
                candidate._require_vanished_pid(11, diagnostics={})
                raise AssertionError('A failed required stat was admitted')
            except PermissionError as actual:
                assert actual is stat_error
        opened.assert_not_called()
    optional_read_cases += 1

old_nodes = {n.name: n for n in ast.parse(base_bytes).body if isinstance(n, ast.FunctionDef)}
new_nodes = {n.name: n for n in ast.parse((REPO / SOURCE).read_bytes()).body if isinstance(n, ast.FunctionDef)}
unchanged = ['service_command', '_memory_within_limits', '_deadline_reason', '_terminal_memory',
             '_cleanup', '_service_memory_observation', '_disappearance_readback']
for name in unchanged:
    assert ast.dump(old_nodes[name], include_attributes=False) == ast.dump(new_nodes[name], include_attributes=False), name


class RemoveDiagnosticProjection(ast.NodeTransformer):
    def visit_Assign(self, node):
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'rss_diagnostic':
            return None
        return self.generic_visit(node)

    def visit_Call(self, node):
        if isinstance(node.func, ast.Name) and node.func.id in ('_process_tree_rss', '_require_vanished_pid'):
            node.keywords = [kw for kw in node.keywords if kw.arg not in ('diagnostic', 'diagnostics')]
        return self.generic_visit(node)

    def visit_Dict(self, node):
        pairs = [(k, v) for k, v in zip(node.keys, node.values) if not (isinstance(k, ast.Constant) and k.value == 'diagnostic')]
        node.keys, node.values = [p[0] for p in pairs], [p[1] for p in pairs]
        return self.generic_visit(node)


for name in ('monitor_service', '_terminal_transition'):
    projected = RemoveDiagnosticProjection().visit(copy.deepcopy(new_nodes[name]))
    assert ast.dump(old_nodes[name], include_attributes=False) == ast.dump(projected, include_attributes=False), name
result = {
    'base_commit': BASE, 'source_sha256': hashlib.sha256((REPO / SOURCE).read_bytes()).hexdigest(),
    'baseline_sha256': hashlib.sha256(base_bytes).hexdigest(), 'authored_rss_differential_cases': len(cases),
    'equal_outcomes_exception_messages_and_read_order': True, 'original_read_exception_instances_preserved': True,
    'optional_read_and_presence_cases': optional_read_cases, 'optional_read_requested_bytes': 4097,
    'unchanged_gate_function_asts': unchanged, 'orchestration_asts_equal_after_removing_only_diagnostic_projection': True,
    'native_execution': False, 'native_saved_response_scoring': False,
}
(ROOT / 'agent-reports/rss-diagnostics-independent-checks.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
