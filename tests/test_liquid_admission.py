"""Fictional readiness declarations exercise admission; no runtime is started."""
import copy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from models_lang_decisions.contract import (
    IDENTITY_FIELDS, OPTIONAL_IDENTITY_FIELDS, ContractError, digest_request, request_bytes,
)
from models_lang_decisions import liquid_admission as admission
from models_lang_decisions.runner import main, run_bundle, validate_admission
from training.decision_models.liquid_issue_canary import build_bundle
from training.tests.test_liquid_issue_canary import fictional_responses


def fictional_admission(bundle):
    """Invented receipts for schema tests, never proof that assets were loaded."""
    records = []
    for row in bundle["requests"]:
        questions = [
            {"name": name,
             "prompt_sha256": hashlib.sha256((row["request_sha256"] + name).encode()).hexdigest(),
             "token_vector_sha256": hashlib.sha256(("tokens:" + row["request_sha256"] + name).encode()).hexdigest(),
             "token_count": 12}
            for name in row["request"]["questions"]
        ]
        records.append({
            "case_id": row["case_id"], "request_sha256": row["request_sha256"],
            "questions": questions, "complete_input_tokens": len(questions) * 12,
        })
    return {
        "schema_version": 3, "execution_condition": admission.CONDITION,
        "purpose": "synthetic_native_canary",
        **{key: bundle[key] for key in (*IDENTITY_FIELDS, *OPTIONAL_IDENTITY_FIELDS)},
        "bundle_sha256": admission.FROZEN_BUNDLE_SHA256,
        "licence_disposition": "synthetic_research_permitted", "qualification_status": "unqualified",
        "paid_fallback": False, "runtime_ready": True, "run_attempt": 1, "trigger": "workflow_dispatch",
        "budgets": dict(admission.BUDGETS),
        "runner_context": {
            "route": "github_standard_public", "repository": "edithatogo/models_lang",
            "repository_visibility": "public", "runner_environment": "github-hosted",
            "runner_label": "ubuntu-24.04", "maximum_spend_usd": 0,
            "ref": "refs/heads/main", "run_id": "12345",
            "reviewed_source_sha": "a" * 40, "checked_out_source_sha": "a" * 40,
        },
        "hardware": {"architecture": "x86_64", "cuda_available": False, "gpu_memory_bytes": 0,
                     "effective_available_memory_bytes": 8 * admission.GIB,
                     "disk_free_bytes": 4 * admission.GIB},
        "verified_assets": {
            "identity_kind": "verified_mounted_assets",
            "model": {**admission.MODEL_ASSET, "verified": True},
            "runtime_archive": {**admission.RUNTIME_ASSET, "verified": True},
            "runtime_binary": {"bytes": 1000, "sha256": "b" * 64,
                               "archive_member_verified": True, "process_executable_verified": True},
            "runtime_dependencies": {"manifest_sha256": "c" * 64, "archive_members_verified": True},
        },
        "runtime": {
            "engine": "llama.cpp", "release": "b11960", "source_revision": admission.RUNTIME_REVISION,
            "platform": "linux-x86_64", "quantization": "Q4_0",
            "reference_sha256": admission.RUNTIME_REFERENCE_SHA256,
            "argv": list(admission.SERVER_ARGUMENTS), "argv_sha256": admission.SERVER_ARGUMENTS_SHA256,
            "tokenizer_model_sha256": admission.MODEL_ASSET["sha256"],
            "named_template_sha256": admission.TEMPLATE_SHA256, "actual_tokenizer_verified": True,
            "actual_template_verified": True, "private_weight_loading": True,
        },
        "memory_enforcement": {
            "controller": "cgroup_v2", "accounting": "cgroup_v2_memory_current_including_cache",
            "active": True, "memory_max_bytes": 6 * admission.GIB, "memory_swap_max_bytes": 0,
            "all_processes_contained": True, "limits_read_back_verified": True,
        },
        "supervision": {"external_supervisor": True, "absolute_deadlines": True,
                        "owned_process_group": True, "cleanup_reserved": True},
        "tokenization": {
            "evidence_kind": "liquid_complete_input_tokens", "runtime_source_revision": admission.RUNTIME_REVISION,
            "model_sha256": admission.MODEL_ASSET["sha256"], "named_template_sha256": admission.TEMPLATE_SHA256,
            "renderer_source_sha256": "e" * 64, "add_special": False, "parse_special": True,
            "actual_tokenizer_verified": True, "actual_template_verified": True,
            "inference_performed": False, "label_token_ids": {name: index for index, name in enumerate("ABCDEFGHI")},
            "records": records,
        },
    }


class LiquidAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.bundle = build_bundle()
        self.receipt = fictional_admission(self.bundle)

    def reject(self, receipt=None, bundle=None, reason=None):
        invoke = Mock()
        with self.assertRaisesRegex(ContractError, reason or ".+"):
            run_bundle(self.bundle if bundle is None else bundle, invoke, execution_mode="live",
                       admission=self.receipt if receipt is None else receipt, max_elapsed_seconds=480)
        invoke.assert_not_called()

    def test_exact_frozen_bundle_and_explicit_condition_are_accepted_without_mutation(self):
        original = copy.deepcopy(self.receipt)
        self.assertEqual(hashlib.sha256(request_bytes(self.bundle)).hexdigest(), admission.FROZEN_BUNDLE_SHA256)
        self.assertEqual(validate_admission(self.bundle, self.receipt), original)
        self.assertEqual(self.receipt, original)
        self.assertEqual(self.receipt["qualification_status"], "unqualified")

    def test_only_explicit_schema_three_condition_reaches_liquid_live_admission(self):
        for changes in ({"schema_version": 1}, {"schema_version": 2}, {"schema_version": True},
                        {"execution_condition": "nemotron_bf16_cpu_offload_v1"},
                        {"execution_condition": "other_liquid_condition"}, {"runtime_ready": False}):
            with self.subTest(changes=changes):
                self.reject({**self.receipt, **changes})
        self.reject({})

    def test_frozen_model_profile_protocol_and_fixture_are_individually_bound(self):
        for key, value in (("model_alias", "other"), ("score_semantics", "expectation"),
                           ("candidate_id", "LiquidAI/d1-2B"), ("checkpoint_revision", "0" * 40),
                           ("protocol_sha256", "0" * 64), ("fixture_sha256", "0" * 64),
                           ("bundle_sha256", "0" * 64), ("qualification_status", "qualified")):
            with self.subTest(key=key):
                self.reject({**self.receipt, key: value})

    def test_changed_questions_cannot_borrow_a_known_fixture_hash(self):
        changed = copy.deepcopy(self.bundle)
        row = changed["requests"][0]
        row["request"]["questions"]["category"]["instructions"] += " Changed."
        row["request_sha256"] = digest_request(row["request"])
        self.reject(bundle=changed, reason="liquid_frozen_bundle")
        changed = copy.deepcopy(self.bundle)
        changed["requests"][0], changed["requests"][1] = changed["requests"][1], changed["requests"][0]
        self.reject(bundle=changed, reason="liquid_frozen_bundle")

    def test_every_declared_budget_is_exact_and_strictly_typed(self):
        for key, value in self.receipt["budgets"].items():
            for alternative in (value + 1, float(value), True):
                changed = copy.deepcopy(self.receipt)
                changed["budgets"][key] = alternative
                with self.subTest(key=key, alternative=alternative):
                    self.reject(changed, reason="liquid_budgets")
        changed = copy.deepcopy(self.receipt)
        changed["budgets"]["unreviewed_extra_budget"] = 1
        self.reject(changed, reason="liquid_budgets")

    def test_public_manual_main_source_and_zero_spend_are_required(self):
        variants = {
            "repository": "other/models_lang", "repository_visibility": "private",
            "runner_environment": "self-hosted", "runner_label": "ubuntu-latest",
            "route": "paid_gpu", "maximum_spend_usd": False, "ref": "refs/heads/feature",
            "reviewed_source_sha": "main", "checked_out_source_sha": "b" * 40,
            "run_id": "1" * 5000,
        }
        for key, value in variants.items():
            changed = copy.deepcopy(self.receipt)
            changed["runner_context"][key] = value
            with self.subTest(key=key):
                self.reject(changed)
        for key, value in (("run_attempt", 2), ("run_attempt", True), ("trigger", "schedule"),
                           ("paid_fallback", True), ("licence_disposition", "unknown")):
            with self.subTest(key=key):
                self.reject({**self.receipt, key: value})

    def test_controller_aware_headroom_and_cpu_only_hardware_are_required(self):
        for key, value in (("architecture", "aarch64"), ("cuda_available", True),
                           ("gpu_memory_bytes", 1), ("effective_available_memory_bytes", None),
                           ("effective_available_memory_bytes", 8 * admission.GIB - 1),
                           ("disk_free_bytes", 4 * admission.GIB - 1)):
            changed = copy.deepcopy(self.receipt)
            changed["hardware"][key] = value
            with self.subTest(key=key):
                self.reject(changed)

    def test_asset_archive_binary_and_dependency_evidence_must_all_be_present(self):
        for section, field, value in (
            ("model", "sha256", "0" * 64), ("model", "bytes", 1), ("model", "verified", False),
            ("runtime_archive", "sha256", "0" * 64), ("runtime_archive", "verified", False),
            ("runtime_binary", "archive_member_verified", False),
            ("runtime_binary", "process_executable_verified", False), ("runtime_binary", "bytes", True),
            ("runtime_dependencies", "manifest_sha256", None),
            ("runtime_dependencies", "archive_members_verified", False),
        ):
            changed = copy.deepcopy(self.receipt)
            changed["verified_assets"][section][field] = value
            with self.subTest(section=section, field=field):
                self.reject(changed)

    def test_fixed_runtime_configuration_and_actual_tokenizer_template_are_required(self):
        for key, value in (("source_revision", "0" * 40), ("reference_sha256", "0" * 64),
                           ("actual_tokenizer_verified", False), ("actual_template_verified", False),
                           ("private_weight_loading", False), ("argv_sha256", "0" * 64),
                           ("tokenizer_model_sha256", "0" * 64), ("named_template_sha256", None)):
            changed = copy.deepcopy(self.receipt)
            changed["runtime"][key] = value
            with self.subTest(key=key):
                self.reject(changed)
        changed = copy.deepcopy(self.receipt)
        changed["runtime"]["argv"].remove("--no-warmup")
        changed["runtime"]["argv_sha256"] = hashlib.sha256(
            request_bytes({"argv": changed["runtime"]["argv"]})).hexdigest()
        self.reject(changed, reason="liquid_server_arguments")

    def test_private_loading_uses_the_pinned_runtime_option_without_mmap_fallback(self):
        argv = self.receipt["runtime"]["argv"]
        index = argv.index("--load-mode")
        self.assertEqual(argv[index + 1], "none")
        self.assertNotIn("--no-mmap", argv)
        for replacement in (("--no-mmap",), ("--load-mode", "auto"), ("--load-mode", "mmap")):
            changed = copy.deepcopy(self.receipt)
            changed["runtime"]["argv"][index:index + 2] = replacement
            changed["runtime"]["argv_sha256"] = hashlib.sha256(
                request_bytes({"argv": changed["runtime"]["argv"]})).hexdigest()
            with self.subTest(replacement=replacement):
                self.reject(changed, reason="liquid_server_arguments")

    def test_kernel_limit_and_external_supervision_cannot_be_replaced_by_sampled_rss(self):
        for group in ("memory_enforcement", "supervision"):
            for key, original in self.receipt[group].items():
                changed = copy.deepcopy(self.receipt)
                changed[group][key] = False if original is True else "unverified"
                with self.subTest(group=group, key=key):
                    self.reject(changed)

    def test_complete_tokenization_requires_every_planned_request_and_question_in_order(self):
        for field in ("records",):
            changed = copy.deepcopy(self.receipt)
            changed["tokenization"][field].pop()
            self.reject(changed, reason="liquid_token_denominator")
        changed = copy.deepcopy(self.receipt)
        changed["tokenization"]["records"][0]["questions"].pop()
        self.reject(changed, reason="liquid_token_question_denominator")
        changed = copy.deepcopy(self.receipt)
        questions = changed["tokenization"]["records"][0]["questions"]
        questions[0], questions[1] = questions[1], questions[0]
        self.reject(changed, reason="liquid_token_question_order")
        changed = copy.deepcopy(self.receipt)
        changed["tokenization"]["records"][0]["request_sha256"] = "0" * 64
        self.reject(changed, reason="liquid_token_request")

    def test_token_counts_include_all_questions_and_reject_incomplete_or_noninteger_totals(self):
        for count, expected in ((0, "liquid_question_token_budget"), (True, "liquid_token_count"),
                                (8193, "liquid_question_token_budget"), (8192, "liquid_complete_token_budget")):
            changed = copy.deepcopy(self.receipt)
            row = changed["tokenization"]["records"][0]
            row["questions"][0]["token_count"] = count
            row["complete_input_tokens"] = count + 12 * (len(row["questions"]) - 1)
            with self.subTest(count=count):
                self.reject(changed, reason=expected)
        changed = copy.deepcopy(self.receipt)
        changed["tokenization"]["records"][0]["complete_input_tokens"] = 12
        self.reject(changed, reason="liquid_complete_token_count")
        changed = copy.deepcopy(self.receipt)
        changed["tokenization"]["records"][-1]["questions"][0]["prompt_sha256"] = "0" * 64
        self.reject(changed, reason="liquid_repeated_tokenization")

    def test_wrong_template_tokenizer_flags_or_label_tokens_are_rejected(self):
        for key, value in (("add_special", True), ("parse_special", False),
                           ("model_sha256", "0" * 64), ("named_template_sha256", "0" * 64),
                           ("renderer_source_sha256", None), ("inference_performed", True),
                           ("actual_tokenizer_verified", False), ("actual_template_verified", False)):
            changed = copy.deepcopy(self.receipt)
            changed["tokenization"][key] = value
            with self.subTest(key=key):
                self.reject(changed)
        for labels in ({name: 0 for name in "ABCDEFGHI"}, {"A": 1},
                       {name: True for name in "ABCDEFGHI"}):
            changed = copy.deepcopy(self.receipt)
            changed["tokenization"]["label_token_ids"] = labels
            self.reject(changed)

    def test_live_recorder_keeps_median_profile_and_stops_after_first_invalid_response(self):
        responses = fictional_responses(self.bundle)
        first, second = [row["case_id"] for row in self.bundle["requests"][:2]]
        responses[second]["answers"]["severity"]["score"] = 1.45
        invoke = Mock(side_effect=[responses[first], responses[second]])
        result = run_bundle(self.bundle, invoke, execution_mode="live", admission=self.receipt,
                            max_elapsed_seconds=480)
        self.assertEqual(invoke.call_count, 2)
        self.assertEqual(result["schema_version"], 2)
        self.assertEqual(result["score_semantics"], "liquid_lfm3_median")
        self.assertEqual(len(result["records"]), 8)
        self.assertEqual(result["valid_responses"], 1)
        self.assertEqual(result["records"][0]["normalized"]["answers"]["severity"]["score"], 1)
        self.assertEqual(result["records"][1]["raw_response"], responses[second])
        self.assertTrue(all(row["error"] == "not_attempted_after_live_error" for row in result["records"][2:]))
        self.assertEqual(result["qualification_status"], "unqualified")

    def test_larger_recorder_budget_cannot_override_the_liquid_condition(self):
        invoke = Mock()
        with self.assertRaisesRegex(ContractError, "liquid_elapsed_budget"):
            run_bundle(self.bundle, invoke, execution_mode="live", admission=self.receipt,
                       max_elapsed_seconds=481)
        invoke.assert_not_called()

    def test_cli_rejects_changed_liquid_bounds_before_transport_or_output_reservation(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            bundle, receipt, output = root / "bundle.json", root / "admission.json", root / "output.json"
            bundle.write_bytes(request_bytes(self.bundle))
            receipt.write_text(json.dumps(self.receipt), encoding="utf-8")
            for extra in (["--timeout-seconds", "61"], ["--max-elapsed-seconds", "481"],
                          ["--endpoint", "http://127.0.0.1:8092/v1/systemone"]):
                with self.subTest(extra=extra), patch("models_lang_decisions.runner.local_transport") as transport:
                    with self.assertRaises(SystemExit) as error:
                        main(["--bundle", str(bundle), "--admission", str(receipt), "--output", str(output),
                              "--mode", "live", "--endpoint", "http://127.0.0.1:8091/v1/systemone", *extra])
                    self.assertEqual(error.exception.code, 2)
                transport.assert_not_called()
                self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
