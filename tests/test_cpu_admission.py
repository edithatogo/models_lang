"""Incomplete CPU proofs never reach the shared live callback."""
import copy
import unittest
from unittest.mock import Mock

from models_lang_decisions.contract import IDENTITY_FIELDS, ContractError
from models_lang_decisions.cpu_admission import (
    CONDITION, GIB, MODEL, REVISION, validate_cpu_preparation, validate_cpu_ready,
)
from models_lang_decisions.runner import run_bundle, validate_admission
from training.decision_models.freeze_canary import build_bundle


class CPUAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.bundle = build_bundle(MODEL)
        digest = "a" * 64
        self.admission = {
            "schema_version": 2, "execution_condition": CONDITION,
            "purpose": "synthetic_native_canary",
            **{key: self.bundle[key] for key in IDENTITY_FIELDS},
            "licence_disposition": "synthetic_research_permitted",
            "qualification_status": "unqualified", "paid_fallback": False,
            "asset_manifest_sha256": digest, "runtime_review_sha256": digest,
            "cpu_condition_sha256": digest, "runtime_lock_sha256": digest,
            "runner_context": {
                "route": "github_standard_public", "repository": "edithatogo/models_lang",
                "repository_visibility": "public", "runner_environment": "github-hosted",
                "runner_label": "ubuntu-24.04", "maximum_spend_usd": 0,
            },
            "run_attempt": 1, "trigger": "same_repo_ready_for_review",
            "proofs": {
                name: {"evidence_kind": kind, "status": "passed",
                       "receipt_sha256": digest, "source_revision": REVISION}
                for name, kind in {
                    "native_tiny": "software_cpu_offload_smoke",
                    "sharded_loader": "software_cpu_sharded_loader_smoke",
                    "resources": "public_cpu_resource_preflight",
                }.items()
            },
            "hardware": {"cuda_available": False, "gpu_memory_bytes": 0,
                         "architecture": "x86_64",
                         "effective_available_memory_bytes": 12 * GIB,
                         "disk_free_bytes": 80_000_000_000},
            "memory_budget": {"resident_limit_bytes": 6 * GIB,
                              "runtime_reserve_bytes": 2 * GIB,
                              "static_cpu_tensor_bytes": 2_147_491_840,
                              "largest_disk_block_bytes": 436_224_000,
                              "largest_shard_bytes": 4_999_819_336,
                              "loader_resident_limit_bytes": 9_294_794_824},
            "runtime_ready": False,
        }

    def ready(self):
        value = copy.deepcopy(self.admission)
        value["runtime_ready"] = True
        value["verified_loaded_identity"] = {
            "model_id": MODEL, "checkpoint_revision": REVISION,
            "identity_kind": "verified_loaded_assets",
            "publisher_model_echo_verified": False,
            "asset_manifest_sha256": value["asset_manifest_sha256"],
            "runtime_lock_sha256": value["runtime_lock_sha256"],
            "tensor_inventory_sha256": "b" * 64, "device_map_sha256": "c" * 64,
            "tensor_count": 309, "tensor_bytes": 16_979_107_840,
            "complete_key_shape_dtype_validation": True, "all_trained_tensors_bf16": True,
            "cpu_parameters_materialized": True, "only_planned_disk_parameters_meta": True,
            "embedding_device": "cpu", "head_device": "cpu",
        }
        return value

    def test_preparation_is_distinct_from_ready_live_admission(self):
        self.assertFalse(validate_cpu_preparation(self.bundle, self.admission)["runtime_ready"])
        invoke = Mock()
        with self.assertRaisesRegex(ContractError, "runtime_not_ready"):
            run_bundle(self.bundle, invoke, execution_mode="live", admission=self.admission)
        invoke.assert_not_called()

    def test_explicit_verified_cpu_ready_path_is_accepted(self):
        result = validate_admission(self.bundle, self.ready())
        self.assertFalse(result["hardware"]["cuda_available"])
        self.assertEqual(result["hardware"]["gpu_memory_bytes"], 0)

    def test_legacy_cuda_path_still_requires_real_cuda_declaration(self):
        value = self.ready()
        value["schema_version"] = 1
        with self.assertRaisesRegex(ContractError, "cuda_unavailable"):
            validate_admission(self.bundle, value)
        value["hardware"].update(cuda_available=True, gpu_memory_bytes=24 * GIB)
        self.assertEqual(validate_admission(self.bundle, value)["schema_version"], 1)

    def test_cpu_rejects_gpu_and_unknown_resource_claims(self):
        for changes in [
            {"cuda_available": True}, {"gpu_memory_bytes": 1},
            {"effective_available_memory_bytes": None},
            {"effective_available_memory_bytes": True},
            {"effective_available_memory_bytes": 8 * GIB - 1},
            {"effective_available_memory_bytes": 9 * GIB},
            {"disk_free_bytes": 49_999_999_999}, {"architecture": "aarch64"},
        ]:
            value = self.ready()
            value["hardware"].update(changes)
            with self.assertRaises(ContractError):
                validate_cpu_ready(self.bundle, value)

    def test_private_paid_self_hosted_routes_and_reruns_are_rejected(self):
        for key, value in [
            ("repository_visibility", "private"), ("runner_environment", "self-hosted"),
            ("runner_label", "ubuntu-latest"), ("maximum_spend_usd", 1),
            ("maximum_spend_usd", False), ("repository", "other/models"),
        ]:
            candidate = self.ready()
            candidate["runner_context"][key] = value
            with self.assertRaises(ContractError):
                validate_cpu_ready(self.bundle, candidate)
        for key, value in [("run_attempt", 2), ("trigger", "synchronize"),
                           ("paid_fallback", True)]:
            candidate = self.ready()
            candidate[key] = value
            with self.assertRaises(ContractError):
                validate_cpu_ready(self.bundle, candidate)

    def test_all_three_passed_proofs_are_required(self):
        for name in self.admission["proofs"]:
            for field, value in [("status", "pending"), ("source_revision", "0" * 40),
                                 ("receipt_sha256", None)]:
                candidate = self.ready()
                candidate["proofs"][name][field] = value
                with self.assertRaises(ContractError):
                    validate_cpu_ready(self.bundle, candidate)

    def test_resident_plan_leaves_explicit_runtime_reserve(self):
        value = self.ready()
        value["memory_budget"]["static_cpu_tensor_bytes"] = 6 * GIB
        with self.assertRaisesRegex(ContractError, "cpu_all_blocks_disk_map"):
            validate_cpu_ready(self.bundle, value)

    def test_loaded_identity_cannot_be_echo_or_partial_tensor_proof(self):
        for key, value in [
            ("checkpoint_revision", "0" * 40), ("identity_kind", "request_model_echo"),
            ("publisher_model_echo_verified", True), ("tensor_count", 308),
            ("tensor_bytes", 16_979_107_839), ("all_trained_tensors_bf16", False),
            ("complete_key_shape_dtype_validation", False),
            ("only_planned_disk_parameters_meta", False), ("embedding_device", "meta"),
        ]:
            candidate = self.ready()
            candidate["verified_loaded_identity"][key] = value
            with self.assertRaises(ContractError):
                validate_cpu_ready(self.bundle, candidate)


if __name__ == "__main__":
    unittest.main()
