"""Software-only preparation/replay; invented responses are never native evidence."""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from models_lang_decisions.contract import ContractError, canonical_bytes, digest_request, validate_run
from models_lang_decisions.runner import run_bundle
from training.decision_models import liquid_issue_canary as canary


def fictional_responses(bundle):
    """Exercise all primitives with a median that differs from its expectation."""
    responses = {}
    for row in bundle['requests']:
        answers = {}
        for name, question in row['request']['questions'].items():
            if question['type'] == 'choice':
                options = list(question['criteria'])
                probabilities = dict.fromkeys(options, 0.0)
                probabilities.update({options[0]: 0.75, options[1]: 0.25})
                answers[name] = {'type': 'choice', 'choice': options[0],
                                 'probabilities': probabilities, 'confidence': 0.7}
            elif question['type'] == 'noul':
                answers[name] = {'type': 'noul', 'noul': 0.6, 'confidence': 0.7}
            else:
                answers[name] = {
                    'type': 'score', 'score': 1, 'confidence': 0.7,
                    'probabilities': {'0': 0.4, '1': 0.2, '2': 0.1, '3': 0.15, '4': 0.15},
                    'legend': dict(zip(map(str, range(5)), question['criteria'])),
                }
        responses[row['case_id']] = {
            'model': bundle['model_alias'], 'answers': answers,
            'usage': {'input_tokens': 512, 'output_tokens': len(answers)},
        }
    return responses


class LiquidIssueCanaryTests(unittest.TestCase):
    def setUp(self):
        self.protocol = json.loads((canary.CANARY / 'protocol.json').read_bytes())
        self.fixture = json.loads((canary.CANARY / 'fixtures.json').read_bytes())
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)

    def write_inputs(self, protocol=None, fixture=None, *, bind_fixture=True):
        protocol = copy.deepcopy(self.protocol if protocol is None else protocol)
        fixture = self.fixture if fixture is None else fixture
        raw = (json.dumps(fixture, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
        if bind_fixture:
            protocol['fixture_sha256'] = hashlib.sha256(raw).hexdigest()
        (self.directory / 'fixtures.json').write_bytes(raw)
        (self.directory / 'protocol.json').write_text(json.dumps(protocol), encoding='utf-8')
        return self.directory

    def test_freezer_preserves_eight_ordered_requests_and_all_one_hundred_answers(self):
        bundle = canary.build_bundle()
        self.assertEqual(bundle['schema_version'], 2)
        self.assertEqual(bundle['candidate_id'], 'LiquidAI/d1-2B-GGUF')
        self.assertEqual(bundle['model_alias'], 'liquid-d1-q4-research')
        self.assertEqual(bundle['score_semantics'], 'liquid_lfm3_median')
        rows = bundle['requests']
        self.assertEqual(len(rows), 8)
        counts = [len(row['request']['questions']) for row in rows]
        self.assertEqual(counts, [11, 12, 13, 14, 14, 13, 12, 11])
        self.assertEqual(sum(counts), 100)
        self.assertEqual(len({row['case_id'] for row in rows}), 8)
        for first, second in zip(rows[:4], reversed(rows[4:])):
            self.assertEqual(first['request'], second['request'])
            self.assertEqual(first['request_sha256'], second['request_sha256'])
        for row in rows:
            self.assertEqual(row['request_sha256'], digest_request(row['request']))
            self.assertEqual(list(row['request']['questions'])[:5],
                             ['category', 'injection_or_abuse', 'severity', 'tracker_kind', 'tracker_intent'])
            self.assertEqual({q['type'] for q in row['request']['questions'].values()},
                             {'choice', 'noul', 'score'})

    def test_preflight_uses_shared_recorder_and_preserves_explicit_unknowns(self):
        with patch.object(canary, 'run_bundle', wraps=run_bundle) as record:
            result = canary.preflight()
        self.assertEqual(record.call_count, 1)
        self.assertEqual(record.call_args.kwargs['execution_mode'], 'preflight')
        self.assertEqual(result['preparation_status'], 'held')
        self.assertEqual(result['resource_fit'], 'unknown')
        self.assertFalse(result['tokenization_verified'])
        self.assertFalse(result['execution_enabled'])
        self.assertFalse(result['model_executed'])
        self.assertFalse(result['independent_labels_verified'])
        self.assertEqual(result['run']['attempted_requests'], 0)
        self.assertEqual(result['run']['valid_responses'], 0)
        self.assertEqual(result['run']['qualification_status'], 'unqualified')
        self.assertEqual(result['run']['schema_version'], 2)
        self.assertEqual(result['planned_requests'], 8)
        self.assertEqual(result['planned_answers'], 100)
        self.assertEqual(result['budgets'], self.protocol['budgets'])
        self.assertEqual(result['runtime_reference_sha256'],
                         hashlib.sha256(canonical_bytes(self.protocol['runtime_reference'])).hexdigest())
        self.assertEqual(result['complete_input_tokens'], None)
        self.assertIn('aggregate', result['input_token_budget_scope'])

    def test_replay_retains_native_median_usage_and_raw_response_without_inference(self):
        responses = fictional_responses(canary.build_bundle())
        original = copy.deepcopy(responses)
        result = canary.replay(responses)
        self.assertEqual(responses, original)
        self.assertEqual(result['run']['attempted_requests'], 8)
        self.assertEqual(result['run']['valid_responses'], 8)
        self.assertTrue(result['replay_complete'])
        self.assertEqual(result['validated_answers'], 100)
        for row in result['run']['records']:
            self.assertEqual(row['raw_response'], responses[row['case_id']])
            self.assertEqual(row['response'], responses[row['case_id']])
            severity = row['normalized']['answers']['severity']
            self.assertEqual(severity['score'], 1)
            self.assertAlmostEqual(severity['derived_expectation'], 1.45)
            self.assertEqual(severity['provider_confidence'], 0.7)
            self.assertEqual(row['normalized']['usage']['output_tokens'],
                             len(row['normalized']['answers']))
            self.assertIsNone(row['latency_ms'])
        self.assertEqual(result['run']['execution_mode'], 'replay')
        self.assertFalse(result['run']['inference_executed'])
        self.assertFalse(result['model_executed'])
        self.assertFalse(result['inference_authorized'])
        self.assertFalse(result['tokenization_verified'])
        self.assertEqual(result['qualification_status'], 'unqualified')

    def test_missing_invalid_and_later_saved_rows_keep_full_denominator(self):
        bundle = canary.build_bundle()
        responses = fictional_responses(bundle)
        first, second = [row['case_id'] for row in bundle['requests'][:2]]
        del responses[first]
        responses[second]['answers']['severity']['score'] = 1.45
        result = canary.replay(responses)
        records = result['run']['records']
        self.assertEqual(len(records), 8)
        self.assertEqual(records[0]['error'], 'missing_response')
        self.assertEqual(records[1]['status'], 'error')
        self.assertEqual(records[1]['raw_response'], responses[second])
        self.assertTrue(all(row['status'] == 'response' for row in records[2:]))
        self.assertEqual(result['planned_answers'], 100)
        self.assertEqual(result['run']['valid_responses'], 6)
        self.assertFalse(result['replay_complete'])

    def test_foreign_response_and_malformed_map_cannot_enter_recording(self):
        responses = fictional_responses(canary.build_bundle())
        responses['unplanned_case'] = {}
        for supplied in (responses, [], None, {'candidates_0:repeat_1': {'x': float('nan')}}):
            with self.subTest(kind=type(supplied).__name__):
                with patch.object(canary, 'run_bundle') as record:
                    with self.assertRaises(canary.CanaryError):
                        canary.replay(supplied)
                    record.assert_not_called()

    def test_current_cuda_or_nemotron_declarations_never_enable_liquid_live(self):
        bundle = canary.build_bundle()
        invoke = Mock()
        for admission in ({'schema_version': 1, 'hardware': {'cuda_available': True}},
                          {'schema_version': 2, 'execution_condition': 'nemotron_bf16_cpu_offload_v1'}):
            with self.subTest(admission=admission['schema_version']), self.assertRaises(ContractError):
                run_bundle(bundle, invoke, execution_mode='live', admission=admission)
        invoke.assert_not_called()

    def test_source_snapshot_state_policy_and_runtime_bindings_are_preserved(self):
        result = canary.preflight()
        self.assertEqual(result['source'], self.fixture['source'])
        cases = {row['case_id']: row for row in self.fixture['cases']}
        for row in result['bundle']['requests']:
            original = cases[row['source_case_id']]
            self.assertEqual(row['snapshot_sha256'], original['snapshot_sha256'])
            self.assertEqual(row['policy_sha256'], original['policy_sha256'])
            self.assertEqual(row['native_identity_sha256'], original['native_identity_sha256'])
            self.assertEqual(json.loads(row['request']['state']),
                             {key: original['snapshot'][key] for key in ('title', 'body', 'candidates')})

    def test_changed_policy_binding_invalidates_previously_recorded_ledger(self):
        previous = canary.preflight()
        changed = copy.deepcopy(self.fixture)
        changed['cases'][0]['policy_sha256'] = 'b' * 64
        directory = self.write_inputs(fixture=changed)
        next_bundle = canary.build_bundle(directory=directory)
        self.assertEqual(previous['bundle']['requests'][0]['request_sha256'],
                         next_bundle['requests'][0]['request_sha256'])
        self.assertNotEqual(previous['bundle']['fixture_sha256'], next_bundle['fixture_sha256'])
        with self.assertRaises(ContractError):
            validate_run(next_bundle, previous['run'])

    def test_stale_incomplete_reordered_and_nonresidual_fixtures_hold(self):
        def reordered(value):
            row = value['cases'][0]
            row['request']['questions'] = dict(reversed(list(row['request']['questions'].items())))
            row['request_sha256'] = digest_request(row['request'])

        changes = (
            lambda f: f['cases'].pop(),
            lambda f: f['cases'][0].__setitem__('candidate_count', 1),
            lambda f: f['cases'][0].__setitem__('snapshot_sha256', 'a' * 64),
            lambda f: f['cases'][0].__setitem__('request_sha256', 'a' * 64),
            lambda f: f['cases'][0].__setitem__('native_identity_sha256', 'a' * 64),
            lambda f: f['cases'][0]['native_identity'].__setitem__('runtime_sha256', 'a' * 64),
            lambda f: f['cases'][0]['snapshot'].__setitem__('scope', 'live'),
            lambda f: f['cases'][0]['snapshot'].__setitem__('fresh', False),
            lambda f: f['cases'][0]['snapshot'].__setitem__('native_disposition', 'resolved'),
            lambda f: f['cases'][0]['request'].__setitem__('state', '{"title":"changed"}'),
            lambda f: f['cases'][0].__setitem__('labels', {'category': 'documentation'}),
            reordered,
        )
        for index, mutate in enumerate(changes):
            changed = copy.deepcopy(self.fixture)
            mutate(changed)
            with self.subTest(index=index), patch.object(canary, 'run_bundle') as record:
                directory = self.write_inputs(fixture=changed)
                with self.assertRaises(canary.CanaryError):
                    canary.preflight(directory=directory)
                record.assert_not_called()

    def test_unbound_or_broadened_protocol_cannot_prepare_work(self):
        mutations = (
            lambda p: p.__setitem__('execution_enabled', True),
            lambda p: p.__setitem__('tokenization_verified', True),
            lambda p: p.__setitem__('resource_fit', 'verified'),
            lambda p: p.__setitem__('model_alias', 'another_model'),
            lambda p: p.__setitem__('checkpoint_revision', 'a' * 40),
            lambda p: p.__setitem__('score_semantics', 'expectation'),
            lambda p: p['runtime_reference'].__setitem__('source_revision', 'a' * 40),
            lambda p: p['runtime_reference']['model_asset'].__setitem__('sha256', 'a' * 64),
            lambda p: p['runtime_reference'].__setitem__('actual_runtime_verified', True),
            lambda p: p['budgets'].__setitem__('max_complete_input_tokens', 16384),
            lambda p: p['budgets'].__setitem__('gpu_layers', 1),
            lambda p: p['budgets'].__setitem__('max_requests', True),
            lambda p: p['repetitions'].__setitem__(1, p['repetitions'][0]),
        )
        for index, mutate in enumerate(mutations):
            changed = copy.deepcopy(self.protocol)
            mutate(changed)
            with self.subTest(index=index), self.assertRaises(canary.CanaryError):
                canary.build_bundle(directory=self.write_inputs(protocol=changed))

    def test_byte_bound_json_and_file_digests_fail_closed(self):
        directory = self.write_inputs(bind_fixture=False)
        path = directory / 'fixtures.json'
        path.write_bytes(path.read_bytes() + b'\n')
        with self.assertRaises(canary.CanaryError):
            canary.build_bundle(directory=directory)
        for raw in (b'{"schema_version":1,"schema_version":1}', b'{"x":NaN}',
                    b'', b'x' * (canary.MAX_FILE_BYTES + 1)):
            (directory / 'protocol.json').write_bytes(raw)
            with self.subTest(length=len(raw)), self.assertRaises(canary.CanaryError):
                canary.build_bundle(directory=directory)

    def test_cli_preflight_replay_and_invalid_json_are_stdout_only(self):
        environment = {**os.environ, 'PYTHONPATH': str(canary.ROOT / 'src')}
        command = [sys.executable, str(Path(canary.__file__).resolve())]
        before = {name: (canary.CANARY / name).read_bytes() for name in ('fixtures.json', 'protocol.json')}
        completed = subprocess.run(command, env=environment, capture_output=True, text=True, check=False)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(json.loads(completed.stdout)['preparation_status'], 'held')
        path = self.directory / 'responses.json'
        path.write_text(json.dumps(fictional_responses(canary.build_bundle())), encoding='utf-8')
        completed = subprocess.run(command + ['replay', '--responses', str(path)], env=environment,
                                   capture_output=True, text=True, check=False)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertFalse(json.loads(completed.stdout)['model_executed'])
        path.write_text('not json', encoding='utf-8')
        completed = subprocess.run(command + ['replay', '--responses', str(path)], env=environment,
                                   capture_output=True, text=True, check=False)
        self.assertEqual(completed.returncode, 2)
        self.assertEqual(json.loads(completed.stdout)['reason'], 'liquid_issue_canary_unverified')
        self.assertNotIn(str(path), completed.stdout)
        self.assertEqual(before, {name: (canary.CANARY / name).read_bytes() for name in before})


if __name__ == '__main__':
    unittest.main()
