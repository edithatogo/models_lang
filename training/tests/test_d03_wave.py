"""Offline contract and inventory tests for a fixed development run."""
from pathlib import Path
import os
import unittest

from training.decision_models import d03_wave as wave
from training.decision_models import liquid_cpu_isolation as isolation


class Wave(unittest.TestCase):
    def test_manual_gate(self):
        event = {'repository': dict(full_name='edithatogo/models_lang', id=1255096671,
                  private=False, archived=False, fork=False, default_branch='main', visibility='public'),
                 'inputs': {'execute_development': 'true'}}
        env = {**wave.EXPECTED, 'GITHUB_RUN_ID': '51', 'GITHUB_SHA': 'a' * 40}
        self.assertEqual(wave.context(event, env, 'a' * 40)['run_id'], '51')
        for k in wave.EXPECTED:
            with self.subTest(k=k), self.assertRaises(ValueError):
                wave.context(event, {**env, k: ''}, 'a' * 40)
        for e in ({**event, 'inputs': {}}, {**event, 'repository': {**event['repository'], 'fork': True}}):
            with self.assertRaises(ValueError):
                wave.context(e, env, 'a' * 40)

    def test_rank_evidence_requires_actual_logits(self):
        row = {'score': '3.5', 'yes_logit': '2.0', 'no_logit': '-1.5'}
        wave.verify_logits(row)
        for invalid in ({}, {**row, 'score': '3.0'}, {**row, 'yes_logit': 'inf'}):
            with self.assertRaises(ValueError):
                wave.verify_logits(invalid)

    def test_service_targets_separate_workers(self):
        for name, module in [('liquid-d03-cpu-777', 'liquid_cpu_canary'), ('d03-wave-base-777', 'd03_wave')]:
            args = isolation.service_command('liquid-test.service', Path('/tmp') / name,
                                             Path('/tmp/test'), Path('/usr/bin/python3'), 1001)
            self.assertEqual(args[args.index('-m') + 1], 'training.decision_models.' + module)
            self.assertIn('--property=PrivateNetwork=yes', args)
            self.assertIn('--property=MemoryMax=6442450944', args)

    @unittest.skipUnless(os.environ.get('WAVE_CONSUMER'), 'frozen consumer checkout required')
    def test_complete_fixed_panel(self):
        plans = wave.plans()
        self.assertEqual({k: len(v) for k, v in plans.items()},
                         {'base': 20, 'rubric': 20, 'pairs': 64, 'rank': 256})
        for k, rows in plans.items():
            wave.verify_plan(k, rows)
            with self.assertRaises(ValueError):
                wave.verify_plan(k, rows[::-1])
            with self.assertRaises(ValueError):
                wave.verify_plan(k, rows[:-1])
        for name in ('base', 'rubric'):
            self.assertEqual(sum(len(r['request']['questions']) for r in plans[name]), 222)
        for row in plans['pairs']:
            self.assertNotIn(row['id'], row['request']['state'])
            self.assertEqual(list(row['request']['questions']), ['original', 'scope'])
        for variant in ('R00', 'R01', 'R02', 'R03'):
            self.assertEqual([r['pair_sha256'] for r in plans['rank'] if r['panel'] == variant],
                             [r['pair_sha256'] for r in plans['pairs']])
        self.assertEqual(len(set(r['pair_sha256'] for r in plans['pairs'])), 64)
