"""Authored local Git and inert orchestration vectors; no receiving or model run."""
import base64
from contextlib import contextmanager, redirect_stdout
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from training.decision_models import paired_decoder_vision_admission as admission
from training.decision_models import paired_decoder_vision_load_condition as vision


def context_vector(source="a" * 40, run_id="123"):
    event = {"repository": {"id": 1255096671, "full_name": "edithatogo/models_lang", "private": False,
             "visibility": "public", "fork": False, "archived": False, "default_branch": "main"},
             "inputs": {"execute_vision_load_only": "true"}}
    environment = {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": "edithatogo/models_lang",
        "GITHUB_REPOSITORY_ID": "1255096671", "RUNNER_ENVIRONMENT": "github-hosted",
        "DECISION_RUNNER_LABEL": "ubuntu-24.04", "RUNNER_OS": "Linux", "RUNNER_ARCH": "X64",
        "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/heads/main", "GITHUB_RUN_ATTEMPT": "1",
        "GITHUB_RUN_ID": run_id, "GITHUB_SHA": source, "GITHUB_WORKFLOW_SHA": source,
        "GITHUB_WORKFLOW_REF": "edithatogo/models_lang/" + admission.WORKFLOW_PATH + "@refs/heads/main"}
    return event, environment


class VisionAdmissionTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.temp = Path(temporary.name)
        self.root = self.temp / "authored-local-git"
        self.root.mkdir()
        for name in admission.SOURCE_PATHS:
            destination = self.root / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(admission.ROOT / name, destination)
        self.condition = copy.deepcopy(vision.read_condition())
        self.condition["execution_enabled"] = False
        self.condition["received_activation"] = None
        disabled_bytes = (json.dumps(self.condition, indent=2) + "\n").encode()
        (self.root / admission.CONDITION_PATH).write_bytes(disabled_bytes)
        self.original_module = re.sub(r"^NATIVE_VISION_LOAD_ENABLED = (?:True|False)$",
            "NATIVE_VISION_LOAD_ENABLED = False", (self.root / admission.MODULE_PATH).read_text(), flags=re.M)
        self.original_module = re.sub(r'^CONDITION_SHA256 = "[0-9a-f]{64}"$',
            'CONDITION_SHA256 = "' + hashlib.sha256(disabled_bytes).hexdigest() + '"',
            self.original_module, flags=re.M)
        (self.root / admission.MODULE_PATH).write_text(self.original_module)
        self.prefix = "conductor/tracks/qualification-system_20261229/evidence/authored-vision-admission"
        self.review = self.save("review.md", b"Authored temporary source review fixture; no GitHub receiving.\n")
        self.git("init", "--quiet")
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "Authored disabled source fixture")
        self.revision = self.git("rev-parse", "HEAD").strip()
        self.tree = self.git("rev-parse", "HEAD^{tree}").strip()
        with self.authored():
            helpers = admission.helper_bindings()
        self.value = {"schema_version": 1, "profile": admission.PROFILE, "decision": "manual_condition_admitted",
            "execution_scope": admission.SCOPE, "preserved_condition_sha256": admission.preserved_condition_sha256(self.condition),
            "reviewed_disabled_source": {"repository": "edithatogo/models_lang", "revision": self.revision,
                "tree": self.tree, "review_path": self.review["path"], "review_sha256": self.review["sha256"]},
            "reviewed_unchanged_helper_sha256": helpers, "image_encoding_authorised": False,
            "inference_authorised": False, "native_qualification": False, "admission": "none"}
        self.publish(self.value)
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "Authored retained activation assertion; execution still held")

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Authored Fixture", "-c",
            "user.email=fixture@example.invalid", *args], cwd=self.root, stderr=subprocess.DEVNULL,
            timeout=10, text=True)

    def save(self, name, raw):
        relative = self.prefix + "/" + name
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return {"path": relative, "sha256": hashlib.sha256(raw).hexdigest()}

    def publish(self, value=None, *, raw=None):
        self.condition["received_activation"] = self.save("activation.json", raw if raw is not None else vision.canonical_input(value))
        data = (json.dumps(self.condition, indent=2) + "\n").encode()
        (self.root / admission.CONDITION_PATH).write_bytes(data)
        module = re.sub(r'^CONDITION_SHA256 = "[0-9a-f]{64}"$',
                        'CONDITION_SHA256 = "' + hashlib.sha256(data).hexdigest() + '"',
                        self.original_module, flags=re.M)
        (self.root / admission.MODULE_PATH).write_text(module)

    @contextmanager
    def authored(self):
        with patch.object(admission, "ROOT", self.root):
            yield

    def test_actual_local_commit_tree_ancestry_and_bytes_without_authenticating_review(self):
        with self.authored():
            result = admission.load_activation(self.condition)
        self.assertIs(result["local_source_ancestry_verified"], True)
        self.assertEqual(result["reviewed_disabled_source"]["revision"], self.revision)
        self.assertIn("not authenticated", result["review_identity_semantics"])
        self.assertIn("NATIVE_VISION_LOAD_ENABLED = False\n", self.original_module)
        disabled = json.loads(self.git("show", self.revision + ":" + admission.CONDITION_PATH))
        self.assertIs(disabled["execution_enabled"], False)
        self.assertIsNone(disabled["received_activation"])

    def test_valid_but_uncommitted_activation_bytes_are_not_received(self):
        self.publish(raw=vision.canonical_input(self.value) + b"\n")
        with self.authored(), self.assertRaisesRegex(ValueError, "not retained at the current source revision"):
            admission.load_activation(self.condition)

    def test_envelope_scope_types_and_unreceived_objects_are_rejected(self):
        for change in ({"schema_version": True}, {"profile": "other"}, {"decision": "draft"},
                       {"execution_scope": "vision_inference"}, {"inference_authorised": True},
                       {"image_encoding_authorised": True}, {"native_qualification": True},
                       {"admission": "task"}, {"extra": 1}):
            value = copy.deepcopy(self.value)
            value.update(change)
            self.publish(value)
            with self.subTest(change=change), self.authored(), self.assertRaises(ValueError):
                admission.load_activation(self.condition)
        for key, value in (("revision", "0" * 40), ("revision", "f" * 40), ("tree", "f" * 40),
                           ("repository", "other/repository")):
            changed = copy.deepcopy(self.value)
            changed["reviewed_disabled_source"][key] = value
            self.publish(changed)
            with self.subTest(field=key, value=value), self.authored(), self.assertRaises(ValueError):
                admission.load_activation(self.condition)
        unrelated = self.git("commit-tree", self.tree, "-m", "Authored unrelated disabled source").strip()
        changed = copy.deepcopy(self.value)
        changed["reviewed_disabled_source"]["revision"] = unrelated
        self.publish(changed)
        with self.authored(), self.assertRaisesRegex(ValueError, "receiving history"):
            admission.load_activation(self.condition)

    def test_updating_claims_cannot_admit_changed_helper_or_module(self):
        helper = "training/decision_models/paired_decoder_load_only.py"
        path = self.root / helper
        path.write_bytes(path.read_bytes() + b"\n# authored changed helper\n")
        value = copy.deepcopy(self.value)
        with self.authored():
            value["reviewed_unchanged_helper_sha256"] = admission.helper_bindings()
        self.publish(value)
        with self.authored(), self.assertRaisesRegex(ValueError, "received disabled source"):
            admission.load_activation(self.condition)
        path.write_bytes(self.git("show", self.revision + ":" + helper).encode())
        self.publish(self.value)
        module = self.root / admission.MODULE_PATH
        module.write_bytes(module.read_bytes() + b"\n# authored extra module edit\n")
        with self.authored(), self.assertRaisesRegex(ValueError, "two activation literals"):
            admission.load_activation(self.condition)
        self.condition["bounds"]["task_seconds"] += 1
        value = copy.deepcopy(self.value)
        value["preserved_condition_sha256"] = admission.preserved_condition_sha256(self.condition)
        self.publish(value)
        with self.authored(), self.assertRaisesRegex(ValueError, "preserved condition"):
            admission.load_activation(self.condition)

    def test_resource_sampler_drift_cannot_be_admitted_by_updating_claims(self):
        helper = "training/decision_models/nemotron_cpu_canary.py"
        self.assertIn(helper, admission.SOURCE_PATHS)
        workflow = (self.root / admission.WORKFLOW_PATH).read_text()
        self.assertEqual(workflow.count("- '" + helper + "'"), 2)
        path = self.root / helper
        original = path.read_bytes()
        path.write_bytes(original + b"\n# authored resource sampler drift\n")
        changed = copy.deepcopy(self.value)
        with self.authored():
            changed["reviewed_unchanged_helper_sha256"] = admission.helper_bindings()
        self.assertNotEqual(changed["reviewed_unchanged_helper_sha256"][helper],
                            self.value["reviewed_unchanged_helper_sha256"][helper])
        self.publish(changed)
        with self.authored(), self.assertRaisesRegex(ValueError, "received disabled source"):
            admission.load_activation(self.condition)

    def test_references_require_exact_bounded_regular_bytes_and_strict_json(self):
        with self.authored():
            for name in ("../review.md", "/tmp/review.md", self.prefix + "/../review.md", self.prefix + "//review.md"):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    admission.reference_bytes({"path": name, "sha256": self.review["sha256"]}, "authored")
            alias = self.root / self.prefix / "alias.md"
            alias.symlink_to(self.root / self.review["path"])
            with self.assertRaises(ValueError):
                admission.reference_bytes({"path": self.prefix + "/alias.md", "sha256": self.review["sha256"]}, "authored")
            for raw in (b'{"schema_version":1,"schema_version":1}', b'{"schema_version":NaN}'):
                self.publish(raw=raw)
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    admission.load_activation(self.condition)
            self.publish(self.value)
            review_path = self.root / self.review["path"]
            review_path.write_bytes(review_path.read_bytes() + b"changed")
            with self.assertRaisesRegex(ValueError, "retained bytes differ"):
                admission.load_activation(self.condition)

    def test_both_switches_and_received_assertion_precede_any_execution_context(self):
        for source_flag, condition_flag, allowed in ((False, False, False), (False, True, False),
                                                    (True, False, False), (1, True, False),
                                                    (True, 1, False), (True, True, True)):
            self.condition["execution_enabled"] = condition_flag
            self.publish(self.value)
            with self.subTest(source=source_flag, condition=condition_flag), self.authored(), \
                    patch.object(vision, "NATIVE_VISION_LOAD_ENABLED", source_flag), \
                    patch.object(vision, "read_condition", return_value=self.condition):
                if allowed:
                    self.assertEqual(vision._require_enabled(), self.condition)
                else:
                    with self.assertRaises(ValueError):
                        vision._require_enabled()
        with patch.object(vision, "NATIVE_VISION_LOAD_ENABLED", False), \
                patch.object(admission, "bound_context", side_effect=AssertionError("no context")), \
                patch.object(vision, "prepare", side_effect=AssertionError("no acquisition")):
            with self.assertRaisesRegex(ValueError, "held"):
                vision.execute(self.temp / "uncreated")
        self.assertFalse((self.temp / "uncreated").exists())

    def test_exact_manual_public_workflow_context_and_fresh_work_directory(self):
        head = self.git("rev-parse", "HEAD").strip()
        event, environment = context_vector(head)
        event_path = self.temp / "event.json"
        event_path.write_text(json.dumps(event))
        environment.update(GITHUB_EVENT_PATH=str(event_path), RUNNER_TEMP=str(self.temp))
        work = self.temp / "paired-vision-load-123"
        with self.authored(), patch.dict(os.environ, environment, clear=True):
            context = admission.bound_context(work)
            self.assertEqual(context["checked_out_source_sha"], head)
            self.assertEqual(context["workflow_sha"], head)
            self.assertEqual(context["maximum_spend_usd"], 0)
            self.assertFalse(context["image_encoding_executed"] or context["inference_executed"])
            self.assertFalse(work.exists())
            with self.assertRaisesRegex(ValueError, "fresh owned"):
                admission.bound_context(self.temp / "other-work")
            work.mkdir()
            with self.assertRaisesRegex(ValueError, "fresh owned"):
                admission.bound_context(work)
            work.rmdir()
            (self.root / "uncommitted.txt").write_text("authored dirty checkout")
            with self.assertRaisesRegex(ValueError, "clean vision checkout"):
                admission.bound_context(work)

    def test_wrong_attempt_branch_workflow_source_or_cost_route_is_refused(self):
        event, environment = context_vector()
        cases = {"GITHUB_RUN_ATTEMPT": "2", "GITHUB_EVENT_NAME": "push", "GITHUB_REF": "refs/heads/candidate",
                 "GITHUB_WORKFLOW_REF": "edithatogo/models_lang/.github/workflows/other.yml@refs/heads/main",
                 "GITHUB_WORKFLOW_SHA": "b" * 40, "GITHUB_SHA": "b" * 40,
                 "DECISION_RUNNER_LABEL": "ubuntu-latest", "RUNNER_ENVIRONMENT": "self-hosted",
                 "GITHUB_REPOSITORY_ID": "other", "RUNNER_ARCH": "ARM64"}
        for key, value in cases.items():
            with self.subTest(field=key), self.assertRaises(ValueError):
                admission.github_context(event, {**environment, key: value}, "a" * 40)
        for value in (False, None, 1, "TRUE"):
            changed = copy.deepcopy(event)
            changed["inputs"]["execute_vision_load_only"] = value
            with self.subTest(input=value), self.assertRaises(ValueError):
                admission.github_context(changed, environment, "a" * 40)
        for key, value in (("private", True), ("visibility", "private"), ("fork", True), ("archived", True)):
            changed = copy.deepcopy(event)
            changed["repository"][key] = value
            with self.subTest(repository_field=key), self.assertRaises(ValueError):
                admission.github_context(changed, environment, "a" * 40)


class ReceivedVisionActivationTests(unittest.TestCase):
    def test_current_stage_is_held_or_exactly_source_bound_for_loads_only(self):
        # Reading Git objects establishes local source identity only. It does
        # not authenticate review or authorize execution on this local host.
        condition = vision.read_condition()
        reference = condition["received_activation"]
        assertion = None if reference is None else json.loads(
            admission.reference_bytes(reference, "vision activation"))
        held = assertion is None or assertion["reviewed_unchanged_helper_sha256"] != admission.helper_bindings()
        with patch.object(vision, "prepare", side_effect=AssertionError("no acquisition")), \
                patch.object(admission, "bound_context", side_effect=AssertionError("no execution context")):
            if held:
                self.assertIs(vision.NATIVE_VISION_LOAD_ENABLED, False)
                self.assertIs(condition["execution_enabled"], False)
                self.assertIsNone(reference)
                with self.assertRaisesRegex(ValueError, "held"):
                    vision._require_enabled()
            else:
                self.assertIs(vision.NATIVE_VISION_LOAD_ENABLED, True)
                self.assertEqual(vision._require_enabled(), condition)
                self.assertIs(condition["execution_enabled"], True)
            plan = vision.plan()
        self.assertIs(plan["execution_enabled"], not held)
        self.assertIs(plan["activation_received"], not held)
        if held:
            self.assertIsNone(plan["activation"])
        else:
            activation = admission.load_activation(condition)
            self.assertIs(activation["local_source_ancestry_verified"], True)
            self.assertEqual(activation["reviewed_disabled_source"]["revision"],
                             assertion["reviewed_disabled_source"]["revision"])
            self.assertEqual(activation["reviewed_disabled_source"]["tree"],
                             assertion["reviewed_disabled_source"]["tree"])
            self.assertIs(assertion["image_encoding_authorised"], False)
            self.assertIs(assertion["inference_authorised"], False)
        self.assertEqual(plan["planned_load_conditions"], ["standard", "dflash2", "dspark"])
        self.assertEqual(plan["planned_vision_arm_slots"], {"greedy": 64, "sampled": 256})
        self.assertEqual(plan["observations"], [])
        self.assertEqual(plan["image_encoding_attempts"], 0)
        self.assertEqual(plan["inference_attempts"], 0)
        self.assertIs(plan["native_qualification"], False)
        self.assertIs(plan["preprocessing_verified"], False)
        self.assertEqual(plan["admission"], "none")


class VisionWrapperTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.work = self.root / "paired-vision-load-123"
        self.condition = vision.read_condition()
        self.context = admission.github_context(*context_vector(), "a" * 40)

    @contextmanager
    def authored(self, *, prepare=None, capacity=True, modes=None, remove=True):
        # Only orchestration is exercised. No gate change is written and every
        # acquisition/model boundary is replaced by an authored local fixture.
        with patch.object(vision, "_require_enabled", return_value=self.condition), \
                patch.object(vision.sys, "version_info", (3, 12)), \
                patch.object(admission, "bound_context", return_value=self.context), \
                patch.object(admission, "load_activation", return_value={"authored_fixture": "not receiving"}), \
                patch.object(vision.acquisition, "collect_inventory", return_value={"authored_fixture": "not hardware"}), \
                patch.object(vision.acquisition, "capacity", return_value={"passed": capacity}), \
                patch.object(vision, "prepare", side_effect=prepare or self.prepared) as preparation, \
                patch.object(vision, "run_modes", side_effect=modes or self.completed_modes), \
                patch.object(vision.subprocess, "Popen", side_effect=AssertionError("no native child")):
            if remove:
                yield preparation
            else:
                with patch.object(vision.shutil, "rmtree"):
                    yield preparation

    def prepared(self, work, end):
        private = work / "private"
        private.mkdir()
        (private / "inert.txt").write_text("authored temporary file")
        return self.root, self.root, {"authored_fixture": "not a tokenizer observation"}

    def completed_modes(self, work, runtime, assets, target, end):
        evidence = work / "evidence"
        for method in vision.METHODS:
            launch = {"authored_fixture": "not an executed launch", "method": method}
            vision.checkpoint(evidence / (method + "-launch.json"), launch, exclusive=True)
            vision.checkpoint(evidence / (method + "-start.json"), {"method": method}, exclusive=True)
            (evidence / method).mkdir()
            vision.checkpoint(evidence / method / "result.json", {
                "evidence_kind": "native_load_only_observation", "authored_fixture": True,
                "status": "completed", "reason": None, "inference_attempts": 0,
                "native_qualification": False, "admission": "none", "launch_descriptor_sha256": vision._digest(launch),
                "cleanup_confirmed": True, "ready_observed": True, "prompt_witnesses": {}, "vision_load_witness": {
                    "reported_modalities": {"vision": True, "video": False, "audio": False},
                    "image_encoding_observed": False, "preprocessing_verified": False,
                    "projector_sha256": self.condition["assets"]["projector"]["sha256"]}}, exclusive=True)
        return vision.finalize(work)

    def result(self):
        return json.loads((self.work / "evidence/receipt.json").read_bytes())

    def test_authored_complete_wrapper_binds_sources_inventory_rights_and_zero_requests(self):
        with self.authored():
            self.assertEqual(vision.execute(self.work), 0)
        report = self.result()
        self.assertEqual(report["completed_load_observations"], 3)
        self.assertEqual([row["status"] for row in report["conditions"]], ["completed"] * 3)
        self.assertTrue(report["temporary_assets_removed"] and report["source_bindings_unchanged"])
        self.assertTrue(report["json_export_within_bound"] and report["diagnostic_export_within_bound"])
        self.assertEqual(report["image_encoding_attempts"], 0)
        self.assertEqual(report["inference_attempts"], 0)
        self.assertFalse(report["preprocessing_verified"] or report["native_qualification"])
        self.assertEqual(report["vision_dspark_sampled_support"], "unknown")
        self.assertEqual(report["admission"], "none")
        rights = json.loads((self.work / "evidence/rights-review.json").read_bytes())
        self.assertEqual(set(rights["assets"]), set(vision.ROLES))
        for role, asset in self.condition["assets"].items():
            self.assertEqual(rights["assets"][role]["licence"], asset["licence"])
        manifest = self.work / "evidence" / report["evidence_manifest"]["path"]
        self.assertEqual(hashlib.sha256(manifest.read_bytes()).hexdigest(), report["evidence_manifest"]["sha256"])

    def test_preparation_failure_and_interruption_preserve_three_slots_and_remove_private_files(self):
        for error, expected in ((OSError("authored transfer failure"), "failed"),
                                (KeyboardInterrupt("authored interruption"), "unknown")):
            with self.subTest(error=type(error).__name__):
                self.work = self.root / ("work-" + expected)
                def failed(work, end):
                    self.prepared(work, end)
                    vision.checkpoint(work / "evidence/partial-preparation.json", {"authored_fixture": True})
                    raise error
                with self.authored(prepare=failed):
                    self.assertEqual(vision.execute(self.work), 1)
                report = self.result()
                self.assertEqual(report["status"], expected)
                self.assertEqual(report["preparation_status"], expected)
                self.assertEqual([row["status"] for row in report["conditions"]], ["not_attempted"] * 3)
                self.assertTrue(report["temporary_assets_removed"])
                self.assertFalse((self.work / "private").exists())
                self.assertTrue((self.work / "evidence/partial-preparation.json").is_file())
                self.assertFalse((self.work / "evidence/rights-review.json").exists())

    def test_capacity_refusal_precedes_preparation_and_cleanup_is_not_assumed(self):
        with self.authored(capacity=False) as prepare:
            self.assertEqual(vision.execute(self.work), 1)
            prepare.assert_not_called()
        self.assertEqual(self.result()["completed_load_observations"], 0)
        self.work = self.root / "unremoved-private"
        with self.authored(remove=False):
            self.assertEqual(vision.execute(self.work), 1)
        report = self.result()
        self.assertEqual(report["completed_load_observations"], 3)
        self.assertEqual(report["status"], "unknown")
        self.assertIs(report["temporary_assets_removed"], False)

    def test_source_change_cannot_promote_saved_completed_observations(self):
        with self.authored():
            vision.execute(self.work)
        report = self.result()
        child = self.work / "evidence/standard/result.json"
        original = child.read_bytes()
        report["collector_source_sha256"][admission.MODULE_PATH] = "0" * 64
        vision.checkpoint(self.work / "evidence/receipt.json", report)
        result = vision.finalize_receipt(self.work)
        self.assertEqual(result["completed_load_observations"], 3)
        self.assertEqual(result["status"], "unknown")
        self.assertIs(result["source_bindings_unchanged"], False)
        self.assertEqual(child.read_bytes(), original)

    def test_exact_export_retains_full_non_utf8_diagnostic_with_unchanged_bounds(self):
        with self.authored():
            vision.execute(self.work)
        raw = b"authored diagnostic fixture\x00\xff\n" * 2300
        (self.work / "evidence/runtime-help.log").write_bytes(raw)
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertTrue(vision.report_evidence(self.work))
        records = [json.loads(line) for line in output.getvalue().splitlines()]
        chunks = [row for row in records if row.get("path") == "runtime-help.log" and "raw_base64" in row]
        self.assertGreater(len(chunks), 1)
        rebuilt = b"".join(base64.b64decode(row["raw_base64"]) for row in sorted(chunks, key=lambda row: row["chunk_index"]))
        self.assertEqual(rebuilt, raw)
        self.assertEqual(chunks[0]["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertTrue(records[-1]["all_evidence_exported"])
        self.assertEqual(records[-1]["artifact_uploads"], 0)
        self.assertEqual(records[-1]["weight_bytes_exported"], 0)
        self.assertEqual(self.result()["diagnostic_export"]["maximum_file_bytes"], 4194304)
        self.assertEqual(self.result()["diagnostic_export"]["maximum_total_bytes"], 16777216)
        self.assertEqual(self.result()["status"], "completed")

    def test_diagnostic_overflow_stays_explicitly_incomplete_without_losing_slots(self):
        with self.authored():
            vision.execute(self.work)
        (self.work / "evidence/oversized.log").write_bytes(b"x" * (4194304 + 1))
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertFalse(vision.report_evidence(self.work))
        report = self.result()
        self.assertEqual(report["status"], "unknown")
        self.assertEqual(report["completed_load_observations"], 3)
        self.assertFalse(report["diagnostic_export_within_bound"])
        records = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertFalse(records[-1]["all_evidence_exported"])
        self.assertTrue(any(row.get("path") == "oversized.log" and row.get("omitted_due_to_export_bound") for row in records))

    def test_invalid_receipt_is_not_repaired_and_saved_bytes_are_still_exported(self):
        with self.authored():
            vision.execute(self.work)
        path = self.work / "evidence/receipt.json"
        report = self.result()
        report["image_encoding_attempts"] = True
        vision.checkpoint(path, report)
        original = path.read_bytes()
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertFalse(vision.report_evidence(self.work))
        self.assertEqual(path.read_bytes(), original)
        records = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(records[0]["evidence_kind"], "vision_load_finalization_error")
        self.assertTrue(any(row.get("path") == "receipt.json" and "raw_base64" in row for row in records))

    def test_workflow_is_manual_public_first_attempt_and_source_bound(self):
        text = (vision.ROOT / admission.WORKFLOW_PATH).read_text()
        native_job = text.split("  bounded-vision-load-only:\n", 1)[1]
        for required in ("needs.offline-guards.outputs.execution_enabled == 'true'",
                         "github.event_name == 'workflow_dispatch'", "inputs.execute_vision_load_only == true",
                         "github.event.repository.visibility == 'public'", "github.repository == 'edithatogo/models_lang'",
                         "github.ref == 'refs/heads/main'", "github.run_attempt == '1'",
                         "timeout-minutes: 65", "timeout-minutes: 55", "timeout-minutes: 5"):
            self.assertIn(required, native_job)
        self.assertEqual(text.count("runs-on: ubuntu-24.04"), 2)
        self.assertEqual(text.count("ref: ${{ github.sha }}"), 2)
        self.assertEqual(text.count("fetch-depth: 0"), 2)
        self.assertEqual(text.count("persist-credentials: false"), 2)
        self.assertIn("default: false", text)
        self.assertIn("all(value[name] is True for name in names)", text)
        self.assertNotIn("actions/upload-artifact", text)
        self.assertNotIn("actions/cache", text)
        budget = vision.budget_derivation(self.condition)
        self.assertEqual(budget["bounded_preparation_call_seconds"], 1475)
        self.assertEqual(budget["all_profile_phase_seconds"], 441)
        self.assertEqual(budget["terminal_reserve_seconds"], 60)
        self.assertEqual(budget["preparation_allowance_seconds"], 2799)
        self.assertFalse(budget["completion_guaranteed"])


if __name__ == "__main__":
    unittest.main()
