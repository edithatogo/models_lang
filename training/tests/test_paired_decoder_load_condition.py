"""Offline orchestration checks; no acquisition, installation or model calls."""
import base64
import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from training.decision_models import paired_decoder_load_condition as condition


class LoadConditionTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.work = self.root / "paired-load-123"
        self.source = "a" * 40
        self.event = {
            "repository": {"id": 1255096671, "full_name": "edithatogo/models_lang",
                           "private": False, "visibility": "public", "fork": False,
                           "archived": False, "default_branch": "main"},
            "inputs": {"execute_load_only": "true"},
        }
        self.event_path = self.root / "event.json"
        self.event_path.write_text(json.dumps(self.event))
        self.environment = {
            "GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": "edithatogo/models_lang",
            "GITHUB_REPOSITORY_ID": "1255096671", "RUNNER_ENVIRONMENT": "github-hosted",
            "DECISION_RUNNER_LABEL": "ubuntu-24.04", "RUNNER_OS": "Linux", "RUNNER_ARCH": "X64",
            "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/heads/main",
            "GITHUB_RUN_ATTEMPT": "1", "GITHUB_RUN_ID": "123", "GITHUB_SHA": self.source,
            "GITHUB_EVENT_PATH": str(self.event_path), "RUNNER_TEMP": str(self.root),
        }

    def initialize(self, preparation="completed"):
        evidence = self.work / "evidence"
        evidence.mkdir(parents=True)
        condition.checkpoint(evidence / "receipt.json", {
            "preparation_status": preparation, "inference_attempts": 0,
            "native_qualification": False, "admission": "none", "conditions": [],
        }, exclusive=True)
        return evidence

    def observed(self, method, status="completed", *, prompt=1, cleanup=True):
        evidence = self.work / "evidence"
        launch = {"method": method, "fixture": "inert_launch_descriptor"}
        condition.checkpoint(evidence / (method + "-launch.json"), launch, exclusive=True)
        condition.checkpoint(evidence / (method + "-start.json"), {"method": method}, exclusive=True)
        directory = evidence / method
        directory.mkdir()
        value = {
            "evidence_kind": "native_load_only_observation",
            "status": status, "reason": None if status == "completed" else "authored_fixture_outcome",
            "inference_attempts": 0, "native_qualification": False, "admission": "none",
            "launch_descriptor_sha256": condition._digest(launch), "cleanup_confirmed": cleanup,
            "ready_observed": status == "completed", "prompt_witnesses": {"fixture": prompt},
        }
        condition.checkpoint(directory / "result.json", value, exclusive=True)
        return value

    def test_plan_is_offline_and_preserves_both_held_inference_contracts(self):
        with patch.object(condition.subprocess, "run", side_effect=AssertionError("no process")), \
                patch.object(condition, "acquire_asset", side_effect=AssertionError("no acquisition")):
            value = condition.plan()
        self.assertEqual(value["planned_load_conditions"], ["standard", "dflash2", "dspark"])
        self.assertTrue(value["execution_enabled"])
        self.assertFalse(value["original_paired_inference_enabled"])
        from training.decision_models.freeze_paired_decoder_canary import build_plan
        frozen = build_plan(condition.read_inputs())
        self.assertFalse(frozen["execution_enabled"])
        self.assertFalse(frozen["runtime_candidate"]["build_admitted"])
        self.assertFalse(frozen["runtime_candidate"]["device_admitted"])
        self.assertEqual(value["inference_attempts"], 0)
        self.assertFalse(value["native_qualification"])
        self.assertEqual(value["admission"], "none")
        self.assertEqual(len(condition.read_condition()["reader"]["files"]), 13)

    def test_changed_condition_and_reader_lock_are_rejected(self):
        changed = self.root / "condition.json"
        changed.write_bytes(condition.CONDITION_FILE.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "reviewed source"):
            condition.read_condition(changed)
        original = condition.read_condition()
        rows = condition.reader_wheels(original)
        self.assertEqual({row["name"]: row["version"] for row in rows},
                         {"numpy": "2.5.5", "pyyaml": "6.0.5"})
        original["reader"]["wheel_lock_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "wheel lock"):
            condition.reader_wheels(original)

    def test_disabled_load_gate_stops_before_any_work_or_process(self):
        with patch.object(condition.load, "NATIVE_LOAD_ONLY_ENABLED", False), \
                patch.object(condition.subprocess, "check_output", side_effect=AssertionError("no process")):
            with self.assertRaisesRegex(ValueError, "held"):
                condition.execute(self.work)
        self.assertFalse(self.work.exists())

    def test_only_explicit_first_attempt_on_received_public_main_is_accepted(self):
        accepted = condition.github_context(self.event, self.environment, self.source)
        self.assertEqual(accepted["maximum_spend_usd"], 0)
        self.assertEqual(accepted["checked_out_source_sha"], self.source)
        for key, value in (("GITHUB_EVENT_NAME", "pull_request"), ("GITHUB_REF", "refs/heads/other"),
                           ("GITHUB_RUN_ATTEMPT", "2"), ("RUNNER_ENVIRONMENT", "self-hosted"),
                           ("GITHUB_SHA", "b" * 40), ("GITHUB_REPOSITORY_ID", "1")):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    condition.github_context(self.event, {**self.environment, key: value}, self.source)
        for field, value in (("private", True), ("visibility", "private"), ("fork", True)):
            with self.subTest(field=field):
                event = copy.deepcopy(self.event)
                event["repository"][field] = value
                with self.assertRaises(ValueError):
                    condition.github_context(event, self.environment, self.source)
        event = copy.deepcopy(self.event)
        event["inputs"]["execute_load_only"] = "false"
        with self.assertRaises(ValueError):
            condition.github_context(event, self.environment, self.source)

    def test_preparation_failure_reserves_all_modes_and_binds_inventory(self):
        inventory = {"authored_fixture": True}
        def failed_preparation(work, value, end):
            self.assertEqual(end, 3400)
            initial = json.loads((work / "evidence/receipt.json").read_bytes())
            self.assertEqual([row["status"] for row in initial["conditions"]], ["not_attempted"] * 3)
            (work / "private").mkdir()
            (work / "private/inert.txt").write_text("temporary fixture")
            raise ValueError("authored acquisition failure")

        with patch.dict(os.environ, self.environment, clear=True), \
                patch.object(condition.load, "NATIVE_LOAD_ONLY_ENABLED", True), \
                patch.object(condition.subprocess, "check_output", side_effect=[self.source, b""]), \
                patch.object(condition.time, "monotonic", return_value=100), \
                patch.object(condition, "collect_inventory", return_value=inventory), \
                patch.object(condition, "capacity", return_value={"passed": True}), \
                patch.object(condition, "_prepare", side_effect=failed_preparation), \
                patch.object(condition.load, "run_native_load_only", side_effect=AssertionError("no model")):
            self.assertEqual(condition.execute(self.work), 1)
        report = json.loads((self.work / "evidence/receipt.json").read_bytes())
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["preparation_status"], "failed")
        self.assertIn("authored acquisition failure", report["failure"])
        self.assertEqual([row["status"] for row in report["conditions"]], ["not_attempted"] * 3)
        raw_inventory = (self.work / "evidence/device-inventory.json").read_bytes()
        self.assertEqual(report["device_inventory"]["sha256"], hashlib.sha256(raw_inventory).hexdigest())
        self.assertEqual(json.loads(raw_inventory), inventory)
        self.assertTrue(report["temporary_assets_removed"])
        self.assertEqual(report["inference_attempts"], 0)

    def test_unknown_capacity_refuses_before_acquisition(self):
        with patch.dict(os.environ, self.environment, clear=True), \
                patch.object(condition.load, "NATIVE_LOAD_ONLY_ENABLED", True), \
                patch.object(condition.subprocess, "check_output", side_effect=[self.source, b""]), \
                patch.object(condition, "collect_inventory", return_value={"authored_fixture": True}), \
                patch.object(condition, "capacity", return_value={"passed": False}), \
                patch.object(condition, "_prepare", side_effect=AssertionError("no acquisition")) as prepare:
            self.assertEqual(condition.execute(self.work), 1)
        prepare.assert_not_called()
        report = condition.finalize(self.work)
        self.assertEqual([row["status"] for row in report["conditions"]], ["not_attempted"] * 3)
        self.assertEqual(report["completed_load_observations"], 0)

    def test_interrupted_acquisition_preserves_unknown_preparation_and_all_slots(self):
        with patch.dict(os.environ, self.environment, clear=True), \
                patch.object(condition.load, "NATIVE_LOAD_ONLY_ENABLED", True), \
                patch.object(condition.subprocess, "check_output", side_effect=[self.source, b""]), \
                patch.object(condition, "collect_inventory", return_value={"authored_fixture": True}), \
                patch.object(condition, "capacity", return_value={"passed": True}), \
                patch.object(condition, "_prepare", side_effect=KeyboardInterrupt("authored interruption")), \
                patch.object(condition.load, "run_native_load_only", side_effect=AssertionError("no model")):
            self.assertEqual(condition.execute(self.work), 1)
        report = condition.finalize(self.work)
        self.assertEqual(report["status"], "unknown")
        self.assertEqual(report["preparation_status"], "unknown")
        self.assertEqual([row["status"] for row in report["conditions"]], ["not_attempted"] * 3)
        self.assertTrue(report["temporary_assets_removed"])

    def test_missing_terminal_evidence_is_unknown_with_unstarted_slots_preserved(self):
        evidence = self.initialize()
        condition.checkpoint(evidence / "standard-start.json", {"method": "standard"}, exclusive=True)
        report = condition.finalize(self.work)
        self.assertEqual([row["status"] for row in report["conditions"]],
                         ["unknown", "not_attempted", "not_attempted"])
        self.assertEqual(report["status"], "unknown")
        self.assertEqual(report["completed_load_observations"], 0)

    def test_three_complete_readiness_results_never_admit_inference(self):
        evidence = self.initialize()
        for method in condition.METHODS:
            self.observed(method)
        initial = json.loads((evidence / "receipt.json").read_bytes())
        initial["temporary_assets_removed"] = True
        condition.checkpoint(evidence / "receipt.json", initial)
        report = condition.finalize(self.work)
        self.assertEqual(report["status"], "completed")
        self.assertEqual(report["completed_load_observations"], 3)
        self.assertEqual(report["inference_attempts"], 0)
        self.assertFalse(report["native_qualification"])
        self.assertEqual(report["admission"], "none")
        for row in report["conditions"]:
            raw = (self.work / "evidence" / row["method"] / "result.json").read_bytes()
            self.assertEqual(row["observation_sha256"], hashlib.sha256(raw).hexdigest())

    def test_missing_asset_cleanup_confirmation_keeps_overall_result_unknown(self):
        self.initialize()
        for method in condition.METHODS:
            self.observed(method)
        report = condition.finalize(self.work)
        self.assertEqual(report["completed_load_observations"], 3)
        self.assertEqual(report["status"], "unknown")
        self.assertIsNone(report["temporary_assets_removed"])
        self.assertEqual(report["overall_reason"], "temporary_asset_cleanup_unconfirmed")

    def test_prompt_difference_retains_raw_complete_observation_and_fails_comparison(self):
        self.initialize()
        self.observed("standard")
        self.observed("dflash2", prompt=2)
        report = condition.finalize(self.work)
        self.assertEqual(report["conditions"][1]["status"], "failed")
        self.assertEqual(report["conditions"][1]["observation_status"], "completed")
        self.assertEqual(report["conditions"][1]["reason"], "native_prompt_witnesses_differ")
        self.assertEqual(report["conditions"][2]["status"], "not_attempted")
        raw = json.loads((self.work / "evidence/dflash2/result.json").read_bytes())
        self.assertEqual(raw["status"], "completed")

    def test_orchestration_failure_is_not_erased_by_complete_load_observations(self):
        evidence = self.initialize()
        for method in condition.METHODS:
            self.observed(method)
        report = json.loads((evidence / "receipt.json").read_bytes())
        report["failure"] = "authored finalization failure"
        condition.checkpoint(evidence / "receipt.json", report)
        result = condition.finalize(self.work)
        self.assertEqual(result["completed_load_observations"], 3)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["failure"], report["failure"])

    def test_unconfirmed_cleanup_prevents_complete_readiness(self):
        self.initialize()
        self.observed("standard", cleanup=False)
        report = condition.finalize(self.work)
        self.assertEqual(report["status"], "unknown")
        self.assertEqual(report["conditions"][0]["status"], "unknown")

    def test_mode_failure_stops_without_retry_and_retains_all_three_slots(self):
        for status in ("failed", "timed_out", "unsupported", "unknown"):
            with self.subTest(status=status):
                self.work = self.root / status
                self.initialize()
                calls = []
                def observe(inputs, method, runtime, assets, home, work, target, **kwargs):
                    calls.append(method)
                    self.assertEqual(kwargs["budget_end"], 1000)
                    launch = json.loads((work.parent / (method + "-launch.json")).read_bytes())
                    work.mkdir()
                    value = {
                        "evidence_kind": "native_load_only_observation",
                        "status": "completed" if method == "standard" else status,
                        "reason": None if method == "standard" else "authored_fixture_outcome",
                        "inference_attempts": 0, "native_qualification": False, "admission": "none",
                        "launch_descriptor_sha256": condition._digest(launch), "cleanup_confirmed": True,
                        "ready_observed": method == "standard", "prompt_witnesses": {"fixture": 1},
                    }
                    condition.checkpoint(work / "result.json", value, exclusive=True)
                    return value
                with patch.object(condition.session, "prepare_launch", side_effect=lambda *args: {"ordinal": args[1]}), \
                        patch.object(condition.load, "run_native_load_only", side_effect=observe):
                    report = condition.run_modes(self.work, condition.read_inputs(), self.root, self.root,
                                                 {}, self.event, self.environment, 1000)
                self.assertEqual(calls, ["standard", "dflash2"])
                self.assertEqual([row["status"] for row in report["conditions"]],
                                 ["completed", status, "not_attempted"])

    def test_overall_deadline_stops_before_another_command(self):
        with patch.object(condition.time, "monotonic", return_value=50), \
                patch.object(condition.subprocess, "run") as run:
            with self.assertRaises(TimeoutError):
                condition._command(["unused"], self.root / "expired.log", 49, 20)
        run.assert_not_called()
        with patch.object(condition.time, "monotonic", return_value=50):
            self.assertEqual(condition._remaining(53, 20), 3)

    def test_reader_source_bytes_are_checked_against_the_received_blob(self):
        raw = b"inert reader source fixture\n"
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        selected = {"reader": {"files": [{"path": "gguf-py/gguf/inert.py", "bytes": len(raw), "git_blob": blob}]}}
        source = self.root / "source"
        def acquisition(argv, **kwargs):
            Path(argv[-1]).write_bytes(raw)
        with patch.object(condition.time, "monotonic", return_value=50), \
                patch.object(condition.subprocess, "run", side_effect=acquisition):
            observed = condition._reader_source(source, selected, 100)
        self.assertEqual(observed[0]["sha256"], hashlib.sha256(raw).hexdigest())
        selected["reader"]["files"][0]["git_blob"] = "0" * 40
        with patch.object(condition.time, "monotonic", return_value=50), \
                patch.object(condition.subprocess, "run", side_effect=acquisition):
            with self.assertRaisesRegex(ValueError, "pinned reader source differs"):
                condition._reader_source(self.root / "other", selected, 100)

    def test_log_export_reconstructs_json_and_excludes_private_assets(self):
        evidence = self.initialize()
        original = (evidence / "receipt.json").read_bytes()
        (self.work / "private").mkdir()
        (self.work / "private/inert.gguf").write_bytes(b"NEVER_EXPORT_PRIVATE_FIXTURE")
        (evidence / "server.log").write_text("diagnostic" * 1000)
        split_raw = json.dumps({"authored": "x" * 40000}).encode()
        (evidence / "chunked.json").write_bytes(split_raw)
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            self.assertTrue(condition.emit_evidence(self.work))
        text = stream.getvalue()
        self.assertNotIn("NEVER_EXPORT_PRIVATE_FIXTURE", text)
        rows = [json.loads(line) for line in text.splitlines()]
        saved = next(row for row in rows if row.get("path") == "receipt.json")
        self.assertEqual(base64.b64decode(saved["raw_base64"]), original)
        self.assertEqual(saved["sha256"], hashlib.sha256(original).hexdigest())
        chunks = [row for row in rows if row.get("path") == "chunked.json"]
        self.assertEqual([row["chunk_index"] for row in chunks], [0, 1])
        self.assertTrue(all(row["chunk_count"] == 2 for row in chunks))
        self.assertEqual(b"".join(base64.b64decode(row["raw_base64"]) for row in chunks), split_raw)
        log = next(row for row in rows if row.get("path") == "server.log")
        self.assertTrue(log["excerpt_truncated"])
        self.assertLessEqual(len(log["diagnostic_excerpt_utf8"].encode()), 8192)
        self.assertEqual(rows[-1]["artifact_uploads"], 0)

    def test_oversized_json_export_is_explicitly_incomplete(self):
        evidence = self.initialize()
        (evidence / "large.json").write_bytes(b" " * (1024 * 1024 + 1))
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            self.assertFalse(condition.emit_evidence(self.work))
        rows = [json.loads(line) for line in stream.getvalue().splitlines()]
        self.assertTrue(next(row for row in rows if row.get("path") == "large.json")["omitted_due_to_export_bound"])
        self.assertFalse(rows[-1]["all_json_exported"])


if __name__ == "__main__":
    unittest.main()
