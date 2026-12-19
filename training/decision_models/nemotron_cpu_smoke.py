#!/usr/bin/env python3
"""A tiny random-weight CPU/BF16 software test; never an 8B checkpoint trial."""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
import sys
import time
from urllib.parse import unquote, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

try:
    from .runner_policy import verify_github_context
except ImportError:
    from runner_policy import verify_github_context

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = Path(__file__).with_suffix(".json")
SOURCE_MODEL = "nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16"
SOURCE_REVISION = "23d5cfcfa6df559b92b1d4be81c7d980055f829e"
TOY_ID = "software-only/nemotron-tiny-random-bf16-cpu-v1"
METADATA_FILES = {
    "LICENSE", "NOTICE", "chat_template.jinja", "config.json", "decision.json",
    "decision_attention.py", "decision_template.jinja", "decision_utils.py",
    "modeling_nemotron_decision.py", "special_tokens_map.json",
    "tokenizer.json", "tokenizer_config.json",
}
TINY_OVERRIDES = {
    "hidden_size": 64, "intermediate_size": 128, "num_hidden_layers": 2,
    "num_attention_heads": 4, "num_key_value_heads": 2, "head_dim": 16,
}


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def git_blob(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def load_condition(root: Path = ROOT, manifest_path: Path = MANIFEST) -> dict:
    condition = json.loads(manifest_path.read_bytes())
    if (condition["source_model_id"] != SOURCE_MODEL
            or condition["source_revision"] != SOURCE_REVISION
            or condition["tiny_config_overrides"] != TINY_OVERRIDES
            or condition["attention_layout"] != "state_sees_own_question"
            or condition["attention_backend"] != "sdpa"
            or condition["precision"] != "bfloat16"
            or condition["maximum_software_forward_attempts"] != 24
            or condition["maximum_input_tokens"] != 512
            or condition["full_checkpoint_weights_loaded"] is not False
            or condition["full_checkpoint_inference_attempts"] != 0
            or condition["qualification_status"] != "unqualified"
            or condition["maximum_spend_usd"] != 0):
        raise ValueError("unsupported tiny software condition")
    candidate = (root / condition["candidate_path"]).read_bytes()
    if sha256(candidate) != condition["candidate_sha256"]:
        raise ValueError("candidate inventory changed")
    for prefix in ("asset_receipt", "fixture", "protocol"):
        raw = (root / condition[prefix + "_path"]).read_bytes()
        if git_blob(raw) != condition[prefix + "_git_blob"]:
            raise ValueError(prefix + " frozen bytes changed")
    archived = json.loads((root / condition["asset_receipt_path"]).read_bytes())
    expected = [item for item in archived if item["path"] in METADATA_FILES]
    actual = condition["metadata_assets"]
    if (actual != expected or {item["path"] for item in actual} != METADATA_FILES
            or len(actual) != len(METADATA_FILES)
            or sum(item["bytes"] for item in actual) > 18_000_000):
        raise ValueError("only the exact frozen metadata assets are permitted")
    return condition


def verify_asset(raw: bytes, asset: dict) -> None:
    if (asset["path"] not in METADATA_FILES or len(raw) != asset["bytes"]
            or sha256(raw) != asset["sha256"]):
        raise ValueError("metadata content mismatch: " + asset["path"])
    if asset["verified_as"] == "git_blob_sha1":
        if git_blob(raw) != asset["publisher_content_digest"]:
            raise ValueError("publisher Git blob mismatch")
    elif asset["verified_as"] == "lfs_sha256":
        if sha256(raw) != asset["publisher_content_digest"]:
            raise ValueError("publisher LFS digest mismatch")
    else:
        raise ValueError("unsupported publisher metadata digest")


class PublicMetadataRedirects(HTTPRedirectHandler):
    """No auth, retries or arbitrary redirect destinations for metadata reads."""
    max_redirections = 4
    max_repeats = 1

    def redirect_request(self, request, file, code, message, headers, newurl):
        parsed = urlparse(newurl)
        host = parsed.hostname or ""
        if (parsed.scheme != "https" or parsed.username or parsed.password
                or not (host == "huggingface.co" or host.endswith(".huggingface.co")
                        or host.endswith(".hf.co"))):
            raise ValueError("unexpected public metadata redirect")
        return super().redirect_request(request, file, code, message, headers, newurl)


def fetch_metadata(condition: dict, directory: Path) -> list[dict]:
    directory.mkdir(parents=False, exist_ok=False)
    opener = build_opener(PublicMetadataRedirects())
    result = []
    for asset in condition["metadata_assets"]:
        url = ("https://huggingface.co/" + SOURCE_MODEL + "/resolve/"
               + SOURCE_REVISION + "/" + asset["path"])
        request = Request(url, headers={"User-Agent": "models-lang-tiny-cpu-smoke/1"})
        with opener.open(request, timeout=30) as response:
            raw = response.read(asset["bytes"] + 1)
        verify_asset(raw, asset)
        with (directory / asset["path"]).open("xb") as handle:
            handle.write(raw)
        result.append({"path": asset["path"], "bytes": len(raw), "sha256": sha256(raw)})
    # Local package marker only; the three executed publisher files remain byte-exact.
    (directory / "__init__.py").write_text("", encoding="utf-8")
    return result


def build_toy_requests() -> tuple[dict, list[dict]]:
    from models_lang_decisions.contract import digest_request
    from training.decision_models.freeze_canary import build_bundle

    frozen = build_bundle(SOURCE_MODEL)
    result = []
    for row in frozen["requests"]:
        request = copy.deepcopy(row["request"])
        request["model"] = TOY_ID
        result.append({
            "case_id": row["case_id"],
            "source_request_sha256": row["request_sha256"],
            "request_sha256": digest_request(request),
            "request": request,
        })
    return frozen, result


def normalize_toy_response(request: dict, raw: dict) -> dict:
    from models_lang_decisions.contract import normalize_response

    if set(raw) != {"answers", "usage"}:
        raise ValueError("unexpected pinned native response envelope")
    # This synthetic envelope is only for shared structural/numeric validation.
    # It is not a publisher model echo, trained checkpoint identity or trial ledger.
    envelope = {"model": TOY_ID, "answers": raw["answers"], "usage": raw["usage"]}
    return normalize_response(request, envelope)


def parity(left, right, *, absolute: float, relative: float) -> float:
    """Compare the same request on resident/offloaded tiny weights, not accuracy."""
    if isinstance(left, dict) and isinstance(right, dict) and set(left) == set(right):
        return max((parity(left[key], right[key], absolute=absolute, relative=relative)
                    for key in left), default=0.0)
    if isinstance(left, (int, float)) and not isinstance(left, bool):
        if (not isinstance(right, (int, float)) or isinstance(right, bool)
                or not math.isfinite(left) or not math.isfinite(right)
                or not math.isclose(left, right, abs_tol=absolute, rel_tol=relative)):
            raise ValueError("resident/disk offload numeric parity failed")
        return abs(left - right)
    if type(left) is not type(right) or left != right:
        raise ValueError("resident/disk offload structural parity failed")
    return 0.0


def tensor_digest(tensor, torch) -> str:
    return sha256(tensor.detach().cpu().contiguous().view(torch.uint8).numpy().tobytes())


def random_weights_digest(model, torch) -> str:
    digest = hashlib.sha256()
    for name, tensor in sorted(model.state_dict().items()):
        digest.update(json.dumps([name, str(tensor.dtype), list(tensor.shape)],
                                 separators=(",", ":")).encode())
        digest.update(bytes.fromhex(tensor_digest(tensor, torch)))
    return digest.hexdigest()


def cpu_bf16_parameters(module, torch) -> None:
    parameters = list(module.parameters())
    if not parameters or any(p.device.type != "cpu" or p.dtype != torch.bfloat16
                             for p in parameters):
        raise ValueError("tiny parameters must be actual CPU BF16 tensors")


def installation_provenance(condition: dict) -> list[dict]:
    """Keep observed wheel identities separate from predeclared direct pins."""
    result = []
    for filename in ("cpu-torch-install.json", "cpu-native-install.json"):
        path = Path(os.environ["RUNNER_TEMP"]) / filename
        if not path.is_absolute():
            raise ValueError("absolute installation report path is required")
        value = json.loads(path.read_bytes())
        for entry in value["install"]:
            download = entry["download_info"]
            digest = download["archive_info"]["hashes"]["sha256"]
            if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                raise ValueError("installation report lacks an exact wheel SHA256")
            result.append({
                "name": entry["metadata"]["name"],
                "version": entry["metadata"]["version"],
                "url": download["url"], "sha256": digest,
            })
    by_name = {entry["name"].lower(): entry for entry in result}
    for name, source in condition["runtime_package_provenance"].items():
        selected = by_name[name]
        if selected["version"] != source["version"]:
            raise ValueError("installation report direct version mismatch")
        if name == "torch":
            parsed = urlparse(selected["url"])
            if (parsed.scheme != "https" or parsed.hostname not in ("download.pytorch.org", "download-r2.pytorch.org")
                    or unquote(parsed.path).rsplit("/", 1)[-1] != source["wheel_filename"]):
                raise ValueError("expected the explicit official CPU Torch wheel")
        elif (selected["url"].split("#", 1)[0] != source["wheel_url"]
              or selected["sha256"] != source["wheel_sha256"]):
            raise ValueError("direct runtime wheel identity mismatch")
    return result


def run_smoke(report: dict, condition: dict, work: Path, checkpoint) -> None:
    """Only the guarded public workflow calls this runtime-loading function."""
    import torch
    import accelerate
    from accelerate.hooks import ModelHook, add_hook_to_module
    from transformers import AutoTokenizer, Ministral3Config

    report["stage"] = "runtime_identity"
    versions = {name: importlib.metadata.version(name)
                for name in condition["runtime_pins"]}
    if versions != condition["runtime_pins"]:
        raise ValueError("installed CPU runtime versions differ from condition")
    if (sys.version_info[:2] != (3, 12) or platform.machine() != "x86_64"
            or torch.version.cuda is not None or torch.cuda.is_available()):
        raise ValueError("only the reviewed Python 3.12 x86_64 CPU wheel is permitted")
    report["runtime"] = {
        "versions": versions, "python": platform.python_version(),
        "architecture": platform.machine(), "torch_cuda_build": torch.version.cuda,
        "cuda_available": torch.cuda.is_available(),
        "observed_installation_archives": installation_provenance(condition),
        "installed_packages": sorted(
            [{"name": d.metadata["Name"], "version": d.version}
             for d in importlib.metadata.distributions()], key=lambda d: d["name"].lower()),
    }
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.manual_seed(condition["random_seed"])
    torch.use_deterministic_algorithms(True)

    report["stage"] = "verified_metadata_download"
    source = work / "nemotron_pinned_source"
    report["metadata_assets"] = fetch_metadata(condition, source)
    # Offline flags are checked before importing any publisher code or tokenizer.
    if (os.environ.get("HF_HUB_OFFLINE") != "1"
            or os.environ.get("HF_HUB_DISABLE_IMPLICIT_TOKEN") != "1"):
        raise ValueError("offline no-token runtime flags are required")
    sys.path.insert(0, str(work))
    native = importlib.import_module("nemotron_pinned_source.modeling_nemotron_decision")
    tokenizer = AutoTokenizer.from_pretrained(
        source, local_files_only=True, trust_remote_code=False)
    published_config = json.loads((source / "config.json").read_bytes())
    if published_config["vocab_size"] != 131072:
        raise ValueError("unexpected published vocabulary")
    tiny_config = copy.deepcopy(published_config)
    tiny_config.update(TINY_OVERRIDES)
    tiny_config["_attn_implementation"] = "sdpa"
    config = Ministral3Config.from_dict(tiny_config)
    config._attn_implementation = "sdpa"
    report["stage"] = "tiny_random_initialization"
    model = native.NemotronForDecision(config).to(device="cpu", dtype=torch.bfloat16).eval()
    model.decision_config = type(model.decision_config).from_pretrained(
        source, local_files_only=True)
    if (model.decision_config.decision_attention_layout != "state_sees_own_question"
            or model.model.config._attn_implementation != "sdpa"):
        raise ValueError("native attention condition drift")
    cpu_bf16_parameters(model, torch)
    report["tiny_model"] = {
        "model_id": TOY_ID, "identity_kind": "synthetic_seeded_random_weights",
        "trained_checkpoint_weights_loaded": False,
        "random_seed": condition["random_seed"],
        "parameter_count": sum(p.numel() for p in model.parameters()),
        "vocab_size": model.config.vocab_size, "config": model.config.to_dict(),
        "weights_sha256": random_weights_digest(model, torch),
        "embedding_device": str(model.get_input_embeddings().weight.device),
        "embedding_dtype": str(model.get_input_embeddings().weight.dtype),
    }
    if report["tiny_model"]["parameter_count"] > 20_000_000:
        raise ValueError("tiny parameter budget exceeded")

    records = report["records"]
    checkpoint(report)
    baseline = {}

    def before_forward(module, inputs):
        report["software_forward_attempts"] += 1
        if not report["software_forward_successes"]:
            report["inference_executed"] = None
            report["runner_context"]["inference_executed"] = None
        checkpoint(report)
        if report["software_forward_attempts"] > condition["maximum_software_forward_attempts"]:
            raise ValueError("tiny forward budget exceeded")

    def after_forward(module, inputs, output):
        report["software_forward_successes"] += 1
        report["inference_executed"] = True
        report["runner_context"]["inference_executed"] = True
        checkpoint(report)

    model.register_forward_pre_hook(before_forward)
    model.register_forward_hook(after_forward)
    block = model.model.layers[1]
    if type(block).__name__ != "Ministral3DecoderLayer":
        raise ValueError("unexpected native decoder block class")
    original_block = {name: tensor_digest(p, torch) for name, p in block.named_parameters()}

    class OffloadAudit(ModelHook):
        def pre_forward(self, module, *args, **kwargs):
            cpu_bf16_parameters(module, torch)
            if {name: tensor_digest(p, torch) for name, p in module.named_parameters()} != original_block:
                raise ValueError("disk block changed the tiny baseline weights")
            report["offload"]["cpu_bf16_block_entries"] += 1
            checkpoint(report)
            return args, kwargs

        def post_forward(self, module, output):
            if any(p.device.type != "meta" for p in module.parameters()):
                raise ValueError("forced disk block did not return to meta storage")
            report["offload"]["meta_block_exits"] += 1
            checkpoint(report)
            return output

    for row in records:
        report["stage"] = row["phase"] + ":" + row["case_id"]
        if row["phase"] == "disk_offload_cpu" and "offload" not in report:
            offload = work / "tiny-weight-offload"
            device_map = {
                "model.embed_tokens": "cpu", "model.layers.0": "cpu",
                "model.layers.1": "disk", "model.norm": "cpu",
                "model.rotary_emb": "cpu", "lm_head": "cpu",
            }
            model = accelerate.dispatch_model(
                model, device_map=device_map, offload_dir=str(offload), force_hooks=True,
                preload_module_classes=["Ministral3DecoderLayer"])
            hook = getattr(block, "_hf_hook", None)
            if (not getattr(hook, "offload", False)
                    or not getattr(hook, "place_submodules", False)
                    or any(p.device.type != "meta" for p in block.parameters())):
                raise ValueError("requested disk offload was not actually installed")
            index = json.loads((offload / "index.json").read_bytes())
            expected_names = {"model.layers.1." + name for name in original_block}
            if set(index) != expected_names:
                raise ValueError("unexpected offload file inventory")
            artifacts = []
            for name, digest in original_block.items():
                key = "model.layers.1." + name
                raw = (offload / (key + ".dat")).read_bytes()
                if sha256(raw) != digest or index[key]["dtype"] != "bfloat16":
                    raise ValueError("offload bytes differ from the original tiny BF16 block")
                artifacts.append({"name": key, "sha256": sha256(raw), "bytes": len(raw)})
            report["offload"] = {
                "device_map": device_map, "idle_block_device": "meta",
                "preload_module_classes": ["Ministral3DecoderLayer"],
                "whole_block_offload_hook": True,
                "embedding_device": str(model.get_input_embeddings().weight.device),
                "embedding_dtype": str(model.get_input_embeddings().weight.dtype),
                "weight_files": artifacts, "cpu_bf16_block_entries": 0, "meta_block_exits": 0,
            }
            cpu_bf16_parameters(model.get_input_embeddings(), torch)
            add_hook_to_module(block, OffloadAudit(), append=True)
            checkpoint(report)

        request = row["request"]
        # Verify native preparation before forwarding; no truncation or alternate layout.
        batches = model.prepare_decisions(
            {"state": request["state"], "questions": request["questions"]},
            tokenizer=tokenizer, decision_attention_layout="state_sees_own_question")
        if (len(batches) != 3 or any(
                batch.model_inputs["input_ids"].numel() > condition["maximum_input_tokens"]
                or "decision_layout" in batch.model_inputs
                for batch in batches)):
            raise ValueError("unexpected own-question native preparation")
        row["prepared_token_counts"] = [b.model_inputs["input_ids"].numel() for b in batches]
        report["software_request_attempts"] += 1
        row["status"] = "in_progress_unknown_if_interrupted"
        report["software_call_state"] = "in_progress_unknown_if_interrupted"
        if not report["software_forward_successes"]:
            report["inference_executed"] = None
            report["runner_context"]["inference_executed"] = None
        checkpoint(report)
        started = time.monotonic()
        with torch.inference_mode():
            raw = model.system_one(
                state=request["state"], questions=request["questions"], tokenizer=tokenizer,
                decision_attention_layout="state_sees_own_question")
        row["elapsed_ms"] = (time.monotonic() - started) * 1000
        row["raw_response_repr"] = repr(raw)
        checkpoint(report)
        json.dumps(raw, allow_nan=False)  # Non-JSON values fail, rather than being rewritten.
        row["raw_response"] = raw
        checkpoint(report)
        normalized = normalize_toy_response(request, raw)
        row["normalized_toy_response"] = normalized
        if row["phase"] == "resident_cpu":
            baseline[row["case_id"]] = normalized
        else:
            row["parity_max_absolute_error"] = parity(
                baseline[row["case_id"]], normalized,
                absolute=condition["parity"]["absolute_tolerance"],
                relative=condition["parity"]["relative_tolerance"])
        row["status"] = "response"
        report["software_call_state"] = "between_calls"
        checkpoint(report)

    if (report["software_forward_attempts"] != 24
            or report["software_forward_successes"] != 24
            or report["offload"]["cpu_bf16_block_entries"] != 12
            or report["offload"]["meta_block_exits"] != 12):
        raise ValueError("incomplete measured forward/offload denominator")
    report["stage"] = "complete"
    report["software_call_state"] = "complete"
    report["status"] = "passed"
    checkpoint(report)


def write_receipt(handle, report: dict) -> None:
    handle.seek(0)
    json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
    handle.write("\n")
    handle.truncate()
    handle.flush()
    os.fsync(handle.fileno())


def checkpoint_receipt(path: Path, report: dict, emitted_raw: set) -> None:
    """Keep an atomic local snapshot and bounded, flushed CI-log observations."""
    temporary = path.with_name(path.name + ".checkpoint")
    with temporary.open("x", encoding="utf-8") as handle:
        write_receipt(handle, report)
    os.replace(temporary, path)
    descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    identity = {
        "evidence_kind": "software_cpu_offload_smoke_checkpoint",
        "condition_sha256": report["condition_sha256"],
        "checkout_sha": report["checkout_sha"],
        "run_url": report["runner_context"]["run_url"],
        "tiny_model_id": TOY_ID,
        "tiny_weights_sha256": report.get("tiny_model", {}).get("weights_sha256"),
        "trained_checkpoint_weights_loaded": False,
        "full_checkpoint_inference_attempts": 0,
    }
    print(json.dumps({
        **identity, "status": report["status"], "stage": report.get("stage"),
        "software_call_state": report["software_call_state"],
        "inference_executed": report["inference_executed"],
        "software_request_attempts": report["software_request_attempts"],
        "software_forward_attempts": report["software_forward_attempts"],
        "software_forward_successes": report["software_forward_successes"],
        "counts_are_checkpoint_lower_bounds": report["status"] != "passed",
        "rows": [{"phase": row["phase"], "case_id": row["case_id"], "status": row["status"]}
                 for row in report["records"]],
    }, allow_nan=False), flush=True)
    for row in report["records"]:
        key = (row["phase"], row["case_id"])
        if row.get("raw_response") is not None and key not in emitted_raw:
            print(json.dumps({
                **identity, "evidence_kind": "software_cpu_offload_raw_response_checkpoint",
                "phase": row["phase"], "case_id": row["case_id"],
                "request_sha256": row["request_sha256"],
                "normalization_pending": row["status"] != "response",
                "raw_response": row["raw_response"],
            }, ensure_ascii=False, allow_nan=False), flush=True)
            emitted_raw.add(key)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    args = parser.parse_args()
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
    context = verify_github_context(event, os.environ)
    context["scope"] = "tiny_random_weights_cpu_software_smoke"
    condition = load_condition()
    frozen, requests = build_toy_requests()
    report = {
        "schema_version": 1, "evidence_kind": "software_cpu_offload_smoke",
        "condition_id": condition["condition_id"], "status": "incomplete",
        "runner_context": context, "checkout_sha": os.environ.get("GITHUB_SHA"),
        "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "source_revision": SOURCE_REVISION,
        "condition_sha256": sha256(MANIFEST.read_bytes()),
        "probe_sha256": sha256(Path(__file__).read_bytes()),
        "trained_checkpoint_weights_loaded": False, "full_checkpoint_weights_loaded": False,
        "full_checkpoint_inference_attempts": 0, "full_checkpoint_execution_admitted": False,
        "software_request_attempts": 0, "software_forward_attempts": 0,
        "software_forward_successes": 0, "inference_executed": False,
        "qualification_status": "unqualified", "maximum_spend_usd": 0,
        "accuracy_evaluated": False, "software_call_state": "not_started",
        "interruption_semantics": "In-progress rows have unknown terminal outcome; counters are durable lower bounds until complete.",
        "input_provenance": {
            "protocol_sha256": frozen["protocol_sha256"],
            "fixture_sha256": frozen["fixture_sha256"],
            "source_checkpoint_used_only_for_source_and_inputs": SOURCE_REVISION,
            "expected_answers_used": False,
        },
        "records": [
            {"phase": phase, **row, "status": "not_attempted", "raw_response": None}
            for phase in ("resident_cpu", "disk_offload_cpu") for row in requests
        ],
    }
    # Reserve before metadata access or software callbacks; interruption leaves a marker.
    with args.output.open("x", encoding="utf-8") as handle:
        write_receipt(handle, report)
    emitted_raw = set()
    checkpoint = lambda value: checkpoint_receipt(args.output, value, emitted_raw)
    try:
        args.work.mkdir(parents=False, exist_ok=False)
        run_smoke(report, condition, args.work, checkpoint)
    except Exception as error:
        report["status"] = "failed"
        report["error_type"] = type(error).__name__
        report["error"] = str(error)[:2000]
        for row in report["records"]:
            if row["status"] == "in_progress_unknown_if_interrupted":
                row["status"] = "error"
                row["error_type"] = type(error).__name__
    checkpoint(report)
    print(json.dumps(report, ensure_ascii=False, allow_nan=False))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
