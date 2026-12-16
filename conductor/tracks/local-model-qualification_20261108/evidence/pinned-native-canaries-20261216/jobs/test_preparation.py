"""Offline bounded-artifact and job-preparation checks; no model calls."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "jobs")]
from native_job import artifact_lines, planned_records, write_checkpoint
from canary_core import json_bytes
from bootstrap import checkpoint_artifact
from recover_job_artifact import recover
from build_payloads import build


class PreparationTests(unittest.TestCase):
    def test_decoded_artifact_limit_matches_producer_and_decoder(self):
        size = 1000000 - len(json_bytes({"diagnostic": ""}))
        value = {"diagnostic": "x" * size}
        self.assertEqual(len(recover(artifact_lines(value))), 1000000)
        with self.assertRaisesRegex(ValueError, "decoded byte limit"):
            artifact_lines({"diagnostic": "x" * (size + 1)})

    def test_checkpoint_retains_success_unknown_and_unattempted_rows(self):
        spec = json.loads((ROOT / "jobs/elephant/job-config.json").read_text())
        protocol = json.loads((ROOT / "jobs/protocol.json").read_text())
        record = {"records": planned_records(spec, protocol), "status": "running"}
        response = json.loads((ROOT / "evidence/elephant/call-01-receipt.json").read_text())["response"]
        record["records"][0].update(status="response", native_method_entered=True, response=response)
        record["records"][1].update(status="in_progress", native_method_entered=True)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "native-canary-checkpoint.json"
            write_checkpoint(record, path)
            self.assertFalse(path.with_suffix(".pending").exists())
            recovered = json.loads(recover(checkpoint_artifact(Path(directory), "native_canary", {"type": "Timeout"})))
        self.assertEqual([row["status"] for row in recovered["records"]],
                         ["response", "unknown_after_interruption", "unattempted", "unattempted"])
        self.assertEqual(recovered["records"][0]["response"], response)
        self.assertTrue(recovered["inference_attempted"])
        self.assertTrue(recovered["inference_executed"])
        self.assertEqual(recovered["native_method_calls"], 2)
        self.assertEqual(recovered["completed_native_responses"], 1)

    def evidence(self):
        return {"records": [json.loads((ROOT / "evidence/elephant" / f"call-0{i}-receipt.json").read_text()) for i in range(1, 4)],
                "environment": json.loads((ROOT / "evidence/nemotron/preflight-environment.json").read_text())}

    def test_complete_observed_evidence_round_trip_and_log_bounds(self):
        value = self.evidence()
        lines = artifact_lines(value)
        self.assertLess(sum(len(line.encode()) + 1 for line in lines), 60000)
        self.assertTrue(all(len(line) < 3900 for line in lines))
        self.assertEqual(json.loads(recover({"lines": ["setup text", *lines]})), value)

    def test_missing_chunk_rejected(self):
        lines = artifact_lines(self.evidence())
        self.assertGreater(len(lines), 1)
        with self.assertRaises(ValueError):
            recover({"lines": lines[:-1]})

    def test_duplicate_chunk_rejected(self):
        lines = artifact_lines(self.evidence())
        with self.assertRaises(ValueError):
            recover({"lines": [*lines, lines[0]]})

    def test_digest_tampering_rejected(self):
        altered = []
        for line in artifact_lines(self.evidence()):
            row = json.loads(line)
            row["sha256"] = "0" * 64
            altered.append(json.dumps(row))
        with self.assertRaisesRegex(ValueError, "integrity"):
            recover({"lines": altered})

    def test_fresh_requests_and_bounded_unprivileged_payloads(self):
        old = json.loads((ROOT / "elephant/protocol.json").read_text())
        new = json.loads((ROOT / "jobs/protocol.json").read_text())
        self.assertNotEqual(old["protocol_id"], new["protocol_id"])
        self.assertEqual(old["cases"], new["cases"])
        for candidate in ["elephant", "nemotron", "mammoth"]:
            with self.subTest(candidate=candidate):
                payload = build(candidate, "a" * 40)
                spec = json.loads((ROOT / "jobs" / candidate / "job-config.json").read_text())
                self.assertEqual(spec["call_ids"], [row["call_id"] for row in new["call_schedule"]])
                self.assertEqual(len(spec["call_ids"]), 4)
                self.assertTrue(set(spec["call_ids"]).isdisjoint(row["call_id"] for row in old["call_schedule"]))
                self.assertRegex(spec["revision"], r"^[0-9a-f]{40}$")
                self.assertIn("@sha256:", payload["image"])
                self.assertEqual(payload["timeout"], 1800)
                self.assertEqual(payload["schedulingTimeoutSeconds"], 300)
                self.assertFalse(payload["forwardHfToken"])
                self.assertEqual(payload["flavor"], "a100-large")
                self.assertFalse({"ports", "volumes", "secrets", "script", "dependencies"} & payload.keys())
                for term in ["INTERNAL_SECONDS = 1680", "--require-hashes", "--no-deps", '"-m", "pip", "check"']:
                    self.assertIn(term, payload["command"][2])

    def test_deployed_source_locks_and_protocol_preserved(self):
        for candidate in ["elephant", "nemotron"]:
            for row in json.loads((ROOT / candidate / "sources.lock.json").read_text()):
                self.assertEqual(hashlib.sha256((ROOT / candidate / row["path"]).read_bytes()).hexdigest(), row["sha256"])
        self.assertEqual(hashlib.sha256((ROOT / "elephant/protocol.json").read_bytes()).hexdigest(),
                         "296e9a1231b82ec3d910f36efced34b6cd6e1d2197436fcf86e41494973324ca")

    def test_original_quota_ledger_remains_halted(self):
        ledger = json.loads((ROOT / "research/external-attempt-ledger.json").read_text())
        self.assertTrue(ledger["halted"])
        self.assertEqual(len(ledger["attempts"]), 4)
        self.assertEqual(sum(row["outcome"] == "response" for row in ledger["attempts"]), 3)
        self.assertFalse((ROOT / "evidence/elephant/call-04-receipt.json").exists())


if __name__ == "__main__":
    unittest.main()
