"""Native condition checks using received evidence and owned inert workers."""
import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from training.decision_models import paired_decoder_native_condition as native
from training.tests import test_paired_decoder_canary as fixture_module
from training.tests import test_device_inventory as inventory_fixtures


SERVER = '''import base64, json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
c = json.loads(Path(sys.argv[1]).read_text())
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def respond(self):
        size = int(self.headers.get('Content-Length', '0'))
        request = json.loads(self.rfile.read(size)) if size else None
        if self.path == '/health':
            raw = b'{"status":"ok"}'
        else:
            row = next((row for row in c['transaction'] if row['path'] == self.path), None)
            if row is None or row['request'] != request:
                self.send_error(400)
                return
            raw = base64.b64decode(row['response'])
        self.send_response(200)
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
    do_GET = respond
    do_POST = respond
HTTPServer(('127.0.0.1', c['port']), Handler).serve_forever()
'''


def inert_worker(config_path):
    """Run only the test's Python HTTP fixture, with explicitly authored CPU data."""
    config = json.loads(Path(config_path).read_text())
    directory = Path(config["directory"])
    fixture = fixture_module.PairedDecoderAdapterTests()
    fixture.setUp()
    metadata = fixture.metadata(template="fictional chat template\n")
    with patch.object(native.os, "sched_getaffinity", return_value={0, 1, 2, 3}), \
            patch.object(native, "telemetry", return_value={"fixture": "no physical telemetry"}):
        result = native.worker_core(fixture.inputs, 0, metadata, config["launch"], directory,
                                    budget_end=config["budget_end"], prior_prompt=None,
                                    limits=native.supervisor.Limits(**config["limits"]), port=config["port"])
    return 0 if result["record"]["status"] == "completed" else 1


class NativeConditionTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.fixture = fixture_module.PairedDecoderAdapterTests()
        self.fixture.setUp()
        self.inputs = self.fixture.inputs
        self.metadata = self.fixture.metadata(template="fictional chat template\n")

    def test_enabled_native_condition_preserves_frozen_scope_and_held_gate(self):
        plan = native.plan()
        self.assertTrue(plan["execution_enabled"])
        self.assertTrue(plan["load_readiness_received"])
        self.assertEqual(plan["condition"]["planned_pairs"], 32)
        self.assertEqual(plan["condition"]["planned_arm_slots"], 64)
        self.assertEqual(plan["condition"]["bounds"], native.acquisition.read_condition()["bounds"])
        self.assertFalse(plan["condition"]["original_frozen_protocol_execution_enabled"])
        self.assertFalse(plan["native_qualification"])
        self.assertFalse(self.inputs["protocol"]["execution_enabled"])
        with patch.object(native, "NATIVE_GREEDY_ENABLED", False), \
                patch.object(native.acquisition, "_prepare") as prepare:
            with self.assertRaisesRegex(ValueError, "execution is held"):
                native.execute(self.root / "uncreated")
            prepare.assert_not_called()
        self.assertFalse((self.root / "uncreated").exists())

    def test_received_three_profile_load_readiness_binds_actual_receipt_bytes(self):
        condition = native.read_condition()
        reference = condition["received_load_readiness"]
        self.assertEqual(reference, {
            "path": "conductor/tracks/qualification-system_20261229/evidence/"
                    "native-load-20261229/run-52479507213/receipt.json",
            "sha256": "cc60e28d491e5664aa5d96420d703aa394c24aa9890a9061c27200c6062784c7",
        })
        with patch.object(native.acquisition, "_prepare") as prepare:
            readiness = native.load_readiness(condition)
            prepare.assert_not_called()
        self.assertEqual(readiness["receipt"], reference)
        self.assertEqual(set(readiness["prompt_witnesses"]),
                         {case["id"] for case in self.inputs["fixtures"]["cases"]})
        for witness in readiness["prompt_witnesses"].values():
            self.assertEqual(set(witness), {"rendered_prompt_sha256", "prompt_ids_sha256", "prompt_token_count"})
            self.assertIs(type(witness["prompt_token_count"]), int)
            self.assertGreater(witness["prompt_token_count"], 0)
            self.assertLessEqual(witness["prompt_token_count"], 1920)
            for key in ("rendered_prompt_sha256", "prompt_ids_sha256"):
                self.assertRegex(witness[key], r"^[0-9a-f]{64}$")
        changed = copy.deepcopy(condition)
        changed["received_load_readiness"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "receipt bytes differ"):
            native.load_readiness(changed)

    def test_enabling_code_alone_does_not_supply_received_load_readiness(self):
        condition = native.read_condition()
        condition["received_load_readiness"] = None
        with patch.object(native, "NATIVE_GREEDY_ENABLED", True), \
                patch.object(native, "read_condition", return_value=condition), \
                patch.object(native.acquisition, "_prepare") as prepare:
            with self.assertRaisesRegex(ValueError, "three-profile load readiness"):
                native.execute(self.root / "uncreated")
            prepare.assert_not_called()

    def test_condition_digest_refuses_changed_resource_bounds(self):
        path = self.root / "condition.json"
        value = native.read_condition()
        value["bounds"]["overall_seconds"] = 3301
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, "reviewed source"):
            native.read_condition(path)

    def props(self):
        return {"chat_template": "fictional chat template", "total_slots": 1,
                "default_generation_settings": {"n_ctx": 2048, "params": {"speculative.types": "none"}},
                "model_path": "/owned/fictional.gguf", "build_info": "b13358-08c00f2be"}

    def launch(self):
        return {"argv": ["/owned/llama-server", "--spec-type", "none"],
                "assets": {"target": {"local_path": "/owned/fictional.gguf"}}}

    def test_journal_retains_failed_validation_response_before_decode(self):
        directory = self.root / "arm"
        directory.mkdir()
        journal = native.DurableJournal(directory, self.metadata, self.launch())
        raw = b'{"chat_template":"changed"}'
        with self.assertRaises(ValueError):
            journal.append({"path": "/props", "request": None, "response": raw})
        saved = native._json(directory / "step-000.json")
        self.assertEqual(base64.b64decode(saved["raw_response_base64"]), raw)
        self.assertEqual(saved["response_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(len(journal), 1)
        self.assertFalse((directory / "step-001.json").exists())

    def test_journal_requires_fixed_order_and_records_bounded_omission(self):
        directory = self.root / "arm"
        directory.mkdir()
        journal = native.DurableJournal(directory, self.metadata, self.launch())
        with self.assertRaisesRegex(ValueError, "four-step"):
            journal.append({"path": "/completion", "request": {}, "response": b"{}"})
        raw = b" " * native.MAX_JSON_BYTES
        with self.assertRaisesRegex(ValueError, "fixed evidence bound"):
            journal.append({"path": "/props", "request": None, "response": raw})
        omitted = native._json(directory / "step-000-omitted.json")
        self.assertFalse(omitted["raw_response_retained"])
        self.assertEqual(omitted["response_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(len(journal), 0)

    def test_native_startup_requires_the_exact_mode_size_and_no_clamp(self):
        path = self.root / "server.log"
        for mode, count in (("draft-dflash2", 15), ("draft-dspark", 9)):
            with self.subTest(mode=mode):
                raw = (f"common_speculative_impl_draft_dflash: adding speculative implementation '{mode}'\n"
                       f"common_speculative_impl_draft_dflash: - n_max={count}, n_min=0, p_min=0.00\n"
                       "common_speculative_impl_draft_dflash: - block_size=16, mask_token_id=3, n_extract=2\n")
                path.write_text(raw)
                decoded = {"mask_token_id": 3, "vocabulary_count": 8, "expected_runtime_block_size": 16}
                result = native.decoder_startup(path, mode, decoded)
                self.assertFalse(result["draft_activity_verified"])
                with self.assertRaisesRegex(ValueError, "freshly decoded"):
                    native.decoder_startup(path, mode, {**decoded, "mask_token_id": 4})
                path.write_text(raw + "requested draft size -- clamping to 7\n")
                with self.assertRaises(ValueError):
                    native.decoder_startup(path, mode, decoded)
                with self.assertRaises(ValueError):
                    native.decoder_startup(path, "none")
        path.write_text("ordinary baseline startup\n")
        self.assertEqual(native.decoder_startup(path, "none")["reported_implementations"], [])

    def test_fresh_decoded_mask_uses_reader_values_and_vocabulary_range(self):
        def scalar(value):
            return SimpleNamespace(types=[SimpleNamespace(name="UINT32")],
                                   contents=lambda: value, parts=[memoryview(b"authored raw field")])
        fields = {"tokenizer.ggml.tokens": SimpleNamespace(
            types=[SimpleNamespace(name="ARRAY"), SimpleNamespace(name="STRING")], data=list(range(8)))}
        target = native.decoded_tokenizer_fields(fields, drafter=False)
        self.assertIsNone(target["mask_token_id"])
        with self.assertRaisesRegex(ValueError, "field missing"):
            native.decoded_tokenizer_fields(fields, drafter=True)
        fields["tokenizer.ggml.mask_token_id"] = scalar(3)
        draft = native.decoded_tokenizer_fields(fields, drafter=True)
        self.assertEqual(draft["mask_token_id"], 3)
        self.assertEqual(draft["vocabulary_count"], 8)
        self.assertEqual(draft["expected_runtime_block_size"], 16)
        self.assertIsNone(draft["block_size_metadata"])
        fields["dflash.block_size"] = scalar(9)
        self.assertEqual(native.decoded_tokenizer_fields(fields, drafter=True)["expected_runtime_block_size"], 9)
        for invalid in (True, -1, 8):
            fields["tokenizer.ggml.mask_token_id"] = scalar(invalid)
            with self.subTest(mask=invalid), self.assertRaises(ValueError):
                native.decoded_tokenizer_fields(fields, drafter=True)

    def test_decoder_read_uses_one_pinned_reader_process_with_the_existing_budget(self):
        with patch.object(native.acquisition, "_command") as command:
            native.prepare_decoder_metadata(self.root, 1234)
        command.assert_called_once()
        args = command.call_args.args
        self.assertEqual(args[0][0], str(self.root / "private/reader-venv/bin/python"))
        self.assertIn("decoder-metadata", args[0])
        self.assertEqual(args[-2:], (1234, 55))
        environment = command.call_args.kwargs["env"]
        self.assertTrue(environment["PYTHONPATH"].startswith(str(self.root / "private/source/gguf-py")))
        self.assertNotIn("GH_TOKEN", environment)

    def make_arm(self, *, bad_completion=False):
        work = self.root / "evidence"
        work.mkdir()
        native.ledger.initialize(work / "ledger", self.inputs)
        directory = work / "arms/000"
        directory.mkdir(parents=True)
        transaction = self.fixture.transaction(0)
        transaction[0]["response"] = json.dumps(self.props()).encode()
        if bad_completion:
            completion = json.loads(transaction[-1]["response"])
            completion["tokens_predicted"] += 1
            transaction[-1]["response"] = json.dumps(completion).encode()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        server = self.root / "inert_server.py"
        server.write_text(SERVER)
        config_path = self.root / "inert_config.json"
        limits = {"ready_seconds": 3, "task_seconds": 3, "cleanup_seconds": 1,
                  "rest_seconds": 0.01, "poll_seconds": 0.02}
        launch = self.launch()
        launch["argv"] = [sys.executable, str(server), str(config_path), "--spec-type", "none"]
        launch["environment"] = {"PATH": "/usr/bin:/bin", "HOME": str(self.root)}
        config = {"port": port, "directory": str(directory), "launch": launch,
                  "budget_end": time.monotonic() + 25, "limits": limits,
                  "transaction": [{**row, "response": base64.b64encode(row["response"]).decode()}
                                  for row in transaction]}
        config_path.write_text(json.dumps(config))

        def spawn():
            code = ("import sys; from training.tests.test_paired_decoder_native_condition import inert_worker; "
                    "sys.exit(inert_worker(sys.argv[1]))")
            with (directory / "worker.log").open("wb") as log:
                return subprocess.Popen([sys.executable, "-B", "-c", code, str(config_path)],
                                        cwd=native.ROOT, stdin=subprocess.DEVNULL,
                                        stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        return work / "ledger", directory, spawn, config

    def supervise(self, work, directory, spawn, config, *, sample=None):
        if sample is None:
            sample = lambda pid: (64 * 1024 * 1024 if pid is not None else None, 13 * native.supervisor.GIB)
        with patch.object(native.shutil, "disk_usage", return_value=SimpleNamespace(free=8 * native.supervisor.GIB)):
            return native.supervise_native_arm(work, self.inputs, 0, directory, spawn=spawn,
                                               budget_end=config["budget_end"], sample=sample,
                                               limits=native.supervisor.Limits(**config["limits"]))

    @unittest.skipUnless(sys.platform == "linux", "fixed native worker is Linux only")
    def test_owned_inert_worker_completes_only_after_terminal_resource_ack(self):
        work, directory, spawn, config = self.make_arm()
        report = self.supervise(work, directory, spawn, config)
        self.assertEqual(report["status"], "completed", (report, (directory / "worker.log").read_text()))
        self.assertTrue(report["cleanup_confirmed"])
        self.assertTrue(report["rest_completed"])
        result = native._json(directory / "worker-result.json")
        self.assertTrue(result["server_cleanup_confirmed"])
        self.assertTrue(result["terminal_resource_acknowledged"])
        self.assertFalse(result["native_qualification"])
        finished = native._json(directory / "task-finished.json")
        self.assertGreaterEqual(report["terminal_resource_observation"]["observed_at"], finished["finished_at"])
        rows = native.ledger.recover(work, self.inputs)
        self.assertEqual(len(rows), 64)
        self.assertEqual(rows[0]["status"], "completed")
        self.assertTrue(all(row["status"] == "not_attempted" for row in rows[1:]))

    @unittest.skipUnless(sys.platform == "linux", "fixed native worker is Linux only")
    def test_invalid_inert_completion_keeps_raw_failure_and_unattempted_slots(self):
        work, directory, spawn, config = self.make_arm(bad_completion=True)
        report = self.supervise(work, directory, spawn, config)
        self.assertEqual(report["status"], "failed", (report, (directory / "worker.log").read_text()))
        self.assertTrue(report["cleanup_confirmed"])
        self.assertIsNone(report["terminal_resource_observation"])
        rows = native.ledger.recover(work, self.inputs)
        self.assertIsNotNone(rows[0]["raw_response"])
        self.assertTrue(all(row["status"] == "not_attempted" for row in rows[1:]))

    @unittest.skipUnless(sys.platform == "linux", "fixed native worker is Linux only")
    def test_terminal_resource_failure_preserves_response_without_acknowledging_completion(self):
        work, directory, spawn, config = self.make_arm()

        def sample(pid):
            rss = (9 if (directory / "task-finished.json").exists() else 1) * native.supervisor.GIB
            return (rss if pid is not None else None, 13 * native.supervisor.GIB)

        report = self.supervise(work, directory, spawn, config, sample=sample)
        self.assertEqual(report["status"], "failed", report)
        self.assertIn("resource bound", report["reason"])
        self.assertTrue(report["cleanup_confirmed"])
        self.assertFalse((directory / "resource-ack.json").exists())
        rows = native.ledger.recover(work, self.inputs)
        self.assertIsNotNone(rows[0]["raw_response"])
        self.assertTrue(all(row["status"] == "not_attempted" for row in rows[1:]))

    def test_unknown_preflight_capacity_never_starts_a_worker(self):
        work, directory, _, config = self.make_arm()
        with patch.object(native.subprocess, "Popen") as spawn:
            report = self.supervise(work, directory, spawn, config, sample=lambda pid: (None, None))
            spawn.assert_not_called()
        self.assertEqual(report["status"], "not_attempted")
        self.assertTrue(all(row["status"] == "not_attempted" for row in native.ledger.recover(work, self.inputs)))

    def test_failed_acquisition_retains_64_unattempted_slots_without_observed_header(self):
        work = self.root / "condition"
        context = {"checked_out_source_sha": "a" * 40}
        with patch.object(native, "NATIVE_GREEDY_ENABLED", True), \
                patch.object(native, "load_readiness", return_value={"receipt": {"fixture": "authored readiness"}}), \
                patch.object(native, "_bound_context", return_value=(context, {}, "a" * 40)), \
                patch.object(native.sys, "version_info", (3, 12, 0)), \
                patch.object(native, "collect_inventory", return_value={"fixture": "authored inventory"}), \
                patch.object(native.acquisition, "capacity", return_value={"passed": True}), \
                patch.object(native.acquisition, "_prepare", side_effect=ValueError("authored acquisition failure")):
            self.assertEqual(native.execute(work), 1)
        report = native._json(work / "evidence/receipt.json")
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["planned_arm_slots"], 64)
        self.assertEqual(report["completed_arm_slots"], 0)
        self.assertTrue(report["temporary_assets_removed"])
        self.assertEqual(report["portable_receipts"], [])
        self.assertTrue(all(row["status"] == "not_attempted"
                            for row in native.ledger.recover(work / "evidence/ledger", self.inputs)))
        self.assertFalse(report["inference_executed"])

    def test_interrupted_started_slot_preserves_unknown_inference_and_all_remaining_slots(self):
        work = self.root / "condition"
        evidence = work / "evidence"
        evidence.mkdir(parents=True)
        native.ledger.initialize(evidence / "ledger", self.inputs)
        native.ledger.start_arm(evidence / "ledger", self.inputs, 0)
        native.ledger._put(evidence / "receipt.json", {
            "preparation_status": "unknown", "temporary_assets_removed": True, "failure": "authored interruption"})
        report = native.finalize(work)
        self.assertEqual(report["status"], "unknown")
        self.assertEqual(report["planned_arm_slots"], 64)
        self.assertEqual(report["completion_requests_with_received_response"], 0)
        self.assertEqual(report["completion_dispatches_unknown"], 1)
        self.assertIsNone(report["inference_executed"])
        rows = native.ledger.recover(evidence / "ledger", self.inputs)
        self.assertEqual(rows[0]["status"], "unknown")
        self.assertEqual(sum(row["status"] == "not_attempted" for row in rows), 63)

    def authored_preparation(self):
        """Populate explicit fake observations to test v1 serialization, not hardware."""
        evidence = self.root / "prepared"
        evidence.mkdir()
        native.ledger.initialize(evidence / "ledger", self.inputs)
        inventory = inventory_fixtures.DeviceInventoryTests().receipt()
        for key in ("logical_count", "affinity_count"):
            inventory["cpu"][key]["value"] = 4
        native.ledger._put(evidence / "device-inventory.json", inventory)
        native.ledger._put(evidence / "capacity.json", {
            "passed": True, "architecture": "x86_64", "affinity_count": 4,
            "effective_available_memory_bytes": 13 * native.supervisor.GIB,
            "working_disk_free_bytes": 8 * native.supervisor.GIB})
        prior = native.acquisition.read_condition()
        native.ledger._put(evidence / "runtime.json", {**prior["runtime"], "archive_verified": True,
                                                       "attestation_command_passed": True})
        (evidence / "runtime-version.log").write_text("authored fixture: llama version 1.1.1-dev\n")
        native.ledger._put(evidence / "reader-source.json", {"fixture": "authored reader source"})
        native.ledger._put(evidence / "reader-wheels.json", {"fixture": "authored pinned environment"})
        decoded = {}
        mask_raw = b"authored mask field parts"
        mask_hash = hashlib.sha256(mask_raw).hexdigest()
        for role in native.adapter.ASSETS:
            witness = copy.deepcopy(self.metadata)
            if role != "target":
                witness["fields"].append({"key": "tokenizer.ggml.mask_token_id", "size_bytes": len(mask_raw), "sha256": mask_hash})
                witness["fields"].sort(key=lambda row: row["key"])
                witness["tokenizer_sha256"] = native._digest(witness["fields"])
            native.ledger._put(evidence / ("metadata-" + role + ".json"), {
                "evidence_kind": "observed_read_only_gguf_metadata", "asset": native.adapter._asset(role),
                "licence_sha256": prior["licence"]["sha256"], "reader_revision": native.adapter.RUNTIME_REVISION,
                "tokenizer_witness": witness})
            decoded[role] = {"asset": native.adapter._asset(role), "vocabulary_count": 8,
                             "mask_token_id": 3 if role != "target" else None,
                             "mask_field": {"bytes": len(mask_raw), "sha256": mask_hash} if role != "target" else None,
                             "expected_runtime_block_size": 16 if role != "target" else None,
                             "tokenizer_sha256": witness["tokenizer_sha256"],
                             "raw_metadata_receipt_sha256": hashlib.sha256(
                                 (evidence / ("metadata-" + role + ".json")).read_bytes()).hexdigest()}
        native.ledger._put(evidence / "native-decoder-metadata.json", {
            "evidence_kind": "observed_read_only_decoder_metadata", "reader_revision": native.adapter.RUNTIME_REVISION,
            "model_loaded": False, "inference_attempts": 0, "roles": decoded,
            "reader_source_sha256": native._digest(native._json(evidence / "reader-source.json")),
            "reader_wheels_sha256": native._digest(native._json(evidence / "reader-wheels.json"))})
        native.ledger._put(evidence / "rights-review.json", {
            "condition_sha256": native.CONDITION_SHA256,
            "intended_use_confirmation": native.read_condition()["intended_use_confirmation"],
            "licence_sha256": prior["licence"]["sha256"]})
        manifest = {"fixture": "authored manifest"}
        native.ledger._put(evidence / "evidence-manifest.json", manifest)
        return evidence, {"context": {"checked_out_source_sha": "a" * 40},
                          "evaluated_at": "2026-12-29T00:00:00+00:00"}, manifest

    def test_authored_receipt_fixture_keeps_both_full_unattempted_denominators(self):
        evidence, report, manifest = self.authored_preparation()
        receipts = native.bind_observed_receipts(evidence, self.inputs, report, manifest)
        self.assertEqual(len(receipts), 2)
        for receipt in receipts:
            self.assertEqual(len(receipt["schedule"]), 16)
            self.assertEqual(len(receipt["observations"]), 16)
            self.assertEqual(receipt["admission"], "none")
            for pair in receipt["observations"]:
                for arm in native.ARMS:
                    self.assertEqual(pair[arm]["status"], "not_attempted")
                    self.assertIsNone(pair[arm]["receipt_sha256"])
                    self.assertTrue(all(value is None for value in pair[arm]["metrics"].values()))
            native.validate_and_summarize(receipt)

    def test_missing_observed_prerequisite_cannot_create_a_portable_header(self):
        evidence, report, manifest = self.authored_preparation()
        (evidence / "device-inventory.json").unlink()
        with self.assertRaises(OSError):
            native.bind_observed_receipts(evidence, self.inputs, report, manifest)

    def test_authored_completed_receipt_requires_raw_replay_and_terminal_proof(self):
        evidence, report, manifest = self.authored_preparation()
        directory = evidence / "arms/000"
        directory.mkdir(parents=True)
        expected = native.adapter.arm_plan(self.inputs, 0)
        launch = {"executable": {"local_path": "/owned/llama-server", "sha256": native.adapter.BINARY_SHA256},
                  "assets": {"target": {"local_path": "/owned/fictional.gguf"}},
                  "runtime_revision": native.adapter.RUNTIME_REVISION, "arm_plan_sha256": native._digest(expected)}
        launch["argv"] = ["/owned/llama-server", *expected["common_args"], "--model", "/owned/fictional.gguf",
                          *expected["draft_args"]]
        native.ledger._put(directory / "launch.json", launch)
        transaction = self.fixture.transaction(0)
        transaction[0]["response"] = json.dumps(self.props()).encode()
        journal = native.DurableJournal(directory, self.metadata, launch)
        for row in transaction:
            journal.append(row)
        record = native.adapter.replay_fixture_arm(self.inputs, 0, self.metadata, transaction, 10)["record"]
        native.ledger.start_arm(evidence / "ledger", self.inputs, 0)
        native.ledger.finish_arm(evidence / "ledger", self.inputs, 0, record)
        (directory / "server.log").write_text("authored baseline startup\n")
        observation = {"evidence_kind": "native_greedy_arm_observation", "ordinal": 0,
                       "admission": "none", "native_qualification": False,
                       "launch_sha256": native._digest(launch), "properties": journal.properties,
                       "server_cleanup_confirmed": True, "terminal_resource_acknowledged": True,
                       "process_affinity": [0, 1, 2, 3],
                       "mapped_libraries": [{"path": "/owned/authored-library.so", "size_bytes": 10,
                                             "sha256": hashlib.sha256(b"authored library").hexdigest()}],
                       "decoder_startup": native.decoder_startup(directory / "server.log", "none"),
                       **native._encoded_record(record)}
        observation["mapped_libraries_sha256"] = native._digest(observation["mapped_libraries"])
        native.ledger._put(directory / "worker-result.json", observation)
        finished = {"ordinal": 0, "finished_at": 11, "record_sha256": native._digest(native._encoded_record(record))}
        native.ledger._put(directory / "task-finished.json", finished)
        native.ledger._put(directory / "resource-ack.json", {"ordinal": 0, "resource_limits_passed": True,
                                                             "task_finished_sha256": native._digest(finished)})
        proof = {"evidence_kind": "native_greedy_process_supervision", "status": "completed",
                 "ready_observed": True, "child_exit_code": 0,
                 "cleanup_confirmed": True, "rest_completed": True, "observed_peak_rss_bytes": 1024,
                 "terminal_resource_observation": {"observed_at": 12, "rss_bytes": 1024,
                                                    "available_bytes": 13 * native.supervisor.GIB}}
        native.ledger._put(directory / "supervision.json", proof)
        receipts = native.bind_observed_receipts(evidence, self.inputs, report, manifest)
        first = receipts[0]["observations"][0]["baseline"]
        self.assertEqual(first["status"], "completed")
        self.assertEqual(first["metrics"]["peak_ram_bytes"], 1024)
        self.assertTrue(first["correct"])
        self.assertEqual(receipts[0]["target"]["chat_template_sha256"],
                         hashlib.sha256(b"fictional chat template\n").hexdigest())
        self.assertNotEqual(receipts[0]["target"]["chat_template_sha256"],
                            observation["properties"]["runtime_chat_template"]["effective_sha256"])
        self.assertEqual(sum(pair[arm]["status"] == "completed" for receipt in receipts
                             for pair in receipt["observations"] for arm in native.ARMS), 1)
        for key in ("cleanup_confirmed", "ready_observed", "child_exit_code"):
            with self.subTest(missing_proof=key):
                changed = {k: value for k, value in proof.items() if k != key}
                (directory / "supervision.json").write_text(json.dumps(changed))
                with self.assertRaisesRegex(ValueError, "matching process/transaction proof"):
                    native.bind_observed_receipts(evidence, self.inputs, report, manifest)
        (directory / "supervision.json").write_text(json.dumps(proof))
        for key in ("mapped_libraries", "mapped_libraries_sha256"):
            with self.subTest(missing_observation=key):
                changed = {k: value for k, value in observation.items() if k != key}
                (directory / "worker-result.json").write_text(json.dumps(changed))
                with self.assertRaisesRegex(ValueError, "matching process/transaction proof"):
                    native.bind_observed_receipts(evidence, self.inputs, report, manifest)


if __name__ == "__main__":
    unittest.main()
