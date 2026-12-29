"""Bridge fixtures and original receipt identities; no model or task scoring."""
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from models_lang_decisions import consumer_evaluation as intake
from training.decision_models import d03_wave_replay as replay
from training.decision_models import d03_wave as wave


def encoded(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class Archives(unittest.TestCase):
    def test_received_successful_wave_profile_binds_original_archives_and_manifests(self):
        """Check transport identities against retained receipts without task scoring."""
        root = Path(__file__).resolve().parents[2]
        evidence = root / 'conductor/tracks/qualification-system_20261229/evidence/native-d03-52557266059'
        originals = json.loads((evidence / 'artifact-receiving.json').read_bytes())
        profile = replay.PROFILES['d03-wave-52557266059-v1']
        observed = {}
        for original in originals:
            artifact = original['artifact']
            part = artifact['name'].split('-')[2]
            binding = profile['archives'][part]
            self.assertEqual(binding['artifact_id'], artifact['id'])
            self.assertEqual(binding['bytes'], artifact['size_in_bytes'])
            self.assertEqual('sha256:' + binding['sha256'], artifact['digest'])
            self.assertEqual(set(binding['members']), set(original['members']))
            self.assertEqual(profile['source'], artifact['workflow_run']['head_sha'])
            self.assertEqual(profile['run_id'], str(artifact['workflow_run']['id']))
            files = replay.verified_archive(evidence / original['local_file'], binding)
            for name, raw in files.items():
                directory, filename = name.split('/')
                observed.setdefault(directory.split('-')[2], {})[filename] = raw
        self.assertEqual(profile['attempt'], 1)
        self.assertEqual(set(observed), set(replay.COUNTS))
        for part, files in observed.items():
            with self.subTest(part=part):
                replay.verify_manifest(files)
                receipt = json.loads(files['receipt.json'])
                supervision = json.loads(files['supervision.json'])
                self.assertEqual(receipt['planned_calls'], replay.COUNTS[part])
                self.assertEqual(len(receipt['records']), replay.COUNTS[part])
                replay.verify_terminal(receipt, supervision)

    def fixture(self, directory, names=None):
        names = names or {'d03-wave-base-99/receipt.json': b'{"fictional":true}'}
        raw = io.BytesIO()
        with zipfile.ZipFile(raw, 'w') as archive:
            for name, content in names.items():
                archive.writestr(name, content)
        path = directory / 'base.zip'
        path.write_bytes(raw.getvalue())
        binding = {'artifact_id': 1, 'bytes': len(raw.getvalue()), 'sha256': sha(raw.getvalue()),
                   'members': sorted(names)}
        return path, binding

    def test_archive_bytes_and_all_member_bytes_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            path, binding = self.fixture(Path(directory))
            self.assertEqual(replay.verified_archive(path, binding),
                             {'d03-wave-base-99/receipt.json': b'{"fictional":true}'})
            for field, changed in [('bytes', binding['bytes'] + 1), ('sha256', '0' * 64),
                                   ('members', ['d03-wave-base-99/other.json'])]:
                with self.subTest(field=field), self.assertRaises(ValueError):
                    replay.verified_archive(path, {**binding, field: changed})

    def test_duplicate_paths_and_expansion_limits_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path, binding = self.fixture(Path(directory))
            with patch.object(replay, 'MAX_MEMBER_BYTES', 1), self.assertRaises(ValueError):
                replay.verified_archive(path, binding)
            for name in ('../receipt.json', '/receipt.json', 'd03-wave-base-99/../../receipt.json'):
                with self.subTest(name=name):
                    path, binding = self.fixture(Path(directory), {name: b'{}'})
                    with self.assertRaises(ValueError):
                        replay.verified_archive(path, binding)
            raw = io.BytesIO()
            with zipfile.ZipFile(raw, 'w') as archive:
                archive.writestr('d03-wave-base-99/receipt.json', b'{}')
                archive.writestr('d03-wave-base-99/receipt.json', b'{}')
            path.write_bytes(raw.getvalue())
            binding.update(bytes=len(raw.getvalue()), sha256=sha(raw.getvalue()),
                           members=['d03-wave-base-99/receipt.json'])
            with self.assertRaises(ValueError):
                replay.verified_archive(path, binding)

    def test_producer_manifest_must_match_every_original_json_member(self):
        files = {'receipt.json': b'{}', 'assets.json': b'{}', 'worker.log': b'log'}
        files['manifest.json'] = encoded({'files': {k: sha(v) for k, v in files.items() if k.endswith('.json')}})
        replay.verify_manifest(files)
        files['receipt.json'] = b'{"changed":true}'
        with self.assertRaises(ValueError):
            replay.verify_manifest(files)


class Rows(unittest.TestCase):
    def test_envelope_serialization_preserves_order_sensitive_request_identity(self):
        request = {'model': wave.IDENTITY['model_alias'], 'state': 'Fictional fixture',
                   'questions': {'z': {'type': 'noul', 'instructions': 'First question'},
                                 'a': {'type': 'noul', 'instructions': 'Second question'}}}
        before = wave.digest_request(request)
        roundtrip = json.loads(replay.encode({'records': [{'request': request}]}))
        self.assertEqual(wave.digest_request(roundtrip['records'][0]['request']), before)

    def test_failed_execution_retains_raw_row_and_original_status(self):
        plan = {'id': 'fixture', 'panel': 'R00', 'pair_sha256': 'a' * 64, 'body': 'Benign fixture'}
        record = {'id': 'fixture', 'panel': 'R00', 'pair_sha256': 'a' * 64,
                  'status': 'validated', 'yes_logit': '2.0', 'no_logit': '-1.5',
                  'score': '3.5', 'elapsed_seconds': 0.25}
        rows = replay.saved_rows('rank', [plan], [record])
        self.assertEqual(rows[0], {**plan, **record})
        self.assertEqual(record['status'], 'validated')

    def test_every_missing_slot_remains_and_duplicates_are_invalid(self):
        plans = [{'id': f'fixture-{i}', 'panel': 'R00', 'pair_sha256': str(i) * 64,
                  'body': 'Benign fixture'} for i in range(2)]
        rows = replay.saved_rows('rank', plans, [])
        self.assertEqual(len(rows), 2)
        self.assertEqual([row['status'] for row in rows], ['missing', 'missing'])
        self.assertTrue(all(row['score'] is None for row in rows))
        duplicate = [{k: v for k, v in plans[0].items() if k != 'body'} | {'status': 'attempted'}] * 2
        with self.assertRaises(ValueError):
            replay.saved_rows('rank', plans, duplicate)

    def test_mismatched_request_and_nonfinite_elapsed_are_rejected(self):
        plan = {'id': 'fixture', 'panel': 'P00', 'request_sha256': 'a' * 64,
                'request': {'model': wave.IDENTITY['model_alias']}}
        record = {'id': 'fixture', 'panel': 'P00', 'request_sha256': 'a' * 64,
                  'status': 'validated', 'raw_response': {}, 'elapsed_seconds': 0.25}
        for change in ({'request_sha256': 'b' * 64}, {'elapsed_seconds': float('nan')},
                       {'status': 'invented'}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                replay.saved_rows('base', [plan], [{**record, **change}])


class Terminal(unittest.TestCase):
    def fixture(self):
        unit = 'liquid-wave-base-99.service'
        properties = {'InvocationID': 'a' * 32, 'MainPID': '11', 'ExecMainPID': '11',
                      'ExecMainStartTimestampMonotonic': '9500000'}
        sample = {'verified': True, 'main_pid': 11, 'control_group': '/system.slice/' + unit,
                  'parent_netns': 'net:[1]', 'observed_monotonic': 20.5, 'properties': properties}
        receipt = {'status': 'completed', 'phase': 'worker_complete', 'service_unit': unit,
                   'parent_netns': 'net:[1]', 'worker_terminal_memory': sample,
                   'runtime': {'worker_started_monotonic': 10, 'load_started_monotonic': None,
                               'inference_started_monotonic': 12, 'inference_completed_monotonic': 20,
                               'active_request_started_monotonic': None}}
        supervision = {'unit': unit, 'status': 'passed', 'cleanup_confirmed': True,
                       'initial_properties': properties, 'cleanup': {'confirmed': True, 'elapsed_seconds': 1},
                       'observed_peak_rss_bytes': 123, 'observed_cgroup_peak_bytes': 456,
                       'before_stop_properties': {**properties, 'ExecMainStatus': '0', 'ExecMainCode': '1',
                                                  'Result': 'success', 'MainPID': '0', 'ControlPID': '0',
                                                  'ExecMainExitTimestampMonotonic': '21000000'},
                       'terminal_memory': {'verified': True, 'memory_peak_bytes': 456, 'worker_snapshot': sample,
                                           'memory_events': {'oom': 0, 'oom_kill': 0}}}
        return receipt, supervision

    def test_worker_snapshot_identity_cleanup_and_service_deadline_are_bound(self):
        for fault in ('snapshot_missing', 'snapshot_changed', 'invocation', 'cleanup', 'service_deadline'):
            receipt, supervision = self.fixture()
            if fault == 'snapshot_missing': receipt.pop('worker_terminal_memory')
            elif fault == 'snapshot_changed':
                supervision['terminal_memory']['worker_snapshot'] = {**receipt['worker_terminal_memory'], 'main_pid': 12}
            elif fault == 'invocation': supervision['before_stop_properties']['InvocationID'] = 'b' * 32
            elif fault == 'cleanup': supervision['cleanup']['confirmed'] = False
            else: supervision['before_stop_properties']['ExecMainStartTimestampMonotonic'] = '1'
            if fault == 'service_deadline':
                receipt['runtime'].update(worker_started_monotonic=639, inference_started_monotonic=640,
                                          inference_completed_monotonic=641)
                receipt['worker_terminal_memory']['observed_monotonic'] = 641.5
                supervision['before_stop_properties']['ExecMainExitTimestampMonotonic'] = '642000000'
            with self.subTest(fault=fault), self.assertRaises((ValueError, KeyError)):
                replay.verify_terminal(receipt, supervision)

    def test_terminal_resource_success_requires_all_original_gates(self):
        receipt, supervision = self.fixture()
        replay.verify_terminal(receipt, supervision)
        for field, value in [('status', 'failed'), ('cleanup_confirmed', False),
                             ('observed_peak_rss_bytes', None)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                replay.verify_terminal(receipt, {**supervision, field: value})
        for path, value in [('ExecMainStatus', '1'), ('ExecMainCode', '0'), ('Result', 'oom-kill')]:
            changed = deepcopy(supervision)
            changed['before_stop_properties'][path] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                replay.verify_terminal(receipt, changed)
        changed = deepcopy(supervision)
        changed['terminal_memory']['memory_events']['oom'] = 1
        with self.assertRaises(ValueError):
            replay.verify_terminal(receipt, changed)
        changed = deepcopy(receipt)
        changed['runtime']['inference_completed_monotonic'] = 493
        with self.assertRaises(ValueError):
            replay.verify_terminal(changed, supervision)


class Preparation(unittest.TestCase):
    def fixture(self, root, *, rank_passed=False):
        plans, files = {}, {}
        profile = {'run_id': '99', 'source': 'a' * 40, 'attempt': 1, 'archives': {}}
        runtime = {'python_version': '3.12.16', 'packages': {}, 'lock_sha256': 'd' * 64}
        compiled = {'plans': plans, 'rank_manifest': {'prompt': {'prefix': 'prefix', 'suffix': 'suffix'}},
                    'rank_runtime': runtime}
        context = {'run_id': '99', 'source': 'a' * 40, 'consumer': wave.REVISION, 'attempt': 1,
                   'maximum_spend_usd': 0, 'workflow': wave.EXPECTED['GITHUB_WORKFLOW_REF']}
        for part, count in replay.COUNTS.items():
            rows, records, tokens = [], [], []
            receipt, supervision = Terminal().fixture()
            unit = 'liquid-wave-' + part + '-99.service'
            receipt.update(context=context, part=part, condition=wave.CONDITION, plan_sha256=wave.PLAN_HASHES[part],
                           planned_calls=count, qualification_status='unqualified', write_authorized=False,
                           service_unit=unit)
            receipt['worker_terminal_memory']['control_group'] = '/system.slice/' + unit
            supervision['unit'] = unit
            for index in range(count):
                if part == 'rank':
                    row = {'id': f'pair-{index % 64}', 'panel': f'R{index // 64:02}',
                           'pair_sha256': f'{index % 64:064x}', 'body': 'Fictional maintenance fixture'}
                    record = {k: v for k, v in row.items() if k != 'body'}
                    record.update(status='validated', yes_logit='2.0', no_logit='-1.5', score='3.5', elapsed_seconds=0.1)
                    token = {'number': index + 1, 'input_tokens': 3,
                             'prompt_digest': sha(b'prefixFictional maintenance fixturesuffix')}
                else:
                    request = {'model': wave.IDENTITY['model_alias'], 'state': 'Fictional maintenance fixture',
                               'questions': {'q': {'type': 'noul', 'instructions': 'Does this fixture describe maintenance?'}}}
                    row = {'id': f'fixture-{index}', 'request': request, 'request_sha256': wave.digest_request(request)}
                    if part != 'pairs': row['panel'] = 'P00' if part == 'base' else 'P02'
                    else: row['pair_sha256'] = f'{index:064x}'
                    record = {k: v for k, v in row.items() if k != 'request'}
                    record.update(status='validated', elapsed_seconds=0.1,
                                  raw_response={'model': wave.IDENTITY['model_alias'], 'answers': {'q': {'type': 'noul', 'noul': 0.5}},
                                                'usage': {'input_tokens': 1, 'output_tokens': 0}})
                    token = {'case_id': str(index), 'request_sha256': row['request_sha256'],
                             'complete_input_tokens': 1, 'questions': [{'name': 'q', 'token_count': 1}]}
                rows.append(row); records.append(record); tokens.append(token)
            plans[part] = rows
            receipt['records'] = records
            if part == 'rank':
                receipt['decision_receipt_sha256'] = sha(files['pairs']['receipt.json'])
                if not rank_passed: supervision['status'] = 'failed'
            else:
                receipt['server_cleanup'] = {'status': 'passed'}
            data = {'receipt.json': encoded(receipt), 'supervision.json': encoded(supervision),
                    'tokenization.json': encoded({'records': tokens}), 'assets.json': b'{}', 'worker.log': b''}
            if part != 'rank': data.update({'metadata.json': b'{}', 'server.log': b''})
            if part != 'rank' or rank_passed:
                data['manifest.json'] = encoded({'files': {k: sha(v) for k, v in data.items() if k.endswith('.json')}})
            files[part] = data
        for name, parts in [('base', ['base']), ('rubric', ['rubric']), ('pairs', ['pairs', 'rank'])]:
            raw = io.BytesIO()
            members = {}
            for part in parts:
                members.update({'d03-wave-' + part + '-99/' + name: content for name, content in files[part].items()})
            with zipfile.ZipFile(raw, 'w') as archive:
                for name_in_zip, content in members.items(): archive.writestr(name_in_zip, content)
            (root / (name + '.zip')).write_bytes(raw.getvalue())
            profile['archives'][name] = {'artifact_id': 1, 'bytes': len(raw.getvalue()),
                                         'sha256': sha(raw.getvalue()), 'members': sorted(members)}
        return profile, compiled, files

    def run_fixture(self, root, profile, compiled, output):
        with patch.dict(replay.PROFILES, {'fictional-v1': profile}), \
                patch.object(replay, 'compiler', return_value=compiled), \
                patch.object(replay, 'verify_identity'), patch.object(wave, 'received') as received:
            result = replay.prepare(root, output, 'fictional-v1')
        return result, received

    def test_failed_rank_is_diagnostic_with_every_planned_slot_and_original_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            profile, compiled, files = self.fixture(root)
            output = root / 'output'
            result, received = self.run_fixture(root, profile, compiled, output)
            self.assertEqual({p: len(v['records']) for p, v in result['parts'].items()}, replay.COUNTS)
            self.assertEqual({p: v['status'] for p, v in result['parts'].items()},
                             {'base': 'passed', 'rubric': 'passed', 'pairs': 'passed', 'rank': 'failed'})
            self.assertFalse(result['parts']['rank']['execution_verified'])
            self.assertTrue(all(row['status'] == 'validated' and row['score'] == '3.5' for row in result['parts']['rank']['records']))
            self.assertEqual(received.call_count, 3)
            self.assertEqual((output / 'original/d03-wave-rank-99/receipt.json').read_bytes(), files['rank']['receipt.json'])
            self.assertEqual((output / 'archives/pairs.zip').read_bytes(), (root / 'pairs.zip').read_bytes())
            with self.assertRaises(FileExistsError): self.run_fixture(root, profile, compiled, output)

    def test_missing_and_invalid_archives_keep_all_slots_and_invalid_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            profile, compiled, _ = self.fixture(root)
            (root / 'base.zip').unlink()
            (root / 'rubric.zip').write_bytes(b'Invalid authored archive fixture')
            result, _ = self.run_fixture(root, profile, compiled, root / 'output')
            self.assertEqual(result['parts']['base']['status'], 'missing')
            self.assertEqual(result['parts']['rubric']['status'], 'invalid')
            self.assertEqual(sum(len(v['records']) for v in result['parts'].values()), 360)
            self.assertEqual((root / 'output/archives/rubric-unverified.zip').read_bytes(), b'Invalid authored archive fixture')

    def test_archive_changed_after_validation_is_not_copied_as_verified(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            profile, compiled, _ = self.fixture(root)
            original = replay.verified_archive

            def changed(path, binding):
                result = original(path, binding)
                if path.name == 'base.zip': path.write_bytes(b'Changed after validation')
                return result

            with patch.object(replay, 'verified_archive', side_effect=changed):
                result, _ = self.run_fixture(root, profile, compiled, root / 'output')
            self.assertEqual(result['imports']['archives']['base']['status'], 'invalid')
            self.assertFalse(result['parts']['base']['execution_verified'])
            self.assertFalse((root / 'output/archives/base.zip').exists())

    def test_unreceived_evaluator_cannot_be_selected(self):
        with patch.object(replay, 'EVALUATOR', None):
            self.assertFalse(replay.evaluator_pin()['ready'])
            with self.assertRaises(ValueError): replay.verify_evaluator(Path('/fictional'))

    def test_archive_profile_is_required_before_any_output(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(replay, 'compiler') as compiler, self.assertRaises(ValueError):
                replay.prepare(Path(directory), Path(directory) / 'output', 'unknown')
            compiler.assert_not_called()
            self.assertFalse((Path(directory) / 'output').exists())


class LiquidFailureClassification(unittest.TestCase):
    def fixture(self, root, *, completed=False, cleanup=None):
        profile, compiled, parts = Preparation().fixture(root)
        files = parts['rubric']
        receipt = json.loads(files['receipt.json'])
        identity, identity_files = Identity().fixture()
        receipt.update(identity)
        files.update(identity_files)
        supervision = json.loads(files['supervision.json'])
        if cleanup is None:
            receipt.pop('server_cleanup')
        else:
            receipt['server_cleanup'] = {'status': cleanup}
        if not completed:
            receipt.update(status='reserved', phase='native')
            receipt.pop('worker_terminal_memory')
            supervision['status'] = 'failed'
            supervision.pop('terminal_memory')
        files['receipt.json'] = encoded(receipt)
        files['supervision.json'] = encoded(supervision)
        files.pop('manifest.json')
        if completed:
            self.manifest(files)
        return profile, compiled, files

    @staticmethod
    def manifest(files):
        files['manifest.json'] = encoded({'files': {key: sha(raw) for key, raw in files.items()
                                                    if key.endswith('.json') and key != 'manifest.json'}})

    def receive(self, root, profile, compiled, files):
        with patch.object(wave, 'received') as receiver:
            result, reason = replay._part('rubric', files, compiled['plans']['rubric'], compiled, profile, root)
        return result, reason, receiver

    def test_interrupted_twenty_row_part_without_terminal_cleanup_remains_failed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            profile, compiled, files = self.fixture(root)
            originals = dict(files)
            result, reason, receiver = self.receive(root, profile, compiled, files)
            self.assertEqual(result['status'], 'failed')
            self.assertEqual(reason, 'original_execution_failed')
            self.assertFalse(result['execution_verified'])
            self.assertEqual(len(result['records']), 20)
            self.assertTrue(all(row['status'] == 'validated' for row in result['records']))
            self.assertEqual(result['resources']['supervision']['status'], 'failed')
            self.assertNotIn('server_cleanup', result['resources'])
            self.assertNotIn('manifest.json', files)
            self.assertEqual(files, originals)
            receiver.assert_not_called()

    def test_claimed_success_still_requires_passed_server_cleanup(self):
        for cleanup in (None, 'failed', 'passed'):
            with self.subTest(cleanup=cleanup), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                profile, compiled, files = self.fixture(root, completed=True, cleanup=cleanup)
                result, _, receiver = self.receive(root, profile, compiled, files)
                if cleanup == 'passed':
                    self.assertEqual(result['status'], 'passed')
                    self.assertTrue(result['execution_verified'])
                    receiver.assert_called_once()
                else:
                    self.assertEqual(result['status'], 'invalid')
                    self.assertFalse(result['execution_verified'])
                    receiver.assert_not_called()

    def test_interrupted_parts_still_require_all_identity_request_and_token_bindings(self):
        faults = ('model', 'runtime', 'assets', 'request', 'tokens', 'source')
        expected = ('liquid_model', 'liquid_runtime_binding', 'liquid_assets', 'record_identity',
                    'liquid_token_binding', 'receipt_binding')
        for fault, expected_reason in zip(faults, expected, strict=True):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                profile, compiled, files = self.fixture(root)
                receipt = json.loads(files['receipt.json'])
                if fault == 'model': receipt['model']['checkpoint_revision'] = '0' * 40
                elif fault == 'runtime': receipt['server_arguments'] = []
                elif fault == 'assets':
                    assets = json.loads(files['assets.json'])
                    assets['model']['sha256'] = '0' * 64
                    files['assets.json'] = encoded(assets)
                elif fault == 'request': receipt['records'][0]['request_sha256'] = '0' * 64
                elif fault == 'tokens':
                    tokens = json.loads(files['tokenization.json'])
                    tokens['records'][0]['request_sha256'] = '0' * 64
                    files['tokenization.json'] = encoded(tokens)
                else: receipt['context']['source'] = '0' * 40
                files['receipt.json'] = encoded(receipt)
                result, reason, receiver = self.receive(root, profile, compiled, files)
                self.assertEqual(result['status'], 'invalid')
                self.assertFalse(result['execution_verified'])
                self.assertEqual(reason, expected_reason)
                receiver.assert_not_called()


class Intake(unittest.TestCase):
    pin = {'revision': 'a' * 40, 'tree': 'b' * 40, 'script_sha256': 'c' * 64}
    consumer = {'repository': 'edithatogo/repository-standards', 'revision': 'a' * 40,
                'tree': 'b' * 40, 'evaluator_path': 'scripts/issue_prompt_panel_evaluation.py',
                'evaluator_sha256': 'c' * 64}

    def fixture(self, root):
        wrapper = {'saved_wave': {'request': {'questions': {'z': {'fixture': 1}, 'a': {'fixture': 2}}}},
                   'evaluation': {'z': [3, 2, 1], 'a': 'Authored receiving fixture; no native observations'}}
        raw = json.dumps(wrapper, indent=3, ensure_ascii=False).encode() + b'\n\n'
        (root / 'consumer-wrapper.json').write_bytes(raw)
        projection = encoded(wrapper['evaluation']) + b'\n'
        (root / 'raw-evaluation.json').write_bytes(projection)
        return wrapper, raw, projection

    def test_unreceived_or_mismatched_intake_pin_precedes_output(self):
        faults = [(None, self.consumer), (self.pin, None)]
        faults.extend((self.pin, {**self.consumer, key: value}) for key, value in (
            ('revision', 'd' * 40), ('tree', 'e' * 40), ('evaluator_sha256', 'f' * 64),
            ('repository', 'Fictional/other'), ('evaluator_path', 'scripts/other.py')))
        for evaluator, consumer in faults:
            with self.subTest(evaluator=evaluator, consumer=consumer), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                self.fixture(root)
                with patch.object(replay, 'EVALUATOR', evaluator), \
                        patch.object(intake, 'WAVE_CONSUMER', consumer), \
                        patch.object(intake, 'load_intake') as load, self.assertRaises(ValueError):
                    replay.receive_evaluation(root)
                load.assert_not_called()
                self.assertFalse((root / 'consumer-evaluation-intake.json').exists())
                self.assertFalse((root / 'intake-receipt.json').exists())

    def test_existing_intake_receiver_preserves_original_bytes_and_nested_order(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wrapper, raw, projection = self.fixture(root)
            expected = {'schema_version': 1, 'profile': intake.WAVE_PROFILE, 'consumer': self.consumer,
                        'report': {'path': 'consumer-wrapper.json', 'sha256': sha(raw)}}
            receipt = {'profile': intake.WAVE_PROFILE, 'status': 'review_only', 'report_sha256': sha(raw),
                       'consumer_report': wrapper, 'qualification_admitted': False}

            def existing_receiver(received_root, path):
                self.assertEqual(received_root, root)
                self.assertEqual(path, root / 'consumer-evaluation-intake.json')
                self.assertEqual(json.loads(path.read_bytes()), expected)
                return receipt

            with patch.object(replay, 'EVALUATOR', self.pin), \
                    patch.object(intake, 'WAVE_CONSUMER', self.consumer), \
                    patch.object(intake, 'load_intake', side_effect=existing_receiver) as load:
                self.assertEqual(replay.receive_evaluation(root), receipt)
            load.assert_called_once()
            self.assertEqual((root / 'consumer-wrapper.json').read_bytes(), raw)
            self.assertEqual((root / 'raw-evaluation.json').read_bytes(), projection)
            received = json.loads((root / 'intake-receipt.json').read_bytes())
            self.assertEqual(list(received['consumer_report']['saved_wave']['request']['questions']), ['z', 'a'])
            self.assertEqual(list(received['consumer_report']['evaluation']), ['z', 'a'])
            with patch.object(replay, 'EVALUATOR', self.pin), \
                    patch.object(intake, 'WAVE_CONSUMER', self.consumer), self.assertRaises(FileExistsError):
                replay.receive_evaluation(root)
            self.assertEqual((root / 'consumer-wrapper.json').read_bytes(), raw)

    def test_rejected_report_never_produces_an_intake_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _, raw, projection = self.fixture(root)
            with patch.object(replay, 'EVALUATOR', self.pin), \
                    patch.object(intake, 'WAVE_CONSUMER', self.consumer), \
                    patch.object(intake, 'load_intake', side_effect=ValueError('authored rejection')), \
                    self.assertRaisesRegex(ValueError, 'authored rejection'):
                replay.receive_evaluation(root)
            self.assertFalse((root / 'intake-receipt.json').exists())
            self.assertEqual((root / 'consumer-wrapper.json').read_bytes(), raw)
            self.assertEqual((root / 'raw-evaluation.json').read_bytes(), projection)

    def test_cli_accepts_relative_output_without_reordering_the_saved_receipt(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directory:
            root = Path(directory)
            wrapper, raw, _ = self.fixture(root)
            receipt = {'profile': intake.WAVE_PROFILE, 'status': 'review_only', 'report_sha256': sha(raw),
                       'consumer_report': wrapper, 'qualification_admitted': False}

            def existing_receiver(received_root, path):
                self.assertTrue(path.is_absolute())
                self.assertEqual(received_root, root)
                return receipt

            stdout = io.StringIO()
            with patch.object(replay, 'EVALUATOR', self.pin), \
                    patch.object(intake, 'WAVE_CONSUMER', self.consumer), \
                    patch.object(intake, 'load_intake', side_effect=existing_receiver), \
                    patch('sys.stdout', stdout):
                replay.main(['receive-evaluation', '--output', str(root.relative_to(Path.cwd()))])
            self.assertFalse(json.loads(stdout.getvalue())['qualification_admitted'])
            received = json.loads((root / 'intake-receipt.json').read_bytes())
            self.assertEqual(list(received['consumer_report']['saved_wave']['request']['questions']), ['z', 'a'])


class Identity(unittest.TestCase):
    def fixture(self):
        assets = {'model': {**replay.frozen.RUNTIME_REFERENCE['model_asset'], 'verified': True},
                  'runtime_archive': {**replay.frozen.RUNTIME_REFERENCE['runtime_asset'], 'verified': True},
                  'runtime_directory': '/fictional/runtime', 'binary': '/fictional/runtime/llama-b11960/llama-server',
                  'runtime_files': {'llama-b11960/llama-server': {'bytes': 123, 'sha256': 'a' * 64}}}
        receipt = {'model': deepcopy(wave.IDENTITY), 'server_cleanup': {'status': 'passed'},
                   'server_arguments': list(replay.cpu.SERVER_ARGUMENTS),
                   'renderer_sha256': sha(Path(wave.prompts.__file__).read_bytes()),
                   'dependencies': {'archive_members_verified': True},
                   'executable': {'archive_member_verified': True, 'process_executable_verified': True,
                                  'bytes': 123, 'sha256': 'a' * 64}}
        metadata = {'model_asset_verified': True, 'metadata_admitted': True, 'metadata_read_complete': True,
                    'model_sha256': assets['model']['sha256']}
        return receipt, {'assets.json': encoded(assets), 'metadata.json': encoded(metadata)}

    def test_liquid_model_weight_runtime_and_renderer_bindings(self):
        receipt, files = self.fixture()
        replay.verify_identity('base', receipt, files, {})
        for fault in ('model', 'weight', 'runtime', 'renderer', 'arguments', 'executable'):
            r, f = deepcopy(receipt), dict(files)
            if fault == 'model': r['model']['checkpoint_revision'] = '0' * 40
            elif fault in ('weight', 'runtime'):
                asset = json.loads(f['assets.json'])
                asset['model' if fault == 'weight' else 'runtime_archive']['sha256'] = '0' * 64
                f['assets.json'] = encoded(asset)
            elif fault == 'renderer': r['renderer_sha256'] = '0' * 64
            elif fault == 'arguments': r['server_arguments'] = []
            else: r['executable']['sha256'] = '0' * 64
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                replay.verify_identity('base', r, f, {})

    def test_rank_checkpoint_weight_and_observed_runtime_identity(self):
        runtime = {'python_version': '3.12.16', 'packages': {'fixture-runtime': '1.0'},
                   'lock_sha256': 'a' * 64, 'threads': 3}
        manifest = {'model_id': 'Fictional/fixture-model', 'revision': 'b' * 40,
                    'assets': {'weights.fixture': {'bytes': 3, 'sha256': 'c' * 64}}}
        verification = {'model_bytes_verified': True, 'metadata_bytes_verified': True,
                        'verified_assets': deepcopy(manifest['assets'])}
        receipt = {'model': {k: manifest[k] for k in ('model_id', 'revision')},
                   'runtime_condition': {**runtime, 'observed_packages': runtime['packages']},
                   'install': {**runtime, 'verified': True}, 'asset_verification': verification}
        assets = {'verified': True, 'status': 'passed', 'asset_verification': verification}
        compiled = {'rank_manifest': manifest, 'rank_runtime': runtime}
        replay.verify_identity('rank', receipt, {'assets.json': encoded(assets)}, compiled)
        for fault in ('revision', 'runtime', 'installation', 'weight'):
            changed, evidence = deepcopy(receipt), deepcopy(assets)
            if fault == 'revision': changed['model']['revision'] = 'd' * 40
            elif fault == 'runtime': changed['runtime_condition']['observed_packages'] = {}
            elif fault == 'installation': changed['install']['verified'] = False
            else:
                changed['asset_verification']['verified_assets']['weights.fixture']['sha256'] = '0' * 64
                evidence['asset_verification'] = changed['asset_verification']
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                replay.verify_identity('rank', changed, {'assets.json': encoded(evidence)}, compiled)


if __name__ == '__main__':
    unittest.main()
