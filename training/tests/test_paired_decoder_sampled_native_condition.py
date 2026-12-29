"""Authored sampled records and owned inert HTTP only; no model observations."""
import base64
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from training.decision_models import paired_decoder_sampled_native_condition as sampled
from training.tests import test_paired_decoder_sampled_replay as replay_fixtures
from training.tests import test_paired_decoder_native_condition as native_fixtures
from training.tests import test_paired_decoder_load_condition as load_fixtures


def inert_sampled_worker(config_path):
    """Use only the authored Python HTTP service and explicit fixture resources."""
    config = json.loads(Path(config_path).read_text())
    replay_fixtures.SampledReplayTests.setUpClass()
    fixture = replay_fixtures.SampledReplayTests()
    native = sampled.native
    with patch.object(native.os, "sched_getaffinity", return_value={0, 1, 2, 3}), \
            patch.object(native, "telemetry", return_value={"fixture": "authored; no physical telemetry"}):
        result = native.worker_core(fixture.plan, 0, fixture.metadata(), config["launch"],
            Path(config["directory"]), budget_end=config["budget_end"], prior_prompt=None,
            limits=native.supervisor.Limits(**config["limits"]), port=config["port"],
            arm_plan=sampled.arm_plan, collect_transaction=sampled.collect_transaction,
            observation_kind=sampled.OBSERVATION_KIND)
    return 0 if result["record"]["status"] == "completed" else 1


class SampledNativeConditionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        replay_fixtures.SampledReplayTests.setUpClass()
        cls.fixture = replay_fixtures.SampledReplayTests()
        cls.source = cls.fixture.plan

    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.condition = sampled.read_condition()

    def initialise(self):
        evidence = self.root / "evidence"
        evidence.mkdir()
        sampled.ledger.initialize(evidence / "ledger", self.source, contract=sampled.sampled_ledger.CONTRACT)
        return evidence

    def record(self, ordinal=0):
        return self.fixture.replay(ordinal=ordinal)["record"]

    def authored_preparation(self):
        """Existing authored identity vectors only; no actual device/runtime claim."""
        fixture = native_fixtures.NativeConditionTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.root = self.root
        fixture.metadata = self.fixture.metadata()
        evidence, report, _ = fixture.authored_preparation()
        shutil.rmtree(evidence / "ledger")
        sampled.ledger.initialize(evidence / "ledger", self.source, contract=sampled.sampled_ledger.CONTRACT)
        rights = sampled.native._json(evidence / "rights-review.json")
        rights["condition_sha256"] = sampled.CONDITION_SHA256
        (evidence / "rights-review.json").write_bytes(sampled.canonical_input(rights))
        sampled.ledger._put(evidence / "plan.json", sampled.plan())
        report["condition_sha256"] = sampled.CONDITION_SHA256
        return evidence, report

    def authored_manifest(self, evidence):
        excluded = {"evidence-manifest.json", "receipt.json", "sampled-summary.json", "dflash2-receipt.json", "dspark-receipt.json"}
        manifest = {"condition_sha256": sampled.CONDITION_SHA256, "source_plan_sha256": sampled._digest(self.source),
                    "collector_source_sha256": sampled.source_bindings(),
                    "files": [sampled.native._file_identity(path, evidence) for path in sorted(evidence.rglob("*"))
                              if path.is_file() and path.name not in excluded]}
        (evidence / "evidence-manifest.json").write_bytes(sampled.canonical_input(manifest))
        return manifest

    def authored_readiness(self):
        prompts = {}
        for ordinal in range(0, 16, 2):
            witness = self.fixture.replay(ordinal=ordinal)["witness"]
            prompts[witness["fixture_id"]] = {key: witness[key] for key in ("rendered_prompt_sha256", "prompt_ids_sha256")}
        return {"receipt": self.condition["received_load_readiness"], "prompt_witnesses": prompts}

    def authored_complete_arm(self, evidence, ordinal):
        """Fabricated proof fields test the binder; no native run is asserted."""
        request = sampled.arm_plan(self.source, ordinal)
        directory = evidence / "arms" / f"{ordinal:03d}"
        directory.mkdir(parents=True)
        assets = {role: {**request[role], "local_path": "/owned/" + role + ".gguf"}
                  for role in ("target", "drafter") if request[role] is not None}
        launch = {"executable": {"local_path": "/owned/llama-server", "sha256": sampled.adapter.BINARY_SHA256},
                  "assets": assets, "runtime_revision": sampled.adapter.RUNTIME_REVISION,
                  "arm_plan_sha256": sampled._digest(request)}
        launch["argv"] = ["/owned/llama-server", *request["common_args"], "--model", assets["target"]["local_path"], *request["draft_args"]]
        if request["drafter"] is not None:
            launch["argv"] += ["--model-draft", assets["drafter"]["local_path"]]
        sampled.ledger._put(directory / "launch.json", launch)
        tx = self.fixture.transaction(ordinal)
        props = json.loads(tx[0]["response"])
        props.update(model_path=assets["target"]["local_path"], build_info="b13358-08c00f2be")
        tx[0]["response"] = json.dumps(props).encode()
        journal = sampled.native.DurableJournal(directory, self.fixture.metadata(), launch)
        for row in tx:
            journal.append(row)
        record = sampled.replay.replay_saved_transaction(self.source, ordinal, self.fixture.metadata(), tx, 5)["record"]
        sampled.ledger.start_arm(evidence / "ledger", self.source, ordinal, contract=sampled.sampled_ledger.CONTRACT)
        sampled.ledger.finish_arm(evidence / "ledger", self.source, ordinal, record, contract=sampled.sampled_ledger.CONTRACT)
        text = "authored source-test startup; no native execution\n"
        if request["arm"] == "accelerated":
            text += "adding speculative implementation 'draft-dflash2'\n- n_max=15, n_min=0, p_min=0.00\n- block_size=16, mask_token_id=3, n_extract=1\n"
        (directory / "server.log").write_text(text)
        decoded = sampled.native.validated_decoder_metadata(evidence)["dflash2"]
        libraries = [{"path": "/owned/authored-library.so", "size_bytes": 10, "sha256": hashlib.sha256(b"authored library").hexdigest()}]
        observation = {"evidence_kind": sampled.OBSERVATION_KIND, "ordinal": ordinal, "admission": "none",
            "native_qualification": False, "launch_sha256": sampled._digest(launch), "properties": journal.properties,
            "server_cleanup_confirmed": True, "terminal_resource_acknowledged": True, "completion_attempts": 1,
            "process_affinity": [0, 1, 2, 3], "mapped_libraries": libraries,
            "mapped_libraries_sha256": sampled._digest(libraries),
            "decoder_startup": sampled.native.decoder_startup(directory / "server.log", request["decoder_mode"], decoded),
            **sampled.native._encoded_record(record)}
        sampled.ledger._put(directory / "worker-result.json", observation)
        finished = {"ordinal": ordinal, "finished_at": 11, "record_sha256": sampled._digest(sampled.native._encoded_record(record))}
        sampled.ledger._put(directory / "task-finished.json", finished)
        sampled.ledger._put(directory / "resource-ack.json", {"ordinal": ordinal, "resource_limits_passed": True,
                                                               "task_finished_sha256": sampled._digest(finished)})
        proof = {"evidence_kind": sampled.SUPERVISION_KIND, "status": "completed", "ready_observed": True,
                 "child_exit_code": 0, "cleanup_confirmed": True, "rest_completed": True,
                 "sample_interval_seconds": 0.25, "rest_seconds_observed": 2,
                 "observed_peak_rss_bytes": 1024, "minimum_observed_available_bytes": 13 * 1024 ** 3,
                 "resource_samples": [[0, 1024, 13 * 1024 ** 3], [0.25, 1024, 13 * 1024 ** 3]],
                 "terminal_resource_observation": {"observed_at": 12, "rss_bytes": 1024, "available_bytes": 13 * 1024 ** 3}}
        sampled.ledger._put(directory / "supervision.json", proof)
        return directory

    def test_held_condition_keeps_full_scope_budget_and_no_execution(self):
        held = copy.deepcopy(self.condition)
        held.update(execution_enabled=False, received_sampled_activation=None)
        with patch.object(sampled, "NATIVE_SAMPLED_ENABLED", False), \
                patch.object(sampled, "read_condition", return_value=held):
            value = sampled.plan()
            self.assertFalse(value["execution_enabled"])
            self.assertFalse(sampled.NATIVE_SAMPLED_ENABLED)
            self.assertIsNone(value["condition"]["received_sampled_activation"])
            self.assertEqual((self.source["planned_pairs"], self.source["planned_arm_slots"]), (128, 256))
            self.assertEqual(self.source["all_extensions"]["planned_pairs"], 288)
            arithmetic = value["budget_derivation"]
            self.assertEqual(arithmetic["all_dflash2_arm_phase_seconds"], 128 * 147)
            self.assertEqual(arithmetic["bounded_preparation_subprocess_and_transfer_seconds"], 1350)
            self.assertEqual(arithmetic["remaining_overhead_allowance_seconds"], 384)
            self.assertEqual(arithmetic["next_arm_json_file_reservations"], 14)
            self.assertEqual(arithmetic["next_arm_diagnostic_file_reservations"], 2)
            self.assertEqual(arithmetic["maximum_diagnostic_file_bytes"], 4 * 1024 ** 2)
            self.assertEqual(arithmetic["maximum_exported_diagnostic_bytes"], 16 * 1024 ** 2)
            self.assertEqual(arithmetic["maximum_existing_diagnostic_bytes_before_another_arm"], 8 * 1024 ** 2)
            self.assertFalse(arithmetic["completion_guaranteed"])
            self.assertEqual(sampled.native.read_condition()["bounds"]["overall_seconds"], 3300)
            self.assertEqual(sampled.native.MAX_EVIDENCE_BYTES, 4 * 1024 ** 2)
            with patch.object(sampled, "_bound_context", side_effect=AssertionError("no context probe")), \
                    patch.object(sampled.acquisition, "_prepare", side_effect=AssertionError("no acquisition")):
                with self.assertRaisesRegex(ValueError, "held"):
                    sampled.execute(self.root / "not-created")
                with self.assertRaisesRegex(ValueError, "held"):
                    sampled.worker(self.root / "not-created", 0, time.monotonic() + 10)
            self.assertFalse((self.root / "not-created").exists())

    def test_sampled_context_is_separate_and_activation_placeholders_remain_held(self):
        fixture = load_fixtures.LoadConditionTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        event = copy.deepcopy(fixture.event)
        event["inputs"] = {"execute_native_sampled": "true"}
        environment = {**fixture.environment,
            "GITHUB_WORKFLOW_REF": "edithatogo/models_lang/" + sampled.WORKFLOW_PATH + "@refs/heads/main",
            "GITHUB_WORKFLOW_SHA": fixture.source}
        context = sampled.github_context(event, environment, fixture.source)
        self.assertEqual(context["scope"], "frozen_native_sampled_development_canary")
        self.assertEqual(context["workflow_ref"], environment["GITHUB_WORKFLOW_REF"])
        self.assertEqual(context["workflow_sha"], fixture.source)
        for value in (1, False, "false", None):
            changed = copy.deepcopy(event)
            changed["inputs"]["execute_native_sampled"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                sampled.github_context(changed, environment, fixture.source)
        for key in ("GITHUB_WORKFLOW_REF", "GITHUB_WORKFLOW_SHA"):
            for missing in (True, False):
                changed = dict(environment)
                if missing:
                    del changed[key]
                else:
                    changed[key] = "other/workflow@refs/heads/main" if key.endswith("REF") else "b" * 40
                with self.subTest(key=key, missing=missing), self.assertRaises(ValueError):
                    sampled.github_context(event, changed, fixture.source)
        placeholder = copy.deepcopy(self.condition)
        placeholder.update(execution_enabled=True, received_sampled_activation={"unreviewed": True})
        with patch.object(sampled, "NATIVE_SAMPLED_ENABLED", True), patch.object(sampled, "read_condition", return_value=placeholder):
            with self.assertRaisesRegex(ValueError, "activation reference"):
                sampled._require_enabled()

    def test_sampled_worker_environment_preserves_exact_workflow_identity(self):
        self.initialise()
        (self.root / "private").mkdir()
        identity = {"GITHUB_WORKFLOW_REF": "edithatogo/models_lang/" + sampled.WORKFLOW_PATH + "@refs/heads/main",
                    "GITHUB_WORKFLOW_SHA": "a" * 40}

        def inspect_spawn(*args, **kwargs):
            kwargs["spawn"]()
            return {"status": "not_attempted", "reason": "authored spawn inspection only"}

        with patch.dict(sampled.os.environ, identity), \
                patch.object(sampled, "prepare_launch", return_value={"evidence_kind": "authored launch inspection"}), \
                patch.object(sampled.native, "supervise_native_arm", side_effect=inspect_spawn), \
                patch.object(sampled.subprocess, "Popen") as spawn:
            sampled.run_arms(self.root, self.source, self.root / "absent-runtime", self.root / "absent-assets",
                             time.monotonic() + self.condition["bounds"]["overall_seconds"])
        spawn.assert_called_once()
        for name, expected in identity.items():
            self.assertEqual(spawn.call_args.kwargs["env"][name], expected)

    def test_exact_schedule_and_sampled_command_are_separate_from_greedy_defaults(self):
        for ordinal in (0, 1, 16, 17, 126, 127):
            request = sampled.arm_plan(self.source, ordinal)
            self.assertEqual(request["completion_settings"]["seed"], self.source["arm_slots"][ordinal]["seed"])
            self.assertEqual(request["completion_settings"]["temperature"], 0.7)
            if request["arm"] == "accelerated":
                index = request["draft_args"].index("--spec-draft-sampling")
                self.assertEqual(request["draft_args"][index + 1], "probabilistic")
        for ordinal in (True, -1, 128, 255, 256):
            with self.subTest(ordinal=ordinal), self.assertRaises(ValueError):
                sampled.arm_plan(self.source, ordinal)
        self.assertEqual(sampled.adapter.COMPLETION["temperature"], 0)
        old = sampled.adapter.arm_plan(sampled.native.read_inputs(), 1)
        self.assertEqual(old["draft_args"][old["draft_args"].index("--spec-draft-sampling") + 1], "greedy")

    def test_session_reuses_saved_replay_and_retains_rejected_completion_bytes(self):
        for changed in (False, True):
            with self.subTest(changed=changed):
                tx = self.fixture.transaction(1)
                if changed:
                    obj = json.loads(tx[-1]["response"])
                    obj["generation_settings"]["seed"] += 1
                    tx[-1]["response"] = json.dumps(obj).encode()
                journal = []

                def read(port, path, request, deadline):
                    expected = tx[len(journal)]
                    self.assertEqual((path, request), (expected["path"], expected["request"]))
                    return expected["response"]

                with patch.object(sampled.session, "_read_local", side_effect=read):
                    if changed:
                        with self.assertRaises(ValueError):
                            sampled.collect_transaction(self.source, 1, self.fixture.metadata(), port=9931,
                                deadline=time.monotonic() + 5, retained=journal)
                    else:
                        result = sampled.collect_transaction(self.source, 1, self.fixture.metadata(), port=9931,
                            deadline=time.monotonic() + 5, retained=journal)
                        self.assertEqual(result["record"]["status"], "completed")
                        self.assertEqual(result["draft_activity"]["status"], "positive")
                        self.assertFalse(result["execution_verified"] or result["probabilistic_path"]["direct_branch_observed"])
                self.assertEqual(journal, tx)

    def test_property_or_prompt_mismatch_stops_before_completion(self):
        for mismatch in ("slots", "prompt"):
            tx = self.fixture.transaction()
            prior = None
            if mismatch == "slots":
                obj = json.loads(tx[0]["response"])
                obj["total_slots"] = 2
                tx[0]["response"] = json.dumps(obj).encode()
            else:
                prior = {"rendered_prompt_sha256": "0" * 64, "prompt_ids_sha256": "0" * 64}
            journal = []
            with patch.object(sampled.session, "_read_local", side_effect=lambda *args: tx[len(journal)]["response"]) as read:
                with self.subTest(mismatch=mismatch), self.assertRaises(ValueError):
                    sampled.collect_transaction(self.source, 0, self.fixture.metadata(), port=9931,
                        deadline=time.monotonic() + 5, retained=journal, prior_prompt=prior)
            self.assertNotIn("/completion", [call.args[1] for call in read.call_args_list])

    def test_default_ledger_contract_is_byte_compatible_and_sampled_recovery_keeps_all_slots(self):
        greedy = sampled.native.read_inputs()
        explicit = sampled.ledger.LedgerContract(sampled.ledger._plan, sampled.native.summarize_evidence)
        for name, contract in (("default", None), ("explicit", explicit)):
            sampled.ledger.initialize(self.root / name, greedy, contract=contract)
        self.assertEqual((self.root / "default/schedule.json").read_bytes(),
                         (self.root / "explicit/schedule.json").read_bytes())
        self.assertEqual(sampled.ledger.recover(self.root / "default", greedy),
                         sampled.ledger.recover(self.root / "explicit", greedy, contract=explicit))
        evidence = self.initialise()
        rows = sampled.ledger.recover(evidence / "ledger", self.source, contract=sampled.sampled_ledger.CONTRACT)
        self.assertEqual(len(rows), 256)
        self.assertEqual(sum(row["status"] == "unsupported" for row in rows), 64)
        self.assertEqual(sum(row["status"] == "not_attempted" for row in rows), 192)
        sampled.ledger.start_arm(evidence / "ledger", self.source, 0, contract=sampled.sampled_ledger.CONTRACT)
        rows = sampled.ledger.recover(evidence / "ledger", self.source, contract=sampled.sampled_ledger.CONTRACT)
        self.assertEqual(rows[0]["status"], "unknown")
        with self.assertRaises(ValueError):
            sampled.ledger.start_arm(evidence / "ledger", self.source, 1, contract=sampled.sampled_ledger.CONTRACT)
        with self.assertRaises(ValueError):
            sampled.sampled_ledger.empty(self.source["arm_slots"][128], True)

    def test_failed_valid_response_stays_failed_and_missing_denominator_is_rejected(self):
        evidence = self.initialise()
        record = self.record()
        record.update(status="failed", reason="authored post-response resource failure")
        sampled.ledger.start_arm(evidence / "ledger", self.source, 0, contract=sampled.sampled_ledger.CONTRACT)
        sampled.ledger.finish_arm(evidence / "ledger", self.source, 0, record, contract=sampled.sampled_ledger.CONTRACT)
        rows = sampled.ledger.recover(evidence / "ledger", self.source, contract=sampled.sampled_ledger.CONTRACT)
        summary = sampled.sampled_ledger.summarize(self.source, rows)
        self.assertEqual(rows[0]["raw_response"], record["raw_response"])
        self.assertIsNone(summary["observations"][0]["correct"])
        self.assertEqual(summary["conditions"][0]["planned_pairs"], 64)
        self.assertEqual(summary["conditions"][1]["outcome_counts"]["accelerated"]["unsupported"], 64)
        self.assertIsNone(summary["conditions"][0]["mean_differences"]["normalised_length"])
        with self.assertRaises(ValueError):
            sampled.sampled_ledger.summarize(self.source, rows[:-1])
        sampled.ledger._put(evidence / "receipt.json", {"condition_sha256": sampled.CONDITION_SHA256,
            "preparation_status": "failed", "temporary_assets_removed": True, "failure": record["reason"]})
        report = sampled.finalize(self.root)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["planned_arm_slots"], 256)
        self.assertEqual(report["completion_dispatches_unknown"], 1)
        self.assertIsNone(report["inference_executed"])
        self.assertEqual(report["portable_receipts"], [])

    def test_reservation_stops_before_another_arm_without_dropping_slots(self):
        evidence = self.initialise()
        allowance = sampled.remaining_arm_allowance(evidence, self.condition, 447, 0)
        self.assertTrue(allowance["may_start"])
        self.assertFalse(sampled.remaining_arm_allowance(evidence, self.condition, 446.9, 0)["may_start"])
        for index in range(15):
            (evidence / f"authored-{index}.json").write_bytes(b" " * 1024 ** 2)
        self.assertFalse(sampled.remaining_arm_allowance(evidence, self.condition, 21000, 0)["may_start"])
        with patch.object(sampled, "prepare_launch", side_effect=AssertionError("no asset access")):
            result = sampled.run_arms(self.root, self.source, self.root / "absent", self.root / "absent", time.monotonic() + 21000)
        self.assertEqual(result["status"], "not_attempted")
        self.assertEqual(result["ordinal"], 0)
        rows = sampled.ledger.recover(evidence / "ledger", self.source, contract=sampled.sampled_ledger.CONTRACT)
        self.assertEqual(len(rows), 256)
        self.assertFalse(any(path.name.endswith(".start.json") for path in (evidence / "ledger").iterdir()))

    def test_export_defaults_stay_four_mib_and_sampled_explicit_allowance_is_separate(self):
        evidence = self.root / "evidence"
        evidence.mkdir()
        for index in range(5):
            (evidence / f"authored-{index}.json").write_bytes(b"[]" + b" " * (1024 ** 2 - 2))
        for maximum, expected in ((None, False), (32 * 1024 ** 2, True)):
            output = io.StringIO()
            kwargs = {} if maximum is None else {"maximum_exported_json_bytes": maximum}
            with redirect_stdout(output):
                result = sampled.acquisition.emit_evidence(self.root, **kwargs)
            self.assertIs(result, expected)
            summary = json.loads(output.getvalue().splitlines()[-1])
            self.assertIs(summary["all_json_exported"], expected)
            self.assertEqual(summary["json_bytes"], (5 if expected else 4) * 1024 ** 2)
        for bad in (True, 0, -1):
            with self.subTest(maximum=bad), self.assertRaises(ValueError):
                sampled.acquisition.emit_evidence(self.root, maximum_exported_json_bytes=bad)

    def test_default_diagnostic_export_preserves_exact_existing_serialization(self):
        evidence = self.root / "evidence"
        evidence.mkdir()
        document = b'{"authored":true}\n'
        diagnostic = b"\xffauthored diagnostic\n" * 1000
        (evidence / "authored.json").write_bytes(document)
        (evidence / "diagnostic.log").write_bytes(diagnostic)
        expected = [
            {"evidence_kind": "paired_load_evidence_file", "path": "authored.json",
             "size_bytes": len(document), "sha256": hashlib.sha256(document).hexdigest(),
             "chunk_index": 0, "chunk_count": 1, "raw_base64": base64.b64encode(document).decode("ascii")},
            {"evidence_kind": "paired_load_evidence_file", "path": "diagnostic.log",
             "size_bytes": len(diagnostic), "sha256": hashlib.sha256(diagnostic).hexdigest(),
             "diagnostic_excerpt_utf8": diagnostic[:8192].decode("utf-8", errors="replace"), "excerpt_truncated": True},
            {"evidence_kind": "paired_load_log_export", "json_bytes": len(document),
             "all_json_exported": True, "artifact_uploads": 0, "weight_bytes_exported": 0}]
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertTrue(sampled.acquisition.emit_evidence(self.root))
        self.assertEqual(output.getvalue(), "".join(json.dumps(row, sort_keys=True) + "\n" for row in expected))

    def test_exact_diagnostics_round_trip_full_authored_inventory_and_binder(self):
        evidence, report = self.authored_preparation()
        evidence = evidence.rename(self.root / "evidence")
        self.authored_complete_arm(evidence, 0)
        self.authored_complete_arm(evidence, 1)
        (evidence / "runtime-help.log").write_bytes(b"authored help; no native runtime\n" * 1500)
        (evidence / "reader-authored.log").write_bytes(bytes(range(256)) * 160)
        server = evidence / "arms/001/server.log"
        server.write_bytes(server.read_bytes() + b"authored long server diagnostic\n" * 1000)
        manifest = self.authored_manifest(evidence)
        budget = self.condition["evidence"]
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertTrue(sampled.acquisition.emit_evidence(self.root,
                maximum_exported_json_bytes=budget["maximum_exported_json_bytes"],
                maximum_diagnostic_file_bytes=budget["maximum_diagnostic_file_bytes"],
                maximum_exported_diagnostic_bytes=budget["maximum_exported_diagnostic_bytes"]))
        rows = [json.loads(line) for line in output.getvalue().splitlines()]
        summary = rows.pop()
        self.assertTrue(summary["all_json_exported"] and summary["all_diagnostics_exported"]
                        and summary["all_evidence_exported"])
        copied = self.root / "reconstructed"
        copied.mkdir()
        for name in sorted({row["path"] for row in rows}):
            chunks = [row for row in rows if row["path"] == name]
            self.assertEqual([row["chunk_index"] for row in chunks], list(range(len(chunks))))
            self.assertTrue(all(row["chunk_count"] == len(chunks) for row in chunks))
            self.assertFalse(any("diagnostic_excerpt_utf8" in row for row in chunks))
            raw = b"".join(base64.b64decode(row["raw_base64"], validate=True) for row in chunks)
            self.assertEqual(len(raw), chunks[0]["size_bytes"])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), chunks[0]["sha256"])
            self.assertEqual(raw, (evidence / name).read_bytes())
            target = copied / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        self.assertEqual(summary["diagnostic_bytes"], sum(path.stat().st_size for path in evidence.rglob("*.log")))
        self.assertEqual(sampled._retained_files(copied), manifest["files"])
        with patch.object(sampled.native, "load_readiness", return_value=self.authored_readiness()):
            original = sampled.bind_observed_receipts(evidence, self.source, report, manifest)
            received = sampled.bind_observed_receipts(copied, self.source, report, manifest)
        self.assertEqual(received, original)
        self.assertEqual(len(received["receipts"][0]["schedule"]), 64)
        self.assertFalse(received["direct_verifier_branch_observed"])

    def test_diagnostic_bounds_are_explicit_and_omissions_make_export_incomplete(self):
        evidence = self.root / "evidence"
        evidence.mkdir()
        (evidence / "authored.json").write_bytes(b"{}")
        for sizes, limit, total, exported in (((11,), 10, 20, 0), ((8, 8), 10, 10, 8)):
            with self.subTest(sizes=sizes):
                for path in evidence.glob("*.log"):
                    path.unlink()
                for index, size in enumerate(sizes):
                    (evidence / f"authored-{index}.log").write_bytes(b"x" * size)
                output = io.StringIO()
                with redirect_stdout(output):
                    self.assertFalse(sampled.acquisition.emit_evidence(self.root,
                        maximum_diagnostic_file_bytes=limit, maximum_exported_diagnostic_bytes=total))
                rows = [json.loads(line) for line in output.getvalue().splitlines()]
                self.assertTrue(rows[-1]["all_json_exported"])
                self.assertFalse(rows[-1]["all_diagnostics_exported"] or rows[-1]["all_evidence_exported"])
                self.assertEqual(rows[-1]["diagnostic_bytes"], exported)
                omitted = [row for row in rows if row.get("omitted_due_to_export_bound")]
                self.assertEqual(len(omitted), 1)
                self.assertNotIn("raw_base64", omitted[0])
        for limit, total in ((None, 10), (10, None), (True, 10), (10, True), (0, 10),
                             (-1, 10), (10, -1), (10, 9), (1.0, 10), (10, float("inf"))):
            with self.subTest(limit=limit, total=total), self.assertRaises(ValueError):
                sampled.acquisition.emit_evidence(self.root, maximum_diagnostic_file_bytes=limit,
                                                  maximum_exported_diagnostic_bytes=total)

    def test_diagnostic_reserve_and_terminal_overflow_preserve_all_missing_slots(self):
        evidence = self.initialise()
        bound = self.condition["evidence"]["maximum_diagnostic_file_bytes"]
        for index in range(2):
            (evidence / f"authored-{index}.log").write_bytes(b"x" * bound)
        self.assertTrue(sampled.remaining_arm_allowance(evidence, self.condition, 21000, 0)["may_start"])
        (evidence / "authored-extra.log").write_bytes(b"x")
        value = sampled.remaining_arm_allowance(evidence, self.condition, 21000, 0)
        self.assertFalse(value["may_start"])
        self.assertEqual(value["reason"], "sampled_next_arm_diagnostic_evidence_reserve")
        self.assertEqual(value["existing_diagnostic_bytes"], 2 * bound + 1)
        with patch.object(sampled, "prepare_launch", side_effect=AssertionError("no asset access")):
            stopped = sampled.run_arms(self.root, self.source, self.root / "absent", self.root / "absent", time.monotonic() + 21000)
        self.assertEqual(stopped["ordinal"], 0)
        (evidence / "authored-0.log").write_bytes(b"x" * (bound + 1))
        self.assertEqual(sampled.remaining_arm_allowance(evidence, self.condition, 21000, 0)["reason"],
                         "sampled_existing_diagnostic_exceeds_per_file_bound")
        sampled.ledger._put(evidence / "receipt.json", {"condition_sha256": sampled.CONDITION_SHA256,
            "preparation_status": "not_attempted", "temporary_assets_removed": True, "failure": None})
        report = sampled.finalize(self.root)
        self.assertEqual(report["status"], "unknown")
        self.assertEqual(report["dflash2_collection_status"], "unknown")
        self.assertFalse(report["diagnostic_export_within_bound"])
        self.assertTrue(report["json_export_within_bound"])
        self.assertEqual(report["diagnostic_export"]["maximum_total_bytes"], 16 * 1024 ** 2)
        for index in range(5):
            (evidence / f"authored-{index}.log").write_bytes(b"x" * bound)
        report = sampled.finalize(self.root)
        self.assertEqual(report["status"], "unknown")
        self.assertFalse(report["diagnostic_export_within_bound"])
        self.assertEqual(report["diagnostic_export"]["total_bytes"], 5 * bound + 1)
        records = sampled.ledger.recover(evidence / "ledger", self.source, contract=sampled.sampled_ledger.CONTRACT)
        self.assertEqual(len(records), 256)
        self.assertEqual(sum(row["status"] == "not_attempted" for row in records), 192)
        self.assertEqual(sum(row["status"] == "unsupported" for row in records), 64)

    def test_sampled_report_cli_passes_both_separate_diagnostic_limits(self):
        budget = self.condition["evidence"]
        with patch.object(sampled, "finalize") as finalize, patch.object(sampled.acquisition, "emit_evidence", return_value=True) as emit:
            self.assertEqual(sampled.main(["report", "--work", str(self.root)]), 0)
        finalize.assert_called_once_with(self.root)
        emit.assert_called_once_with(self.root, maximum_json_file_bytes=budget["maximum_json_file_bytes"],
            maximum_exported_json_bytes=budget["maximum_exported_json_bytes"],
            maximum_diagnostic_file_bytes=budget["maximum_diagnostic_file_bytes"],
            maximum_exported_diagnostic_bytes=budget["maximum_exported_diagnostic_bytes"])

    def test_authored_binder_keeps_64_pairs_per_method_and_source_inference_distinct(self):
        evidence, report = self.authored_preparation()
        self.authored_complete_arm(evidence, 0)
        self.authored_complete_arm(evidence, 1)
        manifest = self.authored_manifest(evidence)
        with patch.object(sampled.native, "load_readiness", return_value=self.authored_readiness()):
            value = sampled.bind_observed_receipts(evidence, self.source, report, manifest)
        self.assertEqual(len(value["receipts"]), 2)
        self.assertFalse(value["direct_verifier_branch_observed"] or value["equivalence_established"])
        plain, unsupported = value["receipts"]
        self.assertEqual(len(plain["schedule"]), 64)
        self.assertEqual(len(unsupported["schedule"]), 64)
        self.assertEqual(sampled.validate_and_summarize(plain)["complete_pairs"], 1)
        self.assertIsNone(sampled.validate_and_summarize(plain)["greedy_agreement"])
        self.assertTrue(all(row["accelerated"]["status"] == "unsupported" and row["baseline"]["status"] == "not_attempted"
                            for row in unsupported["observations"]))
        witness = value["verifier_witnesses"][1]
        self.assertEqual(witness["reported_draft_activity"]["status"], "positive")
        self.assertTrue(witness["source_inferred_verifier_path"]["actual_launch_and_settings_bound"])
        self.assertFalse(witness["source_inferred_verifier_path"]["direct_branch_observed"])
        self.assertNotEqual(plain["baseline"]["config_sha256"], sampled._digest(self.source["arm_slots"][0]["request"]))
        self.assertEqual(plain["conditions"]["mode"], "sampled")

    def test_authored_binder_refuses_wrong_seed_terminal_and_monitoring_proofs(self):
        evidence, report = self.authored_preparation()
        directory = self.authored_complete_arm(evidence, 0)
        original = (directory / "supervision.json").read_bytes()
        readiness = self.authored_readiness()
        for change in ("cleanup", "gap", "terminal"):
            proof = json.loads(original)
            if change == "cleanup":
                proof["cleanup_confirmed"] = False
            elif change == "gap":
                proof["resource_samples"][1][0] = 1.01
            else:
                proof["terminal_resource_observation"]["available_bytes"] = 1024 ** 3
            (directory / "supervision.json").write_bytes(sampled.canonical_input(proof))
            manifest = self.authored_manifest(evidence)
            with self.subTest(change=change), patch.object(sampled.native, "load_readiness", return_value=readiness):
                with self.assertRaises(ValueError):
                    sampled.bind_observed_receipts(evidence, self.source, report, manifest)
        (directory / "supervision.json").write_bytes(original)
        step = sampled.native._json(directory / "step-003.json")
        response = json.loads(base64.b64decode(step["raw_response_base64"]))
        response["generation_settings"]["seed"] += 1
        raw = sampled.canonical_input(response)
        step.update(raw_response_base64=base64.b64encode(raw).decode(), response_bytes=len(raw), response_sha256=hashlib.sha256(raw).hexdigest())
        (directory / "step-003.json").write_bytes(sampled.canonical_input(step))
        manifest = self.authored_manifest(evidence)
        with patch.object(sampled.native, "load_readiness", return_value=readiness), self.assertRaises(ValueError):
            sampled.bind_observed_receipts(evidence, self.source, report, manifest)

    def test_authored_manifest_cannot_omit_retained_transaction_or_process_proof(self):
        evidence, report = self.authored_preparation()
        self.authored_complete_arm(evidence, 0)
        complete = self.authored_manifest(evidence)
        for missing in (None, "arms/000/step-003.json", "arms/000/worker-result.json", "arms/000/supervision.json"):
            manifest = copy.deepcopy(complete)
            manifest["files"] = [] if missing is None else [row for row in manifest["files"] if row["path"] != missing]
            (evidence / "evidence-manifest.json").write_bytes(sampled.canonical_input(manifest))
            with self.subTest(missing=missing), self.assertRaisesRegex(ValueError, "complete stable retained-file inventory"):
                sampled.bind_observed_receipts(evidence, self.source, report, manifest)

    def test_authored_cleanup_exit_requires_finite_ordered_time_and_integer_zero_exit(self):
        evidence, report = self.authored_preparation()
        directory = self.authored_complete_arm(evidence, 0)
        proof = sampled.native._json(directory / "supervision.json")
        valid = {"child_exit_code": 0, "observed_at": 12.5, "available_bytes": 13 * 1024 ** 3}
        proof["cleanup_exit_observation"] = valid
        (directory / "supervision.json").write_bytes(sampled.canonical_input(proof))
        manifest = self.authored_manifest(evidence)
        readiness = self.authored_readiness()
        with patch.object(sampled.native, "load_readiness", return_value=readiness):
            self.assertEqual(len(sampled.bind_observed_receipts(evidence, self.source, report, manifest)["receipts"]), 2)
        invalid = [[], {}, {**valid, "child_exit_code": False}, {**valid, "child_exit_code": 0.0},
                   {**valid, "child_exit_code": 1}, {**valid, "available_bytes": 1024 ** 3}]
        invalid += [{**valid, "observed_at": value} for value in
                    (None, False, "12.5", 11.5, float("nan"), float("inf"), float("-inf"))]
        for index, exit_proof in enumerate(invalid):
            proof["cleanup_exit_observation"] = exit_proof
            # The deliberately non-finite cases also exercise the saved JSON reader.
            (directory / "supervision.json").write_text(json.dumps(proof), encoding="utf-8")
            manifest = self.authored_manifest(evidence)
            with self.subTest(case=index), patch.object(sampled.native, "load_readiness", return_value=readiness):
                with self.assertRaises(ValueError):
                    sampled.bind_observed_receipts(evidence, self.source, report, manifest)

    @unittest.skipUnless(sys.platform == "linux", "owned native lifecycle fixture is Linux only")
    def test_inert_sampled_worker_uses_shared_terminal_resource_and_cleanup_lifecycle(self):
        evidence = self.initialise()
        directory = evidence / "arms/000"
        directory.mkdir(parents=True)
        tx = self.fixture.transaction()
        props = json.loads(tx[0]["response"])
        props.update(model_path="/owned/authored.gguf", build_info="b13358-08c00f2be")
        tx[0]["response"] = json.dumps(props).encode()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        server = self.root / "authored_http.py"
        server.write_text(native_fixtures.SERVER)
        config_path = self.root / "authored-worker.json"
        launch = {"argv": [sys.executable, str(server), str(config_path), "--spec-type", "none"],
                  "assets": {"target": {"local_path": "/owned/authored.gguf"}},
                  "environment": {"PATH": "/usr/bin:/bin", "HOME": str(self.root)}}
        limits = {"ready_seconds": 5, "task_seconds": 5, "cleanup_seconds": 1,
                  "rest_seconds": 0.01, "poll_seconds": 0.02}
        config = {"port": port, "directory": str(directory), "launch": launch, "limits": limits,
                  "budget_end": time.monotonic() + 30,
                  "transaction": [{**row, "response": base64.b64encode(row["response"]).decode()} for row in tx]}
        config_path.write_text(json.dumps(config))

        def spawn():
            code = ("import sys; from training.tests.test_paired_decoder_sampled_native_condition "
                    "import inert_sampled_worker; sys.exit(inert_sampled_worker(sys.argv[1]))")
            with (directory / "worker.log").open("wb") as stream:
                return subprocess.Popen([sys.executable, "-B", "-c", code, str(config_path)], cwd=sampled.ROOT,
                    stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)

        sample = lambda pid: (64 * 1024 ** 2 if pid is not None else None, 13 * sampled.native.supervisor.GIB)
        with patch.object(sampled.native.shutil, "disk_usage", return_value=SimpleNamespace(free=8 * sampled.native.supervisor.GIB)):
            result = sampled.native.supervise_native_arm(evidence / "ledger", self.source, 0, directory,
                spawn=spawn, budget_end=config["budget_end"], sample=sample, cleanup_sample=sample,
                limits=sampled.native.supervisor.Limits(**limits), ledger_contract=sampled.sampled_ledger.CONTRACT,
                observation_kind=sampled.OBSERVATION_KIND, supervision_kind=sampled.SUPERVISION_KIND)
        self.assertEqual(result["status"], "completed", (result, (directory / "worker.log").read_text()))
        self.assertTrue(result["cleanup_confirmed"] and result["rest_completed"])
        self.assertIsNotNone(result["terminal_resource_observation"])
        rows = sampled.ledger.recover(evidence / "ledger", self.source, contract=sampled.sampled_ledger.CONTRACT)
        self.assertEqual(len(rows), 256)
        self.assertEqual(rows[0]["status"], "completed")
        self.assertEqual(sum(row["status"] == "unsupported" for row in rows), 64)


if __name__ == "__main__":
    unittest.main()
