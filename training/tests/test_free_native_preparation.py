"""Behavioral checks for offline preparation and separation of experiments."""
from contextlib import contextmanager
import copy
import hashlib
import json
from pathlib import Path
import shutil
import socket
import tempfile
import unittest
from unittest.mock import patch
import urllib.request

from models_lang_decisions.contract import validate_bundle
from training.decision_models import freeze_canary
from training.decision_models import prepare_free_native_trial as preparation

CREATED = "2026-12-16T21:10:00Z"
EXPERIMENT = "free-native-preparation-test-v1"


class FreeNativePreparationTests(unittest.TestCase):
    @contextmanager
    def inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in [Path("catalog"), Path("training/decision_models/canary"), preparation.ARCHIVE]:
                shutil.copytree(preparation.ROOT / relative, root / relative)
            with patch.object(preparation, "ROOT", root), patch.object(freeze_canary, "CANARY", root / "training/decision_models/canary"):
                yield root

    def build(self, **kwargs):
        return preparation.build_preparation(EXPERIMENT, created_at=kwargs.get("created_at", CREATED))

    def test_all_three_candidates_and_twelve_ordered_unattempted_requests(self):
        files = self.build()
        report = json.loads(files["readiness.json"])
        ledger = json.loads(files["attempt-ledger.json"])
        self.assertEqual(len(files), 5)
        self.assertEqual(list(files)[-1], "readiness.json")
        self.assertEqual(report["report_validation"], "passed")
        self.assertEqual(report["report_mode"], "offline")
        self.assertEqual(ledger["planned_request_count"], 12)
        self.assertEqual(ledger["attempts"], [])
        self.assertEqual(ledger["dispatch_count"], 0)
        self.assertEqual(ledger["response_count"], 0)
        self.assertEqual(report["ledger_sha256"], hashlib.sha256(files["attempt-ledger.json"]).hexdigest())
        for row in report["rows"]:
            bundle = validate_bundle(json.loads(files[row["bundle_file"]]))
            expected = freeze_canary.build_bundle(row["candidate_id"])
            self.assertEqual(bundle, expected)
            planned = [r for r in ledger["planned_requests"] if r["candidate_id"] == row["candidate_id"]]
            self.assertEqual([r["case_id"] for r in planned], [r["case_id"] for r in expected["requests"]])
            self.assertEqual([r["request_sha256"] for r in planned], [r["request_sha256"] for r in expected["requests"]])
            self.assertTrue(all(r["status"] == "not_dispatched" and r["attempts"] == 0 and r["response"] is None for r in planned))
            self.assertEqual(row["bundle_sha256"], hashlib.sha256(files[row["bundle_file"]]).hexdigest())

    def test_no_network_or_environment_credentials_and_no_historical_writes(self):
        path = preparation.ROOT / preparation.ARCHIVE / "research/external-attempt-ledger.json"
        before = path.read_bytes()
        with patch.object(socket, "create_connection", side_effect=AssertionError("network forbidden")), \
                patch.object(urllib.request, "urlopen", side_effect=AssertionError("network forbidden")), \
                patch.dict("os.environ", {"HF_TOKEN": "must-not-use", "GITHUB_TOKEN": "must-not-use"}, clear=True):
            files = self.build()
        self.assertEqual(path.read_bytes(), before)
        self.assertNotIn(b"must-not-use", b"".join(files.values()))

    def test_readiness_never_becomes_inference_or_admission_when_time_passes(self):
        for timestamp in (CREATED, "2030-01-01T00:00:00Z"):
            report = json.loads(self.build(created_at=timestamp)["readiness.json"])
            self.assertEqual(report["status"], "deferred")
            self.assertFalse(report["paired_comparison_ready"])
            for value in [report] + report["rows"]:
                self.assertFalse(value["execution_enabled"])
                self.assertFalse(value["dispatch_authorized"])
                self.assertFalse(value["inference_executed"])
                self.assertEqual(value["qualification_status"], "unqualified")
            for row in report["rows"]:
                self.assertEqual(row["current_resources"]["free_quota"], "unknown")
                self.assertFalse(row["current_resources"]["zero_cost_verified"])
                self.assertFalse(row["asset_inventory"]["current_local_assets_verified"])
                self.assertIn("free_quota_not_established", row["deferral_reasons"])

    def test_historical_responses_cannot_fill_prospective_comparison(self):
        report = json.loads(self.build()["readiness.json"])
        elephant = next(row for row in report["rows"] if row["candidate_id"] == "baselabs/elephant-1")
        history = elephant["historical_evidence"]
        self.assertEqual((history["native_responses"], history["transport_dispatches"], history["failed_or_uncertain_dispatches"]), (3, 4, 1))
        self.assertEqual(history["raw_model_echoes"], ["", "", ""])
        self.assertIn("different_historical_and_prospective_protocols", history["incompatibilities"])
        self.assertIn("historical_response_model_echo_mismatch", history["incompatibilities"])
        self.assertFalse(history["reusable_as_prospective_responses"])
        self.assertEqual(sum(row["prospective_responses"] for row in report["rows"]), 0)
        mammoth = next(row for row in report["rows"] if row["candidate_id"] == "baselabs/mammoth-1")
        self.assertEqual(mammoth["asset_inventory"]["declared_selected_bytes"], 54733725301)
        self.assertEqual(mammoth["asset_inventory"]["evidence_status"], "publisher_metadata_only_not_downloaded")

    def test_repeated_inputs_and_explicit_timestamp_produce_identical_bytes(self):
        self.assertEqual(self.build(), self.build())

    def test_existing_directory_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "new-experiment"
            preparation.prepare(destination, EXPERIMENT)
            before = {p.name: p.read_bytes() for p in destination.iterdir()}
            with self.assertRaises(FileExistsError):
                preparation.prepare(destination, EXPERIMENT)
            self.assertEqual(before, {p.name: p.read_bytes() for p in destination.iterdir()})

    def test_reusing_historical_or_protocol_identity_is_rejected(self):
        for identity in ["pinned-native-support-canary-20261216-v1", "native-functional-canary-v1", "../escape", ""]:
            with self.subTest(identity=identity), self.assertRaises(ValueError):
                preparation.build_preparation(identity, created_at=CREATED)

    def test_changed_candidate_precision_layout_or_pin_is_rejected(self):
        with self.inputs() as root:
            path = root / "catalog/candidates.json"
            original = json.loads(path.read_text())
            for key, value in [("revision", "0" * 40), ("precision", "int4"), ("attention_layout", "state_sees_no_questions")]:
                changed = copy.deepcopy(original)
                row = next(r for r in changed["models"] if r["hf_model_id"].startswith("nvidia/NVIDIA-Nemotron-3.5"))
                if key == "attention_layout":
                    row["runtime_requirements"][key] = value
                else:
                    row[key] = value
                path.write_text(json.dumps(changed))
                with self.subTest(key=key), self.assertRaises(ValueError):
                    self.build()

    def test_changed_frozen_protocol_or_fixture_bytes_are_rejected(self):
        with self.inputs() as root:
            for name in ["protocol.json", "fixtures.json"]:
                path = root / "training/decision_models/canary" / name
                original = path.read_bytes()
                path.write_bytes(original + b"\n")
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, "digest_mismatch"):
                    self.build()
                path.write_bytes(original)

    def test_changed_archived_runtime_or_asset_inventory_is_rejected(self):
        with self.inputs() as root:
            for relative in ["elephant/requirements.txt", "evidence/elephant/preflight-assets.json"]:
                path = root / preparation.ARCHIVE / relative
                original = path.read_bytes()
                if relative.endswith(".json"):
                    changed = json.loads(original)
                    changed[0]["bytes"] += 1
                    path.write_text(json.dumps(changed))
                else:
                    path.write_bytes(original + b"torch==2.13.0\n")
                with self.subTest(path=relative), self.assertRaisesRegex(ValueError, "digest_mismatch"):
                    self.build()
                path.write_bytes(original)

    def test_historical_dependency_sources_are_recovered_without_replacing_current_bytes(self):
        report = json.loads(self.build()["readiness.json"])
        record_path = preparation.SOURCE_RECOVERY
        record_raw = (preparation.ROOT / record_path).read_bytes()
        record = json.loads(record_raw)
        prior_path = preparation.PREVIOUS_SOURCE_RECOVERY
        prior_raw = (preparation.ROOT / prior_path).read_bytes()
        self.assertEqual(hashlib.sha256(prior_raw).hexdigest(), record["prior_recovery_sha256"])
        self.assertEqual(report["source_file_sha256"][prior_path.as_posix()],
                         record["prior_recovery_sha256"])
        prior = {row["path"]: row for row in json.loads(prior_raw)["files"]}
        for entry in record["files"]:
            self.assertEqual(entry["original_sha256"], prior[entry["path"]]["original_sha256"])
            self.assertEqual(entry["original_text_utf8"], prior[entry["path"]]["original_text_utf8"])
        rows = report["historical_source_reconciliations"]
        self.assertEqual({row["path"] for row in rows}, {
            "elephant/requirements.txt", "nemotron/requirements.txt",
        })
        self.assertEqual(report["source_file_sha256"][record_path.as_posix()],
                         hashlib.sha256(record_raw).hexdigest())
        for entry in record["files"]:
            row = next(row for row in rows if row["path"] == entry["path"])
            actual = (preparation.ROOT / preparation.ARCHIVE / entry["path"]).read_bytes()
            original = entry["original_text_utf8"].encode("utf-8")
            self.assertEqual(hashlib.sha256(original).hexdigest(), entry["original_sha256"])
            self.assertEqual(hashlib.sha256(actual).hexdigest(), entry["observed_sha256"])
            self.assertNotEqual(actual, original)
            self.assertEqual(row["original_sha256"], entry["original_sha256"])
            self.assertEqual(row["observed_sha256"], entry["observed_sha256"])
            self.assertFalse(row["current_runtime_qualified"])
            self.assertEqual(row["original_source_commit"], record["original_source_commit"])
            self.assertEqual(report["source_file_sha256"][
                (preparation.ARCHIVE / entry["path"]).as_posix()], entry["observed_sha256"])
        self.assertFalse(report["execution_enabled"])

    def test_unrecognised_archive_changes_and_changed_recovery_record_still_fail(self):
        with self.inputs() as root:
            for relative in ("elephant/requirements.txt", "nemotron/requirements.txt",
                             "research/dependency-source-reconciliation-20261223.json",
                             "research/dependency-source-reconciliation-20261225.json"):
                path = root / preparation.ARCHIVE / relative
                original = path.read_bytes()
                path.write_bytes(original + b"\n")
                with self.subTest(path=relative), self.assertRaisesRegex(ValueError, "digest_mismatch"):
                    self.build()
                path.write_bytes(original)

    def test_invalid_mammoth_inventory_is_rejected(self):
        with self.inputs() as root:
            path = root / preparation.ARCHIVE / "research/mammoth-assets.json"
            original = json.loads(path.read_text())
            variants = []
            for field, value in [("bytes", False), ("bytes", -1), ("path", "../outside"), ("git_blob", "floating-main")]:
                changed = copy.deepcopy(original)
                changed[0][field] = value
                variants.append(changed)
            variants.extend([[], original + [original[0]]])
            for changed in variants:
                path.write_text(json.dumps(changed))
                with self.subTest(value=changed[:1]), self.assertRaises(ValueError):
                    self.build()

    def test_historical_execution_bindings_cannot_be_changed(self):
        with self.inputs() as root:
            path = root / preparation.ARCHIVE / "evidence/elephant/call-01-receipt.json"
            original = json.loads(path.read_text())
            for field in ["assets_sha256", "sources_lock_sha256", "environment_sha256", "boot_id", "observed_space_source_revision"]:
                changed = copy.deepcopy(original)
                changed[field] = "0" * 64
                path.write_text(json.dumps(changed))
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, "execution_mismatch"):
                    self.build()

    def test_historical_request_digest_and_frozen_schedule_are_required(self):
        with self.inputs() as root:
            path = root / preparation.ARCHIVE / "evidence/elephant/call-01-receipt.json"
            original = json.loads(path.read_text())
            changed = copy.deepcopy(original)
            changed["request"]["state"] = {"ticket": "A different request"}
            path.write_text(json.dumps(changed))
            with self.assertRaisesRegex(ValueError, "request_digest_mismatch"):
                self.build()
            changed["request_sha256"] = preparation.sha256(preparation.ordered_bytes(changed["request"]))
            path.write_text(json.dumps(changed))
            with self.assertRaisesRegex(ValueError, "scheduled_request_mismatch"):
                self.build()
            changed = copy.deepcopy(original)
            changed["case_id"] = "synthetic_invoice"
            path.write_text(json.dumps(changed))
            with self.assertRaisesRegex(ValueError, "identity_mismatch"):
                self.build()
            path.write_text(json.dumps(original))
            ledger_path = root / preparation.ARCHIVE / "research/external-attempt-ledger.json"
            ledger = json.loads(ledger_path.read_text())
            ledger["attempts"][0]["boot_id"] = "different-boot"
            ledger_path.write_text(json.dumps(ledger))
            with self.assertRaisesRegex(ValueError, "attempt_boot_mismatch"):
                self.build()

    def test_paid_policy_or_historical_count_change_fails_before_output(self):
        with self.inputs() as root:
            queue_path = root / "catalog/decision-trials.json"
            original = queue_path.read_bytes()
            queue = json.loads(original)
            queue["runner_policy"]["maximum_spend_usd"] = 5
            queue_path.write_text(json.dumps(queue))
            output = root / "output"
            with self.assertRaises(ValueError):
                preparation.prepare(output, EXPERIMENT)
            self.assertFalse(output.exists())
            queue_path.write_bytes(original)
            ledger_path = root / preparation.ARCHIVE / "research/external-attempt-ledger.json"
            ledger = json.loads(ledger_path.read_text())
            ledger["attempts"].pop()
            ledger_path.write_text(json.dumps(ledger))
            with self.assertRaisesRegex(ValueError, "count_mismatch"):
                preparation.prepare(output, EXPERIMENT)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
