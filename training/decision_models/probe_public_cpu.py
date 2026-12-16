"""Measure public CPU capacity without downloads, installations or inference."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import shutil
import sys
from datetime import datetime, timezone

try:
    from .runner_policy import verify_github_context
except ImportError:
    from runner_policy import verify_github_context

ROOT = Path(__file__).resolve().parents[2]
CANDIDATE_PATH = (
    "conductor/tracks/local-model-qualification_20261108/evidence/"
    "pinned-native-canaries-20261216/nemotron/candidate.json"
)
CANDIDATE_SHA256 = "c2cf1f40ce460c639d096e7ae47a443380287004ef91249b95dd9d05c47109fa"
MODEL_ID = "nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16"
REVISION = "23d5cfcfa6df559b92b1d4be81c7d980055f829e"


def inventory(raw: bytes) -> dict:
    """Inspect frozen metadata, without downloading or verifying checkpoint bytes."""
    if hashlib.sha256(raw).hexdigest() != CANDIDATE_SHA256:
        raise ValueError("published candidate inventory hash mismatch")
    value = json.loads(raw)
    if value["model_id"] != MODEL_ID or value["revision"] != REVISION:
        raise ValueError("published candidate identity mismatch")
    assets = value["assets"]
    weights = [asset for asset in assets if asset["path"].endswith(".safetensors")]
    return {
        "model_id": MODEL_ID, "revision": REVISION,
        "inventory_path": CANDIDATE_PATH, "inventory_sha256": CANDIDATE_SHA256,
        "selected_asset_count": len(assets),
        "selected_asset_bytes": sum(asset["bytes"] for asset in assets),
        "weight_shard_count": len(weights),
        "weight_bytes": sum(asset["bytes"] for asset in weights),
        "checkpoint_bytes_downloaded_or_verified_by_this_probe": False,
    }


def read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def memory_info(text: str) -> dict:
    result = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[2] == "kB" and parts[1].isdigit():
            result[parts[0].rstrip(":")] = int(parts[1]) * 1024
    return {key: result.get(key) for key in (
        "MemTotal", "MemAvailable", "SwapTotal", "SwapFree"
    )}


def cgroup_memory(proc_text: str | None, mount: Path) -> dict:
    """Read v2 process and ancestor caps; unsupported or unreadable means unknown."""
    result = {"version": None, "observations": [], "accounting_complete": False}
    paths = [line[3:] for line in (proc_text or "").splitlines()
             if line.startswith("0::")]
    if len(paths) != 1:
        return result
    relative = PurePosixPath(paths[0])
    if not relative.is_absolute() or ".." in relative.parts or len(relative.parts) > 33:
        return result
    result["version"] = 2
    node = mount.joinpath(*relative.parts[1:])
    complete = True
    while True:
        limit_text = read_text(node / "memory.max")
        current_text = read_text(node / "memory.current")
        limit, current = (limit_text or "").strip(), (current_text or "").strip()
        known = (limit == "max" or limit.isdigit()) and current.isdigit()
        result["observations"].append({
            "path": str(node), "limit_raw": limit_text, "current_raw": current_text,
            "limit_bytes": int(limit) if limit.isdigit() else None,
            "current_bytes": int(current) if current.isdigit() else None,
            "unbounded": limit == "max", "known": known,
        })
        complete = complete and known
        if node == mount:
            break
        node = node.parent
    result["accounting_complete"] = complete
    return result


def effective_available(memory: dict, cgroup: dict) -> int | None:
    available = memory.get("MemAvailable")
    if available is None or not cgroup["accounting_complete"]:
        return None
    caps = [max(0, item["limit_bytes"] - item["current_bytes"])
            for item in cgroup["observations"] if item["limit_bytes"] is not None]
    return min([available, *caps])


def disk_info(path: Path) -> dict:
    try:
        usage = shutil.disk_usage(path)
        return {"path": str(path), "known": True, "total_bytes": usage.total,
                "used_bytes": usage.used, "free_bytes": usage.free}
    except OSError as error:
        return {"path": str(path), "known": False, "total_bytes": None,
                "used_bytes": None, "free_bytes": None, "error_type": type(error).__name__}


def comparison(available: int | None, known_bytes: int) -> dict:
    return {
        "known_bytes": known_bytes, "available_bytes": available,
        "known_bytes_fit": available >= known_bytes if available is not None else None,
        "remaining_after_known_bytes": (
            available - known_bytes if available is not None else None
        ),
        "complete_runtime_requirement": False,
    }


def build_report(event: object, environment: dict[str, str], candidate: bytes) -> dict:
    context = verify_github_context(event, environment)
    context["scope"] = "cpu_resource_inventory_only"
    model = inventory(candidate)
    temp = environment.get("RUNNER_TEMP")
    if not temp or not Path(temp).is_absolute():
        raise ValueError("absolute RUNNER_TEMP is required")
    memory = memory_info(read_text(Path("/proc/meminfo")) or "")
    cgroup = cgroup_memory(read_text(Path("/proc/self/cgroup")), Path("/sys/fs/cgroup"))
    available = effective_available(memory, cgroup)
    disk = disk_info(Path(temp))
    fields = {}
    for line in (read_text(Path("/proc/cpuinfo")) or "").split("\n\n")[0].splitlines():
        key, separator, value = line.partition(":")
        if separator:
            fields[key.strip()] = value.strip()
    try:
        affinity = len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        affinity = None
    return {
        "schema_version": 1, "evidence_kind": "public_cpu_resource_preflight",
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "checkout_sha": environment.get("GITHUB_SHA"),
        "run_attempt": environment.get("GITHUB_RUN_ATTEMPT"),
        "probe_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "runner_context": context, "model_inventory": model,
        "cpu": {
            "architecture": platform.machine(), "logical_count": os.cpu_count(),
            "affinity_count": affinity, "first_logical_cpu_model": fields.get("model name"),
            "first_logical_cpu_vendor": fields.get("vendor_id"),
            "first_logical_cpu_flags": sorted(fields.get("flags", "").split()),
        },
        "memory": {"host_bytes": memory, "cgroup": cgroup,
                   "effective_available_bytes": available,
                   "swap_counted_as_available_ram": False},
        "disk": {"runner_temp": disk, "checkout": disk_info(ROOT)},
        "capacity_comparisons": {
            "resident_weight_bytes_only": comparison(available, model["weight_bytes"]),
            "original_selected_assets_once": comparison(
                disk["free_bytes"], model["selected_asset_bytes"]),
            "selected_assets_plus_duplicate_weight_offload": comparison(
                disk["free_bytes"], model["selected_asset_bytes"] + model["weight_bytes"]),
        },
        "unmeasured_requirements": [
            "CPU kernels and custom model compatibility",
            "runtime packages, temporary downloads and filesystem overhead",
            "loader copies, activations, attention buffers and peak resident memory",
            "whether a reviewed loader can use original safetensors without duplicates",
            "native latency and semantic parity",
        ],
        "native_feasibility": "deferred_pending_separate_loader_and_runtime_review",
        "native_execution_admitted": False, "native_inference_attempts": 0,
        "model_weight_downloads": 0, "runtime_installs": 0, "maximum_spend_usd": 0,
    }


def main() -> int:
    try:
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
        report = build_report(event, dict(os.environ), (ROOT / CANDIDATE_PATH).read_bytes())
    except (KeyError, OSError, ValueError) as error:
        print(json.dumps({"evidence_kind": "public_cpu_resource_preflight",
                          "status": "rejected", "reason": str(error),
                          "native_execution_admitted": False,
                          "native_inference_attempts": 0, "maximum_spend_usd": 0}))
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
