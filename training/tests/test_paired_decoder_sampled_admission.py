"""Authored gate vectors and received byte bindings; no native execution."""
from contextlib import contextmanager
import copy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from training.decision_models import paired_decoder_sampled_native_condition as sampled


class SampledAdmissionTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.condition = copy.deepcopy(sampled.read_condition())
        self.bindings = sampled.source_bindings()
        workflow = self.root / sampled.WORKFLOW_PATH
        workflow.parent.mkdir(parents=True)
        workflow.write_bytes((sampled.ROOT / sampled.WORKFLOW_PATH).read_bytes())
        self.prefix = "conductor/tracks/qualification-system_20261229/evidence/authored-admission"
        self.review = self.save("review.json", b'{"evidence_kind":"authored_temporary_review_only"}\n')
        self.parents = copy.deepcopy(sampled.PARENT_RUNS)
        runs = {}
        for role, expected in self.parents.items():
            receipt = {"evidence_kind": "authored_temporary_parent_receipt_only",
                "context": {"run_id": expected["run_id"], "checked_out_source_sha": expected["source_revision"]},
                "condition_sha256": sampled.native.CONDITION_SHA256, "planned_arm_slots": 64,
                "completed_arm_slots": expected["completed_arm_slots"], "status": expected["status"],
                "canary_fidelity_complete": expected["canary_fidelity_complete"],
                "native_qualification": False, "admission": "none"}
            reference = self.save(role + ".json", sampled.canonical_input(receipt))
            # Production pins are unchanged; only this labelled temporary
            # vector substitutes its own authored receipt digest.
            expected["receipt_sha256"] = reference["sha256"]
            runs[role] = {"run_id": expected["run_id"], "source_revision": expected["source_revision"], "receipt": reference}
        with self.authored():
            helpers = sampled.activation_helper_bindings()
        self.value = {"schema_version": 1, "profile": sampled.ACTIVATION_PROFILE,
            "decision": "manual_condition_admitted", "execution_scope": sampled.ACTIVATION_SCOPE,
            "preserved_condition_sha256": sampled.preserved_condition_sha256(self.condition),
            "reviewed_disabled_source": {"repository": "edithatogo/models_lang", "revision": "a" * 40,
                "tree": "b" * 40, "review_path": self.review["path"], "review_sha256": self.review["sha256"]},
            "reviewed_unchanged_helper_sha256": helpers, "load_readiness": self.condition["received_load_readiness"],
            "parent_greedy_disposition": {**runs, "review": self.review,
                "observed_failure": "cleanup_rss_unavailable_headroom_known", "underlying_cause": "not_established",
                "decision": "one_bounded_dflash2_sampled_diagnostic", "limits_changed": False,
                "original_outcomes_preserved": True}, "native_qualification": False, "admission": "none"}
        self.publish(self.value)

    def save(self, name, raw):
        relative = self.prefix + "/" + name
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return {"path": relative, "sha256": hashlib.sha256(raw).hexdigest()}

    def publish(self, value):
        self.condition["received_sampled_activation"] = self.save("activation.json", sampled.canonical_input(value))

    @contextmanager
    def authored(self):
        with patch.object(sampled, "ROOT", self.root), patch.object(sampled, "source_bindings", return_value=self.bindings), \
                patch.object(sampled, "PARENT_RUNS", self.parents), \
                patch.object(sampled.native, "load_readiness", return_value={"receipt": self.condition["received_load_readiness"]}):
            yield

    def test_authored_exact_receipt_accepts_without_claiming_review_authentication(self):
        with self.authored():
            received = sampled.load_activation(self.condition)
        self.assertEqual(received["receipt"], self.condition["received_sampled_activation"])
        self.assertIn("not authenticated", received["review_identity_semantics"])

    def test_both_exact_switches_are_required_before_existing_execution_context(self):
        for source_flag, condition_flag, allowed in ((False, False, False), (False, True, False),
                                                    (True, False, False), (1, True, False),
                                                    (True, 1, False), (True, True, True)):
            self.condition["execution_enabled"] = condition_flag
            with self.subTest(source=source_flag, condition=condition_flag), self.authored(), \
                    patch.object(sampled, "NATIVE_SAMPLED_ENABLED", source_flag), \
                    patch.object(sampled, "read_condition", return_value=self.condition), \
                    patch.object(sampled, "_bound_context", side_effect=AssertionError("no context or acquisition")):
                if allowed:
                    self.assertEqual(sampled._require_enabled(), self.condition)
                else:
                    with self.assertRaises(ValueError):
                        sampled._require_enabled()

    def test_exact_envelope_rejects_draft_scope_types_authority_and_missing_receiving_facts(self):
        cases = ({"schema_version": True}, {"schema_version": 2}, {"profile": "other"},
                 {"decision": "draft_not_admitted"}, {"execution_scope": "any_runtime"},
                 {"native_qualification": True}, {"admission": "task"}, {"extra": True})
        for change in cases:
            value = copy.deepcopy(self.value)
            value.update(change)
            self.publish(value)
            with self.subTest(change=change), self.authored(), self.assertRaises(ValueError):
                sampled.load_activation(self.condition)
        for name, item in (("revision", None), ("tree", "0" * 40), ("repository", "other/repository")):
            value = copy.deepcopy(self.value)
            value["reviewed_disabled_source"][name] = item
            self.publish(value)
            with self.subTest(field=name), self.authored(), self.assertRaises(ValueError):
                sampled.load_activation(self.condition)

    def test_preserved_fields_helpers_and_workflow_must_match_exactly(self):
        changed = copy.deepcopy(self.condition)
        changed["bounds"]["task_seconds"] += 1
        with self.authored(), self.assertRaisesRegex(ValueError, "preserved condition"):
            sampled.load_activation(changed)
        for change in ("missing", "altered", "extra"):
            value = copy.deepcopy(self.value)
            helpers = value["reviewed_unchanged_helper_sha256"]
            first = next(iter(helpers))
            if change == "missing":
                del helpers[first]
            elif change == "altered":
                helpers[first] = "0" * 64
            else:
                helpers["authored_extra.py"] = "a" * 64
            self.publish(value)
            with self.subTest(change=change), self.authored(), self.assertRaises(ValueError):
                sampled.load_activation(self.condition)
        self.publish(self.value)
        workflow = self.root / sampled.WORKFLOW_PATH
        workflow.write_bytes(workflow.read_bytes() + b"# authored changed workflow\n")
        with self.authored(), self.assertRaisesRegex(ValueError, "helper binding"):
            sampled.load_activation(self.condition)

    def test_parent_disposition_cannot_reinterpret_failure_or_change_received_run(self):
        cases = ({"underlying_cause": "proved_thread_race"}, {"limits_changed": True},
                 {"original_outcomes_preserved": False}, {"decision": "unbounded_execution"})
        for change in cases:
            value = copy.deepcopy(self.value)
            value["parent_greedy_disposition"].update(change)
            self.publish(value)
            with self.subTest(change=change), self.authored(), self.assertRaises(ValueError):
                sampled.load_activation(self.condition)
        value = copy.deepcopy(self.value)
        value["parent_greedy_disposition"]["failed_run"]["source_revision"] = "c" * 40
        self.publish(value)
        with self.authored(), self.assertRaisesRegex(ValueError, "parent run identity"):
            sampled.load_activation(self.condition)
        self.publish(self.value)
        reference = self.value["parent_greedy_disposition"]["failed_run"]["receipt"]
        path = self.root / reference["path"]
        path.write_bytes(path.read_bytes() + b" ")
        with self.authored(), self.assertRaisesRegex(ValueError, "retained bytes differ"):
            sampled.load_activation(self.condition)

    def test_reference_reader_rejects_changed_review_paths_symlinks_and_non_strict_json(self):
        review_path = self.root / self.review["path"]
        original = review_path.read_bytes()
        review_path.write_bytes(original + b" ")
        with self.authored(), self.assertRaisesRegex(ValueError, "retained bytes differ"):
            sampled.load_activation(self.condition)
        review_path.write_bytes(original)
        for path in ("../review.json", "/tmp/review.json", self.prefix + "/../review.json", self.prefix + "//review.json"):
            with self.subTest(path=path), self.authored(), self.assertRaises(ValueError):
                sampled._activation_reference({"path": path, "sha256": self.review["sha256"]}, "authored reference")
        outside = self.root / "outside.json"
        outside.write_bytes(original)
        alias = review_path.parent / "alias.json"
        alias.symlink_to(outside)
        with self.authored(), self.assertRaises(ValueError):
            sampled._activation_reference({"path": self.prefix + "/alias.json", "sha256": self.review["sha256"]}, "authored reference")
        for raw in (b'{"schema_version":1,"schema_version":1}', b'{"schema_version":NaN}'):
            self.condition["received_sampled_activation"] = self.save("activation.json", raw)
            with self.subTest(raw=raw), self.authored(), self.assertRaises(ValueError):
                sampled.load_activation(self.condition)

    def test_plan_separates_received_admission_from_actual_switches_and_keeps_all_slots(self):
        condition = copy.deepcopy(sampled.read_condition())
        condition.update(execution_enabled=False, received_sampled_activation=None)
        with patch.object(sampled, "NATIVE_SAMPLED_ENABLED", False), \
                patch.object(sampled, "read_condition", return_value=condition):
            held = sampled.plan()
        self.assertFalse(held["execution_enabled"] or held["activation_received"])
        self.assertTrue(held["load_readiness_received"])
        with self.authored(), patch.object(sampled, "NATIVE_SAMPLED_ENABLED", False), \
                patch.object(sampled, "read_condition", return_value=self.condition):
            value = sampled.plan()
        self.assertTrue(value["activation_received"] and value["load_readiness_received"])
        self.assertFalse(value["execution_enabled"] or value["native_qualification"])
        self.assertEqual(value["source_contract"]["planned_arm_slots"], 256)
        self.assertEqual(value["source_contract"]["planned_pairs"], 128)

    def test_current_gate_is_held_after_rebinding_and_original_activation_is_retained(self):
        condition = sampled.read_condition()
        with patch.object(sampled, "execute", side_effect=AssertionError("no native execution")), \
                patch.object(sampled, "worker", side_effect=AssertionError("no native worker")), \
                patch.object(sampled, "_bound_context", side_effect=AssertionError("no hosted context")):
            value = sampled.plan()
        self.assertIs(sampled.NATIVE_SAMPLED_ENABLED, False)
        self.assertIs(condition["execution_enabled"], False)
        self.assertIsNone(condition["received_sampled_activation"])
        self.assertFalse(value["execution_enabled"] or value["activation_received"])
        self.assertTrue(value["load_readiness_received"])
        path = sampled.ROOT / "conductor/tracks/qualification-system_20261229/evidence/native-sampled-activation-20261229/activation.json"
        raw = path.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), "c10821706c109204f1fd1ff0b2dbfd983e0305761d751f4233f76147bd9c8184")
        historical = json.loads(raw)
        self.assertEqual(historical["reviewed_disabled_source"]["revision"], "26c4a6df3feaadc7ccd5bdd2e6b7445e8feb875e")
        self.assertEqual(historical["reviewed_disabled_source"]["tree"], "08aba82599c72287ed1af7f3616b103f70fc3b5d")
        # The new shared scorer deliberately changes the current source plan.
        # The earlier received activation is retained byte-for-byte; it cannot
        # authorize this newly bound condition.
        self.assertEqual(historical["preserved_condition_sha256"],
                         "3e63bbe420b8e74b3e8d8962b74d3019e62645ecab25a58d1a5accb235b873fc")
        self.assertEqual(condition["sampled_source_plan_sha256"],
                         "ad367705469e8712cd3cc05110310e39f465a2351249b7370acec4b2e42b2342")
        self.assertNotEqual(sampled.preserved_condition_sha256(condition), historical["preserved_condition_sha256"])
        self.assertEqual(value["source_contract"]["planned_arm_slots"], 256)
        self.assertFalse(value["native_qualification"] or value["direct_verifier_branch_observed"])
        self.assertEqual(value["admission"], "none")
        self.assertEqual(value["observations"], [])

    def test_workflow_native_job_requires_manual_received_gate_and_bounded_public_route(self):
        text = (sampled.ROOT / sampled.WORKFLOW_PATH).read_text()
        native_job = text.split("  bounded-native-sampled:\n", 1)[1]
        for required in ("needs.offline-guards.outputs.execution_enabled == 'true'", "github.event_name == 'workflow_dispatch'",
                         "inputs.execute_native_sampled == true", "github.event.repository.visibility == 'public'",
                         "github.repository == 'edithatogo/models_lang'", "github.ref == 'refs/heads/main'",
                         "github.run_attempt == '1'", "timeout-minutes: 360", "timeout-minutes: 350", "timeout-minutes: 5"):
            self.assertIn(required, native_job)
        self.assertEqual(text.count("runs-on: ubuntu-24.04"), 2)
        self.assertIn("default: false", text)
        self.assertIn("all(value[name] is True for name in names)", text)
        self.assertIn("'activation_received', 'load_readiness_received'", text)
        self.assertEqual(text.count("actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1"), 2)
        self.assertEqual(text.count("persist-credentials: false"), 2)
        self.assertNotIn("actions/upload-artifact", text)
        self.assertNotIn("actions/cache", text)


if __name__ == "__main__":
    unittest.main()
