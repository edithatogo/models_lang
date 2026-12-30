"""Authored local-load contract tests; no asset acquisition or native model use."""
from copy import deepcopy
import base64
import hashlib
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import subprocess
import unittest
from unittest.mock import patch

from training.decision_models import paired_decoder_local_load as local
from training.tests import test_device_inventory as inventories
from training.tests import test_paired_decoder_canary as canary


def inventory():
    value = inventories.DeviceInventoryTests().receipt()
    value["os"]["distribution_id"]["value"] = "debian"
    value["os"]["version"]["value"] = "13"
    value["cpu"]["affinity_count"]["value"] = 4
    value["cpu"]["logical_count"]["value"] = 4
    value["memory"]["effective_available_bytes"]["value"] = 12 * local.supervisor.GIB
    value["memory"]["cgroup"]["minimum_headroom_bytes"] = 12 * local.supervisor.GIB
    return value


def encoded(value):
    return (json.dumps(value, sort_keys=True) + "\n").encode()


def source_identity():
    # Real local checkout identity, not evidence of a native observation or an
    # authenticated review. Activations/measurements below are authored mocks.
    return {name: local.references._git("rev-parse", ref).strip().decode()
            for name, ref in (("checked_out_source_sha", "HEAD"), ("checked_out_tree_sha", "HEAD^{tree}"))}


def complete_files():
    """Entirely authored readiness transcript, never a native receipt."""
    fixture = canary.PairedDecoderAdapterTests()
    fixture.setUp()
    metadata = fixture.metadata()
    files = {"metadata-target.json": encoded({"tokenizer_witness": metadata})}
    for method, ordinal in local.load.load_ordinals(fixture.inputs).items():
        plan = local.adapter.arm_plan(fixture.inputs, ordinal)
        assets = {"target": {**plan["target"], "local_path": "/fictional/" + plan["target"]["path"]}}
        argv = ["/fictional/llama-server", *plan["common_args"], "--model", assets["target"]["local_path"], *plan["draft_args"]]
        if plan["drafter"] is not None:
            assets["drafter"] = {**plan["drafter"], "local_path": "/fictional/" + plan["drafter"]["path"]}
            argv += ["--model-draft", assets["drafter"]["local_path"]]
        launch = {"runtime_revision": local.adapter.RUNTIME_REVISION, "arm_plan_sha256": local._digest(plan),
                  "executable": {"sha256": local.adapter.BINARY_SHA256, "local_path": "/fictional/llama-server"},
                  "assets": assets, "argv": argv}
        files[method + "-launch.json"] = encoded(launch)
        files[method + "-start.json"] = encoded({"method": method, "controller_invoked": True,
                                                 "launch_sha256": local._digest(launch)})
        props = {"chat_template": "fictional chat template", "total_slots": 1,
                 "default_generation_settings": {"n_ctx": 2048, "params": {"speculative.types": "none"}},
                 "model_path": assets["target"]["local_path"], "build_info": "b13358-08c00f2be"}
        transcript = [("/health", None, {"status": "ok"}), ("/props", None, props)]
        witnesses = {}
        for case in fixture.inputs["fixtures"]["cases"]:
            prompt, ids = "fictional rendering " + case["id"], [1, 2, 3]
            transcript += [("/apply-template", case["request"], {"prompt": prompt}),
                           ("/tokenize", {"content": prompt, "add_special": True, "parse_special": True,
                                          "with_pieces": False}, {"tokens": ids})]
            witnesses[case["id"]] = {"rendered_prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                                      "prompt_ids_sha256": local._digest(ids), "prompt_token_count": 3}
        steps = []
        for index, (path, request, response) in enumerate(transcript):
            raw = encoded(response)
            step = {"path": path, "request": request, "response_bytes": len(raw),
                    "response_sha256": hashlib.sha256(raw).hexdigest()}
            steps.append(step)
            files[f"{method}/step-{index:03d}.json"] = encoded({**step, "raw_response_base64": base64.b64encode(raw).decode()})
        files[f"{method}/result.json"] = encoded({
            "evidence_kind": "native_load_only_observation", "status": "completed", "reason": None,
            "inference_attempts": 0, "native_qualification": False, "admission": "none",
            "launch_descriptor_sha256": local._digest(launch), "ready_observed": True, "cleanup_confirmed": True,
            "child_exit_code": -15, "process_affinity": [0, 1, 2, 3], "observed_peak_rss_bytes": 4096,
            "minimum_observed_available_bytes": 12 * local.supervisor.GIB,
            "mapped_libraries": [{"path": "/fictional/libc.so.6", "size_bytes": 1234, "sha256": "a" * 64}],
            "startup_seconds": 0.1, "elapsed_seconds": 2.5,
            "steps": steps, "prompt_witnesses": witnesses,
            **local.load.load_properties_witness(props, metadata, launch),
        })
    return files


def prepared_files(condition, activation):
    """Authored acquisition and readiness records, not actual measurements."""
    files = complete_files()
    parent = local.acquisition.read_condition()
    target = json.loads(files["metadata-target.json"])["tokenizer_witness"]
    for role in local.adapter.ASSETS:
        witness = deepcopy(target)
        if role != "target":
            witness["fields"].append({"key": "tokenizer.ggml.mask_token_id", "size_bytes": 10, "sha256": "b" * 64})
            witness["tokenizer_sha256"] = local._digest(witness["fields"])
        files["metadata-" + role + ".json"] = encoded({
            "evidence_kind": "observed_read_only_gguf_metadata", "asset": local.adapter._asset(role),
            "licence_sha256": parent["licence"]["sha256"], "reader_revision": local.adapter.RUNTIME_REVISION,
            "python": "3.12.0 (fictional authored fixture)", "numpy": "2.5.5", "pyyaml": "6.0.5",
            "architecture": "fictional", "tensor_count": 1, "tokenizer_witness": witness,
            "model_loaded": False, "inference_attempts": 0, "admission": "none",
        })
    libraries = [{"path": "/fictional/libc.so.6", "size_bytes": 1234, "sha256": "a" * 64}]
    files.update({
        "device-inventory.json": encoded(inventory()),
        "host.json": encoded(local.host_requirements(inventory(), "glibc 2.41")),
        "controller-libraries.json": encoded({"mapped_libraries": libraries}),
        "capacity.json": encoded({"passed": True, "architecture": "x86_64", "affinity_count": 4,
                                  "effective_available_memory_bytes": 12 * local.supervisor.GIB,
                                  "working_disk_free_bytes": 4 * local.supervisor.GIB}),
        "runtime.json": encoded({**parent["runtime"], "archive_verified": True, "attestation_command_passed": True}),
        "runtime-attestation.log": b"Fictional authored attestation command fixture\n",
        "runtime-version.log": b"Fictional authored 1.1.1-dev fixture\n",
        "runtime-help.log": b"Fictional authored draft-dflash2 draft-dspark fixture\n",
        "reader-source.json": encoded({"revision": local.adapter.RUNTIME_REVISION,
                                       "files": [{**row, "sha256": "c" * 64} for row in parent["reader"]["files"]]}),
        "reader-wheels.json": encoded({"lock_sha256": parent["reader"]["wheel_lock_sha256"],
                                       "wheels": local.acquisition.reader_wheels(parent)}),
        "rights-review.json": encoded({"scope": condition["purpose"], "condition_sha256": local.CONDITION_SHA256,
                                       "intended_use_confirmation": condition["intended_use_confirmation"],
                                       "licence_sha256": parent["licence"]["sha256"]}),
        "receipt.json": encoded({
            "evidence_kind": "local_load_only_condition_receipt", "condition_sha256": local.CONDITION_SHA256,
            "condition": condition, "activation": activation, "preparation_status": "completed",
            "context": {"execution_scope": local.SCOPE, "device_class": "local_owner_controlled_environment",
                        "collector_source_sha256": local.source_bindings(), "inference_executed": False,
                        **source_identity()},
            "inference_attempts": 0, "native_qualification": False, "admission": "none",
            "status": "completed", "failure": None, "temporary_assets_removed": True,
        }),
    })
    manifest = encoded({"evidence_kind": "observed_local_load_evidence_manifest", "admission": "none",
                        "native_qualification": False, "condition_sha256": local.CONDITION_SHA256,
                        "files": [{"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
                                  for name, raw in sorted(files.items())]})
    return files, manifest


class LocalLoadTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_disabled_plan_reuses_exact_assets_runtime_scope_and_numeric_bounds(self):
        condition = deepcopy(local.read_condition())
        condition.update(execution_enabled=False, received_activation=None)
        with patch.object(local, "NATIVE_LOCAL_LOAD_ENABLED", False), \
                patch.object(local, "read_condition", return_value=condition), \
                patch.object(local.acquisition, "_prepare", side_effect=AssertionError("no acquisition")), \
                patch.object(local.subprocess, "Popen", side_effect=AssertionError("no process")):
            plan = local.plan()
        parent = local.acquisition.read_condition()
        self.assertFalse(plan["execution_enabled"])
        self.assertFalse(plan["activation_received"])
        self.assertEqual(plan["condition"]["host"], {
            "os": "linux", "distribution_id": "debian", "version": "13",
            "architecture": "x86_64", "libc": "glibc", "backend": "cpu",
        })
        self.assertEqual(plan["bounds"], parent["bounds"])
        self.assertEqual(plan["runtime"], parent["runtime"])
        self.assertEqual(plan["planned_load_conditions"], ["standard", "dflash2", "dspark"])
        self.assertEqual(plan["inference_attempts"], 0)
        self.assertEqual(plan["observations"], [])
        self.assertEqual(plan["admission"], "none")
        self.assertFalse(plan["native_qualification"])

    def test_source_and_condition_holds_stop_before_context_collection_or_acquisition(self):
        for enabled, condition_enabled, activation in (
                (False, False, None), (False, True, {"path": "fictional"}),
                (True, False, None), (True, True, None)):
            condition = deepcopy(local.read_condition())
            condition.update(execution_enabled=condition_enabled, received_activation=activation)
            with self.subTest(source=enabled, condition=condition_enabled, activation=activation), \
                    patch.object(local, "NATIVE_LOCAL_LOAD_ENABLED", enabled), \
                    patch.object(local, "read_condition", return_value=condition), \
                    patch.object(local, "local_context", side_effect=AssertionError("no context")), \
                    patch.object(local, "collect_inventory", side_effect=AssertionError("no inventory")), \
                    patch.object(local.acquisition, "_prepare", side_effect=AssertionError("no acquisition")):
                with self.assertRaisesRegex(ValueError, "held"):
                    local.execute(self.root / "attempt", "fixture-device")
            self.assertFalse((self.root / "attempt").exists())

    def test_debian_is_observed_and_not_relabelled_as_the_hosted_ubuntu_class(self):
        original = inventory()
        before = deepcopy(original)
        report = local.host_requirements(original, "glibc 2.41")
        self.assertTrue(report["eligible"])
        self.assertEqual(report["distribution_id"], "debian")
        self.assertEqual(report["version"], "13")
        self.assertEqual(report["libc"], "glibc 2.41")
        self.assertFalse(report["runtime_compatibility_verified"])
        self.assertEqual(original, before)

    def test_unsupported_or_unknown_host_properties_never_gain_eligibility(self):
        faults = ("ubuntu", "version", "arm", "affinity", "unknown_memory", "small_memory", "libc")
        for fault in faults:
            with self.subTest(fault=fault):
                value, libc = inventory(), "glibc 2.41"
                if fault == "ubuntu": value["os"]["distribution_id"]["value"] = "ubuntu"
                elif fault == "version": value["os"]["version"]["value"] = "12"
                elif fault == "arm": value["cpu"]["architecture"]["value"] = "arm64"
                elif fault == "affinity": value["cpu"]["affinity_count"]["value"] = 8
                elif fault == "unknown_memory":
                    value["memory"] = local.inventory_module._empty_memory("linux")
                    value["memory"]["cgroup"].update(status="unknown", reason="incomplete_cgroup_accounting")
                elif fault == "small_memory":
                    value["memory"]["effective_available_bytes"]["value"] -= 1
                    value["memory"]["cgroup"]["minimum_headroom_bytes"] -= 1
                else: libc = None
                report = local.host_requirements(value, libc)
                self.assertFalse(report["eligible"])
                self.assertTrue(report["reasons"])
                self.assertFalse(report["runtime_compatibility_verified"])

    def test_condition_change_is_not_an_environment_or_command_line_override(self):
        changed = self.root / "changed.json"
        changed.write_bytes(local.CONDITION_FILE.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "reviewed source"):
            local.read_condition(changed)
        with patch.object(local, "NATIVE_LOCAL_LOAD_ENABLED", False), \
                patch.dict(local.os.environ, {"EXECUTE_LOCAL_LOAD": "true", "GITHUB_ACTIONS": "true"}):
            with self.assertRaisesRegex(ValueError, "held"):
                local.execute(self.root / "attempt", "fixture-device")
        with patch.dict(local.os.environ, {"GITHUB_ACTIONS": "true"}), \
                self.assertRaisesRegex(ValueError, "not a hosted dispatch"):
            local.local_context(self.root / "attempt")

    def test_missing_and_interrupted_profiles_remain_in_the_three_slot_denominator(self):
        summary = local.summarize_load_files({})
        self.assertEqual(summary["planned_condition_count"], 3)
        self.assertEqual([r["status"] for r in summary["conditions"]], ["not_attempted"] * 3)
        summary = local.summarize_load_files({"standard-start.json": b'{"method":"standard"}'})
        self.assertEqual([r["status"] for r in summary["conditions"]], ["unknown", "not_attempted", "not_attempted"])
        self.assertEqual(summary["completed_load_observations"], 0)

    def test_claimed_success_without_original_observation_proofs_is_rejected(self):
        files = {"standard-start.json": b'{"method":"standard"}',
                 "standard-launch.json": b'{"fictional":true}',
                 "standard/result.json": json.dumps({
                     "evidence_kind": "native_load_only_observation", "status": "completed",
                     "reason": None, "inference_attempts": 0, "native_qualification": False,
                     "admission": "none", "launch_descriptor_sha256": local._digest({"fictional": True}),
                     "ready_observed": True, "cleanup_confirmed": True,
                 }).encode()}
        with self.assertRaises(ValueError):
            local.summarize_load_files(files)

    def test_complete_authored_load_transcript_reuses_properties_and_token_validators(self):
        files = complete_files()
        original = deepcopy(files)
        result = local.summarize_load_files(files)
        self.assertEqual(result["planned_condition_count"], 3)
        self.assertEqual(result["completed_load_observations"], 3)
        self.assertEqual(files, original)
        self.assertEqual([r["method"] for r in result["conditions"]], list(local.METHODS))

    def test_altered_completed_proof_is_rejected_without_scoring_or_promotion(self):
        for fault in ("missing_step", "raw_bytes", "cleanup", "memory", "rss", "cpu_types", "startup_time", "elapsed_time", "start_identity"):
            with self.subTest(fault=fault):
                files = complete_files()
                value = json.loads(files["standard/result.json"])
                if fault == "missing_step": del files["standard/step-017.json"]
                elif fault == "raw_bytes":
                    saved = json.loads(files["standard/step-000.json"])
                    saved["raw_response_base64"] = base64.b64encode(b"{}").decode()
                    files["standard/step-000.json"] = encoded(saved)
                elif fault == "cleanup": value["cleanup_confirmed"] = False
                elif fault == "memory": value["minimum_observed_available_bytes"] = 2 * local.supervisor.GIB - 1
                elif fault == "rss": value["observed_peak_rss_bytes"] = 8 * local.supervisor.GIB + 1
                elif fault == "cpu_types": value["process_affinity"] = ["0", "1", "2", "3"]
                elif fault == "startup_time": value["startup_seconds"] = -1
                elif fault == "elapsed_time": value["elapsed_seconds"] = None
                elif fault == "start_identity":
                    files["standard-start.json"] = encoded({"method": "dspark", "controller_invoked": True, "launch_sha256": "0" * 64})
                files["standard/result.json"] = encoded(value)
                with self.assertRaises(ValueError):
                    local.summarize_load_files(files)

    def test_complete_authored_return_checks_original_preparation_without_authenticating_it(self):
        condition = deepcopy(local.read_condition())
        condition.update(execution_enabled=True, received_activation={"path": "fictional", "sha256": "0" * 64})
        activation = {"fictional_unit_test_activation": True}
        with patch.object(local, "read_condition", return_value=condition), \
                patch.object(local, "NATIVE_LOCAL_LOAD_ENABLED", True), \
                patch.object(local, "load_activation", return_value=activation):
            files, manifest = prepared_files(condition, activation)
            before = deepcopy(files)
            result = local.return_receipt(files, manifest)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["summary"]["completed_load_observations"], 3)
        self.assertFalse(result["measurements_authenticated"])
        self.assertFalse(result["rights_authenticated"])
        self.assertFalse(result["native_qualification"])
        self.assertEqual(files, before)

    def test_original_aggregate_failure_is_not_promoted_from_complete_load_steps(self):
        condition = deepcopy(local.read_condition())
        condition.update(execution_enabled=True, received_activation={"path": "fictional", "sha256": "0" * 64})
        activation = {"fictional_unit_test_activation": True}
        with patch.object(local, "read_condition", return_value=condition), \
                patch.object(local, "NATIVE_LOCAL_LOAD_ENABLED", True), \
                patch.object(local, "load_activation", return_value=activation):
            for status in ("failed", "unknown", "not_attempted"):
                with self.subTest(status=status):
                    files, manifest = prepared_files(condition, activation)
                    original = json.loads(files["receipt.json"])
                    original["status"] = status
                    files["receipt.json"] = encoded(original)
                    result = local.return_receipt(files, manifest)
                    self.assertEqual(result["status"], "incomplete")
                    self.assertEqual(result["summary"]["completed_load_observations"], 3)
                    self.assertEqual(json.loads(files["receipt.json"])["status"], status)
                    self.assertFalse(result["native_qualification"])

    def test_original_source_commit_and_tree_must_match_the_actual_return_checkout(self):
        condition = deepcopy(local.read_condition())
        condition.update(execution_enabled=True, received_activation={"path": "fictional", "sha256": "0" * 64})
        activation = {"fictional_unit_test_activation": True}
        with patch.object(local, "read_condition", return_value=condition), \
                patch.object(local, "NATIVE_LOCAL_LOAD_ENABLED", True), \
                patch.object(local, "load_activation", return_value=activation):
            for field in ("checked_out_source_sha", "checked_out_tree_sha"):
                with self.subTest(field=field):
                    files, manifest = prepared_files(condition, activation)
                    report = json.loads(files["receipt.json"])
                    report["context"][field] = "1" * 40
                    files["receipt.json"] = encoded(report)
                    with self.assertRaisesRegex(ValueError, "source"):
                        local.return_receipt(files, manifest)

    def test_wrong_return_manifest_or_preparation_proof_never_claims_completion(self):
        condition = deepcopy(local.read_condition())
        condition.update(execution_enabled=True, received_activation={"path": "fictional", "sha256": "0" * 64})
        activation = {"fictional_unit_test_activation": True}
        faults = ("manifest_kind", "manifest_condition", "reader_source", "reader_wheels", "metadata_python",
                  "metadata_loaded", "drafter_tokenizer", "controller_libraries", "runtime_help", "preparation_status")
        with patch.object(local, "read_condition", return_value=condition), \
                patch.object(local, "NATIVE_LOCAL_LOAD_ENABLED", True), \
                patch.object(local, "load_activation", return_value=activation):
            for fault in faults:
                with self.subTest(fault=fault):
                    files, manifest = prepared_files(condition, activation)
                    if fault.startswith("manifest_"):
                        value = json.loads(manifest)
                        value["evidence_kind" if fault == "manifest_kind" else "condition_sha256"] = "observed_other"
                        manifest = encoded(value)
                    elif fault == "reader_source":
                        value = json.loads(files["reader-source.json"])
                        value["files"][0]["git_blob"] = "0" * 40
                        files["reader-source.json"] = encoded(value)
                    elif fault == "reader_wheels":
                        value = json.loads(files["reader-wheels.json"])
                        value["wheels"][0]["sha256"] = "0" * 64
                        files["reader-wheels.json"] = encoded(value)
                    elif fault in ("metadata_python", "metadata_loaded", "drafter_tokenizer"):
                        name = "metadata-dflash2.json"
                        value = json.loads(files[name])
                        if fault == "metadata_python": value["python"] = "3.13.0 authored incompatible reader"
                        elif fault == "metadata_loaded": value["model_loaded"] = True
                        else: value["tokenizer_witness"]["fields"][0]["sha256"] = "0" * 64
                        files[name] = encoded(value)
                    elif fault == "controller_libraries": files["controller-libraries.json"] = encoded({"mapped_libraries": []})
                    elif fault == "runtime_help": files["runtime-help.log"] = b"unsupported fictional runtime"
                    else:
                        value = json.loads(files["receipt.json"])
                        value.update(preparation_status="failed", status="failed", failure="fictional failure")
                        files["receipt.json"] = encoded(value)
                    with self.assertRaises(ValueError):
                        local.return_receipt(files, manifest)

    def test_separate_activation_failure_prevents_all_work(self):
        condition = deepcopy(local.read_condition())
        condition.update(execution_enabled=True, received_activation={"path": "fictional", "sha256": "0" * 64})
        with patch.object(local, "NATIVE_LOCAL_LOAD_ENABLED", True), \
                patch.object(local, "read_condition", return_value=condition), \
                patch.object(local, "load_activation", side_effect=ValueError("changed source binding")), \
                patch.object(local, "local_context", side_effect=AssertionError("no context")):
            with self.assertRaisesRegex(ValueError, "changed source binding"):
                local.execute(self.root / "attempt", "fixture-device")
        self.assertFalse((self.root / "attempt").exists())

    def test_prompt_mismatch_stops_the_next_profile_under_the_existing_finalizer(self):
        work, calls = self.root / "attempt", []
        evidence = work / "evidence"
        evidence.mkdir(parents=True)
        (evidence / "receipt.json").write_bytes(encoded({"preparation_status": "completed", "failure": None,
                                                        "temporary_assets_removed": None, "inference_attempts": 0}))
        launch = {"fictional": "launch"}

        def observe(metadata, directory, **kwargs):
            method = directory.name
            calls.append(method)
            self.assertEqual(kwargs["sample"], local.supervisor.sample_resources)
            self.assertEqual(kwargs["limits"], local.supervisor.Limits())
            self.assertEqual(kwargs["port"], 9931)
            self.assertEqual(len(kwargs["template_fixtures"]), 8)
            directory.mkdir()
            value = {"evidence_kind": "native_load_only_observation", "status": "completed", "reason": None,
                     "inference_attempts": 0, "native_qualification": False, "admission": "none",
                     "launch_descriptor_sha256": local._digest(launch), "cleanup_confirmed": True,
                     "ready_observed": True, "prompt_witnesses": {"authored": method}}
            (directory / "result.json").write_bytes(encoded(value))
            return value

        with patch.object(local.session, "prepare_launch", return_value=launch), \
                patch.object(local.load, "observe_validated_load", side_effect=observe), \
                patch.object(local.subprocess, "Popen", side_effect=AssertionError("no model process")):
            local.run_modes(work, self.root, self.root, {}, 1234)
        self.assertEqual(calls, ["standard", "dflash2"])
        self.assertFalse((evidence / "dspark-start.json").exists())

    def test_failed_preparation_retains_all_slots_and_removes_only_its_private_directory(self):
        condition = deepcopy(local.read_condition())
        condition.update(execution_enabled=True, received_activation={"path": "fictional", "sha256": "0" * 64})
        activation = {"fictional_unit_test_activation": True}
        context = {"execution_scope": local.SCOPE, "device_class": "local_owner_controlled_environment",
                   **source_identity(),
                   "collector_source_sha256": local.source_bindings(), "inference_executed": False}
        work = self.root / "attempt"
        unrelated = self.root / "unrelated.txt"
        unrelated.write_bytes(b"authored unrelated bytes")

        def fail_preparation(path, received, end):
            self.assertEqual(received, local.acquisition.read_condition())
            (path / "private").mkdir()
            (path / "private/fixture.txt").write_bytes(b"fictional temporary payload")
            (path / "evidence/preparation.log").write_bytes(b"authored failed preparation\n")
            raise OSError("authored acquisition failure")

        with patch.object(local, "NATIVE_LOCAL_LOAD_ENABLED", True), \
                patch.object(local, "read_condition", return_value=condition), \
                patch.object(local, "load_activation", return_value=activation), \
                patch.object(local, "local_context", return_value=context), \
                patch.object(local, "_source_identity", return_value=(context["checked_out_source_sha"], context["checked_out_tree_sha"])), \
                patch.object(local, "collect_inventory", return_value=inventory()), \
                patch.object(local.os, "confstr", return_value="glibc 2.41"), \
                patch.object(local.load, "mapped_libraries", return_value=[{"fixture": "not measured"}]), \
                patch.object(local.acquisition, "capacity", return_value={"passed": True}), \
                patch.object(local.acquisition, "_prepare", side_effect=fail_preparation), \
                patch.object(local, "run_modes", side_effect=AssertionError("no model stage")), \
                patch.object(local.subprocess, "Popen", side_effect=AssertionError("no native process")):
            self.assertEqual(local.execute(work, "fixture-device"), 1)
        receipt = json.loads((work / "evidence/local-load-receipt.json").read_bytes())
        self.assertEqual(receipt["status"], "incomplete")
        self.assertEqual([r["status"] for r in receipt["summary"]["conditions"]], ["not_attempted"] * 3)
        self.assertFalse(receipt["native_qualification"])
        self.assertFalse((work / "private").exists())
        self.assertEqual(unrelated.read_bytes(), b"authored unrelated bytes")
        self.assertEqual((work / "evidence/preparation.log").read_bytes(), b"authored failed preparation\n")

    def test_activation_binds_real_authored_git_history_and_only_two_source_literals(self):
        # Temporary commits/review text are fictional unit-test material. They
        # authenticate no review, real receiving event, or model observation.
        root = self.root / "authored-history"
        root.mkdir()
        for name in local.SOURCE_PATHS:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((local.ROOT / name).read_bytes())
        condition = deepcopy(local.read_condition())
        condition.update(execution_enabled=False, received_activation=None)
        disabled_raw = encoded(condition)
        (root / local.CONDITION_PATH).write_bytes(disabled_raw)
        module = root / local.MODULE_PATH
        original = re.sub(rb'^NATIVE_LOCAL_LOAD_ENABLED = (?:False|True)$',
                          b'NATIVE_LOCAL_LOAD_ENABLED = False', module.read_bytes(), flags=re.M)
        original = re.sub(rb'^CONDITION_SHA256 = "[0-9a-f]{64}"$',
                          ('CONDITION_SHA256 = "' + hashlib.sha256(disabled_raw).hexdigest() + '"').encode(),
                          original, flags=re.M)
        module.write_bytes(original)

        def git(*args):
            return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.DEVNULL)

        def commit(message):
            git("add", ".")
            git("-c", "user.name=Authored fixture", "-c", "user.email=fixture@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-m", message)
            return git("rev-parse", "HEAD").strip().decode()

        git("init", "-q")
        source = commit("Fictional disabled source fixture")
        tree = git("rev-parse", "HEAD^{tree}").strip().decode()
        relative = "conductor/tracks/qualification-system_20261229/evidence/authored-local-load/"
        review_path, activation_path = relative + "review.md", relative + "activation.json"
        review = b"Fictional unit-test review text; no independent approval or native evidence.\n"
        (root / review_path).parent.mkdir(parents=True)
        (root / review_path).write_bytes(review)
        reviewed = {"repository": "edithatogo/models_lang", "revision": source, "tree": tree,
                    "review_path": review_path, "review_sha256": hashlib.sha256(review).hexdigest()}
        with patch.object(local, "ROOT", root), patch.object(local.references, "ROOT", root), \
                patch.object(local, "CONDITION_FILE", root / local.CONDITION_PATH):
            activation = {"schema_version": 1, "profile": "paired-local-load-activation-v1",
                          "decision": "manual_local_load_admitted", "execution_scope": local.SCOPE,
                          "preserved_condition_sha256": local.preserved_condition(condition),
                          "reviewed_disabled_source": reviewed,
                          "reviewed_unchanged_helper_sha256": {k: v for k, v in local.source_bindings().items()
                                                                if k not in (local.MODULE_PATH, local.CONDITION_PATH)},
                          "inference_authorised": False, "native_qualification": False, "admission": "none"}
            raw = encoded(activation)
            (root / activation_path).write_bytes(raw)
            condition.update(execution_enabled=True,
                             received_activation={"path": activation_path, "sha256": hashlib.sha256(raw).hexdigest()})
            condition_raw = encoded(condition)
            local.CONDITION_FILE.write_bytes(condition_raw)
            enabled = original.replace(b'NATIVE_LOCAL_LOAD_ENABLED = False\n', b'NATIVE_LOCAL_LOAD_ENABLED = True\n').replace(
                ('CONDITION_SHA256 = "' + hashlib.sha256(disabled_raw).hexdigest() + '"\n').encode(),
                ('CONDITION_SHA256 = "' + hashlib.sha256(condition_raw).hexdigest() + '"\n').encode())
            module.write_bytes(enabled)
            commit("Fictional exact activation fixture")
            accepted = local.load_activation(condition)
            self.assertEqual(accepted["reviewed_disabled_source"], reviewed)
            self.assertFalse(accepted["receiving_and_review_authenticated"])
            read_condition = local.read_condition
            with patch.object(local, "NATIVE_LOCAL_LOAD_ENABLED", True), \
                    patch.object(local, "CONDITION_SHA256", hashlib.sha256(condition_raw).hexdigest()), \
                    patch.object(local, "read_condition", side_effect=lambda: read_condition(local.CONDITION_FILE)), \
                    patch.object(local.acquisition, "_prepare", side_effect=AssertionError("no acquisition")), \
                    patch.object(local, "run_modes", side_effect=AssertionError("no model process")):
                plan = local.plan()
            self.assertTrue(plan["execution_enabled"])
            self.assertTrue(plan["activation_received"])
            self.assertEqual(plan["planned_load_conditions"], ["standard", "dflash2", "dspark"])
            self.assertEqual(plan["planned_condition_count"], 3)
            self.assertEqual(plan["bounds"], condition["bounds"])
            self.assertEqual(plan["observations"], [])
            self.assertEqual(plan["inference_attempts"], 0)
            self.assertFalse(plan["native_qualification"])
            self.assertEqual(plan["admission"], "none")
            for change in ({"schema_version": True}, {"inference_authorised": True},
                           {"native_qualification": True}, {"admission": "task"}, {"extra": 1}):
                altered = encoded({**activation, **change})
                (root / activation_path).write_bytes(altered)
                altered_condition = deepcopy(condition)
                altered_condition["received_activation"]["sha256"] = hashlib.sha256(altered).hexdigest()
                with self.subTest(activation_change=change), \
                        self.assertRaisesRegex(ValueError, "local activation scope or helper identity differs"):
                    local.load_activation(altered_condition)
            (root / activation_path).write_bytes(raw)
            for fault in ("helper", "module", "review", "condition"):
                with self.subTest(fault=fault):
                    changed = (root / "training/decision_models/paired_decoder_load_only.py" if fault == "helper"
                               else module if fault == "module" else root / review_path if fault == "review"
                               else local.CONDITION_FILE)
                    saved = changed.read_bytes()
                    changed.write_bytes(saved + b"\n# authored drift\n")
                    with self.assertRaises(ValueError):
                        local.load_activation(condition)
                    changed.write_bytes(saved)


if __name__ == "__main__":
    unittest.main()
