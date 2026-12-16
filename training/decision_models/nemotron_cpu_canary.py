#!/usr/bin/env python3
"""Separately reviewed, zero-budget CPU canary; default mode never executes."""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib
import importlib.metadata
import json
import math
import multiprocessing
import os
from pathlib import Path
import platform
import signal
import sys
import time
from urllib.parse import urlparse
from urllib.request import Request, build_opener

from models_lang_decisions.contract import (
    IDENTITY_FIELDS, canonical_bytes, normalize_response, request_bytes, validate_run,
)
from models_lang_decisions.cpu_admission import (
    CONDITION, MODEL, REVISION, validate_cpu_preparation, validate_cpu_ready,
)
from models_lang_decisions.runner import run_bundle
from training.decision_models import nemotron_cpu_smoke as tiny
from training.decision_models import probe_public_cpu as capacity
from training.decision_models.freeze_canary import build_bundle
from training.decision_models.runner_policy import verify_github_context

ROOT = Path(__file__).resolve().parents[2]
CONDITION_PATH = Path(__file__).with_suffix(".json")
GIB = 1024 ** 3
SOURCE_CLASSES = ["Ministral3DecoderLayer"]


def digest(value) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_bytes())


def execution_context(event: dict, environment: dict) -> dict:
    context = verify_github_context(event, environment)
    if environment.get("GITHUB_RUN_ATTEMPT") != "1":
        raise ValueError("reruns are not permitted for CPU checkpoint experiments")
    source = environment.get("CPU_REVIEWED_SOURCE_SHA")
    event_name = environment.get("GITHUB_EVENT_NAME")
    if event_name == "pull_request":
        pr = event.get("pull_request", {})
        if (event.get("action") != "ready_for_review" or pr.get("draft") is not False
                or pr.get("head", {}).get("repo", {}).get("full_name") != context["repository"]
                or source != pr.get("head", {}).get("sha")):
            raise ValueError("only the reviewed same-repository ready event is permitted")
        trigger = "same_repo_ready_for_review"
    elif event_name == "workflow_dispatch":
        if environment.get("GITHUB_REF") != "refs/heads/main" or source != environment.get("GITHUB_SHA"):
            raise ValueError("manual CPU execution requires the receiving main revision")
        trigger = "workflow_dispatch"
    else:
        raise ValueError("CPU checkpoint work is not automatic on push or synchronization")
    if (not isinstance(source, str) or len(source) != 40
            or any(c not in "0123456789abcdef" for c in source)):
        raise ValueError("immutable reviewed source identity is required")
    context.update(
        scope="reviewed_synthetic_cpu_canary", trigger=trigger, run_attempt=1,
        reviewed_source_sha=source, experiment_id="nemotron-cpu-" + environment["GITHUB_RUN_ID"],
    )
    return context


def read_bound_proof(reference: dict, root: Path = ROOT) -> tuple[dict, str]:
    if not isinstance(reference, dict):
        raise ValueError("required public proof has not been frozen")
    relative = Path(reference["path"])
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("proof must be a repository-relative public receipt")
    raw = (root / relative).read_bytes()
    if hashlib.sha256(raw).hexdigest() != reference["sha256"]:
        raise ValueError("public proof bytes changed")
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("proof must be a JSON object")
    return value, reference["sha256"]


def condition_and_proofs(*, require_execution: bool, root: Path = ROOT) -> tuple[dict, dict, dict]:
    condition = read_json(root / "training/decision_models/nemotron_cpu_canary.json")
    if (condition["condition_id"] != CONDITION or condition["source_model_id"] != MODEL
            or condition["source_revision"] != REVISION
            or condition["maximum_spend_usd"] != 0 or condition["paid_fallback"] is not False
            or condition["maximum_native_requests"] != 4
            or condition["maximum_native_forward_attempts"] != 12
            or condition["maximum_run_attempt"] != 1):
        raise ValueError("unsupported CPU canary condition")
    if require_execution and condition["full_checkpoint_execution_enabled"] is not True:
        raise ValueError("trained checkpoint execution is deferred")
    proofs = condition["required_proofs"]
    software, software_sha = read_bound_proof(proofs["native_tiny"], root)
    if (software.get("evidence_kind") != "software_cpu_offload_smoke"
            or software.get("status") != "passed"
            or software.get("source_revision") != REVISION
            or software.get("trained_checkpoint_weights_loaded") is not False
            or software.get("full_checkpoint_inference_attempts") != 0
            or software.get("software_forward_attempts") != 24
            or software.get("software_forward_successes") != 24
            or software.get("offload", {}).get("cpu_bf16_block_entries") != 12
            or software.get("offload", {}).get("meta_block_exits") != 12
            or software.get("probe_sha256") != hashlib.sha256(
                (root / "training/decision_models/nemotron_cpu_smoke.py").read_bytes()).hexdigest()):
        raise ValueError("exact public tiny BF16/offload proof is incomplete")
    resources, resources_sha = read_bound_proof(proofs["resources"], root)
    if (resources.get("evidence_kind") != "public_cpu_resource_preflight"
            or resources.get("model_inventory", {}).get("revision") != REVISION
            or resources.get("probe_sha256") != hashlib.sha256(
                (root / "training/decision_models/probe_public_cpu.py").read_bytes()).hexdigest()):
        raise ValueError("exact public resource inventory proof is required")
    validate_capacity(resources, condition)
    runtime, runtime_sha = read_bound_proof(proofs["runtime_lock"], root)
    validate_runtime_lock(runtime)
    if runtime.get("tiny_receipt_sha256") != software_sha:
        raise ValueError("runtime lock must derive from the successful tiny receipt")
    # Derived gate summaries bind the unchanged source receipts.
    summaries = {
        "native_tiny": {"evidence_kind": "software_cpu_offload_smoke", "status": "passed",
                        "receipt_sha256": software_sha, "source_revision": REVISION},
        "resources": {"evidence_kind": "public_cpu_resource_preflight", "status": "passed",
                      "receipt_sha256": resources_sha, "source_revision": REVISION,
                      "meaning": "derived inventory/headroom gate, not model feasibility"},
    }
    return condition, summaries, {"value": runtime, "sha256": runtime_sha}


def validate_runtime_lock(value: dict) -> list[dict]:
    if value.get("evidence_kind") != "cpu_runtime_wheel_lock":
        raise ValueError("complete CPU runtime wheel lock is required")
    wheels = value.get("wheels")
    if not isinstance(wheels, list) or not wheels:
        raise ValueError("CPU wheel inventory is missing")
    names = set()
    for row in wheels:
        name = row["name"].lower().replace("_", "-")
        parsed = urlparse(row["url"])
        sha = row["sha256"]
        if (name in names or name.startswith("nvidia-") or name == "triton"
                or parsed.scheme != "https"
                or parsed.hostname not in ("files.pythonhosted.org", "download.pytorch.org",
                                            "download-r2.pytorch.org")
                or not parsed.path.endswith(".whl") or parsed.username or parsed.password
                or parsed.query or parsed.fragment
                or not isinstance(sha, str) or len(sha) != 64
                or any(c not in "0123456789abcdef" for c in sha)):
            raise ValueError("runtime lock must contain unique exact public CPU wheels")
        names.add(name)
    selected = {row["name"].lower().replace("_", "-"): row["version"] for row in wheels}
    if any(selected.get(name) != version for name, version in {
            "torch": "2.13.0+cpu", "transformers": "5.25.0", "accelerate": "1.15.0"}.items()):
        raise ValueError("CPU direct runtime versions changed")
    return wheels


def validate_capacity(report: dict, condition: dict) -> dict:
    context = report.get("runner_context", {})
    if (context.get("route") != "github_standard_public"
            or context.get("runner_label") != "ubuntu-24.04"
            or context.get("repository") != "edithatogo/models_lang"
            or context.get("repository_visibility") != "public"):
        raise ValueError("resource proof is not from the free public standard route")
    memory = report.get("memory", {})
    available = memory.get("effective_available_bytes")
    free = report.get("disk", {}).get("runner_temp", {}).get("free_bytes")
    if (memory.get("cgroup", {}).get("accounting_complete") is not True
            or type(available) is not int or type(free) is not int
            or available < condition["minimum_effective_available_memory_bytes"]
            or free < condition["minimum_disk_free_bytes"]):
        raise ValueError("controller-aware loader memory and disk headroom are required")
    if report.get("cpu", {}).get("architecture") != "x86_64":
        raise ValueError("CPU proof requires the reviewed x86_64 condition")
    return {"cuda_available": False, "gpu_memory_bytes": 0, "architecture": "x86_64",
            "effective_available_memory_bytes": available, "disk_free_bytes": free}


def fresh_capacity(event: dict, condition: dict, environment: dict) -> tuple[dict, dict]:
    candidate = tiny.load_condition()["candidate_path"]
    report = capacity.build_report(event, environment, (ROOT / candidate).read_bytes())
    return report, validate_capacity(report, condition)


def frozen_assets() -> tuple[list[dict], str]:
    original = tiny.load_condition()
    raw = (ROOT / original["asset_receipt_path"]).read_bytes()
    assets = json.loads(raw)
    if (len(assets) != 17 or sum(a["bytes"] for a in assets) != 16_996_500_214
            or sum(a["bytes"] for a in assets if a["path"].endswith(".safetensors")) != 16_979_143_792):
        raise ValueError("complete published asset inventory changed")
    return assets, hashlib.sha256(raw).hexdigest()


def stream_assets(assets: list[dict], directory: Path, progress) -> list[dict]:
    """One bounded anonymous pass; no snapshot download, retry or RAM-held shard."""
    directory.mkdir(parents=False, exist_ok=False)
    opener = build_opener(tiny.PublicMetadataRedirects())
    observed = []
    for asset in assets:
        name = asset["path"]
        if Path(name).name != name or name in (".", ".."):
            raise ValueError("flat frozen asset filename required")
        url = "https://huggingface.co/" + MODEL + "/resolve/" + REVISION + "/" + name
        sha = hashlib.sha256()
        git = hashlib.sha1(b"blob " + str(asset["bytes"]).encode() + b"\0")
        count = 0
        with opener.open(Request(url, headers={"User-Agent": "models-lang-cpu-canary/1"}),
                         timeout=30) as response, (directory / name).open("xb") as handle:
            while block := response.read(min(1024 * 1024, asset["bytes"] - count + 1)):
                count += len(block)
                if count > asset["bytes"]:
                    raise ValueError("asset exceeds frozen byte count")
                sha.update(block)
                git.update(block)
                handle.write(block)
        if count != asset["bytes"] or sha.hexdigest() != asset["sha256"]:
            raise ValueError("published asset digest/size mismatch: " + name)
        publisher = git.hexdigest() if asset["verified_as"] == "git_blob_sha1" else sha.hexdigest()
        if publisher != asset["publisher_content_digest"]:
            raise ValueError("publisher asset identity mismatch: " + name)
        observed.append({"path": name, "bytes": count, "sha256": sha.hexdigest()})
        progress(observed)
    return observed


def verify_installed_runtime(lock: dict) -> dict:
    wheels = validate_runtime_lock(lock)
    versions = {}
    for row in wheels:
        observed = importlib.metadata.version(row["name"])
        if observed != row["version"]:
            raise ValueError("installed runtime differs from frozen CPU wheel lock")
        versions[row["name"]] = observed
    import torch
    if (torch.version.cuda is not None or torch.cuda.is_available()
            or sys.version_info[:2] != (3, 12) or platform.machine() != "x86_64"):
        raise ValueError("only the reviewed Python3.12/x86_64 CPU runtime is permitted")
    if os.environ.get("HF_HUB_OFFLINE") != "1" or os.environ.get("HF_HUB_DISABLE_IMPLICIT_TOKEN") != "1":
        raise ValueError("local-only no-token loading flags are required")
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    return {"versions": versions, "python": platform.python_version(),
            "torch_cuda_build": None, "cuda_available": False}


def import_native(source: Path):
    marker = source / "__init__.py"
    with marker.open("x", encoding="utf-8") as handle:
        handle.write("")
    sys.path.insert(0, str(source.parent))
    return importlib.import_module(source.name + ".modeling_nemotron_decision")


def explicit_device_map(model) -> dict:
    return {
        "model.embed_tokens": "cpu", "model.norm": "cpu",
        "model.rotary_emb": "cpu", "lm_head": "cpu",
        **{"model.layers." + str(i): "disk" for i in range(model.config.num_hidden_layers)},
    }


def expected_tensors(model) -> dict:
    # Meta placeholders can be FP32; checkpoint truth is the separately declared BF16 condition.
    return {name: {"shape": list(value.shape), "dtype": "BF16"}
            for name, value in model.state_dict().items()}


def tensor_map_budget(model, device_map: dict, largest_shard: int) -> dict:
    resident = 0
    blocks = {}
    for name, value in model.state_dict().items():
        count = value.numel() * 2
        matches = [key for key in device_map if name == key or name.startswith(key + ".")]
        if not matches:
            raise ValueError("device map does not cover every trained tensor")
        owner = max(matches, key=len)
        if device_map[owner] == "cpu":
            resident += count
        else:
            blocks[owner] = blocks.get(owner, 0) + count
    active = max(blocks.values())
    return {"resident_limit_bytes": 6 * GIB, "runtime_reserve_bytes": 2 * GIB,
            "static_cpu_tensor_bytes": resident, "largest_disk_block_bytes": active,
            "largest_shard_bytes": largest_shard,
            "loader_resident_limit_bytes": largest_shard + resident + 2 * GIB}



def verify_rotary_buffers(model) -> dict:
    """Compare both nonpersistent FP32 buffers with the pinned native initializer."""
    import torch
    rotary = model.model.rotary_emb
    with torch.device("cpu"):
        reference = type(rotary)(model.model.config)
    expected_names = {"inv_freq", "original_inv_freq"}
    actual = dict(rotary.named_buffers())
    expected = dict(reference.named_buffers())
    if set(actual) != expected_names or set(expected) != expected_names:
        raise ValueError("unexpected native rotary buffer inventory")
    if not expected_names <= rotary._non_persistent_buffers_set:
        raise ValueError("native rotary buffers must remain nonpersistent")
    result = {}
    width = model.config.head_dim // 2
    for name in sorted(expected_names):
        value, original = actual[name], expected[name]
        if (value.device.type != "cpu" or value.dtype != torch.float32
                or list(value.shape) != [width]
                or original.dtype != torch.float32 or not torch.equal(value, original)):
            raise ValueError("native YaRN FP32 rotary buffer identity changed")
        result[name] = {"device": "cpu", "dtype": "torch.float32", "shape": [width],
                        "sha256": tiny.tensor_digest(value, torch)}
    scaling = float(rotary.attention_scaling)
    if not math.isfinite(scaling) or scaling <= 0 or scaling != float(reference.attention_scaling):
        raise ValueError("native attention scaling changed")
    result["attention_scaling"] = scaling
    return result

def new_meta_model(native, configuration: dict):
    from accelerate import init_empty_weights
    from transformers import Ministral3Config

    config = Ministral3Config.from_dict(copy.deepcopy(configuration))
    config._attn_implementation = "sdpa"
    # BF16 parameter placeholders; native YaRN explicitly constructs FP32 buffers.
    import torch
    previous = torch.get_default_dtype()
    try:
        torch.set_default_dtype(torch.bfloat16)
        with init_empty_weights(include_buffers=False):
            model = native.NemotronForDecision(config).eval()
    finally:
        torch.set_default_dtype(previous)
    verify_rotary_buffers(model)
    return model


def payload_digest(path: Path, offset: int, length: int) -> str:
    result = hashlib.sha256()
    with path.open("rb", buffering=0) as handle:
        handle.seek(offset)
        remaining = length
        while remaining:
            raw = handle.read(min(1024 * 1024, remaining))
            if not raw:
                raise ValueError("truncated tensor payload")
            result.update(raw)
            remaining -= len(raw)
    return result.hexdigest()


def bounded_cpu_tensor_digest(value, torch) -> str:
    result = hashlib.sha256()
    flat = value.detach().reshape(-1)
    for start in range(0, flat.numel(), 512 * 1024):
        result.update(flat[start:start + 512 * 1024].contiguous().view(torch.uint8).numpy().tobytes())
    return result.hexdigest()


def load_and_verify(native, configuration: dict, checkpoint: Path, source: Path,
                    offload: Path, allowed_shards: list[str] | None, *, full: bool) -> tuple:
    import torch
    from accelerate import load_checkpoint_and_dispatch
    from transformers import AutoTokenizer
    from training.decision_models.native_tensor_inventory import inspect_sharded_inventory

    model = new_meta_model(native, configuration)
    expected = expected_tensors(model)
    inventory = inspect_sharded_inventory(checkpoint, expected, allowed_shards=allowed_shards)
    if full and (inventory["tensor_count"] != 309
                 or inventory["total_tensor_bytes"] != 16_979_107_840):
        raise ValueError("trained tensor inventory does not match the frozen checkpoint")
    initial_rotary = verify_rotary_buffers(model)
    device_map = explicit_device_map(model)
    largest_shard = max(value["file_bytes"] for value in inventory["shards"].values())
    budget = tensor_map_budget(model, device_map, largest_shard)
    model = load_checkpoint_and_dispatch(
        model, str(checkpoint), device_map=device_map, dtype=torch.bfloat16,
        offload_folder=str(offload), offload_state_dict=True, strict=True,
        force_hooks=True, preload_module_classes=SOURCE_CLASSES,
    )
    model.eval()
    if verify_rotary_buffers(model) != initial_rotary:
        raise ValueError("native rotary buffers changed during checkpoint dispatch")
    model.decision_config = type(model.decision_config).from_pretrained(
        source, local_files_only=True)
    tokenizer = AutoTokenizer.from_pretrained(
        source, local_files_only=True, trust_remote_code=False)
    if (model.decision_config.decision_attention_layout != "state_sees_own_question"
            or model.model.config._attn_implementation != "sdpa"):
        raise ValueError("loaded native attention condition changed")
    index = read_json(offload / "index.json")
    checked = []
    for name, parameter in model.named_parameters():
        item = inventory["tensors"][name]
        shard = inventory["shards"][item["shard"]]
        original = payload_digest(
            checkpoint / item["shard"], 8 + shard["header_bytes"] + item["data_offsets"][0],
            item["bytes"])
        prefix = max((p for p in device_map if name == p or name.startswith(p + ".")), key=len)
        target = device_map[prefix]
        if parameter.dtype != torch.bfloat16 or list(parameter.shape) != item["shape"]:
            raise ValueError("loaded tensor shape or BF16 dtype changed")
        if target == "cpu":
            if parameter.device.type != "cpu" or bounded_cpu_tensor_digest(parameter, torch) != original:
                raise ValueError("materialized CPU tensor differs from the verified checkpoint")
        else:
            if parameter.device.type != "meta" or index.get(name, {}).get("dtype") != "bfloat16":
                raise ValueError("only planned BF16 disk tensors may remain meta")
            path = offload / (name + ".dat")
            if path.stat().st_size != item["bytes"] or payload_digest(path, 0, item["bytes"]) != original:
                raise ValueError("offloaded tensor bytes differ from the verified checkpoint")
        checked.append({"name": name, "sha256": original, "device": target})
    if set(index) != {row["name"] for row in checked if row["device"] == "disk"}:
        raise ValueError("unexpected disk offload tensor inventory")
    for block in model.model.layers:
        hook = getattr(block, "_hf_hook", None)
        if (type(block).__name__ != "Ministral3DecoderLayer"
                or not getattr(hook, "offload", False)
                or not getattr(hook, "place_submodules", False)):
            raise ValueError("whole-block disk hooks must actually be installed")
    loaded = {
        "tensor_count": inventory["tensor_count"], "tensor_bytes": inventory["total_tensor_bytes"],
        "tensor_inventory_sha256": inventory["inventory_sha256"],
        "device_map": device_map, "device_map_sha256": digest(device_map),
        "verified_tensor_payloads_sha256": digest(checked),
        "complete_key_shape_dtype_validation": True, "all_trained_tensors_bf16": True,
        "cpu_parameters_materialized": True, "only_planned_disk_parameters_meta": True,
        "embedding_device": str(model.get_input_embeddings().weight.device),
        "head_device": str(model.lm_head.weight.device),
        "native_rotary_buffers": initial_rotary,
        "memory_budget": budget,
    }
    return model, tokenizer, loaded


def sharded_loader_proof(source: Path, native, work: Path, progress) -> dict:
    """Generate tiny random shards locally, then exercise the exact trained loader path."""
    import gc
    import torch
    from transformers import AutoTokenizer, Ministral3Config

    configuration = read_json(source / "config.json")
    configuration.update(tiny.TINY_OVERRIDES)
    configuration["_attn_implementation"] = "sdpa"
    torch.manual_seed(20261217)
    config = Ministral3Config.from_dict(configuration)
    config._attn_implementation = "sdpa"
    previous = torch.get_default_dtype()
    try:
        torch.set_default_dtype(torch.bfloat16)
        model = native.NemotronForDecision(config).eval()
    finally:
        torch.set_default_dtype(previous)
    initial_rotary = verify_rotary_buffers(model)
    model.decision_config = type(model.decision_config).from_pretrained(source, local_files_only=True)
    tokenizer = AutoTokenizer.from_pretrained(source, local_files_only=True, trust_remote_code=False)
    frozen, requests = tiny.build_toy_requests()
    report = {
        "schema_version": 1, "evidence_kind": "software_cpu_sharded_loader_smoke",
        "status": "incomplete", "source_revision": REVISION,
        "model_id": tiny.TOY_ID, "identity_kind": "synthetic_seeded_random_weights",
        "trained_checkpoint_weights_loaded": False, "full_checkpoint_inference_attempts": 0,
        "software_request_attempts": 0, "software_forward_attempts": 0,
        "software_forward_successes": 0, "inference_executed": False,
        "weights_sha256": tiny.random_weights_digest(model, torch),
        "fixture_sha256": frozen["fixture_sha256"], "protocol_sha256": frozen["protocol_sha256"],
        "records": [{"phase": phase, **row, "status": "not_attempted", "raw_response": None}
                    for phase in ("resident", "meta_sharded_disk_load") for row in requests],
    }
    baseline = {}

    def before_forward(module, inputs):
        if report["software_forward_attempts"] >= 24:
            raise ValueError("software loader forward budget exceeded")
        report["software_forward_attempts"] += 1
        progress(report)

    def after_forward(module, inputs, output):
        report["software_forward_successes"] += 1
        report["inference_executed"] = True
        progress(report)

    for phase in ("resident", "meta_sharded_disk_load"):
        if phase == "meta_sharded_disk_load":
            saved = work / "tiny-sharded-checkpoint"
            model.save_pretrained(saved, max_shard_size="12MB", safe_serialization=True)
            model = None
            gc.collect()
            model, tokenizer, loaded = load_and_verify(
                native, configuration, saved, source, work / "tiny-reload-offload", None, full=False)
            report["verified_reload"] = loaded
        model.register_forward_pre_hook(before_forward)
        model.register_forward_hook(after_forward)
        for row in [r for r in report["records"] if r["phase"] == phase]:
            row["status"] = "in_progress_unknown_if_interrupted"
            report["software_request_attempts"] += 1
            report["inference_executed"] = None if not report["software_forward_successes"] else True
            progress(report)
            request = row["request"]
            batches = model.prepare_decisions(
                {"state": request["state"], "questions": request["questions"]},
                tokenizer=tokenizer, decision_attention_layout="state_sees_own_question")
            if len(batches) != 3 or any(b.model_inputs["input_ids"].numel() > 512 for b in batches):
                raise ValueError("tiny sharded-loader request budget changed")
            with torch.inference_mode():
                raw = model.system_one(
                    state=request["state"], questions=request["questions"], tokenizer=tokenizer,
                    decision_attention_layout="state_sees_own_question")
            row["raw_response"] = raw
            normalized = tiny.normalize_toy_response(request, raw)
            if phase == "resident":
                baseline[row["case_id"]] = normalized
            else:
                row["parity_max_absolute_error"] = tiny.parity(
                    baseline[row["case_id"]], normalized, absolute=1e-5, relative=1e-5)
            if verify_rotary_buffers(model) != initial_rotary:
                raise ValueError("native rotary buffers changed during software forward")
            row["status"] = "response"
            progress(report)
    if report["software_forward_attempts"] != 24 or report["software_forward_successes"] != 24:
        raise ValueError("incomplete software loader proof")
    report["status"] = "passed"
    progress(report)
    return report


def checkpoint(path: Path, value: dict, emitted: set) -> None:
    temporary = path.with_name(path.name + ".checkpoint")
    with temporary.open("x", encoding="utf-8") as handle:
        tiny.write_receipt(handle, value)
    os.replace(temporary, path)
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    print(json.dumps({
        "evidence_kind": value["evidence_kind"] + "_checkpoint",
        "experiment_id": value.get("experiment_id"), "status": value.get("status"),
        "phase": value.get("phase"), "receipt_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "trained_checkpoint_weights_loaded": value.get("trained_checkpoint_weights_loaded", False),
        "native_request_attempts": value.get("native_request_attempts", 0),
        "native_forward_attempts": value.get("native_forward_attempts", 0),
        "native_forward_successes": value.get("native_forward_successes", 0),
        "software_forward_attempts": value.get("software_forward_attempts", 0),
        "software_forward_successes": value.get("software_forward_successes", 0),
        "counts_are_checkpoint_lower_bounds": value.get("status") != "passed",
        "rows": [{"case_id": row["case_id"], "phase": row.get("phase"), "status": row["status"]}
                 for row in value.get("records", [])],
    }, allow_nan=False), flush=True)
    for row in value.get("records", []):
        raw = row.get("publisher_response", row.get("raw_response"))
        key = (row.get("phase"), row["case_id"])
        if raw is not None and key not in emitted:
            print(json.dumps({
                "evidence_kind": "cpu_publisher_response_checkpoint",
                "experiment_id": value.get("experiment_id"), "case_id": row["case_id"],
                "phase": row.get("phase"), "request_sha256": row["request_sha256"],
                "status": row["status"], "publisher_response": raw,
            }, ensure_ascii=False, allow_nan=False), flush=True)
            emitted.add(key)


def prepare_admission(bundle: dict, context: dict, condition: dict, proofs: dict,
                      hardware: dict, budget: dict, assets_sha: str, runtime_sha: str) -> dict:
    return {
        "schema_version": 2, "execution_condition": CONDITION,
        "purpose": "synthetic_native_canary",
        **{key: bundle[key] for key in IDENTITY_FIELDS},
        "asset_manifest_sha256": assets_sha, "runtime_review_sha256": digest({
            "source_revision": REVISION, "runtime_lock_sha256": runtime_sha,
            "reviewed_source_sha": context["reviewed_source_sha"]}),
        "cpu_condition_sha256": hashlib.sha256(CONDITION_PATH.read_bytes()).hexdigest(),
        "runtime_lock_sha256": runtime_sha,
        "licence_disposition": "synthetic_research_permitted",
        "qualification_status": "unqualified", "paid_fallback": False,
        "runner_context": context, "run_attempt": 1, "trigger": context["trigger"],
        "proofs": proofs, "hardware": hardware, "memory_budget": budget, "runtime_ready": False,
    }


def serving_envelope(request: dict, raw: dict, identity: dict) -> dict:
    if (request["model"] != identity["model_id"]
            or identity["checkpoint_revision"] != REVISION
            or identity["identity_kind"] != "verified_loaded_assets"
            or set(raw) != {"answers", "usage"}):
        raise ValueError("verified loaded identity/native publisher envelope mismatch")
    return {
        "model": identity["model_id"], "answers": raw["answers"], "usage": raw["usage"],
        "identity_kind": "verified_loaded_assets_adapter",
        "publisher_model_echo_verified": False,
        "verified_loaded_identity": identity,
        "publisher_response": raw,
        "publisher_response_sha256": hashlib.sha256(request_bytes(raw)).hexdigest(),
    }


def execute_worker(report: dict, work: Path, condition: dict, proofs: dict,
                   runtime_lock: dict, event: dict, save) -> None:
    import gc
    import torch
    from accelerate.hooks import ModelHook, add_hook_to_module

    report["phase"] = "verified_runtime"
    report["runtime"] = verify_installed_runtime(runtime_lock["value"])
    assets, assets_sha = frozen_assets()
    source = work / "nemotron_full_source"

    def record_assets(key, rows):
        report[key] = copy.deepcopy(rows)
        save()

    report["phase"] = "metadata_only"
    metadata = [a for a in assets if not a["path"].endswith(".safetensors")]
    stream_assets(metadata, source, lambda rows: record_assets("metadata_assets", rows))
    native = import_native(source)
    report["phase"] = "tiny_sharded_loader_proof"
    save()
    proof_path = work / "sharded-loader-proof.json"
    with proof_path.open("x", encoding="utf-8") as handle:
        tiny.write_receipt(handle, {"evidence_kind": "software_cpu_sharded_loader_smoke",
                                   "status": "incomplete", "trained_checkpoint_weights_loaded": False})
    proof_emitted = set()
    proof = sharded_loader_proof(
        source, native, work,
        lambda current: checkpoint(proof_path, current, proof_emitted))
    proof_sha = hashlib.sha256(proof_path.read_bytes()).hexdigest()
    report["software_loader_proof_sha256"] = proof_sha
    proofs = copy.deepcopy(proofs)
    proofs["sharded_loader"] = {
        "evidence_kind": proof["evidence_kind"], "status": "passed",
        "receipt_sha256": proof_sha, "source_revision": REVISION}
    gc.collect()
    report["phase"] = "fresh_cpu_preparation"
    resources, hardware = fresh_capacity(event, condition, dict(os.environ))
    report["fresh_resources_before_weights"] = resources
    configuration = read_json(source / "config.json")
    meta = new_meta_model(native, configuration)
    budget = tensor_map_budget(meta, explicit_device_map(meta), condition["largest_shard_bytes"])
    if (budget["loader_resident_limit_bytes"] != condition["loader_resident_limit_bytes"]
            or budget["resident_limit_bytes"] != condition["cpu_resident_limit_bytes"]):
        raise ValueError("derived meta-model budget differs from the reviewed condition")
    bundle = report["bundle"]
    admission = prepare_admission(
        bundle, report["runner_context"], condition, proofs, hardware, budget,
        assets_sha, runtime_lock["sha256"])
    validate_cpu_preparation(bundle, admission)
    report["preparation_admission"] = admission
    save()
    meta = None
    gc.collect()

    report["phase"] = "trained_assets"
    report["trained_asset_download_started"] = True
    save()
    shards = [a for a in assets if a["path"].endswith(".safetensors")]
    shard_directory = work / "verified_trained_shards"
    stream_assets(shards, shard_directory, lambda rows: record_assets("trained_assets", rows))
    for asset in shards:
        os.rename(shard_directory / asset["path"], source / asset["path"])
    report["phase"] = "fresh_loader_capacity"
    resources, hardware = fresh_capacity(event, condition, dict(os.environ))
    report["fresh_resources_before_load"] = resources
    admission["hardware"] = hardware
    validate_cpu_preparation(bundle, admission)
    report["phase"] = "trained_load"
    report["trained_checkpoint_weights_loaded"] = None
    report["weight_loading_started"] = True
    save()
    model, tokenizer, loaded = load_and_verify(
        native, configuration, source, source, work / "trained-disk-offload",
        [a["path"] for a in shards], full=True)
    if loaded["memory_budget"] != budget:
        raise ValueError("verified shard/model memory budget changed during loading")
    identity = {
        "model_id": MODEL, "checkpoint_revision": REVISION,
        "identity_kind": "verified_loaded_assets", "publisher_model_echo_verified": False,
        "asset_manifest_sha256": assets_sha, "runtime_lock_sha256": runtime_lock["sha256"],
        **loaded,
    }
    admission.update(runtime_ready=True, verified_loaded_identity=identity)
    validate_cpu_ready(bundle, admission)
    report["admission"] = admission
    report["verified_loaded_identity"] = identity
    report["trained_checkpoint_weights_loaded"] = True
    report["phase"] = "native_ready"
    save()


    def before_forward(module, inputs):
        if report["native_forward_attempts"] >= condition["maximum_native_forward_attempts"]:
            raise ValueError("native forward budget exceeded")
        report["native_forward_attempts"] += 1
        save()

    def after_forward(module, inputs, output):
        report["native_forward_successes"] += 1
        report["actual_native_inference_observed"] = True
        save()

    model.register_forward_pre_hook(before_forward)
    model.register_forward_hook(after_forward)
    report["offload_block_entries"] = {str(i): 0 for i in range(34)}
    report["offload_block_exits"] = {str(i): 0 for i in range(34)}

    class AuditBlock(ModelHook):
        def __init__(self, index):
            self.index = str(index)

        def pre_forward(self, module, *args, **kwargs):
            tiny.cpu_bf16_parameters(module, torch)
            report["offload_block_entries"][self.index] += 1
            return args, kwargs

        def post_forward(self, module, output):
            if any(p.device.type != "meta" for p in module.parameters()):
                raise ValueError("native disk block did not return to meta")
            report["offload_block_exits"][self.index] += 1
            return output

    for index, block in enumerate(model.model.layers):
        add_hook_to_module(block, AuditBlock(index), append=True)
    report["phase"] = "native_calls"
    report["native_started_monotonic"] = time.monotonic()
    save()

    def invoke(request):
        index = report["native_request_attempts"]
        if index >= 4:
            raise ValueError("four-request native limit reached")
        row = report["records"][index]
        if hashlib.sha256(request_bytes(request)).hexdigest() != row["request_sha256"]:
            raise ValueError("native request order or bytes changed")
        batches = model.prepare_decisions(
            {"state": request["state"], "questions": request["questions"]},
            tokenizer=tokenizer, decision_attention_layout="state_sees_own_question")
        if (len(batches) != 3 or any(
                b.model_inputs["input_ids"].numel() > condition["maximum_complete_input_tokens"]
                or "decision_layout" in b.model_inputs for b in batches)):
            raise ValueError("frozen native own-question input budget changed")
        row["status"] = "in_progress_unknown_if_interrupted"
        report["native_request_attempts"] += 1
        report["actual_native_inference_observed"] = (
            True if report["native_forward_successes"] else None)
        save()
        started = time.monotonic()
        with torch.inference_mode():
            raw = model.system_one(
                state=request["state"], questions=request["questions"], tokenizer=tokenizer,
                decision_attention_layout="state_sees_own_question")
        row["latency_ms"] = (time.monotonic() - started) * 1000
        row["publisher_response_repr"] = repr(raw)
        json.dumps(raw, allow_nan=False)
        row["publisher_response"] = raw
        save()
        envelope = serving_envelope(request, raw, identity)
        row["normalized"] = normalize_response(request, envelope)
        row["serving_response"] = envelope
        if verify_rotary_buffers(model) != loaded["native_rotary_buffers"]:
            raise ValueError("native rotary buffers changed during trained forward")
        row["status"] = "response"
        save()
        return envelope


    result = run_bundle(
        bundle, invoke, execution_mode="live", admission=admission,
        runtime=report["runtime"],
        provenance={"bundle_sha256": report["bundle_sha256"],
                    "experiment_id": report["experiment_id"],
                    "verified_loaded_identity_sha256": digest(identity)},
        max_elapsed_seconds=condition["native_elapsed_seconds"])
    for observed, recorded in zip(report["records"], result["records"]):
        if recorded["status"] == "error":
            observed["status"] = "error"
            observed["error"] = recorded["error"]
    complete = result["valid_responses"] == 4
    if complete and (report["native_forward_attempts"] != 12
                     or report["native_forward_successes"] != 12
                     or any(v != 12 for v in report["offload_block_entries"].values())
                     or any(v != 12 for v in report["offload_block_exits"].values())):
        raise ValueError("incomplete native/offload forward denominator")
    report["shared_recorder_outcome"] = {
        "attempted_requests": result["attempted_requests"],
        "valid_responses": result["valid_responses"],
        "inference_executed_semantics": "legacy flag means at least one structurally valid response",
    }
    report["status"] = "passed" if complete else "failed"
    report["phase"] = "complete"
    save()
    result["provenance"]["cpu_execution_receipt_sha256"] = hashlib.sha256(
        (work / "execution-receipt.json").read_bytes()).hexdigest()
    validate_run(bundle, result)
    with (work / "native-run.json").open("x", encoding="utf-8") as handle:
        tiny.write_receipt(handle, result)
    print(json.dumps(result, ensure_ascii=False, allow_nan=False), flush=True)


def worker_entry(work: str, condition: dict, proofs: dict, lock: dict, event: dict, connection) -> None:
    os.setsid()
    connection.send(os.getpid())
    connection.close()
    directory = Path(work)
    path = directory / "execution-receipt.json"
    report = read_json(path)
    emitted = set()

    def save():
        checkpoint(path, report, emitted)

    def stop_requested(signum, frame):
        raise InterruptedError("supervisor requested a bounded stop")

    signal.signal(signal.SIGTERM, stop_requested)
    try:
        execute_worker(report, directory, condition, proofs, lock, event, save)
    except BaseException as error:
        report["status"] = "failed"
        report["error_type"] = type(error).__name__
        report["error"] = str(error)[:2000]
        # Active native rows remain unknown, including cancellation during a kernel.
        save()
        raise SystemExit(1) from None
    raise SystemExit(0 if report["status"] == "passed" else 1)


def process_tree_rss(pid: int) -> int:
    """Conservatively sum child RSS; shared pages may be counted more than once."""
    seen = set()
    pending = [pid]
    total = 0
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        seen.add(current)
        status = Path("/proc") / str(current) / "status"
        lines = status.read_text().splitlines()
        rss = [line.split() for line in lines if line.startswith("VmRSS:")]
        if len(rss) != 1 or len(rss[0]) != 3 or rss[0][2] != "kB":
            raise ValueError("process RSS observation is unavailable")
        total += int(rss[0][1]) * 1024
        children = Path("/proc") / str(current) / "task" / str(current) / "children"
        pending.extend(int(child) for child in children.read_text().split())
    return total


def phase_limit(condition: dict, report: dict) -> int:
    if report.get("phase") == "trained_load":
        return condition["loader_resident_limit_bytes"]
    return condition["cpu_resident_limit_bytes"]
