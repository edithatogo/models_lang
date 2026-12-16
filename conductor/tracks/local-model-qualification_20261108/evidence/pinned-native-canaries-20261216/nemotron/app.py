import spaces  # ZeroGPU must intercept CUDA before any torch-dependent import.

from dataclasses import asdict
import hashlib
from importlib import metadata
import inspect
import json
import os
from pathlib import Path
import platform
import shutil
import time
import uuid

import gradio as gr
from huggingface_hub import HfApi, snapshot_download
import torch

from canary_core import (digest_file, finish_call, json_bytes, memory_observation,
                         read_calls, reserve_call, utc_now, verify_asset)

ROOT = Path(__file__).resolve().parent
SPEC = json.loads((ROOT / "candidate.json").read_text())
PROTOCOL_BYTES = (ROOT / "protocol.json").read_bytes()
PROTOCOL_SHA256 = hashlib.sha256(PROTOCOL_BYTES).hexdigest()
PROTOCOL = json.loads(PROTOCOL_BYTES)
JOURNAL = "/tmp/pinned-native-canary.sqlite"
BOOT = {"status": "starting", "boot_id": str(uuid.uuid4()), "started_at_utc": utc_now(),
        "model_id": SPEC["model_id"], "checkpoint_revision": SPEC["revision"],
        "protocol_sha256": PROTOCOL_SHA256, "qualification_status": "unqualified"}
ASSETS, ENVIRONMENT, MODEL, TOKENIZER = [], {}, None, None


def prepare_runtime():
    global MODEL, TOKENIZER
    if os.environ.get("SPACES_ZERO_GPU") != "1":
        raise RuntimeError("This entrypoint is restricted to the authorized free ZeroGPU route")
    versions = {dist.metadata["Name"]: dist.version for dist in metadata.distributions()
                if dist.metadata.get("Name")}
    ENVIRONMENT.update(python=platform.python_version(), platform=platform.platform(),
                       packages=dict(sorted(versions.items())), torch_cuda=torch.version.cuda)
    BOOT["disk_free_before_download_bytes"] = shutil.disk_usage("/tmp").free
    BOOT["memory_before_download"] = memory_observation()
    for name, expected in SPEC["package_pins"].items():
        if metadata.version(name).split("+", 1)[0] != expected:
            raise RuntimeError("Runtime package pin mismatch: " + name)
    if torch.version.cuda != SPEC["cuda_runtime"]:
        raise RuntimeError("CUDA runtime pin mismatch")
    BOOT["runtime_versions"] = {name: metadata.version(name) for name in SPEC["package_pins"]}
    BOOT["environment_sha256"] = hashlib.sha256(json_bytes(ENVIRONMENT)).hexdigest()
    source_lock = json.loads((ROOT / "sources.lock.json").read_text())
    for entry in source_lock:
        if digest_file(ROOT / entry["path"]) != entry["sha256"]:
            raise RuntimeError("Application source byte mismatch: " + entry["path"])
    BOOT["source_files"] = source_lock
    BOOT["sources_lock_sha256"] = digest_file(ROOT / "sources.lock.json")
    BOOT["disk_free_before_download_bytes"] = shutil.disk_usage("/tmp").free
    BOOT["memory_before_download"] = memory_observation()
    if BOOT["disk_free_before_download_bytes"] < SPEC["minimum_disk_free_bytes"]:
        raise RuntimeError("Insufficient free ephemeral storage for checkpoint plus ZeroGPU packing")
    if BOOT["memory_before_download"]["available_within_limit_bytes"] < SPEC["minimum_ram_available_bytes"]:
        raise RuntimeError("Insufficient available host RAM for native checkpoint loading")
    api = HfApi(token=False)
    BOOT["observed_space_source_revision"] = api.space_info(SPEC["space_id"]).sha
    model_info = api.model_info(SPEC["model_id"], revision=SPEC["revision"], files_metadata=True)
    if model_info.sha != SPEC["revision"]:
        raise RuntimeError("Publisher checkpoint revision mismatch")
    remote = {entry.rfilename: entry for entry in model_info.siblings}
    for entry in SPEC["assets"]:
        if entry["path"] not in remote or remote[entry["path"]].blob_id != entry["git_blob"]:
            raise RuntimeError("Frozen asset inventory mismatch: " + entry["path"])
    model_path = snapshot_download(
        SPEC["model_id"], revision=SPEC["revision"], token=False,
        allow_patterns=[entry["path"] for entry in SPEC["assets"]],
        cache_dir="/tmp/pinned-native-model-cache", max_workers=2,
    )
    if Path(model_path).name != SPEC["revision"]:
        raise RuntimeError("Local snapshot is not the requested immutable revision")
    for entry in SPEC["assets"]:
        ASSETS.append(verify_asset(Path(model_path) / entry["path"], entry, remote[entry["path"]]))
    BOOT["assets_sha256"] = hashlib.sha256(json_bytes(ASSETS)).hexdigest()
    BOOT["verified_asset_count"] = len(ASSETS)
    if SPEC["family"] == "base_qev":
        from qev.engine import DecisionEngine
        MODEL = DecisionEngine(model_path, device="cuda", dtype="bfloat16", head_dtype="float32",
                               fork_mode="batched", max_branch_tokens=4096, max_request_tokens=4096)
        BOOT["native_runtime"] = asdict(MODEL.info)
    elif SPEC["family"] == "nemotron":
        from transformers import AutoModel, AutoTokenizer
        TOKENIZER = AutoTokenizer.from_pretrained(model_path, trust_remote_code=False, local_files_only=True)
        MODEL = AutoModel.from_pretrained(
            model_path, trust_remote_code=True, local_files_only=True,
            dtype=torch.bfloat16, attn_implementation="sdpa", low_cpu_mem_usage=True,
        ).to("cuda").eval()
        MODEL.decision_config.max_input_tokens = 4096
        code_path = Path(inspect.getfile(type(MODEL)))
        expected_code = next(row["sha256"] for row in ASSETS if row["path"] == "modeling_nemotron_decision.py")
        if digest_file(code_path) != expected_code:
            raise RuntimeError("Loaded model class differs from reviewed checkpoint source")
        BOOT["native_runtime"] = {"class": type(MODEL).__name__, "module": type(MODEL).__module__,
                                  "custom_code_sha256": expected_code,
                                  "attention_backend": MODEL.model.config._attn_implementation,
                                  "decision_attention_layout": "state_sees_own_question"}
    else:
        raise ValueError("Unknown frozen model family")
    BOOT["status"] = "ready"
    BOOT["ready_at_utc"] = utc_now()


try:
    prepare_runtime()
except Exception as exc:
    BOOT.update(status="blocked", error_type=type(exc).__name__, error=str(exc), ended_at_utc=utc_now())
    print(json.dumps({"canary_startup": BOOT}, ensure_ascii=False, allow_nan=False), flush=True)


@spaces.GPU(duration=30, size="large")
def run_canary(call_id: str) -> str:
    """Execute one frozen synthetic request, once, within the four-request budget.

    Args:
        call_id: Exactly call-01, call-02, call-03 or call-04, in that order.
    Returns:
        A JSON receipt with the exact native request, unmodified response or error,
        measured CUDA hardware and timing, and immutable source/asset digest references.
    """
    if BOOT["status"] != "ready":
        return json.dumps({"status": "blocked", "startup": BOOT}, allow_nan=False)
    reserved, receipt = reserve_call(JOURNAL, call_id, PROTOCOL["call_schedule"], PROTOCOL_SHA256)
    if not reserved:
        return json.dumps({"cached_receipt": True, "receipt": receipt}, allow_nan=False)
    case = next(case for case in PROTOCOL["cases"] if case["case_id"] == receipt["case_id"])
    request = case["request"]
    receipt.update(request=request, request_sha256=hashlib.sha256(json_bytes(request)).hexdigest(),
                   boot_id=BOOT["boot_id"],
                   checkpoint_revision=SPEC["revision"], model_id=SPEC["model_id"],
                   observed_space_source_revision=BOOT["observed_space_source_revision"],
                   sources_lock_sha256=BOOT["sources_lock_sha256"], assets_sha256=BOOT["assets_sha256"],
                   environment_sha256=BOOT["environment_sha256"], started_at_utc=utc_now())
    started = time.perf_counter()
    try:
        properties = torch.cuda.get_device_properties(torch.cuda.current_device())
        receipt["hardware"] = {"name": properties.name, "total_vram_bytes": properties.total_memory,
                               "compute_capability": [properties.major, properties.minor],
                               "torch_cuda": torch.version.cuda}
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
        native_started = time.perf_counter()
        if SPEC["family"] == "base_qev":
            from qev.schema import SystemOneRequest
            response, runtime_meta = MODEL.decide(SystemOneRequest.model_validate(request))
            response = response.model_dump()
        else:
            response = MODEL.system_one(state=request["state"], questions=request["questions"],
                                        tokenizer=TOKENIZER, decision_attention_layout="state_sees_own_question")
            runtime_meta = {"decision_attention_layout": "state_sees_own_question"}
        torch.cuda.synchronize()
        receipt.update(status="response", response=response, error=None, runtime_meta=runtime_meta,
                       native_latency_ms=(time.perf_counter() - native_started) * 1000,
                       peak_cuda_allocated_bytes=torch.cuda.max_memory_allocated(),
                       peak_cuda_reserved_bytes=torch.cuda.max_memory_reserved())
    except Exception as exc:
        receipt.update(status="error", response=None,
                       error={"type": type(exc).__name__, "message": str(exc)})
    receipt.update(ended_at_utc=utc_now(), handler_elapsed_ms=(time.perf_counter() - started) * 1000,
                   qualification_status="unqualified")
    finish_call(JOURNAL, receipt)
    return json.dumps(receipt, ensure_ascii=False, allow_nan=False)


def get_evidence(section: str = "status") -> str:
    """Read captured evidence without invoking the model or allocating a GPU.

    Args:
        section: One of status, assets, environment or receipts.
    Returns:
        The requested JSON evidence section.
    """
    if section == "status":
        result = BOOT
    elif section == "assets":
        result = ASSETS
    elif section == "environment":
        result = ENVIRONMENT
    elif section == "receipts":
        result = read_calls(JOURNAL)
    else:
        raise ValueError("Unknown evidence section")
    return json.dumps(result, ensure_ascii=False, allow_nan=False)


with gr.Blocks(title="Pinned native decision canary") as demo:
    gr.Markdown("# Pinned native decision canary\nTwo synthetic support tickets; four fixed calls. Experimental evidence only.")
    call = gr.Dropdown([row["call_id"] for row in PROTOCOL["call_schedule"]], value="call-01", label="Frozen call")
    output = gr.Textbox(label="Native receipt", lines=12)
    gr.Button("Run frozen call").click(run_canary, call, output, api_name="run_canary", concurrency_limit=1)
    section = gr.Dropdown(["status", "assets", "environment", "receipts"], value="status", label="Evidence section")
    # ZeroGPU's Gradio hook expects the queued path's wrapped gr.Request.
    # This plain CPU handler never calls spaces.GPU or the model.
    gr.Button("Read evidence").click(get_evidence, section, output, api_name="get_evidence")

if __name__ == "__main__":
    demo.queue(default_concurrency_limit=1, max_size=4).launch(mcp_server=True, show_error=True)
