"""Explicit admission for one reviewed synthetic CPU/offload canary condition."""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import cast

from .contract import IDENTITY_FIELDS, as_object, require, validate_bundle

MODEL = "nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16"
REVISION = "23d5cfcfa6df559b92b1d4be81c7d980055f829e"
CONDITION = "nemotron_bf16_cpu_offload_v1"
GIB = 1024 ** 3


def _integer(value: object, reason: str) -> int:
    require(type(value) is int, reason)
    return cast(int, value)


def _digest(value: object, reason: str) -> None:
    require(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None, reason)


def validate_cpu_preparation(
    bundle: Mapping[str, object], admission: Mapping[str, object],
) -> dict[str, object]:
    """Bind declared reviewed CPU proofs before trained download/load; no dispatch."""
    frozen = validate_bundle(bundle)
    result = dict(admission)
    require(type(result.get("schema_version")) is int and result["schema_version"] == 2, "cpu_admission_schema")
    require(result.get("execution_condition") == CONDITION, "cpu_condition")
    require(result.get("purpose") == "synthetic_native_canary", "cpu_purpose")
    require(frozen["data_class"] == "synthetic", "synthetic_only")
    require(frozen["candidate_id"] == MODEL and frozen["checkpoint_revision"] == REVISION, "cpu_checkpoint")
    require(len(cast(list[object], frozen["requests"])) == 4, "cpu_four_request_limit")
    for key in IDENTITY_FIELDS:
        require(result.get(key) == frozen[key], "cpu_admission_identity")
    require(result.get("licence_disposition") == "synthetic_research_permitted", "licence_disposition")
    require(result.get("qualification_status") == "unqualified", "cpu_qualification")
    for key in ("asset_manifest_sha256", "runtime_review_sha256", "cpu_condition_sha256", "runtime_lock_sha256"):
        _digest(result.get(key), key)
    context = as_object(result.get("runner_context"), "cpu_runner_context")
    for key, value in {
        "route": "github_standard_public", "repository": "edithatogo/models_lang",
        "repository_visibility": "public", "runner_environment": "github-hosted",
        "runner_label": "ubuntu-24.04",
    }.items():
        require(context.get(key) == value, "cpu_public_runner")
    require(_integer(context.get("maximum_spend_usd"), "cpu_spend") == 0, "cpu_spend")
    require(_integer(result.get("run_attempt"), "cpu_run_attempt") == 1, "cpu_no_rerun")
    require(result.get("trigger") in ("same_repo_ready_for_review", "workflow_dispatch"), "cpu_reviewed_trigger")
    require(result.get("paid_fallback") is False, "cpu_paid_fallback")
    proofs = as_object(result.get("proofs"), "cpu_proofs")
    for name, kind in {
        "native_tiny": "software_cpu_offload_smoke",
        "sharded_loader": "software_cpu_sharded_loader_smoke",
        "resources": "public_cpu_resource_preflight",
    }.items():
        proof = as_object(proofs.get(name), "cpu_proof_missing")
        require(proof.get("evidence_kind") == kind and proof.get("status") == "passed", "cpu_proof_unpassed")
        _digest(proof.get("receipt_sha256"), "cpu_proof_digest")
        require(proof.get("source_revision") == REVISION, "cpu_proof_source")
    hardware = as_object(result.get("hardware"), "cpu_hardware")
    require(hardware.get("cuda_available") is False, "cpu_cuda_claim")
    require(_integer(hardware.get("gpu_memory_bytes"), "cpu_gpu_memory") == 0, "cpu_gpu_memory")
    require(hardware.get("architecture") == "x86_64", "cpu_architecture")
    require(_integer(hardware.get("effective_available_memory_bytes"), "cpu_memory_unknown") >= 8 * GIB, "cpu_memory_headroom")
    require(_integer(hardware.get("disk_free_bytes"), "cpu_disk_unknown") >= 50_000_000_000, "cpu_disk_headroom")
    budget = as_object(result.get("memory_budget"), "cpu_memory_budget")
    limit = _integer(budget.get("resident_limit_bytes"), "cpu_resident_limit")
    reserve = _integer(budget.get("runtime_reserve_bytes"), "cpu_runtime_reserve")
    resident = _integer(budget.get("static_cpu_tensor_bytes"), "cpu_static_tensor_bytes")
    active = _integer(budget.get("largest_disk_block_bytes"), "cpu_active_block_bytes")
    require(limit == 6 * GIB and reserve == 2 * GIB, "cpu_reviewed_memory_budget")
    require(resident == 2_147_491_840 and active == 436_224_000, "cpu_all_blocks_disk_map")
    require(resident + active + reserve <= limit, "cpu_tensor_budget")
    shard = _integer(budget.get("largest_shard_bytes"), "cpu_largest_shard")
    loader = _integer(budget.get("loader_resident_limit_bytes"), "cpu_loader_limit")
    require(shard == 4_999_819_336 and loader == shard + resident + reserve, "cpu_loader_budget")
    require(_integer(hardware.get("effective_available_memory_bytes"), "cpu_memory_unknown") >= loader + 2 * GIB, "cpu_loader_headroom")
    return result


def validate_cpu_ready(
    bundle: Mapping[str, object], admission: Mapping[str, object],
) -> dict[str, object]:
    """Require verified-load declarations before the shared live recorder starts."""
    result = validate_cpu_preparation(bundle, admission)
    require(result.get("runtime_ready") is True, "runtime_not_ready")
    loaded = as_object(result.get("verified_loaded_identity"), "cpu_loaded_identity")
    require(loaded.get("model_id") == MODEL and loaded.get("checkpoint_revision") == REVISION, "cpu_loaded_checkpoint")
    require(loaded.get("identity_kind") == "verified_loaded_assets", "cpu_identity_kind")
    require(loaded.get("publisher_model_echo_verified") is False, "cpu_publisher_echo_claim")
    require(loaded.get("asset_manifest_sha256") == result["asset_manifest_sha256"], "cpu_loaded_asset_binding")
    require(loaded.get("runtime_lock_sha256") == result["runtime_lock_sha256"], "cpu_loaded_runtime_binding")
    for key in ("tensor_inventory_sha256", "device_map_sha256"):
        _digest(loaded.get(key), key)
    require(_integer(loaded.get("tensor_count"), "cpu_tensor_count") == 309, "cpu_tensor_count")
    require(_integer(loaded.get("tensor_bytes"), "cpu_tensor_bytes") == 16_979_107_840, "cpu_tensor_bytes")
    require(loaded.get("complete_key_shape_dtype_validation") is True, "cpu_tensor_validation")
    require(loaded.get("all_trained_tensors_bf16") is True, "cpu_tensor_precision")
    require(loaded.get("cpu_parameters_materialized") is True, "cpu_parameters_meta")
    require(loaded.get("only_planned_disk_parameters_meta") is True, "cpu_unplanned_meta")
    require(loaded.get("embedding_device") == "cpu" and loaded.get("head_device") == "cpu", "cpu_embedding_head")
    return result
