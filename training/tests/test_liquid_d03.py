"""Offline tests only: no runtime, no asset downloads and no model calls."""
import copy
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from models_lang_decisions import liquid_admission as admission
from models_lang_decisions.contract import ContractError
from models_lang_decisions.runner import validate_admission, run_bundle
from tests.test_liquid_admission import fictional_admission
from training.decision_models import liquid_cpu_canary as cpu
from training.decision_models import liquid_d03_inputs as inputs
from training.decision_models import liquid_prompt_tokens as prompts
from training.tests import test_liquid_prompt_tokens as prompt_tests


class D03StaticTests(unittest.TestCase):
    def test_separate_frozen_profile(self):
        self.assertEqual(admission.D03_BUDGETS, {
            **admission.BUDGETS, 'max_requests': 10, 'max_answers': 111,
        })
        self.assertNotEqual(admission.CONDITION, admission.D03_CONDITION)
        self.assertEqual(len(prompts._D03_FROZEN_REQUESTS), 10)
        condition, bundle = cpu.condition_and_bundle()
        self.assertEqual(condition['execution_condition'], admission.CONDITION)
        self.assertEqual(len(bundle['requests']), 8)

    def test_empty_input_is_rejected(self):
        with TemporaryDirectory() as directory, self.assertRaisesRegex(ValueError, 'd03_input_inventory'):
            inputs.verify_inputs(directory)


@unittest.skipUnless(os.environ.get('D03_TEST_DIRECTORY'), 'exact frozen D03 export required')
class D03BoundTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(os.environ['D03_TEST_DIRECTORY'])
        self.condition, self.bundle, self.files = cpu.d03_condition_and_bundle(self.directory)

    def test_exact_input_and_no_calls(self):
        plan = cpu.d03_plan(self.directory)
        self.assertFalse(plan['model_executed'])
        self.assertEqual((plan['planned_requests'], plan['planned_answers']), (10, 111))
        self.assertEqual(self.condition['execution_condition'], admission.D03_CONDITION)
        self.assertEqual(cpu.d03_binding(self.files), plan['input_reference'])

    def test_mutations_fail_closed(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for name, data in self.files.items():
                (root / name).write_bytes(data)
            self.assertEqual(inputs.verify_inputs(root)[0], self.files)
            (root / 'bundle.json').write_bytes(self.files['bundle.json'] + b' ')
            with self.assertRaisesRegex(ValueError, 'd03_frozen_input_bundle.json'):
                inputs.verify_inputs(root)
            (root / 'bundle.json').write_bytes(self.files['bundle.json'])
            report = json.loads(self.files['preflight.json'])
            report['inference_executed'] = True
            changed = inputs.canonical_file(report)
            (root / 'preflight.json').write_bytes(changed)
            manifest = json.loads(self.files['manifest.json'])
            manifest['files']['preflight.json'].update(bytes=len(changed), sha256=inputs.sha(changed))
            (root / 'manifest.json').write_bytes(inputs.canonical_file(manifest))
            with self.assertRaisesRegex(ValueError, 'd03_preflight_identity'):
                inputs.verify_inputs(root)

    def test_admission_rejects_legacy_and_wrong_denominators_without_calls(self):
        receipt = fictional_admission(self.bundle)
        receipt.update(execution_condition=admission.D03_CONDITION,
                       bundle_sha256=admission.D03_FROZEN_BUNDLE_SHA256,
                       budgets=dict(admission.D03_BUDGETS), d03_inputs=cpu.d03_binding(self.files))
        self.assertEqual(validate_admission(self.bundle, receipt), receipt)
        with self.assertRaises(ContractError):
            admission.validate_liquid_cpu_ready(self.bundle, receipt)
        for field, value in [('execution_condition', admission.CONDITION),
                             ('budgets', admission.BUDGETS),
                             ('d03_inputs', {}),
                             ('bundle_sha256', '0' * 64)]:
            changed = {**receipt, field: value}
            call = Mock()
            with self.assertRaises(ContractError):
                run_bundle(self.bundle, call, execution_mode='live', admission=changed)
            call.assert_not_called()
        changed = copy.deepcopy(receipt)
        changed['tokenization']['records'].pop()
        with self.assertRaises(ContractError):
            validate_admission(self.bundle, changed)

    def test_renderer_preserves_question_order_and_separation(self):
        fixture = prompt_tests.LiquidPromptTests()
        fixture.setUp()
        try:
            count = 0
            for row in self.bundle['requests']:
                request = row['request']
                rendered = prompts.render_d03_request(request, fixture.meta, label_tokens=fixture.labels)
                self.assertEqual([p['question_id'] for p in rendered],
                                 [q['id'] for q in request['questions'].values()])
                count += len(rendered)
                with self.assertRaises(prompts.PromptError):
                    prompts.render_request(request, fixture.meta, label_tokens=fixture.labels)
            self.assertEqual(count, 111)
            with self.assertRaises(prompts.PromptError):
                prompts.render_d03_request(fixture.bundle['requests'][0]['request'],
                                           fixture.meta, label_tokens=fixture.labels)
        finally:
            fixture.doCleanups()

    def test_interruption_preserves_full_denominator(self):
        with TemporaryDirectory() as directory:
            work = Path(directory) / 'liquid-d03-cpu-12345'
            context = {'checked_out_source_sha': 'a' * 40}
            receipt = cpu.reserve(work, self.condition, self.bundle, context,
                                  {'parent_netns': 'net:[1]'}, input_files=self.files)
            self.assertEqual(receipt['planned_requests'], 10)
            self.assertEqual(receipt['planned_answers'], 111)
            self.assertEqual(cpu.finish(work, {'status': 'failed', 'stop_reason': 'fictional'}), 1)
            summary = cpu.read_json(work / 'summary.json')
            self.assertEqual((summary['planned_requests'], summary['planned_answers']), (10, 111))
            self.assertEqual((summary['attempted_requests'], summary['valid_responses']), (0, 0))
            run = cpu.read_json(work / 'native-run.json')
            self.assertEqual(len(run['records']), 10)
            self.assertFalse(run['inference_executed'])
