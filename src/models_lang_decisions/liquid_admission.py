"""Declarations for one frozen Liquid CPU canary, not resource attestation.

The launcher verifies mounted bytes, process identity, tokenization and kernel
controls before supplying this receipt. This module only validates the supplied
declarations. A successful check does not dispatch work or qualify the model.
"""
from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from typing import cast

from .contract import (
    IDENTITY_FIELDS, OPTIONAL_IDENTITY_FIELDS, as_object, canonical_bytes,
    request_bytes, require, validate_bundle,
)

SCHEMA_VERSION = 3
CONDITION = "liquid_d1_q4_cpu_v1"
GIB = 1024 ** 3
MODEL = "LiquidAI/d1-2B-GGUF"
REVISION = "4a181094d1b6addfaa3a0956f78e7ab2aa406a0c"
ALIAS = "liquid-d1-q4-research"
SEMANTICS = "liquid_lfm3_median"
ENDPOINT = "http://127.0.0.1:8091/v1/systemone"
PROTOCOL_SHA256 = "a5abe851e456c712f3123d32b475fa17389005913cab11d1f8881f1b9cad6794"
FIXTURE_SHA256 = "5273793d7c08cca251b73204136ed52c60bcb29633d278eaeac7daaa18a0aca0"
FROZEN_BUNDLE_SHA256 = "b3d8ba8beb04b36816e28149db73547d7e2c310d4d91ebae2a66c45a423412c4"
RUNTIME_REFERENCE_SHA256 = "2cb90b1a03c9d644dbc82e3503816fb9c5a611d0e965f2f5c77686a72a080fa2"
RUNTIME_REVISION = "8642541b255bfb5dc39cd351a178be09013a55d6"
TEMPLATE_SHA256 = "ee5fc62461a9bbbcb8389c57f4cd2cd694ccb0dec19521576bd1419049490d8b"
MODEL_ASSET: dict[str, object] = {
    "filename": "d1-2B-Q4_0.gguf", "bytes": 1049617728,
    "sha256": "ba3f4f437746636dfd51e3b68d5a7858b56de44b54299a189f91c246db0a08ea",
}
RUNTIME_ASSET: dict[str, object] = {
    "filename": "llama-b11960-bin-ubuntu-x64.tar.gz", "bytes": 22686210,
    "sha256": "31cc3a6bc638ac6c48dc4b1b74888f1eaadf3d14227c1e5f67daf9a49541d97a",
}
BUDGETS: dict[str, object] = {
    "max_request_bytes": 65536, "max_response_bytes": 1048576,
    "max_complete_input_tokens": 8192, "max_questions_per_request": 14,
    "max_requests": 8, "max_answers": 100, "max_elapsed_seconds": 480,
    "per_request_seconds": 60, "load_seconds": 120, "cleanup_seconds": 20,
    "worker_seconds": 660, "cpu_threads": 3, "resident_limit_bytes": 6 * GIB,
    "gpu_layers": 0,
}
# Separate frozen D03 workload; only the population bounds differ.
D03_CONDITION = "liquid_d1_q4_cpu_d03_v1"
D03_PROTOCOL_ID = "d03-liquid-native-collection-preflight-v1"
D03_PROTOCOL_SHA256 = "6cf70d8149e203c837ac30aef1c4323e84a592e50abe11d8c4ce660890f210e5"
D03_FIXTURE_SHA256 = "8c8f94a797e88daa6e5442ea26b88ff1cca1c4744c30b34449a5dde94af7c1c2"
D03_FROZEN_BUNDLE_SHA256 = "ece5c668aea37b0d9547dce6a14a9251292dac002f567b4ae896d9e0d9d1f99b"
D03_BUDGETS: dict[str, object] = {**BUDGETS, "max_requests": 10, "max_answers": 111}
D03_INPUT_REFERENCE: dict[str, object] = {
    "consumer_revision": "f295b29315cc1763f73ed2d7b05212f6ed9cc52d",
    "consumer_tree": "c2d14012c43e011ab0019106e34a53124f8a9396",
    "original_archive_sha256": "a4cc3af4f182f4f903e9d50fb96c36e6472fb73848b7d61e47f301f8847f8c73",
    "collection_sha256": "d88f232170440f806bc0b6c00912aba92a6a6ae61a450ccd580d35c776856d6f",
    "bundle_file_sha256": "7e573e3fd0bc7152b6b7533cadbad60b4d0eaa3b6ff4f8dc80d82712e122fc5f",
}
# The executable is separately verified against its archive member and /proc.
# These arguments run from the directory containing the verified model asset.
SERVER_ARGUMENTS = (
    "--model", "d1-2B-Q4_0.gguf", "--alias", ALIAS,
    "--host", "127.0.0.1", "--port", "8091", "--ctx-size", "8192",
    "--batch-size", "8192", "--ubatch-size", "8192", "--parallel", "1",
    "--threads", "3", "--threads-batch", "3", "--device", "none",
    # b11960 selects ordinary allocated loading through --load-mode none.
    "--gpu-layers", "0", "--no-warmup", "--no-context-shift", "--load-mode", "none",
    "--threads-http", "1", "--cache-ram", "0", "--no-cache-prompt",
    "--no-mmproj", "--offline", "--no-ui", "--timeout", "60",
)
SERVER_ARGUMENTS_SHA256 = hashlib.sha256(
    request_bytes({"argv": list(SERVER_ARGUMENTS)}),
).hexdigest()


def _integer(value: object, reason: str) -> int:
    require(type(value) is int, reason)
    return cast(int, value)


def _digest(value: object, reason: str, length: int = 64) -> str:
    require(isinstance(value, str)
            and re.fullmatch(r"[0-9a-f]{" + str(length) + "}", value) is not None, reason)
    return cast(str, value)


def _fixed_fields(
    value: Mapping[str, object], expected: Mapping[str, object], reason: str,
) -> None:
    for key, item in expected.items():
        require(type(value.get(key)) is type(item) and value[key] == item, reason)


def _assets(value: object) -> None:
    assets = as_object(value, "liquid_assets")
    require(assets.get("identity_kind") == "verified_mounted_assets", "liquid_asset_identity")
    for key, expected in (("model", MODEL_ASSET), ("runtime_archive", RUNTIME_ASSET)):
        asset = as_object(assets.get(key), "liquid_asset_missing")
        _fixed_fields(asset, {**expected, "verified": True}, "liquid_asset_bytes")
    binary = as_object(assets.get("runtime_binary"), "liquid_binary_missing")
    require(_integer(binary.get("bytes"), "liquid_binary_size") > 0, "liquid_binary_size")
    _digest(binary.get("sha256"), "liquid_binary_digest")
    _fixed_fields(binary, {"archive_member_verified": True, "process_executable_verified": True},
                  "liquid_binary_identity")
    dependencies = as_object(assets.get("runtime_dependencies"), "liquid_dependencies")
    _digest(dependencies.get("manifest_sha256"), "liquid_dependencies_digest")
    require(dependencies.get("archive_members_verified") is True, "liquid_dependencies_identity")


def _runtime(value: object) -> dict[str, object]:
    runtime = as_object(value, "liquid_runtime")
    _fixed_fields(runtime, {
        "engine": "llama.cpp", "release": "b11960", "source_revision": RUNTIME_REVISION,
        "platform": "linux-x86_64", "quantization": "Q4_0",
        "reference_sha256": RUNTIME_REFERENCE_SHA256,
        "tokenizer_model_sha256": MODEL_ASSET["sha256"],
        "actual_tokenizer_verified": True, "actual_template_verified": True,
        "private_weight_loading": True,
        "named_template_sha256": TEMPLATE_SHA256,
    }, "liquid_runtime_identity")
    require(type(runtime.get("argv")) is list
            and runtime["argv"] == list(SERVER_ARGUMENTS), "liquid_server_arguments")
    require(runtime.get("argv_sha256") == SERVER_ARGUMENTS_SHA256, "liquid_arguments_digest")
    _digest(runtime.get("named_template_sha256"), "liquid_template_digest")
    return runtime


def _tokenization(
    value: object, bundle: Mapping[str, object], runtime: Mapping[str, object],
    *, request_count: int = 8, answer_total: int = 100,
) -> None:
    proof = as_object(value, "liquid_tokenization")
    _fixed_fields(proof, {
        "evidence_kind": "liquid_complete_input_tokens",
        "runtime_source_revision": RUNTIME_REVISION,
        "model_sha256": MODEL_ASSET["sha256"],
        "named_template_sha256": runtime["named_template_sha256"],
        "add_special": False, "parse_special": True,
        "actual_tokenizer_verified": True, "actual_template_verified": True,
        "inference_performed": False,
    }, "liquid_tokenizer_identity")
    _digest(proof.get("renderer_source_sha256"), "liquid_renderer_digest")
    labels = as_object(proof.get("label_token_ids"), "liquid_label_tokens")
    require(set(labels) == set("ABCDEFGHI"), "liquid_label_tokens")
    label_ids = [_integer(labels[name], "liquid_label_token_id") for name in "ABCDEFGHI"]
    require(all(0 <= value < 2 ** 31 for value in label_ids)
            and len(set(label_ids)) == 9, "liquid_label_token_id")
    require(type(proof.get("records")) is list, "liquid_token_records")
    records = cast(list[object], proof["records"])
    requests = cast(list[object], bundle["requests"])
    require(len(records) == len(requests) == request_count, "liquid_token_denominator")
    seen_requests: dict[str, bytes] = {}
    answer_count = 0
    for supplied, source in zip(records, requests, strict=True):
        record, request = as_object(supplied), as_object(source)
        _fixed_fields(record, {"case_id": request["case_id"],
                               "request_sha256": request["request_sha256"]}, "liquid_token_request")
        require(type(record.get("questions")) is list, "liquid_token_questions")
        questions = cast(list[object], record["questions"])
        names = list(as_object(as_object(request["request"])["questions"]))
        require(len(questions) == len(names), "liquid_token_question_denominator")
        total = 0
        checked_questions: list[object] = []
        for supplied_question, name in zip(questions, names, strict=True):
            question = as_object(supplied_question, "liquid_token_question")
            require(question.get("name") == name, "liquid_token_question_order")
            prompt = _digest(question.get("prompt_sha256"), "liquid_prompt_digest")
            tokens = _digest(question.get("token_vector_sha256"), "liquid_token_vector_digest")
            count = _integer(question.get("token_count"), "liquid_token_count")
            require(0 < count <= 8192, "liquid_question_token_budget")
            total += count
            checked_questions.append({"name": name, "prompt_sha256": prompt,
                                      "token_vector_sha256": tokens, "token_count": count})
        require(_integer(record.get("complete_input_tokens"), "liquid_complete_token_count") == total,
                "liquid_complete_token_count")
        require(total <= 8192, "liquid_complete_token_budget")
        request_digest = cast(str, request["request_sha256"])
        token_bytes = canonical_bytes({"questions": checked_questions, "complete_input_tokens": total})
        require(request_digest not in seen_requests or seen_requests[request_digest] == token_bytes,
                "liquid_repeated_tokenization")
        seen_requests[request_digest] = token_bytes
        answer_count += len(questions)
    require(answer_count == answer_total, "liquid_token_answer_denominator")


def validate_liquid_cpu_ready(
    bundle: Mapping[str, object], admission: Mapping[str, object],
) -> dict[str, object]:
    """Validate declarations for the historical condition only."""
    return _validate_liquid_ready(bundle, admission, d03=False)


def validate_liquid_d03_cpu_ready(
    bundle: Mapping[str, object], admission: Mapping[str, object],
) -> dict[str, object]:
    """Validate the distinct D03 condition; never attest execution."""
    return _validate_liquid_ready(bundle, admission, d03=True)


def _validate_liquid_ready(
    bundle: Mapping[str, object], admission: Mapping[str, object], *, d03: bool,
) -> dict[str, object]:
    frozen = validate_bundle(bundle)
    condition = D03_CONDITION if d03 else CONDITION
    bundle_sha = D03_FROZEN_BUNDLE_SHA256 if d03 else FROZEN_BUNDLE_SHA256
    expected_budgets = D03_BUDGETS if d03 else BUDGETS
    result = dict(admission)
    _fixed_fields(result, {
        "schema_version": SCHEMA_VERSION, "execution_condition": condition,
        "purpose": "synthetic_native_canary", "qualification_status": "unqualified",
        "licence_disposition": "synthetic_research_permitted", "paid_fallback": False,
        "run_attempt": 1, "trigger": "workflow_dispatch", "runtime_ready": True,
        "bundle_sha256": bundle_sha,
    }, "liquid_admission_condition")
    _fixed_fields(frozen, {
        "schema_version": 2,
        "protocol_id": D03_PROTOCOL_ID if d03 else "liquid-issue-triage-functional-v1",
        "protocol_sha256": D03_PROTOCOL_SHA256 if d03 else PROTOCOL_SHA256,
        "fixture_sha256": D03_FIXTURE_SHA256 if d03 else FIXTURE_SHA256,
        "candidate_id": MODEL, "checkpoint_revision": REVISION, "data_class": "synthetic",
        "model_alias": ALIAS, "score_semantics": SEMANTICS,
    }, "liquid_frozen_identity")
    for key in (*IDENTITY_FIELDS, *OPTIONAL_IDENTITY_FIELDS):
        require(result.get(key) == frozen[key], "liquid_admission_identity")
    require(hashlib.sha256(request_bytes(frozen)).hexdigest() == bundle_sha,
            "liquid_frozen_bundle")
    budgets = as_object(result.get("budgets"), "liquid_budgets")
    require(set(budgets) == set(expected_budgets), "liquid_budgets")
    _fixed_fields(budgets, expected_budgets, "liquid_budgets")
    if d03:
        inputs = as_object(result.get("d03_inputs"), "d03_input_reference")
        require(set(inputs) == set(D03_INPUT_REFERENCE) | {"preflight_sha256", "manifest_sha256"},
                "d03_input_reference")
        _fixed_fields(inputs, D03_INPUT_REFERENCE, "d03_input_reference")
        _digest(inputs["preflight_sha256"], "d03_preflight_digest")
        _digest(inputs["manifest_sha256"], "d03_manifest_digest")
    context = as_object(result.get("runner_context"), "liquid_runner_context")
    _fixed_fields(context, {
        "route": "github_standard_public", "repository": "edithatogo/models_lang",
        "repository_visibility": "public", "runner_environment": "github-hosted",
        "runner_label": "ubuntu-24.04", "maximum_spend_usd": 0, "ref": "refs/heads/main",
    }, "liquid_public_runner")
    source = _digest(context.get("reviewed_source_sha"), "liquid_reviewed_source", 40)
    require(context.get("checked_out_source_sha") == source, "liquid_checked_out_source")
    run_id = context.get("run_id")
    require(isinstance(run_id, str) and re.fullmatch(r"[1-9][0-9]{0,31}", run_id) is not None,
            "liquid_run_identity")
    hardware = as_object(result.get("hardware"), "liquid_hardware")
    _fixed_fields(hardware, {"architecture": "x86_64", "cuda_available": False,
                             "gpu_memory_bytes": 0}, "liquid_cpu_hardware")
    require(_integer(hardware.get("effective_available_memory_bytes"), "liquid_memory_unknown") >= 8 * GIB,
            "liquid_memory_headroom")
    require(_integer(hardware.get("disk_free_bytes"), "liquid_disk_unknown") >= 4 * GIB,
            "liquid_disk_headroom")
    _assets(result.get("verified_assets"))
    runtime = _runtime(result.get("runtime"))
    memory = as_object(result.get("memory_enforcement"), "liquid_memory_enforcement")
    _fixed_fields(memory, {
        "controller": "cgroup_v2", "accounting": "cgroup_v2_memory_current_including_cache",
        "active": True, "memory_max_bytes": 6 * GIB, "memory_swap_max_bytes": 0,
        "all_processes_contained": True, "limits_read_back_verified": True,
    }, "liquid_kernel_memory_limit")
    supervision = as_object(result.get("supervision"), "liquid_supervision")
    _fixed_fields(supervision, {
        "external_supervisor": True, "absolute_deadlines": True,
        "owned_process_group": True, "cleanup_reserved": True,
    }, "liquid_external_supervision")
    _tokenization(result.get("tokenization"), frozen, runtime,
                  request_count=10 if d03 else 8, answer_total=111 if d03 else 100)
    return result
