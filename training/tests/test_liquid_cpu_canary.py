"""Functional runner fault cases with fictional data; no assets or inference."""
from __future__ import annotations

import copy
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import signal
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from models_lang_decisions.contract import ContractError, normalize_response, validate_run
from tests.test_liquid_admission import fictional_admission
from training.decision_models import liquid_cpu_canary as cpu
from training.decision_models import liquid_issue_canary as frozen
from training.tests.test_liquid_issue_canary import fictional_responses


class LiquidCpuCanaryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.parent = Path(self.temporary.name)
        self.work = self.parent / 'experiment'
        self.condition, self.bundle = cpu.condition_and_bundle()
        self.ready = fictional_admission(self.bundle)
        self.context = self.ready['runner_context']
        self.hardware = {**self.ready['hardware'], 'parent_netns': 'net:[fictional]', 'passed': True}

    def reserve(self):
        return cpu.reserve(self.work, self.condition, self.bundle, self.context, self.hardware)

    def test_default_plan_and_explicitly_disabled_run_perform_no_process_or_network_work(self):
        with patch.object(cpu.subprocess, 'run') as launch, patch.object(cpu.subprocess, 'check_output') as git:
            report = cpu.plan()
            self.assertEqual(report['execution_enabled'], self.condition['execution_enabled'])
            self.assertFalse(report['model_executed'])
            self.assertEqual(report['planned_requests'], 8)
            self.assertEqual(report['planned_answers'], 100)
            disabled = {**self.condition, 'execution_enabled': False}
            with patch.object(cpu, 'condition_and_bundle', return_value=(disabled, self.bundle)):
                with self.assertRaisesRegex(ContractError, 'liquid_execution_disabled'):
                    cpu.execute(self.work)
        launch.assert_not_called()
        git.assert_not_called()
        self.assertFalse(self.work.exists())

    def test_enabled_condition_requires_explicit_use_specific_rights_basis(self):
        path = self.parent / 'condition.json'
        candidate = copy.deepcopy(self.condition)
        candidate['execution_enabled'] = True
        candidate['rights'].update(disposition='held_use_specific_eligibility_unresolved', use_basis=None)
        path.write_text(json.dumps(candidate))
        with self.assertRaisesRegex(ContractError, 'liquid_rights_unresolved'):
            cpu.condition_and_bundle(path)
        candidate['rights'].update(disposition='synthetic_research_permitted',
                                   use_basis='Fictional test declaration; not real permission.')
        path.write_text(json.dumps(candidate))
        self.assertTrue(cpu.condition_and_bundle(path)[0]['execution_enabled'])
        candidate['execution_enabled'] = False
        path.write_text(json.dumps(candidate))
        self.assertFalse(cpu.condition_and_bundle(path)[0]['execution_enabled'])

    def test_condition_cannot_change_frozen_bytes_or_budget(self):
        path = self.parent / 'condition.json'
        for key, value in [('bundle_sha256', '0' * 64), ('protocol_sha256', '1' * 64),
                           ('maximum_spend_usd', 1), ('asset_acquisition_seconds', 900),
                           ('manual_dispatch_only', False)]:
            with self.subTest(key=key):
                candidate = {**self.condition, key: value}
                path.write_text(json.dumps(candidate))
                with self.assertRaises(ContractError):
                    cpu.condition_and_bundle(path)

    def test_public_first_manual_main_context_is_exact(self):
        environment = {
            'GITHUB_REPOSITORY': 'edithatogo/models_lang', 'GITHUB_REPOSITORY_ID': '1255096671',
            'GITHUB_EVENT_NAME': 'workflow_dispatch', 'GITHUB_REF': 'refs/heads/main',
            'GITHUB_RUN_ATTEMPT': '1', 'RUNNER_ENVIRONMENT': 'github-hosted',
            'RUNNER_OS': 'Linux', 'RUNNER_ARCH': 'X64', 'DECISION_RUNNER_LABEL': 'ubuntu-24.04',
            'LIQUID_CANARY_EXECUTE': 'true', 'GITHUB_RUN_ID': '12345', 'GITHUB_SHA': 'a' * 40,
        }
        event = {'repository': {'id': 1255096671, 'full_name': 'edithatogo/models_lang',
                                'visibility': 'public', 'private': False, 'fork': False,
                                'archived': False, 'default_branch': 'main'},
                 'inputs': {'execute_cpu_canary': 'true'}}
        self.assertEqual(cpu.github_context(event, environment, 'a' * 40)['maximum_spend_usd'], 0)
        for key, value in [('GITHUB_RUN_ATTEMPT', '2'), ('GITHUB_EVENT_NAME', 'pull_request'),
                           ('RUNNER_ENVIRONMENT', 'self-hosted'), ('GITHUB_REF', 'refs/heads/test'),
                           ('LIQUID_CANARY_EXECUTE', 'false'), ('GITHUB_REPOSITORY_ID', '42')]:
            with self.subTest(key=key), self.assertRaises(ContractError):
                cpu.github_context(event, {**environment, key: value}, 'a' * 40)
        for property_name in ('private', 'fork', 'archived'):
            changed = copy.deepcopy(event)
            changed['repository'][property_name] = True
            with self.subTest(property=property_name), self.assertRaises(ContractError):
                cpu.github_context(changed, environment, 'a' * 40)
        with self.assertRaisesRegex(ContractError, 'liquid_checkout_identity'):
            cpu.github_context(event, environment, 'b' * 40)

    def test_reservation_preserves_eight_rows_and_cannot_be_reused(self):
        report = self.reserve()
        self.assertEqual(report['native_request_attempts'], 0)
        self.assertEqual(len(report['records']), 8)
        self.assertEqual({row['status'] for row in report['records']}, {'not_attempted'})
        original = (self.work / 'receipt.json').read_bytes()
        with self.assertRaises(FileExistsError):
            self.reserve()
        self.assertEqual((self.work / 'receipt.json').read_bytes(), original)

    def test_stale_partial_cannot_block_atomic_recovery_or_replace_final(self):
        self.work.mkdir()
        path = self.work / 'native-run.json'
        (self.work / 'native-run.json.tmp').write_bytes(b'partial old staging data')
        (self.work / '.native-run.json.old.partial').write_bytes(b'incomplete')
        cpu.checkpoint(path, {'status': 'recovered'}, exclusive=True)
        with self.assertRaises(FileExistsError):
            cpu.checkpoint(path, {'status': 'overwritten'}, exclusive=True)
        self.assertEqual(cpu.read_json(path), {'status': 'recovered'})
        self.assertEqual((self.work / '.native-run.json.old.partial').read_bytes(), b'incomplete')

    def test_actual_asset_verification_rejects_changed_bytes(self):
        path = self.parent / 'fixture.bin'
        path.write_bytes(b'fictional bytes')
        expected = {'filename': path.name, 'bytes': path.stat().st_size,
                    'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        self.assertTrue(cpu.verify_asset(path, expected)['verified'])
        path.write_bytes(b'fictional bytex')
        with self.assertRaisesRegex(ContractError, 'liquid_asset_digest'):
            cpu.verify_asset(path, expected)

    def test_complete_token_count_sums_all_questions_and_keeps_repetition_order(self):
        from training.decision_models import liquid_prompt_tokens as prompts
        metadata = SimpleNamespace(template_sha256='d' * 64, tokenizer_vocab_size=2000)
        labels = {name: index for index, name in enumerate('ABCDEFGHI')}

        def rendered(request, _metadata, *, label_tokens):
            self.assertEqual(label_tokens, labels)
            return [{'question_id': name, 'text': name,
                     'utf8_sha256': hashlib.sha256(name.encode()).hexdigest()}
                    for name in request['questions']]

        tokenize = Mock(return_value={'tokens': list(range(10))})
        with patch.object(prompts, 'validate_label_tokens', return_value=labels), \
             patch.object(prompts, 'render_request', side_effect=rendered):
            result = cpu.tokenize_bundle(self.bundle, metadata, tokenize)
        self.assertEqual([r['complete_input_tokens'] for r in result['records']],
                         [110, 120, 130, 140, 140, 130, 120, 110])
        self.assertEqual([r['case_id'] for r in result['records']], [r['case_id'] for r in self.bundle['requests']])
        self.assertEqual(sum(len(r['questions']) for r in result['records']), 100)
        self.assertFalse(result['inference_performed'])
        self.assertEqual(tokenize.call_count, len(prompts.LABEL_PROBES) + 50)
        for call in tokenize.call_args_list[len(prompts.LABEL_PROBES):]:
            self.assertFalse(call.args[0]['add_special'])
            self.assertTrue(call.args[0]['parse_special'])

    def test_individually_fitting_questions_still_reject_complete_token_overflow(self):
        from training.decision_models import liquid_prompt_tokens as prompts
        metadata = SimpleNamespace(template_sha256='d' * 64, tokenizer_vocab_size=3000)
        labels = {name: index for index, name in enumerate('ABCDEFGHI')}
        rendered = [{'question_id': name, 'text': name, 'utf8_sha256': 'e' * 64}
                    for name in self.bundle['requests'][0]['request']['questions']]
        with patch.object(prompts, 'validate_label_tokens', return_value=labels), \
             patch.object(prompts, 'render_request', return_value=rendered):
            with self.assertRaisesRegex(ContractError, 'liquid_complete_input_tokens'):
                cpu.tokenize_bundle(self.bundle, metadata, lambda _: {'tokens': list(range(1000))})

    def test_zero_boolean_or_out_of_vocabulary_token_counts_fail(self):
        from training.decision_models import liquid_prompt_tokens as prompts
        metadata = SimpleNamespace(template_sha256='d' * 64, tokenizer_vocab_size=100)
        rendered = [{'question_id': 'category', 'text': 'fictional', 'utf8_sha256': 'f' * 64}]
        labels = {name: index for index, name in enumerate('ABCDEFGHI')}
        for invalid in ([], [True], [100], [-1], [0] * 8193):
            with self.subTest(tokens=str(invalid)[:40]), \
                 patch.object(prompts, 'validate_label_tokens', return_value=labels), \
                 patch.object(prompts, 'render_request', return_value=rendered):
                with self.assertRaisesRegex(ContractError, 'liquid_prompt_token_count'):
                    cpu.tokenize_bundle(self.bundle, metadata, lambda _: {'tokens': invalid})

    def test_launcher_admission_shape_matches_typed_validator(self):
        report = self.reserve()
        metadata = SimpleNamespace(template_sha256=self.ready['runtime']['named_template_sha256'])
        assets = {'model': self.ready['verified_assets']['model'],
                  'runtime_archive': self.ready['verified_assets']['runtime_archive']}
        actual = cpu.make_admission(report, assets, self.ready['verified_assets']['runtime_binary'],
                                    self.ready['verified_assets']['runtime_dependencies'], metadata,
                                    self.ready['tokenization'], self.ready['memory_enforcement'])
        self.assertEqual(actual['bundle_sha256'], cpu.FROZEN_BUNDLE_SHA256)
        self.assertEqual(actual['runtime']['argv_sha256'], cpu.SERVER_ARGUMENTS_SHA256)
        self.assertEqual(actual['tokenization'], self.ready['tokenization'])

    def test_interruption_retains_completed_raw_and_unknown_active_and_unattempted(self):
        report = self.reserve()
        report['admission'] = self.ready
        report['native_request_attempts'] = 2
        first = self.bundle['requests'][0]
        raw = fictional_responses(self.bundle)[first['case_id']]
        raw['usage'] = {'input_tokens': self.ready['tokenization']['records'][0]['complete_input_tokens'],
                        'output_tokens': 0}
        report['records'][0].update(status='response', raw_response=raw,
                                   normalized=normalize_response(first['request'], raw,
                                                                 score_semantics=frozen.SEMANTICS),
                                   latency_ms=1.25)
        report['records'][1]['status'] = 'in_progress_unknown_if_interrupted'
        with patch.object(cpu, 'local_json') as transport:
            run = cpu.interrupted_run(self.bundle, report)
        transport.assert_not_called()
        validate_run(self.bundle, run)
        self.assertEqual(run['attempted_requests'], 2)
        self.assertEqual(run['valid_responses'], 1)
        self.assertTrue(run['inference_executed'])
        self.assertEqual(run['records'][0]['raw_response'], raw)
        self.assertEqual(run['records'][1]['error'], 'supervisor_interrupted_outcome_unknown')
        self.assertEqual(len(run['records']), 8)
        self.assertTrue(all(row['error'] == 'not_attempted_after_supervisor_stop' for row in run['records'][2:]))

    def test_recovery_cannot_weaken_native_input_or_output_usage_checks(self):
        report = self.reserve()
        report['admission'] = self.ready
        report['native_request_attempts'] = 1
        first = self.bundle['requests'][0]
        raw = fictional_responses(self.bundle)[first['case_id']]
        expected = self.ready['tokenization']['records'][0]['complete_input_tokens']
        for usage in ({'input_tokens': expected + 1, 'output_tokens': 0},
                      {'input_tokens': expected, 'output_tokens': 1}):
            raw['usage'] = usage
            report['records'][0].update(status='response', raw_response=raw,
                                       normalized=normalize_response(first['request'], raw,
                                                                     score_semantics=frozen.SEMANTICS),
                                       latency_ms=1.25)
            with self.subTest(usage=usage), self.assertRaisesRegex(ContractError, 'liquid_native_.*usage_mismatch'):
                cpu.interrupted_run(self.bundle, report)

    def test_pre_inference_failure_cannot_become_live_evidence(self):
        report = self.reserve()
        run = cpu.interrupted_run(self.bundle, report)
        self.assertEqual(run['execution_mode'], 'preflight')
        self.assertFalse(run['inference_executed'])
        self.assertEqual(run['attempted_requests'], 0)
        self.assertEqual(run['valid_responses'], 0)

    def test_metadata_failure_persists_reason_and_observation_before_any_process_or_request(self):
        from training.decision_models import liquid_cpu_isolation as isolation
        from training.decision_models import liquid_prompt_tokens as prompts
        from training.tests.test_liquid_prompt_tokens import fields, metadata

        report = self.reserve()
        report['service_unit'] = 'liquid-canary-12345.service'
        cpu.checkpoint(self.work / 'receipt.json', report)
        assets = self.work / 'assets'
        assets.mkdir()
        entries = [(key, kind, 'fictional mismatch' if key == prompts.TEMPLATE_KEY else item)
                   for key, kind, item in fields()]
        (assets / frozen.RUNTIME_REFERENCE['model_asset']['filename']).write_bytes(metadata(entries))
        cpu.checkpoint(self.work / 'assets.json', {})
        memory = {**self.ready['memory_enforcement'], 'verified': True}
        with patch.object(isolation, 'service_memory', return_value=memory), \
             patch.object(cpu, 'verify_asset'), patch.object(cpu, 'verify_extracted_files'), \
             patch.object(cpu.subprocess, 'run') as version, patch.object(cpu.subprocess, 'Popen') as process, \
             patch.object(cpu, 'local_json') as transport:
            self.assertEqual(cpu.worker(self.work), 1)
        version.assert_not_called()
        process.assert_not_called()
        transport.assert_not_called()
        report = cpu.read_json(self.work / 'receipt.json')
        self.assertEqual(report['failure_kind'], 'systemone_template_mismatch')
        self.assertEqual(report['failure_phase'], 'metadata_validation')
        self.assertEqual(report['native_request_attempts'], 0)
        self.assertEqual({row['status'] for row in report['records']}, {'not_attempted'})
        self.assertEqual(report['server_cleanup']['status'], 'not_started')
        diagnostic = cpu.read_json(self.work / 'metadata.json')
        self.assertFalse(diagnostic['metadata_admitted'])
        self.assertTrue(diagnostic['metadata_read_complete'])
        self.assertEqual(cpu.finish(self.work, {'status': 'failed'}), 1)
        manifest = cpu.read_json(self.work / 'manifest.json')
        self.assertEqual(manifest['files']['metadata.json']['sha256'], cpu.sha256(self.work / 'metadata.json'))

    def test_final_failure_preserves_complete_denominator_and_hashes_only_evidence(self):
        self.reserve()
        (self.work / 'assets').mkdir()
        (self.work / 'assets' / 'weights.bin').write_bytes(b'never uploaded')
        (self.work / '.receipt.json.fixture.partial').write_bytes(b'incomplete fictional receipt')
        status = cpu.finish(self.work, {'status': 'failed', 'stop_reason': 'fictional_interruption'})
        self.assertEqual(status, 1)
        summary = cpu.read_json(self.work / 'summary.json')
        self.assertEqual(summary['planned_answers'], 100)
        self.assertEqual(summary['attempted_requests'], 0)
        self.assertEqual(summary['qualification_status'], 'unqualified')
        manifest = cpu.read_json(self.work / 'manifest.json')
        self.assertNotIn('assets', manifest['files'])
        self.assertNotIn('weights.bin', manifest['files'])
        self.assertIn('.receipt.json.fixture.partial', manifest['files'])
        for name, expected in manifest['files'].items():
            self.assertEqual(cpu.sha256(self.work / name), expected['sha256'])
        with self.assertRaises(FileExistsError):
            cpu.finish(self.work, {'status': 'passed'})

    def test_finalization_rejects_a_changed_actual_bundle_despite_matching_claimed_hash(self):
        self.reserve()
        bundle = copy.deepcopy(self.bundle)
        bundle['requests'].reverse()
        cpu.checkpoint(self.work / 'bundle.json', bundle)
        with self.assertRaisesRegex(ContractError, 'liquid_final_bundle_identity'):
            cpu.finish(self.work, {'status': 'passed'})

    def fictional_worker(self, *, bad_usage=False):
        """Exercise integration with invented assets, process and controller evidence."""
        from training.decision_models import liquid_cpu_isolation as isolation
        from training.decision_models import liquid_prompt_tokens as prompts

        report = self.reserve()
        report['service_unit'] = 'liquid-canary-12345.service'
        cpu.checkpoint(self.work / 'receipt.json', report)
        assets_dir = self.work / 'assets'
        assets_dir.mkdir()
        runtime = assets_dir / 'runtime'
        runtime.mkdir()
        binary = runtime / 'llama-server'
        binary.write_bytes(b'fictional executable; never executed')
        assets = {'model': self.ready['verified_assets']['model'],
                  'runtime_archive': self.ready['verified_assets']['runtime_archive'],
                  'binary': str(binary), 'runtime_directory': str(runtime), 'runtime_files': {}}
        cpu.checkpoint(self.work / 'assets.json', assets)
        enabled = copy.deepcopy(self.condition)
        enabled['execution_enabled'] = True
        metadata = SimpleNamespace(template_sha256=self.ready['runtime']['named_template_sha256'])
        memory = {**self.ready['memory_enforcement'], 'verified': True}
        replies = fictional_responses(self.bundle)
        calls = []
        for index, row in enumerate(self.bundle['requests']):
            replies[row['case_id']]['usage'] = {
                'input_tokens': self.ready['tokenization']['records'][index]['complete_input_tokens'],
                'output_tokens': 0,
            }
        if bad_usage:
            replies[self.bundle['requests'][1]['case_id']]['usage']['input_tokens'] += 1

        def local(path, payload=None, **_):
            if path == '/health':
                return {'status': 'ok'}
            self.assertEqual(path, '/v1/systemone')
            row = self.bundle['requests'][len(calls)]
            self.assertEqual(payload, row['request'])
            calls.append(row['case_id'])
            return replies[row['case_id']]

        process = Mock(pid=999995)
        process.poll.return_value = None
        original_resolve, original_read = Path.resolve, Path.read_bytes

        def resolved(path, *args, **kwargs):
            if str(path) == '/proc/999995/exe':
                return original_resolve(binary)
            if str(path) == '/proc/999995/cwd':
                return original_resolve(assets_dir)
            return original_resolve(path, *args, **kwargs)

        def read(path):
            if str(path) == '/proc/999995/cmdline':
                return b'\0'.join([os.fsencode(str(binary)), *(arg.encode() for arg in cpu.SERVER_ARGUMENTS)]) + b'\0'
            if str(path) == '/proc/999995/cgroup':
                return original_read(Path('/proc/self/cgroup'))
            return original_read(path)

        with ExitStack() as stack:
            stack.enter_context(patch.object(cpu, 'condition_and_bundle', return_value=(enabled, self.bundle)))
            stack.enter_context(patch.object(isolation, 'service_memory', return_value=memory))
            stack.enter_context(patch.object(cpu, 'verify_asset'))
            stack.enter_context(patch.object(cpu, 'verify_extracted_files'))
            stack.enter_context(patch.object(prompts, 'read_metadata', return_value=metadata))
            stack.enter_context(patch.object(cpu.subprocess, 'run', return_value=SimpleNamespace(
                returncode=0, stdout=b'version: 0.8.0 (build 11960, commit 8642541b)\n', stderr=b'')))
            stack.enter_context(patch.object(cpu.subprocess, 'Popen', return_value=process))
            stack.enter_context(patch.object(cpu.socket, 'socket'))
            stack.enter_context(patch.object(Path, 'resolve', resolved))
            stack.enter_context(patch.object(Path, 'read_bytes', read))
            stack.enter_context(patch.object(cpu, 'mounted_dependencies',
                                             return_value=self.ready['verified_assets']['runtime_dependencies']))
            stack.enter_context(patch.object(cpu, 'tokenize_bundle', return_value=self.ready['tokenization']))
            stack.enter_context(patch.object(cpu, 'local_json', side_effect=local))
            cleanup = stack.enter_context(patch.object(cpu, 'stop_server', return_value={
                'status': 'passed', 'owned_group_gone': True, 'listener_gone': True, 'elapsed_seconds': 0.1}))
            result = cpu.worker(self.work)
            cleanup.assert_called_once_with(process)
        return result, calls

    def test_complete_mocked_worker_preserves_all_answers_and_terminal_receipts(self):
        result, calls = self.fictional_worker()
        self.assertEqual(result, 0)
        self.assertEqual(len(calls), 8)
        report = cpu.read_json(self.work / 'receipt.json')
        self.assertEqual(report['phase'], 'worker_complete')
        self.assertEqual(report['status'], 'completed')
        self.assertTrue(report['worker_terminal_memory']['verified'])
        self.assertIn('inference_completed_monotonic', report['runtime'])
        self.assertIsNone(report['runtime']['active_request_started_monotonic'])
        self.assertEqual(cpu.finish(self.work, {'status': 'passed'}), 0)
        self.assertEqual(cpu.read_json(self.work / 'summary.json')['validated_answers'], 100)

    def test_mocked_native_usage_mismatch_stops_later_calls_and_preserves_raw(self):
        result, calls = self.fictional_worker(bad_usage=True)
        self.assertEqual(result, 1)
        self.assertEqual(len(calls), 2)
        report = cpu.read_json(self.work / 'receipt.json')
        run = cpu.read_json(self.work / 'native-run.json')
        self.assertEqual(run['valid_responses'], 1)
        self.assertEqual(run['attempted_requests'], 2)
        self.assertEqual(run['records'][1]['status'], 'error')
        self.assertEqual(run['records'][1]['raw_response'], report['records'][1]['raw_response'])
        self.assertIsNotNone(run['records'][1]['raw_response'])
        self.assertEqual(cpu.finish(self.work, {'status': 'passed'}), 1)

    def test_absolute_deadline_stops_a_trickling_or_blocked_body(self):
        old_handler = signal.getsignal(signal.SIGALRM)
        started = time.monotonic()
        with self.assertRaises(TimeoutError):
            with cpu.absolute_deadline(0.03):
                time.sleep(0.25)
        self.assertLess(time.monotonic() - started, 0.2)
        self.assertEqual(signal.getitimer(signal.ITIMER_REAL), (0.0, 0.0))
        self.assertEqual(signal.getsignal(signal.SIGALRM), old_handler)

    def test_request_timer_includes_pre_call_checkpoint_and_rejects_late_completion(self):
        self.assertEqual(cpu.remaining_native_seconds(100, 80, 159), 1)
        self.assertEqual(cpu.remaining_native_seconds(540, 80, 559), 1)
        with self.assertRaisesRegex(ContractError, 'liquid_request_deadline'):
            cpu.remaining_native_seconds(100, 80, 160.001)
        with self.assertRaisesRegex(ContractError, 'liquid_aggregate_deadline'):
            cpu.remaining_native_seconds(540, 80, 560.001)

    def test_error_after_possible_inference_does_not_claim_no_execution(self):
        with patch.object(cpu, 'execute', side_effect=OSError('fictional finalization failure')), \
             patch('builtins.print') as output:
            self.assertEqual(cpu.main(['run', '--work', str(self.work)]), 2)
        report = json.loads(output.call_args.args[0])
        self.assertNotIn('model_executed', report)
        self.assertEqual(report['execution_observation'], 'consult_durable_receipt_or_unknown')


if __name__ == '__main__':
    unittest.main()
