"""Held vision-native orchestration tested with authored data and inert processes."""
import base64
from contextlib import contextmanager, ExitStack, redirect_stdout
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from training.decision_models import paired_decoder_native_condition as shared
from training.decision_models import paired_decoder_vision_greedy as vision
from training.decision_models import paired_decoder_vision_admission as admission
from training.tests import test_paired_decoder_vision_greedy as fixtures
from training.tests import test_paired_decoder_vision_runtime as image_fixtures
from training.tests import test_paired_decoder_native_condition as native_fixtures
from training.tests import test_paired_decoder_vision_admission as admission_fixtures


def inert_vision_worker(config_path):
    """Only an owned Python HTTP fixture; every diagnostic/resource value is authored."""
    from training.decision_models import paired_decoder_vision_native_condition as native
    config = json.loads(Path(config_path).read_text())
    fixture = fixtures.VisionGreedyTests()
    fixture.setUp()
    with patch.object(shared.os, "sched_getaffinity", return_value={0, 1, 2, 3}), \
            patch.object(shared, "telemetry", return_value={"fixture": "no physical telemetry"}):
        result = shared.worker_core(fixture.plan, 0, fixture.metadata, config["launch"], Path(config["directory"]),
            budget_end=config["budget_end"], prior_prompt=None, limits=shared.supervisor.Limits(**config["limits"]),
            port=config["port"], arm_plan=native.arm_plan, collect_transaction=native.collect_transaction,
            observation_kind=native.OBSERVATION_KIND,
            journal_factory=lambda *args, **kwargs: native.VisionJournal(*args, **kwargs, source=fixture.plan, ordinal=0))
    return 0 if result["record"]["status"] == "completed" else 1


class SharedJournalTests(unittest.TestCase):
    def test_activation_projection_requires_exact_condition_specific_switch(self):
        raw = b'CONDITION_SHA256 = "' + b'a' * 64 + b'"\nNATIVE_VISION_GREEDY_ENABLED = False\n'
        projected, enabled, digest = admission._module_activation_projection(
            raw, enabled_literal="NATIVE_VISION_GREEDY_ENABLED")
        self.assertFalse(enabled)
        self.assertEqual(digest, "a" * 64)
        self.assertIn(b'NATIVE_VISION_GREEDY_ENABLED = False\n', projected)
        self.assertIn(b'"' + b'0' * 64 + b'"', projected)
        with self.assertRaises(ValueError):
            admission._module_activation_projection(raw)
        with self.assertRaises(ValueError):
            admission._module_activation_projection(raw, enabled_literal=".*")

    def test_condition_journal_extends_sequence_without_losing_append_before_validation(self):
        class ImageJournal(shared.DurableJournal):
            PATHS = vision.STEPS

            def validate_properties(self, props):
                return vision.vision_load.properties_witness(props, self.metadata, None)

        fixture = fixtures.VisionGreedyTests()
        fixture.setUp()
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            journal = ImageJournal(directory, fixture.metadata, {})
            for row in fixture.transaction():
                journal.append(row)
            self.assertEqual(len(journal), 5)
            self.assertEqual(journal.completion_attempts(), (1, "response_received"))
            for index, row in enumerate(journal):
                saved = json.loads((directory / f"step-{index:03d}.json").read_bytes())
                self.assertEqual(base64.b64decode(saved["raw_response_base64"]), row["response"])
            partial = journal.partial_record(fixture.plan["arm_slots"][0], "failed", "fixture stop")
            self.assertEqual(partial["status"], "failed")
            self.assertEqual(partial["raw_response"], journal[-1]["response"])
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            journal = ImageJournal(directory, fixture.metadata, {}, owner_check=lambda: False)
            with self.assertRaisesRegex(ValueError, "owned native listener"):
                journal.append(fixture.transaction()[0])
            self.assertEqual(len(journal), 1)
            self.assertTrue((directory / "step-000.json").is_file())


class VisionActivationTests(unittest.TestCase):
    """Real temporary Git history; authored reviews authenticate no receiving."""

    def setUp(self):
        from training.decision_models import paired_decoder_vision_native_condition as native
        self.native = native
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.condition_path = str(native.CONDITION_FILE.relative_to(native.ROOT))
        self.relocated = {module: str(Path(module.__file__).relative_to(native.ROOT)) for module in
                          (native, vision, native.vision_ledger, native.image_runtime, shared.isolation)}
        for name in native.source_bindings():
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((native.ROOT / name).read_bytes())
        self.disabled = copy.deepcopy(native.read_condition())
        self.disabled.update(execution_enabled=False, received_activation=None)
        readiness = self.disabled["received_load_readiness"]["path"]
        target = self.root / readiness
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((native.ROOT / readiness).read_bytes())
        disabled_raw = (json.dumps(self.disabled, indent=2) + "\n").encode()
        (self.root / self.condition_path).write_bytes(disabled_raw)
        self.original_module = re.sub(r'^NATIVE_VISION_GREEDY_ENABLED = (?:False|True)$',
            'NATIVE_VISION_GREEDY_ENABLED = False', (self.root / native.MODULE_PATH).read_text(), flags=re.M)
        self.original_module = re.sub(r'^CONDITION_SHA256 = "[0-9a-f]{64}"$',
            'CONDITION_SHA256 = "' + hashlib.sha256(disabled_raw).hexdigest() + '"',
            self.original_module, flags=re.M)
        (self.root / native.MODULE_PATH).write_text(self.original_module)
        self.prefix = "conductor/tracks/qualification-system_20261229/evidence/authored-vision-greedy/"
        self.review = self.save("source-review.md", b"Authored temporary source review; no real independent approval.\n")
        self.images = self.save("image-review.md", b"Authored temporary image review; no actual receiving claim.\n")
        self.git("init", "-q")
        self.commit("Authored disabled source fixture")
        self.revision, self.tree = (self.git("rev-parse", value) for value in ("HEAD", "HEAD^{tree}"))
        with self.authored():
            helpers = native.helper_bindings()
        self.value = {"schema_version": 1, "profile": native.ACTIVATION_PROFILE,
            "decision": "manual_condition_admitted", "execution_scope": native.ACTIVATION_SCOPE,
            "preserved_condition_sha256": admission.preserved_condition_sha256(self.disabled),
            "reviewed_disabled_source": {"repository": "edithatogo/models_lang", "revision": self.revision,
                "tree": self.tree, "review_path": self.review["path"], "review_sha256": self.review["sha256"]},
            "reviewed_unchanged_helper_sha256": helpers,
            "load_readiness": self.disabled["received_load_readiness"], "fixture_review": self.images,
            "image_encoding_authorised": True, "inference_authorised": True, "limits_changed": False,
            "earlier_failed_outcomes_preserved": True, "native_qualification": False, "admission": "none"}
        self.publish(self.value)
        self.commit("Authored exact activation fixture; no native execution")

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Authored fixture", "-c",
            "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false", *args],
            cwd=self.root, stderr=subprocess.DEVNULL, timeout=10, text=True).strip()

    def commit(self, message):
        self.git("add", ".")
        self.git("commit", "-qm", message)

    def save(self, name, raw):
        relative = self.prefix + name
        target = self.root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        return {"path": relative, "sha256": hashlib.sha256(raw).hexdigest()}

    def publish(self, value, *, condition=None, raw=None):
        self.condition = copy.deepcopy(self.disabled if condition is None else condition)
        receipt = (json.dumps(value, indent=2) + "\n").encode() if raw is None else raw
        self.condition.update(execution_enabled=True, received_activation=self.save("activation.json", receipt))
        data = (json.dumps(self.condition, indent=2) + "\n").encode()
        (self.root / self.condition_path).write_bytes(data)
        self.condition_sha256 = hashlib.sha256(data).hexdigest()
        module = self.original_module.replace('NATIVE_VISION_GREEDY_ENABLED = False\n',
                                               'NATIVE_VISION_GREEDY_ENABLED = True\n')
        module = re.sub(r'^CONDITION_SHA256 = "[0-9a-f]{64}"$',
            'CONDITION_SHA256 = "' + self.condition_sha256 + '"', module, flags=re.M)
        (self.root / self.native.MODULE_PATH).write_text(module)

    @contextmanager
    def authored(self):
        with ExitStack() as stack:
            for module in (self.native, admission):
                stack.enter_context(patch.object(module, "ROOT", self.root))
            stack.enter_context(patch.object(self.native, "CONDITION_FILE", self.root / self.condition_path))
            for module, name in self.relocated.items():
                stack.enter_context(patch.object(module, "__file__", str(self.root / name)))
            yield

    def test_committed_activation_plan_preserves_scope_without_native_work(self):
        read_condition = self.native.read_condition
        with self.authored(), patch.object(self.native, "NATIVE_VISION_GREEDY_ENABLED", True), \
                patch.object(self.native, "CONDITION_SHA256", self.condition_sha256), \
                patch.object(self.native, "read_condition", side_effect=lambda: read_condition(self.native.CONDITION_FILE)), \
                patch.object(vision.vision_load, "prepare", side_effect=AssertionError("no acquisition")), \
                patch.object(self.native, "execute", side_effect=AssertionError("no native execution")):
            value = self.native.plan()
        self.assertTrue(value["execution_enabled"])
        self.assertTrue(value["activation_received"])
        self.assertTrue(value["activation"]["local_source_ancestry_verified"])
        self.assertEqual(value["activation"]["reviewed_disabled_source"], self.value["reviewed_disabled_source"])
        self.assertIn("not authenticated", value["activation"]["review_identity_semantics"])
        self.assertEqual((value["planned_pairs"], value["planned_arm_slots"]), (32, 64))
        self.assertEqual(value["condition"]["bounds"], self.disabled["bounds"])
        self.assertEqual(value["observations"], [])
        self.assertFalse(value["native_qualification"])
        self.assertEqual(value["admission"], "none")
        self.assertFalse(value["source_contract"]["execution_enabled"])

    def test_exact_scope_permissions_and_preserved_limits_cannot_be_relaxed(self):
        changes = ({"schema_version": True}, {"profile": "other"}, {"decision": "draft"},
            {"execution_scope": "other"}, {"image_encoding_authorised": False}, {"inference_authorised": False},
            {"limits_changed": True}, {"earlier_failed_outcomes_preserved": False},
            {"native_qualification": True}, {"admission": "task"}, {"extra": 1},
            {"load_readiness": {"path": "fictional", "sha256": "0" * 64}})
        for change in changes:
            value = copy.deepcopy(self.value)
            value.update(change)
            self.publish(value)
            self.commit("Authored invalid activation scope fixture")
            with self.subTest(change=change), self.authored(), self.assertRaisesRegex(ValueError, "activation"):
                self.native.load_activation(self.condition)

    def test_real_git_tree_and_ancestry_are_required(self):
        orphan = self.git("commit-tree", self.tree, "-m", "Authored unrelated source")
        for field, value in (("revision", "0" * 40), ("revision", "f" * 40), ("revision", self.tree),
                             ("tree", "f" * 40), ("revision", orphan)):
            changed = copy.deepcopy(self.value)
            changed["reviewed_disabled_source"][field] = value
            self.publish(changed)
            with self.subTest(field=field, value=value), self.authored(), \
                    self.assertRaisesRegex(ValueError, "source revision|source commit|receiving history"):
                self.native.load_activation(self.condition)

    def test_uncommitted_activation_and_reviews_cannot_be_rehashed_into_receiving(self):
        for fault in ("activation", "source_review", "image_review"):
            self.git("checkout", "--", ".")
            value = copy.deepcopy(self.value)
            raw = None
            if fault == "activation":
                raw = (self.root / self.condition["received_activation"]["path"]).read_bytes() + b"\n"
            elif fault == "source_review":
                reference = self.save("source-review.md", b"Different authored source review.\n")
                value["reviewed_disabled_source"]["review_sha256"] = reference["sha256"]
            else:
                value["fixture_review"] = self.save("image-review.md", b"Different authored image review.\n")
            self.publish(value, raw=raw)
            with self.subTest(fault=fault), self.authored(), \
                    self.assertRaisesRegex(ValueError, "not retained|not received"):
                self.native.load_activation(self.condition)

    def test_current_hashes_cannot_rebind_changed_helpers_module_or_condition(self):
        for fault in ("helper", "module", "budget", "denominator"):
            self.git("checkout", "--", ".")
            value, condition = copy.deepcopy(self.value), copy.deepcopy(self.disabled)
            if fault == "helper":
                helper = self.root / self.native.WORKFLOW_PATH
                helper.write_bytes(helper.read_bytes() + b"\n# authored helper drift\n")
                with self.authored():
                    value["reviewed_unchanged_helper_sha256"] = self.native.helper_bindings()
            elif fault in ("budget", "denominator"):
                if fault == "budget":
                    condition["bounds"]["overall_seconds"] += 1
                else:
                    condition["planned_pairs"] = 31
                value["preserved_condition_sha256"] = admission.preserved_condition_sha256(condition)
            self.publish(value, condition=condition)
            if fault == "module":
                module = self.root / self.native.MODULE_PATH
                module.write_bytes(module.read_bytes() + b"\n# authored non-activation edit\n")
            with self.subTest(fault=fault), self.authored(), \
                    self.assertRaisesRegex(ValueError, "helper differs|preserved condition differs|module differs"):
                self.native.load_activation(self.condition)


class VisionLedgerTests(unittest.TestCase):
    def setUp(self):
        from training.decision_models import paired_decoder_vision_ledger as ledger
        self.ledger = ledger
        self.fixture = fixtures.VisionGreedyTests()
        self.fixture.setUp()
        self.plan = self.fixture.plan

    def test_recovery_keeps_all_slots_and_stopped_record_original_bytes(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "ledger"
            shared.ledger.initialize(path, self.plan, contract=self.ledger.CONTRACT)
            shared.ledger.start_arm(path, self.plan, 0, contract=self.ledger.CONTRACT)
            rows = shared.ledger.recover(path, self.plan, contract=self.ledger.CONTRACT)
            self.assertEqual(len(rows), 64)
            self.assertEqual([row["status"] for row in rows[:2]], ["unknown", "not_attempted"])
            record = self.fixture.replay()["record"]
            shared.ledger.finish_arm(path, self.plan, 0, record, contract=self.ledger.CONTRACT)
            shared.ledger.start_arm(path, self.plan, 1, contract=self.ledger.CONTRACT)
            failed = self.fixture.replay(ordinal=1)["record"]
            failed.update(status="failed", reason="required_cleanup_resource_unavailable")
            shared.ledger.finish_arm(path, self.plan, 1, failed, contract=self.ledger.CONTRACT)
            rows = shared.ledger.recover(path, self.plan, contract=self.ledger.CONTRACT)
            self.assertEqual(rows[1]["raw_response"], failed["raw_response"])
            self.assertEqual(sum(row["status"] == "not_attempted" for row in rows), 62)
            with self.assertRaises(ValueError):
                shared.ledger.start_arm(path, self.plan, 2, contract=self.ledger.CONTRACT)

    def test_completed_ledger_never_establishes_independent_multimodal_count(self):
        records = [shared.ledger._empty(slot, False) for slot in self.plan["arm_slots"]]
        records[0] = self.fixture.replay()["record"]
        result = self.ledger.summarize(self.plan, records)
        self.assertFalse(result["image_encoding_verified"])
        self.assertFalse(result["full_prompt_count_independently_verified"])
        self.assertEqual(result["observations"][0]["output_tokens"], 2)
        with self.assertRaises(ValueError):
            self.ledger.summarize(self.plan, records[:-1])


class VisionNativeConditionTests(unittest.TestCase):
    def setUp(self):
        from training.decision_models import paired_decoder_vision_native_condition as native
        self.native = native

    def test_source_is_held_with_frozen_scope_and_original_resource_limits(self):
        condition = copy.deepcopy(self.native.read_condition())
        condition.update(execution_enabled=False, received_activation=None)
        with patch.object(self.native, "NATIVE_VISION_GREEDY_ENABLED", False), \
                patch.object(self.native, "read_condition", return_value=condition), \
                patch.object(vision.vision_load, "prepare", side_effect=AssertionError("no acquisition")), \
                patch.object(self.native, "execute", side_effect=AssertionError("no native execution")):
            value = self.native.plan()
        self.assertFalse(value["execution_enabled"])
        self.assertFalse(value["activation_received"])
        self.assertIsNone(value["condition"]["received_activation"])
        self.assertTrue(value["load_readiness_received"])
        self.assertEqual(value["planned_arm_slots"], 64)
        self.assertEqual(value["planned_pairs"], 32)
        self.assertEqual(value["observations"], [])
        original = vision.vision_load.read_condition()["bounds"]
        for key in original:
            if key != "overall_seconds":
                self.assertEqual(value["condition"]["bounds"][key], original[key])
        self.assertGreaterEqual(value["budget_derivation"]["remaining_overhead_allowance_seconds"], 0)

    def test_both_source_switches_and_activation_precede_context_or_acquisition(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "not-created"
            for switch, condition_enabled, activation in (
                    (False, False, None), (False, True, {"path": "fictional"}),
                    (True, False, None), (True, True, None)):
                condition = copy.deepcopy(self.native.read_condition())
                condition.update(execution_enabled=condition_enabled, received_activation=activation)
                with self.subTest(source=switch, condition=condition_enabled, activation=activation), \
                        patch.object(self.native, "NATIVE_VISION_GREEDY_ENABLED", switch), \
                        patch.object(self.native, "read_condition", return_value=condition), \
                        patch.object(self.native, "bound_context", side_effect=AssertionError("no hosted context")), \
                        patch.object(vision.vision_load, "prepare", side_effect=AssertionError("no acquisition")):
                    with self.assertRaisesRegex(ValueError, "held|activation"):
                        self.native.execute(path)
                    with self.assertRaisesRegex(ValueError, "held|activation"):
                        self.native.worker(path, 0, 10)
                self.assertFalse(path.exists())

    def test_readiness_is_actual_original_receipt_and_has_no_image_witness(self):
        value = self.native.load_readiness(self.native.read_condition())
        self.assertEqual(value["run_id"], "52557389537")
        self.assertEqual(value["source_revision"], "35af8227bc62824fd2170e3965dbfaaa98e7fe7c")
        self.assertFalse(value["image_encoding_verified"])
        changed = copy.deepcopy(self.native.read_condition())
        changed["received_load_readiness"]["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            self.native.load_readiness(changed)

    def test_exact_separate_manual_context_rejects_unreceived_or_paid_routes(self):
        event, environment = admission_fixtures.context_vector()
        event["inputs"] = {"execute_vision_greedy": "true"}
        environment["GITHUB_WORKFLOW_REF"] = "edithatogo/models_lang/" + self.native.WORKFLOW_PATH + "@refs/heads/main"
        context = self.native.github_context(event, environment, "a" * 40)
        self.assertEqual(context["scope"], self.native.ACTIVATION_SCOPE)
        for key, value in (("GITHUB_RUN_ATTEMPT", "2"), ("GITHUB_REF", "refs/heads/candidate"),
                ("GITHUB_WORKFLOW_REF", environment["GITHUB_WORKFLOW_REF"].replace("vision-greedy", "vision-load")),
                ("GITHUB_WORKFLOW_SHA", "b" * 40), ("RUNNER_ENVIRONMENT", "self-hosted"),
                ("DECISION_RUNNER_LABEL", "ubuntu-latest-8-cores")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.native.github_context(event, {**environment, key: value}, "a" * 40)
        for requested in (1, False, "false", None):
            changed = copy.deepcopy(event)
            changed["inputs"]["execute_vision_greedy"] = requested
            with self.subTest(requested=requested), self.assertRaises(ValueError):
                self.native.github_context(changed, environment, "a" * 40)

    def test_workflow_guards_all_bound_source_and_keeps_native_manual_and_held(self):
        workflow = (shared.ROOT / self.native.WORKFLOW_PATH).read_text()
        self.assertEqual(workflow.count("'training/decision_models/score_paired_decoder_native.py'"), 2)
        for fragment in ("default: false", "fetch-depth: 0", "persist-credentials: false",
                "github.event_name == 'workflow_dispatch'", "inputs.execute_vision_greedy == true",
                "github.event.repository.visibility == 'public'", "github.repository == 'edithatogo/models_lang'",
                "github.ref == 'refs/heads/main'", "github.run_attempt == '1'", "runs-on: ubuntu-24.04",
                "if: always()", "cancel-in-progress: false", "timeout-minutes: 210",
                "training.tests.test_paired_decoder_vision_native", "training.tests.test_paired_decoder_vision_runtime"):
            self.assertIn(fragment, workflow)
        self.assertNotIn("actions/upload-artifact", workflow)
        self.assertNotIn("actions/cache", workflow)

    def test_invalid_receiving_still_exports_original_bytes_with_exact_limits(self):
        with TemporaryDirectory() as temporary:
            work = Path(temporary)
            budget = self.native.read_condition()["evidence"]
            with patch.object(self.native, "finalize", side_effect=ValueError("authored missing image proof")), \
                    patch.object(self.native.acquisition, "emit_evidence", return_value=True) as emit, \
                    redirect_stdout(io.StringIO()) as output:
                self.assertFalse(self.native.report_evidence(work))
            self.assertIn("vision_greedy_finalization_error", output.getvalue())
            emit.assert_called_once_with(work, **{key: budget[key] for key in (
                "maximum_json_file_bytes", "maximum_exported_json_bytes", "maximum_diagnostic_file_bytes",
                "maximum_exported_diagnostic_bytes")})

    def test_capacity_failure_preserves_all_64_unattempted_slots_and_no_acquisition(self):
        with TemporaryDirectory() as temporary:
            work = Path(temporary) / "inert"
            condition = self.native.read_condition()
            with patch.object(self.native, "_require_enabled", return_value=condition), \
                    patch.object(self.native, "bound_context", return_value={"fixture": "authored context"}), \
                    patch.object(shared, "collect_inventory", return_value={"fixture": "authored inventory"}), \
                    patch.object(shared.acquisition, "capacity", return_value={"passed": False}), \
                    patch.object(vision.vision_load, "prepare", side_effect=AssertionError("no acquisition")):
                self.assertEqual(self.native.execute(work), 1)
            result = shared._json(work / "evidence/receipt.json")
            self.assertEqual(result["planned_arm_slots"], 64)
            self.assertEqual(result["completed_arm_slots"], 0)
            self.assertEqual(result["status_counts"]["not_attempted"], 64)
            self.assertEqual(result["status"], "failed")
            self.assertTrue(result["temporary_assets_removed"])
            self.assertFalse(result["native_qualification"])

    def test_budget_reserves_terminal_export_and_next_full_arm(self):
        import time
        condition = self.native.read_condition()
        with TemporaryDirectory() as temporary:
            evidence = Path(temporary)
            now = time.monotonic()
            self.assertTrue(self.native.remaining_arm_allowance(evidence, condition, now + 1000, now)["may_start"])
            result = self.native.remaining_arm_allowance(evidence, condition, now + 100, now)
            self.assertFalse(result["may_start"])
            self.assertIn("time", result["reason"])
            (evidence / "oversized.log").write_bytes(b"x" * (4 * 1024 * 1024 + 1))
            result = self.native.remaining_arm_allowance(evidence, condition, now + 1000, now)
            self.assertFalse(result["may_start"])
            self.assertIn("diagnostic", result["reason"])

    @unittest.skipUnless(sys.platform == "linux", "owned fixture uses Linux process groups")
    def test_inert_five_step_worker_requires_image_success_and_terminal_resource_ack(self):
        fixture = fixtures.VisionGreedyTests()
        fixture.setUp()
        for mode in ("complete", "missing_encoder", "terminal_resource_failure"):
            with self.subTest(mode=mode), TemporaryDirectory() as temporary:
                root = Path(temporary)
                evidence = root / "evidence"
                directory = evidence / "arms/000"
                directory.mkdir(parents=True)
                shared.ledger.initialize(evidence / "ledger", fixture.plan, contract=self.native.vision_ledger.CONTRACT)
                shared.ledger._put(evidence / "metadata-projector.json", image_fixtures.projector_metadata())
                transaction = fixture.transaction(count=40)
                props = json.loads(transaction[0]["response"])
                props.update(model_path="/authored/target.gguf", build_info="b13358-08c00f2be")
                transaction[0]["response"] = json.dumps(props).encode()
                with socket.socket() as sock:
                    sock.bind(("127.0.0.1", 0))
                    port = sock.getsockname()[1]
                server = root / "inert_server.py"
                body = native_fixtures.SERVER.replace("class Handler", "print(c['startup'], end='', flush=True)\nclass Handler")
                body = body.replace("        self.send_response(200)",
                    "        if self.path == '/completion': print(c['encoding'], end='', flush=True)\n        self.send_response(200)")
                server.write_text(body)
                config_path = root / "inert_config.json"
                launch = {"assets": {"target": {"local_path": "/authored/target.gguf"},
                    "projector": {"local_path": "/authored/projector.gguf", "sha256": "b" * 64}},
                    "argv": [sys.executable, str(server), str(config_path), "--spec-type", "none", "--mmproj",
                             "/authored/projector.gguf", "--no-mmproj-offload"],
                    "environment": {"PATH": "/usr/bin:/bin", "HOME": str(root)}}
                limits = {"ready_seconds": 3, "task_seconds": 3, "cleanup_seconds": 1, "rest_seconds": 0.01, "poll_seconds": 0.02}
                config = {"port": port, "directory": str(directory), "launch": launch, "limits": limits,
                    "budget_end": time.monotonic() + 30, "startup": image_fixtures.startup().decode(),
                    "encoding": image_fixtures.encoding().decode() if mode != "missing_encoder" else "",
                    "transaction": [{**row, "response": base64.b64encode(row["response"]).decode()} for row in transaction]}
                config_path.write_text(json.dumps(config))

                def spawn():
                    code = "import sys; from training.tests.test_paired_decoder_vision_native import inert_vision_worker; sys.exit(inert_vision_worker(sys.argv[1]))"
                    with (directory / "worker.log").open("xb") as stream:
                        return subprocess.Popen([sys.executable, "-B", "-c", code, str(config_path)], cwd=shared.ROOT,
                            stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)

                def sample(pid):
                    rss = None if mode == "terminal_resource_failure" and (directory / "task-finished.json").exists() else 1024
                    return rss, 13 * shared.supervisor.GIB

                with patch.object(shared.shutil, "disk_usage", return_value=SimpleNamespace(free=8 * shared.supervisor.GIB)):
                    result = shared.supervise_native_arm(evidence / "ledger", fixture.plan, 0, directory, spawn=spawn,
                        budget_end=config["budget_end"], sample=sample, cleanup_sample=lambda pid: (1024, 13 * shared.supervisor.GIB),
                        limits=shared.supervisor.Limits(**limits), ledger_contract=self.native.vision_ledger.CONTRACT,
                        observation_kind=self.native.OBSERVATION_KIND, supervision_kind=self.native.SUPERVISION_KIND)
                expected = "completed" if mode == "complete" else "failed"
                self.assertEqual(result["status"], expected, (result, (directory / "worker.log").read_text()))
                records = shared.ledger.recover(evidence / "ledger", fixture.plan, contract=self.native.vision_ledger.CONTRACT)
                self.assertEqual(len(records), 64)
                self.assertEqual(sum(row["status"] == "not_attempted" for row in records), 63)
                self.assertEqual(records[0]["raw_response"], transaction[-1]["response"])
                self.assertTrue(result["cleanup_confirmed"])
                if mode == "complete":
                    self.assertTrue((directory / "image-processing.json").is_file())
                    self.assertTrue((directory / "resource-ack.json").is_file())
                elif mode == "terminal_resource_failure":
                    self.assertFalse((directory / "resource-ack.json").exists())


class VisionReceivingTests(unittest.TestCase):
    def setUp(self):
        from training.decision_models import paired_decoder_vision_native_condition as native
        self.native = native
        self.fixture = fixtures.VisionGreedyTests()
        self.fixture.setUp()
        self.source = self.fixture.plan
        self.parent = native_fixtures.NativeConditionTests()
        self.parent.setUp()
        self.addCleanup(self.parent.doCleanups)
        self.parent.metadata = self.fixture.metadata

    def preparation(self):
        evidence, report, _ = self.parent.authored_preparation()
        shutil.rmtree(evidence / "ledger")
        shared.ledger.initialize(evidence / "ledger", self.source, contract=self.native.vision_ledger.CONTRACT)
        decoded = shared._json(evidence / "native-decoder-metadata.json")
        decoded["evidence_kind"] = "observed_read_only_vision_decoder_metadata"
        for role, identity in vision.vision_load.read_condition()["assets"].items():
            row = image_fixtures.projector_metadata() if role == "projector" else shared._json(evidence / ("metadata-" + role + ".json"))
            row.update(evidence_kind="observed_read_only_vision_gguf_metadata", asset=identity, role=role,
                licence_sha256=identity["licence"]["sha256"], reader_revision=vision.adapter.RUNTIME_REVISION,
                model_loaded=False, inference_attempts=0, image_encoding_attempts=0)
            if role == "projector":
                row["tokenizer_witness"] = None
            path = evidence / ("metadata-" + role + ".json")
            path.write_bytes(vision.canonical_input(row))
            if role != "projector":
                decoded["roles"][role].update(asset=identity, raw_metadata_receipt_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        shared.ledger._put(evidence / "native-vision-decoder-metadata.json", decoded)
        (evidence / "rights-review.json").write_bytes(vision.canonical_input({
            "condition_sha256": self.native.CONDITION_SHA256, "intended_use_confirmation": self.native.read_condition()["intended_use_confirmation"],
            "source_revision": "a" * 40, "assets": {role: {"asset_sha256": row["sha256"], "licence": row["licence"]}
                for role, row in vision.vision_load.read_condition()["assets"].items()}}))
        shared.ledger._put(evidence / "plan.json", self.native.plan())
        event, environment = admission_fixtures.context_vector()
        event["inputs"] = {"execute_vision_greedy": "true"}
        environment["GITHUB_WORKFLOW_REF"] = "edithatogo/models_lang/" + self.native.WORKFLOW_PATH + "@refs/heads/main"
        report.update(condition_sha256=self.native.CONDITION_SHA256,
                      context=self.native.github_context(event, environment, "a" * 40))
        return evidence, report

    def manifest(self, evidence):
        value = {"condition_sha256": self.native.CONDITION_SHA256, "source_plan_sha256": vision._digest(self.source),
                 "collector_source_sha256": self.native.source_bindings(), "files": self.native.retained_files(evidence)}
        (evidence / "evidence-manifest.json").write_bytes(vision.canonical_input(value))
        return value

    def completed(self, evidence):
        ordinal = 0
        request = self.native.arm_plan(self.source, ordinal)
        directory = evidence / "arms/000"
        directory.mkdir(parents=True)
        assets = {role: {**request[role], "local_path": "/owned/" + role + ".gguf"}
                  for role in ("target", "projector")}
        launch = {"executable": {"local_path": "/owned/runtime/llama-server", "sha256": vision.adapter.BINARY_SHA256},
            "assets": assets, "runtime_revision": vision.adapter.RUNTIME_REVISION,
            "arm_plan_sha256": vision._digest(request), "vision_source_plan_sha256": vision._digest(self.source),
            "environment": {"PATH": "/usr/bin:/bin", "HOME": "/owned/home-000", "LD_LIBRARY_PATH": "/owned/runtime",
                            "LLAMA_MEDIA_MARKER": vision.MEDIA_MARKER}}
        launch["argv"] = [launch["executable"]["local_path"], *request["common_args"], "--model", assets["target"]["local_path"],
            *request["draft_args"], "--mmproj", assets["projector"]["local_path"], *request["projector_args"], *request["diagnostic_args"]]
        shared.ledger._put(directory / "launch.json", launch)
        tx = self.fixture.transaction(count=40)
        props = json.loads(tx[0]["response"])
        props.update(model_path=assets["target"]["local_path"], build_info="b13358-08c00f2be")
        tx[0]["response"] = json.dumps(props).encode()
        journal = self.native.VisionJournal(directory, self.fixture.metadata, launch, source=self.source, ordinal=ordinal)
        (directory / "server.log").write_bytes(image_fixtures.startup())
        for row in tx:
            if row["path"] == "/completion":
                journal.before_completion()
            journal.append(row)
        result = vision.replay_saved_transaction(self.source, ordinal, self.fixture.metadata, tx, 5)
        journal.after_collection(result)
        (directory / "server.log").write_bytes(image_fixtures.startup() + image_fixtures.encoding())
        record = result["record"]
        journal.after_cleanup(record)
        shared.ledger.start_arm(evidence / "ledger", self.source, ordinal, contract=self.native.vision_ledger.CONTRACT)
        shared.ledger.finish_arm(evidence / "ledger", self.source, ordinal, record, contract=self.native.vision_ledger.CONTRACT)
        libraries = [{"path": "/owned/authored-library.so", "size_bytes": 10, "sha256": "c" * 64}]
        observation = {"evidence_kind": self.native.OBSERVATION_KIND, "ordinal": ordinal, "admission": "none", "native_qualification": False,
            "launch_sha256": vision._digest(launch), "properties": journal.properties, "server_cleanup_confirmed": True,
            "terminal_resource_acknowledged": True, "completion_attempts": 1, "process_affinity": [0, 1, 2, 3],
            "mapped_libraries": libraries, "mapped_libraries_sha256": vision._digest(libraries),
            "decoder_startup": shared.decoder_startup(directory / "server.log", request["decoder_mode"]),
            "worker_pid": 100, "server_pid": 101, "startup_seconds": 1, **shared._encoded_record(record)}
        shared.ledger._put(directory / "worker-result.json", observation)
        finished = {"ordinal": ordinal, "finished_at": 11, "record_sha256": vision._digest(shared._encoded_record(record))}
        shared.ledger._put(directory / "task-finished.json", finished)
        shared.ledger._put(directory / "resource-ack.json", {"ordinal": ordinal, "resource_limits_passed": True,
            "task_finished_sha256": vision._digest(finished)})
        shared.ledger._put(directory / "ready.json", {"ready_at": 10, "server_pid": 101})
        proof = {"evidence_kind": self.native.SUPERVISION_KIND, "status": "completed", "ready_observed": True,
            "child_exit_code": 0, "cleanup_confirmed": True, "rest_completed": True, "sample_interval_seconds": 0.25,
            "rest_seconds_observed": 2, "observed_peak_rss_bytes": 1024, "minimum_observed_available_bytes": 13 * 1024 ** 3,
            "resource_samples": [[0, 1024, 13 * 1024 ** 3], [0.25, 1024, 13 * 1024 ** 3]],
            "terminal_resource_observation": {"observed_at": 12, "rss_bytes": 1024, "available_bytes": 13 * 1024 ** 3}}
        shared.ledger._put(directory / "supervision.json", proof)
        return directory

    def test_authored_receiving_keeps_64_slots_and_requires_actual_image_and_resource_proof(self):
        evidence, report = self.preparation()
        bound = self.native.bind_observed_receipts(evidence, self.source, report, self.manifest(evidence))
        self.assertEqual(len(bound["receipts"]), 2)
        self.assertEqual(bound["image_processing_witnesses"], [])
        self.assertEqual(sum(len(row["observations"]) * 2 for row in bound["receipts"]), 64)
        directory = self.completed(evidence)
        bound = self.native.bind_observed_receipts(evidence, self.source, report, self.manifest(evidence))
        self.assertEqual(len(bound["image_processing_witnesses"]), 1)
        self.assertEqual(bound["image_processing_witnesses"][0]["image_tokens"], 28)
        self.assertFalse(bound["native_qualification"])
        path = directory / "supervision.json"
        proof = shared._json(path)
        proof["terminal_resource_observation"]["rss_bytes"] = None
        path.write_bytes(vision.canonical_input(proof))
        with self.assertRaises(ValueError):
            self.native.bind_observed_receipts(evidence, self.source, report, self.manifest(evidence))

    def test_original_encoder_bytes_and_manifest_cannot_be_replaced_by_success_claims(self):
        evidence, report = self.preparation()
        directory = self.completed(evidence)
        manifest = self.manifest(evidence)
        changed = copy.deepcopy(manifest)
        changed["files"] = [row for row in changed["files"] if row["path"] != "arms/000/server.log"]
        with self.assertRaisesRegex(ValueError, "exact complete stable"):
            self.native.bind_observed_receipts(evidence, self.source, report, changed)
        (directory / "server.log").write_bytes(image_fixtures.startup())
        with self.assertRaises(ValueError):
            self.native.bind_observed_receipts(evidence, self.source, report, self.manifest(evidence))

    def test_malformed_or_inconsistent_completed_lifecycle_is_not_receivable(self):
        evidence, report = self.preparation()
        directory = self.completed(evidence)
        original = {name: shared._json(directory / name) for name in ("supervision.json", "worker-result.json")}
        mutations = [
            ("supervision.json", {"cleanup_exit_observation": {"child_exit_code": 0, "observed_at": 13,
                "available_bytes": 13 * 1024 ** 3}, "resource_observation_error": "not an observation"}),
            ("worker-result.json", {"worker_pid": None}),
            ("worker-result.json", {"startup_seconds": 46}),
            ("worker-result.json", {"process_affinity": [0, 0, 0, 0]}),
        ]
        for name, changes in mutations:
            with self.subTest(changes=changes):
                path = directory / name
                path.write_bytes(vision.canonical_input({**original[name], **changes}))
                try:
                    with self.assertRaises(ValueError):
                        self.native.bind_observed_receipts(evidence, self.source, report, self.manifest(evidence))
                finally:
                    path.write_bytes(vision.canonical_input(original[name]))


if __name__ == "__main__":
    unittest.main()
