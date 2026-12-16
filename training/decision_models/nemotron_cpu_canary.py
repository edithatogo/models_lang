#!/usr/bin/env python3
"""Separately reviewed, zero-budget CPU canary; default mode never executes."""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib
import importlib.metadata
import json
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
