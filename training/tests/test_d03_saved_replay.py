"""Offline receipt-envelope tests; use the original public synthetic receipt only."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from training.decision_models import d03_saved_replay as replay


class SavedReplayTests(unittest.TestCase):
    def test_wrong_archive_stops_before_parsing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'bad.zip'
            path.write_bytes(b'not the received archive')
            with self.assertRaisesRegex(ValueError, 'archive_identity'):
                replay.prepare(path, Path(directory) / 'output')
            self.assertFalse((Path(directory) / 'output').exists())

    @unittest.skipUnless(os.environ.get('D03_RECEIPT_ARCHIVE'), 'original D03 receipt required')
    def test_received_archive_and_ten_envelopes(self):
        path = Path(os.environ['D03_RECEIPT_ARCHIVE'])
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / 'output'
            summary = replay.prepare(path, out)
            self.assertEqual(summary['valid_responses'], 10)
            self.assertEqual(summary['validated_answers'], 111)
            self.assertEqual(summary['new_model_calls'], 0)
            index = json.loads((out / 'decision-index.json').read_bytes())
            self.assertEqual(index['record_origin'], 'claimed_native_execution')
            self.assertEqual(len(index['records']), 10)
            source = json.loads((out / 'native-run.json').read_bytes())
            for row in source['records']:
                binding = index['records'][row['case_id']]['artifact']
                raw = (out / binding['path']).read_bytes()
                envelope = json.loads(raw)
                self.assertEqual(replay.digest(raw), binding['sha256'])
                self.assertEqual(envelope['response'], row['raw_response'])
                self.assertEqual(envelope['request_sha256'], row['request_sha256'])
            with self.assertRaises(FileExistsError):
                replay.prepare(path, out)


if __name__ == '__main__':
    unittest.main()
