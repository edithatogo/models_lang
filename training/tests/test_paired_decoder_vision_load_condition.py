"""Offline fixtures only: no asset transfer, GGUF model read or native launch."""
import copy
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from training.decision_models import paired_decoder_vision_load_condition as vision
from training.tests import test_paired_decoder_canary as fixtures


class VisionLoadTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.fixture = fixtures.PairedDecoderAdapterTests()
        self.fixture.setUp()
        self.held_condition = copy.deepcopy(vision.read_condition())
        self.held_condition["execution_enabled"] = False
        self.held_condition["received_activation"] = None

    def test_offline_plan_preserves_assets_slots_and_held_admission(self):
        with patch.object(vision, "read_condition", return_value=self.held_condition), \
                patch.object(vision, "NATIVE_VISION_LOAD_ENABLED", False), \
                patch.object(vision.acquisition, "acquire_asset", side_effect=AssertionError("no transfer")), \
                patch.object(vision.subprocess, "Popen", side_effect=AssertionError("no child")):
            plan = vision.plan()
        self.assertEqual(plan["asset_bytes"], 1853222080)
        self.assertEqual(plan["planned_load_conditions"], ["standard", "dflash2", "dspark"])
        self.assertEqual(plan["planned_vision_arm_slots"], {"greedy": 64, "sampled": 256})
        self.assertEqual(plan["planned_vision_pairs"], {"greedy": 32, "sampled": 128})
        self.assertEqual(plan["observations"], [])
        for key in ("execution_enabled", "activation_received", "native_qualification", "preprocessing_verified"):
            self.assertIs(plan[key], False)
        self.assertEqual(plan["image_encoding_attempts"], 0)
        self.assertEqual(plan["inference_attempts"], 0)
        self.assertEqual(plan["vision_dspark_sampled_support"], "unknown")
        self.assertEqual(plan["admission"], "none")
        assets = plan["condition"]["assets"]
        self.assertEqual(assets["target"]["licence"], assets["projector"]["licence"])
        self.assertEqual(assets["dflash2"]["licence"], assets["dspark"]["licence"])
        self.assertNotEqual(assets["target"]["licence"]["sha256"], assets["dflash2"]["licence"]["sha256"])
        self.assertEqual(plan["condition"]["bounds"], vision.acquisition.read_condition()["bounds"])

    def test_changed_condition_and_both_native_entrypoints_stop_without_work(self):
        changed = self.root / "condition.json"
        changed.write_bytes(vision.CONDITION_FILE.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "reviewed source"):
            vision.read_condition(changed)
        work = self.root / "uncreated"
        with patch.object(vision, "read_condition", return_value=self.held_condition), \
                patch.object(vision.acquisition, "prepare_runtime_reader") as prepare, \
                patch.object(vision.subprocess, "Popen") as spawn:
            for flag in (False, True):
                with self.subTest(source_flag=flag), patch.object(vision, "NATIVE_VISION_LOAD_ENABLED", flag):
                    with self.assertRaisesRegex(ValueError, "held"):
                        vision.execute(work)
                    with self.assertRaisesRegex(ValueError, "held"):
                        vision.run_modes(work, self.root, self.root, {}, 0)
            prepare.assert_not_called()
            spawn.assert_not_called()
        self.assertFalse(work.exists())

    def local_files(self):
        runtime, assets, home = (self.root / name for name in ("runtime", "assets", "home"))
        for directory in (runtime, assets, home):
            directory.mkdir()
        binary = runtime / "llama-server"
        binary.write_bytes(b"inert executable fixture, never executed")
        binary.chmod(0o700)
        for identity in vision.read_condition()["assets"].values():
            (assets / identity["path"]).write_bytes(b"inert asset fixture, never parsed")
        return runtime, assets, home

    def test_projector_is_verified_and_bound_for_each_inert_profile(self):
        runtime, assets, home = self.local_files()
        def verify(path, size, digest):
            return {"size_bytes": size, "sha256": digest}
        with patch.object(vision.adapter, "verify_file", side_effect=verify) as checked:
            for method in vision.METHODS:
                with self.subTest(method=method):
                    descriptor = vision.prepare_launch(method, runtime, assets, home)
                    projector = vision.read_condition()["assets"]["projector"]
                    path = str(assets / projector["path"])
                    self.assertEqual(descriptor["argv"][-3:], ["--mmproj", path, "--no-mmproj-offload"])
                    self.assertEqual(descriptor["assets"]["projector"]["sha256"], projector["sha256"])
                    self.assertEqual(descriptor["argv"].count("--no-mmproj-offload"), 1)
                    self.assertIs(descriptor["execution_enabled"], False)
                    self.assertEqual(descriptor["admission"], "none")
                    self.assertEqual("drafter" in descriptor["assets"], method != "standard")
                    checked.assert_any_call(assets / projector["path"], projector["size_bytes"], projector["sha256"])
                    props = {"chat_template": "fictional chat template", "total_slots": 1,
                             "model_path": descriptor["assets"]["target"]["local_path"],
                             "build_info": "b13358-08c00f2be",
                             "default_generation_settings": {"n_ctx": 2048, "params": {"speculative.types": "none"}},
                             "modalities": {"vision": True, "video": False, "audio": False},
                             "media_marker": "<authored-media-fixture>"}
                    row = vision.properties_witness(props, self.fixture.metadata(), descriptor)
                    self.assertEqual(row["vision_load_witness"]["projector_sha256"], projector["sha256"])
                    self.assertEqual(row["configured_decoder_mode"], "none" if method == "standard" else "draft-" + method)
                    self.assertIs(row["decoder_compatibility_verified"], False)
                    self.assertIs(row["draft_activity_verified"], False)
                    changed = copy.deepcopy(descriptor)
                    changed["argv"].remove("--no-mmproj-offload")
                    with self.assertRaisesRegex(ValueError, "CPU projector"):
                        vision.properties_witness(props, self.fixture.metadata(), changed)
        projector_path = assets / vision.read_condition()["assets"]["projector"]["path"]
        projector_path.unlink()
        projector_path.symlink_to(runtime / "llama-server")
        with patch.object(vision.adapter, "verify_file", side_effect=verify):
            with self.assertRaisesRegex(ValueError, "direct regular"):
                vision.prepare_launch("standard", runtime, assets, home)

    @staticmethod
    def field(value, raw=b"authored raw field"):
        return SimpleNamespace(parts=[memoryview(raw)], contents=lambda: value)

    def test_field_absence_is_distinct_from_false_and_unprojected_content(self):
        absent, false = vision._field(None), vision._field(self.field(False))
        self.assertIs(absent["present"], False)
        self.assertIsNone(absent["value"])
        self.assertIs(false["present"], True)
        self.assertIs(false["value"], False)
        self.assertEqual(false["value_status"], "observed")
        for value in ([0] * 65, "x" * 4097, float("nan"), {"nested": "value"}):
            with self.subTest(kind=type(value).__name__):
                result = vision._field(self.field(value))
                self.assertIsNone(result["value"])
                self.assertEqual(result["value_status"], "not_projected")
                self.assertEqual(result["sha256"], hashlib.sha256(b"authored raw field").hexdigest())

    def fake_metadata(self, role, fields):
        source, assets = self.root / "source", self.root / "metadata-assets"
        (source / "gguf-py").mkdir(parents=True, exist_ok=True)
        assets.mkdir(exist_ok=True)
        identity = vision.read_condition()["assets"][role]
        (assets / identity["path"]).write_bytes(b"unparsed metadata fixture")
        (assets / (role + "-LICENSE")).write_bytes(b"unparsed licence fixture")
        module = SimpleNamespace(__file__=str(source / "gguf-py/gguf/__init__.py"),
                                 GGUFReader=lambda *a, **k: SimpleNamespace(fields=fields, tensors=[None]))
        output = self.root / (role + "-metadata.json")
        with patch.dict(sys.modules, {"gguf": module, "numpy": SimpleNamespace(__version__="2.5.5"),
                                      "yaml": SimpleNamespace(__version__="6.0.5")}), \
                patch.object(vision.sys, "version_info", (3, 12)), \
                patch.object(vision.adapter, "verify_file") as verify:
            vision.metadata(source, assets, role, output)
        self.assertEqual(verify.call_count, 2)
        return json.loads(output.read_bytes())

    def test_projector_metadata_never_becomes_tokenizer_or_preprocessing_evidence(self):
        fields = {"general.architecture": self.field("clip"), "clip.vision.image_size": self.field(512)}
        with patch.object(vision.adapter, "tokenizer_witness", side_effect=AssertionError("projector has no tokenizer")):
            row = self.fake_metadata("projector", fields)
        self.assertIsNone(row["tokenizer_witness"])
        self.assertEqual(row["tokenizer_scope"], "not_applicable_projector")
        self.assertEqual(row["metadata_fields"]["clip.vision.image_size"]["value"], 512)
        self.assertIs(row["preprocessing_verified"], False)
        self.assertIs(row["model_loaded"], False)
        self.assertEqual(row["image_encoding_attempts"], 0)

    def test_head_raw_capability_field_retains_presence_and_never_admits_sampling(self):
        for value in (None, False, True):
            with self.subTest(raw_field=value):
                fields = {"general.architecture": self.field("authored dspark")}
                if value is not None:
                    fields["dflash.has_markov_context"] = self.field(value)
                output = self.root / "dspark-metadata.json"
                output.unlink(missing_ok=True)
                row = self.fake_metadata("dspark", fields)
                self.assertEqual(row["dspark_markov_context_field"]["present"], value is not None)
                self.assertIs(row["dspark_markov_context_field"]["value"], value)
                self.assertIsNone(row["tokenizer_witness"])
                self.assertEqual(row["vision_dspark_sampled_support"], "unknown")
        with self.assertRaisesRegex(ValueError, "target tokenizer/template"):
            self.fake_metadata("target", {"general.architecture": self.field("authored target")})

    def preparation_fixture(self, *, text=False, corrupt=False):
        work = self.root / ("text-preparation" if text else "vision-preparation")
        evidence, assets = work / "evidence", work / "private/assets"
        evidence.mkdir(parents=True)
        assets.mkdir(parents=True)
        runtime, python, environment = self.root / "runtime", "/inert/python", {"FIXTURE": "no process"}
        target = self.fixture.metadata()
        roles = vision.adapter.ASSETS if text else vision.ROLES
        def command(argv, log, end, seconds, *, env=None):
            self.assertEqual(argv[3], "training.decision_models.paired_decoder_" +
                             ("load_condition" if text else "vision_load_condition"))
            self.assertEqual(seconds, 55)
            self.assertEqual(env, environment)
            role = argv[argv.index("--role") + 1]
            witness = copy.deepcopy(target)
            if text and role != "target":
                witness["fields"].append({"key": "tokenizer.ggml.mask_token_id", "sha256": "1" * 64})
            row = {"asset": vision.adapter._asset(role) if text else vision.read_condition()["assets"][role],
                   "role": role, "tokenizer_witness": witness, "model_loaded": False,
                   "inference_attempts": 0, "image_encoding_attempts": False if corrupt else 0,
                   "vision_dspark_sampled_support": "unknown"}
            Path(argv[argv.index("--output") + 1]).write_text(json.dumps(row))
        with patch.object(vision.acquisition, "prepare_runtime_reader", return_value=(runtime, assets, python, environment)), \
                patch.object(vision.acquisition, "acquire_asset") as acquire, \
                patch.object(vision.acquisition, "_command", side_effect=command) as commands, \
                patch.object(vision.time, "monotonic", return_value=100):
            if corrupt:
                with self.assertRaisesRegex(ValueError, "metadata identity"):
                    vision.prepare(work, 1000)
                self.assertEqual(acquire.call_count, 2)
                self.assertEqual(commands.call_count, 1)
                self.assertTrue((evidence / "metadata-target.json").is_file())
                return
            result = (vision.acquisition._prepare(work, vision.acquisition.read_condition(), 1000)
                      if text else vision.prepare(work, 1000))
        self.assertEqual(result, (runtime, assets, target))
        self.assertEqual(commands.call_count, len(roles))
        self.assertEqual(acquire.call_count, 2 * len(roles))
        for index, role in enumerate(roles):
            identity = vision.adapter._asset(role) if text else vision.read_condition()["assets"][role]
            licence = vision.acquisition.read_condition()["licence"] if text else identity["licence"]
            licence_call, asset_call = acquire.call_args_list[2 * index:2 * index + 2]
            self.assertEqual(licence_call.args[2:], (licence, 125))
            self.assertEqual(asset_call.args[2:], ({"bytes": identity["size_bytes"], "sha256": identity["sha256"]}, 200))
            self.assertIn("/resolve/" + identity["revision"] + "/", asset_call.args[0])

    def test_four_asset_preparation_keeps_role_licences_bounds_and_metadata_module(self):
        self.preparation_fixture()

    def test_original_three_asset_text_preparation_retains_defaults_and_comparisons(self):
        self.preparation_fixture(text=True)

    def test_incorrect_metadata_counter_stops_without_replacing_partial_evidence(self):
        self.preparation_fixture(corrupt=True)

    def test_runtime_reader_extraction_preserves_fixed_commands_and_attestation(self):
        work = self.root / "runtime-preparation"
        (work / "evidence").mkdir(parents=True)
        parent = vision.acquisition.read_condition()
        commands = []
        def command(argv, log, end, seconds, **kwargs):
            commands.append((argv, seconds, kwargs))
            if argv[0] == "tar":
                directory = Path(argv[argv.index("--directory") + 1]) / "llama-b13358"
                directory.mkdir()
                (directory / "llama-server").write_bytes(b"inert runtime fixture")
            log.write_text("1.1.1-dev draft-dflash2 draft-dspark")
        with patch.object(vision.acquisition, "_reader_source", return_value=[]), \
                patch.object(vision.acquisition, "acquire_asset") as acquire, \
                patch.object(vision.adapter, "verify_file") as verify, \
                patch.object(vision.acquisition, "_command", side_effect=command), \
                patch.object(vision.time, "monotonic", return_value=100):
            runtime, assets, python, environment = vision.acquisition.prepare_runtime_reader(work, parent, 1000)
        self.assertEqual([seconds for _, seconds, _ in commands], [60, 120, 30, 60, 30, 20, 20])
        self.assertEqual(acquire.call_count, 1)
        self.assertEqual(acquire.call_args.args[0], parent["runtime"]["url"])
        self.assertEqual(acquire.call_args.args[-1], 190)
        attestation = commands[3][0]
        self.assertEqual(attestation[:3], ["gh", "attestation", "verify"])
        self.assertIn("--deny-self-hosted-runners", attestation)
        self.assertEqual(attestation[attestation.index("--source-digest") + 1], vision.adapter.RUNTIME_REVISION)
        self.assertEqual(verify.call_args.args[-1], vision.adapter.BINARY_SHA256)
        self.assertEqual(runtime.name, "llama-b13358")
        self.assertEqual(assets, work / "private/assets")
        self.assertEqual(python, str(work / "private/reader-venv/bin/python"))
        self.assertEqual(environment["PYTHONDONTWRITEBYTECODE"], "1")
        self.assertTrue((work / "evidence/reader-source.json").is_file())
        self.assertTrue((work / "evidence/reader-wheels.json").is_file())
        self.assertTrue((work / "evidence/runtime.json").is_file())

    def test_effective_decoder_flag_never_fills_raw_field_or_sampling_support(self):
        prefix = b"common_speculative_impl_draft_dspark: - sample_from_anchor=true, has_markov_context="
        for value in (False, True):
            with self.subTest(effective=value):
                raw = prefix + str(value).lower().encode() + b"\n"
                row = vision.decoder_log_witness(raw, "dspark")
                self.assertEqual(row["status"], "observed")
                self.assertIs(row["effective_has_markov_context"], value)
                self.assertEqual(row["vision_dspark_sampled_support"], "unknown")
                self.assertNotIn("raw_field_present", row)
                self.assertIs(row["draft_activity_verified"], False)
        for raw in (b"no flag", (prefix + b"true\n") * 2):
            self.assertEqual(vision.decoder_log_witness(raw, "dspark")["status"], "unknown")
        self.assertEqual(vision.decoder_log_witness(b"", "standard")["status"], "not_applicable")
        with self.assertRaisesRegex(ValueError, "bounded"):
            vision.decoder_log_witness(b"x" * (4 * 1024 * 1024 + 1), "dspark")

    def observe_inert(self, *, vision_capability=True, available=16 * 1024 ** 3):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        calls = self.root / "calls.jsonl"
        props = {"chat_template": "fictional chat template", "total_slots": 1,
                 "default_generation_settings": {"n_ctx": 2048},
                 "modalities": {"vision": vision_capability, "audio": False, "video": False},
                 "media_marker": "<authored-media-fixture>"}
        program = r'''
import json,sys
from http.server import BaseHTTPRequestHandler,HTTPServer
port,log,props=sys.argv[1:]
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        with open(log,"a") as stream: stream.write(json.dumps(self.path)+"\n")
        if self.path=="/health": body=b'{"status":"ok"}'
        elif self.path=="/props": body=props.encode()
        else: self.send_error(400); return
        self.send_response(200)
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
HTTPServer(("127.0.0.1",int(port)),Handler).serve_forever()
'''
        children = []
        def spawn():
            child = subprocess.Popen([sys.executable, "-I", "-c", program, str(port), str(calls), json.dumps(props)],
                                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, start_new_session=True)
            children.append(child)
            def cleanup():
                if child.poll() is None:
                    child.kill()
                child.wait(timeout=2)
            self.addCleanup(cleanup)
            return child
        with patch.object(vision, "read_condition", return_value=self.held_condition), \
                patch.object(vision, "NATIVE_VISION_LOAD_ENABLED", False):
            row = vision.observe_fixture(self.fixture.metadata(), self.root / "observation", spawn=spawn,
                                         port=port, budget_end=time.monotonic() + 12,
                                         sample=lambda pid: (None if pid is None else 4096, available),
                                         limits=vision.supervisor.Limits(3, 4, 1, 0.01, 0.05))
        return row, calls, children

    def test_owned_inert_readiness_has_only_health_props_and_no_image_or_token_witness(self):
        row, calls, children = self.observe_inert()
        self.assertEqual(row["status"], "completed")
        self.assertIs(row["cleanup_confirmed"], True)
        self.assertIsNotNone(children[0].poll())
        self.assertEqual([json.loads(line) for line in calls.read_text().splitlines()], ["/health", "/props"])
        self.assertEqual(row["prompt_witnesses"], {})
        self.assertEqual(row["inference_attempts"], 0)
        self.assertIs(row["native_qualification"], False)
        self.assertIs(row["vision_load_witness"]["image_encoding_observed"], False)
        self.assertIs(row["vision_load_witness"]["preprocessing_verified"], False)
        self.assertEqual(row["vision_load_witness"]["vision_dspark_sampled_support"], "unknown")

    def test_missing_vision_capability_fails_after_props_and_confirms_cleanup(self):
        row, calls, children = self.observe_inert(vision_capability=False)
        self.assertEqual(row["status"], "failed")
        self.assertIn("vision capability", row["reason"])
        self.assertIs(row["cleanup_confirmed"], True)
        self.assertEqual(row["prompt_witnesses"], {})
        self.assertEqual(len(row["steps"]), 2)
        self.assertIsNotNone(children[0].poll())
        self.assertNotIn("/completion", calls.read_text())

    def test_unknown_capacity_prevents_inert_child(self):
        row, calls, children = self.observe_inert(available=None)
        self.assertEqual(row["status"], "not_attempted")
        self.assertEqual(children, [])
        self.assertFalse(calls.exists())

    def receipt_fixture(self, *, complete=(), cleanup=True):
        work = self.root / "receipt-fixture"
        evidence = work / "evidence"
        evidence.mkdir(parents=True)
        receipt = {"evidence_kind": "native_vision_load_only_condition_receipt", "condition": vision.read_condition(),
                   "condition_sha256": vision.CONDITION_SHA256, "planned_condition_count": 3,
                   "image_encoding_attempts": 0, "inference_attempts": 0,
                   "vision_dspark_sampled_support": "unknown", "preprocessing_verified": False,
                   "native_qualification": False, "admission": "none", "preparation_status": "completed",
                   "failure": None, "temporary_assets_removed": cleanup}
        vision.checkpoint(evidence / "receipt.json", receipt, exclusive=True)
        for method in complete:
            launch = {"method": method, "fixture": "authored descriptor, never executed"}
            vision.checkpoint(evidence / (method + "-launch.json"), launch, exclusive=True)
            vision.checkpoint(evidence / (method + "-start.json"), {"method": method}, exclusive=True)
            (evidence / method).mkdir()
            row = {"evidence_kind": "native_load_only_observation", "status": "completed", "reason": None,
                   "inference_attempts": 0, "native_qualification": False, "admission": "none",
                   "launch_descriptor_sha256": vision._digest(launch), "cleanup_confirmed": True,
                   "ready_observed": True, "prompt_witnesses": {}, "vision_load_witness": {
                       "reported_modalities": {"vision": True, "audio": False, "video": False},
                       "image_encoding_observed": False, "preprocessing_verified": False,
                       "projector_sha256": vision.read_condition()["assets"]["projector"]["sha256"]}}
            vision.checkpoint(evidence / method / "result.json", row, exclusive=True)
        return work

    def test_finalizer_preserves_all_three_slots_and_never_admits_vision_execution(self):
        work = self.receipt_fixture(complete=("standard",))
        result = vision.finalize(work)
        self.assertEqual([row["status"] for row in result["conditions"]], ["completed", "not_attempted", "not_attempted"])
        self.assertEqual(result["completed_load_observations"], 1)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["vision_dspark_sampled_support"], "unknown")
        self.assertIs(result["native_qualification"], False)
        self.assertEqual(result["admission"], "none")

    def test_finalizer_requires_asset_cleanup_and_rejects_invented_prompt_witness(self):
        work = self.receipt_fixture(complete=vision.METHODS, cleanup=False)
        result = vision.finalize(work)
        self.assertEqual(result["completed_load_observations"], 3)
        self.assertEqual(result["status"], "unknown")
        result["temporary_assets_removed"] = True
        vision.checkpoint(work / "evidence/receipt.json", result)
        self.assertEqual(vision.finalize(work)["status"], "completed")
        child = work / "evidence/dspark/result.json"
        row = json.loads(child.read_bytes())
        row["prompt_witnesses"] = {"invented-image": {"tokens": [1, 2]}}
        vision.checkpoint(child, row)
        with self.assertRaisesRegex(ValueError, "bounded properties"):
            vision.finalize(work)

    def test_late_diagnostic_overflow_keeps_failed_slot_and_unattempted_denominator(self):
        with patch.object(vision, "read_condition", return_value=self.held_condition):
            work = self.receipt_fixture()
        def authored_observation(target, directory, **kwargs):
            directory.mkdir()
            (directory / "server.log").write_bytes(b"x" * (4 * 1024 * 1024 + 1))
            return {"evidence_kind": "native_load_only_observation", "status": "completed", "reason": None,
                    "inference_attempts": 0, "native_qualification": False, "admission": "none",
                    "launch_descriptor_sha256": vision._digest(kwargs["native_launch"]),
                    "cleanup_confirmed": True, "ready_observed": True, "prompt_witnesses": {}}
        with patch.object(vision, "read_condition", return_value=self.held_condition), \
                patch.object(vision, "NATIVE_VISION_LOAD_ENABLED", False), \
                patch.object(vision, "_require_enabled"), \
                patch.object(vision, "prepare_launch", side_effect=lambda method, *args: {"authored_method": method}), \
                patch.object(vision.load, "observe_validated_load", side_effect=authored_observation) as observe, \
                patch.object(vision.subprocess, "Popen", side_effect=AssertionError("no native child")):
            result = vision.run_modes(work, self.root, self.root, {}, 1000)
        self.assertEqual(observe.call_count, 1)
        self.assertEqual([row["status"] for row in result["conditions"]], ["failed", "not_attempted", "not_attempted"])
        saved = json.loads((work / "evidence/standard/result.json").read_bytes())
        self.assertEqual(saved["reason"], "bounded_decoder_diagnostic_unavailable")
        self.assertEqual(saved["decoder_runtime_witness"]["status"], "unavailable")
        self.assertIs(saved["cleanup_confirmed"], True)


if __name__ == "__main__":
    unittest.main()
