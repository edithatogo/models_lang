"""Finite CUDA canary job. Requires a separately approved paid HF Job launch.

No server, exposed port, credential forwarding, private data, or inference retry.
The bootstrap installs hash-locked wheels and verifies every source file first.
"""

from dataclasses import asdict
from importlib import metadata
import base64
import hashlib
import inspect
import json
import os
from pathlib import Path
import platform
import signal
import time
import zlib

from canary_core import digest_file, json_bytes, memory_observation, utc_now, verify_asset

ROOT = Path(__file__).resolve().parent
MAX_ARTIFACT_BYTES = 1000000


def artifact_lines(value):
    """Bound complete output for HF Jobs' 80KB log and 4KB line limits."""
    raw = json_bytes(value)
    if len(raw) > MAX_ARTIFACT_BYTES:
        raise ValueError("Complete artifact exceeds decoded byte limit")
    encoded = base64.b64encode(zlib.compress(raw, 9)).decode("ascii")
    chunks = [encoded[index:index + 2500] for index in range(0, len(encoded), 2500)]
    rows = [{"kind": "native_canary_artifact", "encoding": "zlib+base64",
             "sha256": hashlib.sha256(raw).hexdigest(), "index": index, "total": len(chunks),
             "data": chunk} for index, chunk in enumerate(chunks)]
    lines = [json.dumps(row, separators=(",", ":")) for row in rows]
    if sum(len(line.encode()) + 1 for line in lines) > 60000 or any(len(line) > 3900 for line in lines):
        raise ValueError("Complete artifact exceeds bounded Jobs log envelope")
    return lines


def planned_records(spec, protocol):
    schedule = {row["call_id"]: row for row in protocol["call_schedule"]}
    cases = {case["case_id"]: case for case in protocol["cases"]}
    rows = []
    for call_id in spec["call_ids"]:
        scheduled = schedule[call_id]
        request = cases[scheduled["case_id"]]["request"]
        rows.append({**scheduled, "request": request,
            "request_sha256": hashlib.sha256(json_bytes(request)).hexdigest(),
            "status": "unattempted", "native_method_entered": False,
            "started_at_utc": None, "ended_at_utc": None, "response": None, "error": None})
    return rows


def write_checkpoint(record, path=None):
    """Atomically retain the complete denominator before/after native calls."""
    record["native_method_calls"] = sum(row["native_method_entered"] for row in record["records"])
    record["completed_native_responses"] = sum(row["status"] == "response" for row in record["records"])
    record["inference_attempted"] = record["native_method_calls"] > 0
    record["inference_executed"] = record["completed_native_responses"] > 0
    raw = json_bytes(record)
    if len(raw) > MAX_ARTIFACT_BYTES:
        raise ValueError("Checkpoint exceeds decoded artifact byte limit")
    target = Path(path) if path is not None else ROOT / "native-canary-checkpoint.json"
    temporary = target.with_suffix(".pending")
    temporary.write_bytes(raw)
    temporary.replace(target)


def _timeout(_signum, _frame):
    raise TimeoutError("Internal canary deadline exceeded")


def run():
    spec_bytes = (ROOT / "job-config.json").read_bytes()
    spec = json.loads(spec_bytes)
    protocol_bytes = (ROOT / "protocol.json").read_bytes()
    protocol = json.loads(protocol_bytes)
    record = {"schema_version": 1, "evidence_kind": "pinned_native_a100_canary",
              "experiment_id": spec["experiment_id"], "protocol_id": protocol["protocol_id"],
              "protocol_sha256": hashlib.sha256(protocol_bytes).hexdigest(),
              "model_id": spec["model_id"], "checkpoint_revision": spec["revision"],
              "planned_call_ids": spec["call_ids"], "status": "starting", "inference_attempted": False,
              "inference_executed": False, "job_config_sha256": hashlib.sha256(spec_bytes).hexdigest(),
              "qualification_status": "unqualified", "data_class": "synthetic",
              "started_at_utc": utc_now(), "records": [], "assets": [],
              "runtime_image": spec["runtime_image"], "runtime_source_commit": os.environ["CANARY_SOURCE_REVISION"],
              "runtime_source": spec["runtime_source"],
              "cross_runtime_limitation": spec["cross_runtime_limitation"]}
    record["records"] = planned_records(spec, protocol)
    write_checkpoint(record)
    signal.signal(signal.SIGALRM, _timeout)
    remaining = int(float(os.environ["CANARY_DEADLINE_EPOCH"]) - time.time())
    if remaining <= 0:
        raise TimeoutError("Bootstrap exhausted the internal deadline")
    signal.alarm(remaining)
    try:
        import torch
        from huggingface_hub import HfApi, snapshot_download

        if len(spec["call_ids"]) != 4 or len(set(spec["call_ids"])) != 4:
            raise ValueError("Invalid frozen request count")
        schedule = {row["call_id"]: row for row in protocol["call_schedule"]}
        if any(call_id not in schedule for call_id in spec["call_ids"]):
            raise ValueError("Call absent from frozen synthetic protocol")
        if record["protocol_sha256"] != spec["protocol_sha256"]:
            raise ValueError("Frozen protocol mismatch")
        for entry in spec["source_files"]:
            if digest_file(ROOT / entry["path"]) != entry["sha256"]:
                raise ValueError("Source byte mismatch: " + entry["path"])
        record["source_files"] = spec["source_files"]
        record["environment"] = {"python": platform.python_version(), "platform": platform.platform(),
            "packages": dict(sorted((dist.metadata["Name"], dist.version) for dist in metadata.distributions()
                                    if dist.metadata.get("Name"))), "torch_cuda": torch.version.cuda}
        for name, expected in spec["package_pins"].items():
            if metadata.version(name).split("+", 1)[0] != expected:
                raise ValueError("Package pin mismatch: " + name)
        if torch.__version__.split("+", 1)[0] != "2.8.0" or torch.version.cuda != "12.8":
            raise ValueError("Pinned image Torch/CUDA mismatch")
        if not torch.cuda.is_available() or torch.cuda.device_count() != 1:
            raise ValueError("Exactly one CUDA device is required")
        properties = torch.cuda.get_device_properties(0)
        record["hardware"] = {"name": properties.name, "total_vram_bytes": properties.total_memory,
                              "compute_capability": [properties.major, properties.minor],
                              "torch_cuda": torch.version.cuda}
        if "A100" not in properties.name or properties.total_memory < 75000000000:
            raise ValueError("The approved route requires one A100 80GB")
        record["memory_before_download"] = memory_observation()
        if record["memory_before_download"]["available_within_limit_bytes"] < spec["minimum_ram_available_bytes"]:
            raise ValueError("Insufficient host RAM")
        import shutil
        record["disk_free_before_download_bytes"] = shutil.disk_usage("/tmp").free
        if record["disk_free_before_download_bytes"] < spec["minimum_disk_free_bytes"]:
            raise ValueError("Insufficient ephemeral storage")
        api = HfApi(token=False)
        model_info = api.model_info(spec["model_id"], revision=spec["revision"], files_metadata=True)
        if model_info.sha != spec["revision"]:
            raise ValueError("Checkpoint revision mismatch")
        remote = {entry.rfilename: entry for entry in model_info.siblings}
        for entry in spec["assets"]:
            if entry["path"] not in remote or remote[entry["path"]].blob_id != entry["git_blob"]:
                raise ValueError("Frozen checkpoint asset inventory mismatch")
        model_path = snapshot_download(spec["model_id"], revision=spec["revision"], token=False,
            allow_patterns=[entry["path"] for entry in spec["assets"]], cache_dir="/tmp/native-job-model", max_workers=2)
        if Path(model_path).name != spec["revision"]:
            raise ValueError("Unexpected local snapshot revision")
        for entry in spec["assets"]:
            record["assets"].append(verify_asset(Path(model_path) / entry["path"], entry, remote[entry["path"]]))
        record["assets_sha256"] = hashlib.sha256(json_bytes(record["assets"])).hexdigest()
        if spec["family"] == "base_qev":
            from qev.engine import DecisionEngine
            from qev.schema import SystemOneRequest
            model = DecisionEngine(model_path, device="cuda", dtype="bfloat16", head_dtype="float32",
                                   fork_mode="batched", max_branch_tokens=4096, max_request_tokens=4096)
            record["native_runtime"] = asdict(model.info)
        elif spec["family"] == "nemotron":
            from transformers import AutoModel, AutoTokenizer
            tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=False, local_files_only=True)
            model = AutoModel.from_pretrained(model_path, trust_remote_code=True, local_files_only=True,
                dtype=torch.bfloat16, attn_implementation="sdpa", low_cpu_mem_usage=True).to("cuda").eval()
            model.decision_config.max_input_tokens = 4096
            source_digest = digest_file(inspect.getfile(type(model)))
            expected_code = next(row["sha256"] for row in record["assets"] if row["path"] == "modeling_nemotron_decision.py")
            if source_digest != expected_code:
                raise ValueError("Loaded model class differs from reviewed source")
            record["native_runtime"] = {"class": type(model).__name__, "custom_code_sha256": source_digest,
                "attention_backend": model.model.config._attn_implementation,
                "decision_attention_layout": "state_sees_own_question"}
        else:
            raise ValueError("Unknown frozen model family")
        record["loaded_at_utc"] = utc_now()
        record["status"] = "running"
        write_checkpoint(record)
        for row in record["records"]:
            request = row["request"]
            row.update(status="in_progress", started_at_utc=utc_now())
            write_checkpoint(record)
            started = time.perf_counter()
            try:
                torch.cuda.synchronize()
                torch.cuda.reset_peak_memory_stats()
                with torch.inference_mode():
                    if spec["family"] == "base_qev":
                        native_request = SystemOneRequest.model_validate(request)
                        row["native_method_entered"] = True
                        record["inference_attempted"] = True
                        write_checkpoint(record)
                        started = time.perf_counter()
                        response, runtime_meta = model.decide(native_request)
                        response = response.model_dump()
                    else:
                        row["native_method_entered"] = True
                        record["inference_attempted"] = True
                        write_checkpoint(record)
                        started = time.perf_counter()
                        response = model.system_one(state=request["state"], questions=request["questions"],
                            tokenizer=tokenizer, decision_attention_layout="state_sees_own_question")
                        runtime_meta = {"decision_attention_layout": "state_sees_own_question"}
                torch.cuda.synchronize()
                elapsed_ms = (time.perf_counter() - started) * 1000
                json_bytes(response)  # Reject non-finite or non-JSON values without changing the answer.
                row.update(status="response", response=response, runtime_meta=runtime_meta,
                           native_latency_ms=elapsed_ms,
                           peak_cuda_allocated_bytes=torch.cuda.max_memory_allocated(),
                           peak_cuda_reserved_bytes=torch.cuda.max_memory_reserved())
                record["inference_executed"] = True
            except Exception as exc:
                row.update(status="error", error={"type": type(exc).__name__, "message": str(exc)})
                raise
            finally:
                row["ended_at_utc"] = utc_now()
                write_checkpoint(record)
        record["status"] = "complete"
    except Exception as exc:
        record.update(status="error", error={"type": type(exc).__name__, "message": str(exc)})
    finally:
        signal.alarm(0)
        record["ended_at_utc"] = utc_now()
        write_checkpoint(record)
        output = ROOT / "native-canary-result.json"
        output.write_bytes(json_bytes(record))
        for line in artifact_lines(record):
            print(line, flush=True)
    return 0 if record["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(run())

