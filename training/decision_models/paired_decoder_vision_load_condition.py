"""Disabled four-asset vision preparation and three-profile load readiness.

No image encoding, completion, sampled-path admission or vision qualification.
Reuse the existing attested runtime/reader, owned-process observer and exporter.
The receiver/workflow is present but held until actual source receiving and
a separate activation receipt. No activation identity is populated here.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time

from . import freeze_paired_decoder_extensions as extension
from . import paired_decoder_llama_adapter as adapter
from . import paired_decoder_llama_session as session
from . import paired_decoder_load_condition as acquisition
from . import paired_decoder_load_only as load
from . import paired_decoder_supervisor as supervisor
from . import paired_decoder_vision_admission as admission
from .freeze_paired_decoder_canary import _digest, canonical_input
from .liquid_cpu_canary import checkpoint
from .paired_decoder_native_condition import _file_identity
from .score_paired_decoder_native import _strict_json

ROOT = acquisition.ROOT
MODULE = __package__ + ".paired_decoder_vision_load_condition"
CONDITION_FILE = Path(__file__).with_suffix(".json")
CONDITION_SHA256 = "983c9a1b3e61b033755ea2a787eb28825b08d50c3d011985bc989bc67b0e9f79"
NATIVE_VISION_LOAD_ENABLED = False
METHODS = ("standard", "dflash2", "dspark")
ROLES = ("target", "projector", "dflash2", "dspark")


def read_condition(path: Path = CONDITION_FILE) -> dict:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CONDITION_SHA256:
        raise ValueError("vision load condition differs from reviewed source")
    value = _strict_json(raw)
    parent = acquisition.read_condition()
    if (value["methods"] != list(METHODS) or tuple(value["assets"]) != ROLES
            or type(value["execution_enabled"]) is not bool
            or (value["received_activation"] is not None and not isinstance(value["received_activation"], dict))
            or value["acquisition_condition_sha256"] != acquisition.CONDITION_SHA256
            or value["bounds"] != parent["bounds"]
            or value["intended_use_confirmation"] != parent["intended_use_confirmation"]):
        raise ValueError("vision load scope or inherited resource bounds differ")
    for name in ("frozen_protocol", "historical_asset_receipt"):
        key = name + "_path" if name == "frozen_protocol" else name
        if hashlib.sha256((ROOT / value[key]).read_bytes()).hexdigest() != value[name + "_sha256"]:
            raise ValueError("received vision input differs: " + name)
    inputs = extension.read_inputs()
    frozen = extension.build_plans(inputs)[1]
    target = value["assets"]["target"]
    if (target["id"], target["revision"], target["path"]) != (
            frozen["target"]["id"], frozen["target"]["revision"], frozen["target"]["asset_path"]):
        raise ValueError("vision target differs from frozen extension")
    projector = value["assets"]["projector"]
    if (projector["id"], projector["revision"], projector["path"], projector["size_bytes"]) != (
            target["id"], target["revision"], frozen["projection"]["asset_path"], frozen["projection"]["size_bytes"]):
        raise ValueError("vision projector differs from frozen extension")
    catalogue = inputs["greedy"]["catalogue"]
    by_id = {row["hf_model_id"]: row for row in catalogue["models"] + catalogue["speculative_drafters"]}
    for role, asset in value["assets"].items():
        if by_id[asset["id"]]["licence_hub_oid"] != asset["licence"]["git_blob"]:
            raise ValueError("vision licence differs from pinned catalogue")
        if role in METHODS[1:]:
            spec = next(row for row in frozen["conditions"] if row["method"] == role)
            if (asset["id"], asset["revision"], asset["path"]) != (
                    spec["drafter_id"], spec["drafter_revision"], spec["drafter_asset_path"]):
                raise ValueError("vision head differs from frozen extension")
    return value


def plan() -> dict:
    condition = read_condition()
    frozen = extension.build_plans(extension.read_inputs())
    activation = None if condition["received_activation"] is None else admission.load_activation(condition)
    return {
        "evidence_kind": "prospective_vision_load_only_plan", "condition": condition,
        "condition_sha256": CONDITION_SHA256,
        "execution_enabled": NATIVE_VISION_LOAD_ENABLED is True and condition["execution_enabled"] is True and activation is not None,
        "activation_received": activation is not None, "activation": activation,
        "collector_source_sha256": admission.source_bindings(),
        "budget_derivation": budget_derivation(condition), "planned_load_conditions": list(METHODS),
        "planned_condition_count": 3, "asset_bytes": sum(a["size_bytes"] for a in condition["assets"].values()),
        "runtime": acquisition.read_condition()["runtime"],
        "frozen_extension_plan_sha256": _digest(frozen),
        "planned_vision_pairs": {"greedy": 32, "sampled": 128},
        "planned_vision_arm_slots": {"greedy": 64, "sampled": 256},
        "observations": [], "inference_attempts": 0, "image_encoding_attempts": 0,
        "preprocessing_verified": False, "vision_dspark_sampled_support": "unknown",
        "native_qualification": False, "admission": "none",
    }


def budget_derivation(condition: dict) -> dict:
    per_profile = sum(condition["bounds"][name] for name in ("ready_seconds", "task_seconds", "cleanup_seconds", "rest_seconds"))
    terminal = condition["terminal_reserve_seconds"]
    return {"per_profile_phase_seconds": per_profile, "all_profile_phase_seconds": 3 * per_profile,
            "bounded_preparation_call_seconds": 25 * len(acquisition.read_condition()["reader"]["files"])
                + 60 + 120 + 30 + 90 + 60 + 30 + 40 + 4 * (25 + 100 + 55),
            "terminal_reserve_seconds": terminal,
            "preparation_allowance_seconds": condition["bounds"]["overall_seconds"] - 3 * per_profile - terminal,
            "completion_guaranteed": False}


def _require_enabled() -> dict:
    if NATIVE_VISION_LOAD_ENABLED is not True:
        raise ValueError("native vision load execution is held")
    condition = read_condition()
    if condition["execution_enabled"] is not True or condition["received_activation"] is None:
        raise ValueError("native vision load execution is held")
    admission.load_activation(condition)
    return condition


def launch_plan(method: str) -> dict:
    condition = read_condition()
    if method not in METHODS:
        raise ValueError("unknown fixed vision load profile")
    inputs = extension.read_inputs()["greedy"]
    text = adapter.arm_plan(inputs, load.load_ordinals(inputs)[method])
    return {
        "evidence_kind": "held_vision_load_launch", "execution_enabled": False, "admission": "none",
        "method": method, "condition_sha256": CONDITION_SHA256,
        "runtime_revision": adapter.RUNTIME_REVISION, "binary_sha256": adapter.BINARY_SHA256,
        "target": copy.deepcopy(condition["assets"]["target"]),
        "projector": copy.deepcopy(condition["assets"]["projector"]),
        "drafter": copy.deepcopy(condition["assets"][method]) if method != "standard" else None,
        "common_args": list(adapter.COMMON_ARGS), "draft_args": text["draft_args"],
        "decoder_mode": text["decoder_mode"], "projector_args": ["--no-mmproj-offload"],
        "inference_attempts": 0, "image_encoding_attempts": 0,
    }


def prepare_launch(method: str, runtime: Path, assets: Path, home: Path) -> dict:
    """Verify existing local bytes and return an inert projector-aware launch."""
    proposed = launch_plan(method)
    launch = session.prepare_validated_arm_launch(proposed, runtime, assets, home)
    projector = proposed["projector"]
    path = session._file(session._directory(assets), projector["path"])
    witness = adapter.verify_file(path, projector["size_bytes"], projector["sha256"])
    launch["assets"]["projector"] = {**projector, **witness, "local_path": str(path)}
    launch["argv"] += ["--mmproj", str(path), *proposed["projector_args"]]
    return launch


def _field(field) -> dict:
    if field is None:
        return {"present": False, "value": None, "value_status": "unavailable", "size_bytes": 0,
                "sha256": None}
    digest, size = hashlib.sha256(), 0
    for part in field.parts:
        raw = part.tobytes()
        size += len(raw)
        digest.update(raw)
    value = field.contents()
    if hasattr(value, "tolist"):
        value = value.tolist()
    scalar = lambda x: type(x) in (str, bool, int) or type(x) is float and math.isfinite(x)
    supported = scalar(value) or (isinstance(value, list) and len(value) <= 64 and all(map(scalar, value)))
    if supported and len(json.dumps(value, ensure_ascii=False).encode()) > 4096:
        supported = False
    return {"present": True, "value": value if supported else None,
            "value_status": "observed" if supported else "not_projected",
            "size_bytes": size, "sha256": digest.hexdigest()}


def metadata(source: Path, assets: Path, role: str, output: Path) -> None:
    """Read exact GGUF metadata; projector fields are not tokenizer evidence."""
    import gguf
    import numpy
    import yaml

    condition, parent = read_condition(), acquisition.read_condition()
    if role not in ROLES:
        raise ValueError("unknown vision metadata role")
    if (list(sys.version_info[:2]) != parent["reader"]["python_version"]
            or numpy.__version__ != "2.5.5" or yaml.__version__ != "6.0.5"
            or not Path(gguf.__file__).resolve().is_relative_to((source / "gguf-py").resolve())):
        raise ValueError("actual pinned vision reader environment differs")
    identity = condition["assets"][role]
    asset = session._file(session._directory(assets), identity["path"])
    adapter.verify_file(asset, identity["size_bytes"], identity["sha256"])
    licence = identity["licence"]
    adapter.verify_file(session._file(assets, role + "-LICENSE"), licence["bytes"], licence["sha256"])
    reader = gguf.GGUFReader(str(asset), mode="r")
    fields = reader.fields
    non_tokenizer = {key: _field(value) for key, value in sorted(fields.items())
                     if not key.startswith("tokenizer.")}
    witness = None if role == "projector" else adapter.tokenizer_witness(fields)
    if role == "target" and (witness is None or not witness.get("chat_template_sha256")):
        raise ValueError("vision target tokenizer/template witness unavailable")
    result = {
        "evidence_kind": "observed_read_only_vision_gguf_metadata", "role": role,
        "asset": identity, "licence_sha256": licence["sha256"],
        "reader_revision": adapter.RUNTIME_REVISION, "python": sys.version,
        "numpy": numpy.__version__, "pyyaml": yaml.__version__, "tensor_count": len(reader.tensors),
        "metadata_fields": non_tokenizer, "tokenizer_witness": witness,
        "tokenizer_scope": "not_applicable_projector" if role == "projector" else "observed_if_present",
        "dspark_markov_context_field": _field(fields.get("dflash.has_markov_context")) if role == "dspark" else None,
        "preprocessing_verified": False, "vision_dspark_sampled_support": "unknown",
        "model_loaded": False, "inference_attempts": 0, "image_encoding_attempts": 0, "admission": "none",
    }
    if len(json.dumps(result, ensure_ascii=False, allow_nan=False).encode()) > 1024 * 1024:
        raise ValueError("vision metadata exceeds existing evidence bound")
    checkpoint(output, result, exclusive=True)


def prepare(work: Path, end: float) -> tuple[Path, Path, dict]:
    """Prepare only the fixed four assets using existing bounded acquisition."""
    condition, parent = read_condition(), acquisition.read_condition()
    runtime, assets, python, environment = acquisition.prepare_runtime_reader(work, parent, end)
    source, evidence = work / "private/source", work / "evidence"
    records = {}
    for role, identity in condition["assets"].items():
        base = "https://huggingface.co/" + identity["id"] + "/resolve/" + identity["revision"] + "/"
        acquisition.acquire_asset(base + "LICENSE", assets / (role + "-LICENSE"), identity["licence"],
                                  min(end, time.monotonic() + 25))
        acquisition.acquire_asset(base + identity["path"], assets / identity["path"],
                                  {"bytes": identity["size_bytes"], "sha256": identity["sha256"]},
                                  min(end, time.monotonic() + 100))
        output = evidence / ("metadata-" + role + ".json")
        acquisition._command([python, "-B", "-m", MODULE, "metadata", "--source", str(source),
                              "--assets", str(assets), "--role", role, "--output", str(output)],
                             evidence / ("metadata-" + role + ".log"), end, 55, env=environment)
        records[role] = _strict_json(output.read_bytes())
        if (records[role].get("asset") != identity or records[role].get("role") != role
                or records[role].get("model_loaded") is not False
                or type(records[role].get("inference_attempts")) is not int
                or records[role]["inference_attempts"] != 0
                or type(records[role].get("image_encoding_attempts")) is not int
                or records[role]["image_encoding_attempts"] != 0
                or records[role].get("vision_dspark_sampled_support") != "unknown"):
            raise ValueError("observed vision metadata identity differs")
    return runtime, assets, records["target"]["tokenizer_witness"]


def properties_witness(props: dict, metadata: dict, native_launch: dict | None) -> dict:
    result = load.load_properties_witness(props, metadata, native_launch)
    modalities = props.get("modalities")
    if (not isinstance(modalities, dict) or set(modalities) != {"vision", "video", "audio"}
            or any(type(value) is not bool for value in modalities.values()) or modalities["vision"] is not True
            or not isinstance(props.get("media_marker"), str) or not props["media_marker"]):
        raise ValueError("reported vision capability or media marker unavailable")
    projector = None
    if native_launch is not None:
        projector = native_launch["assets"]["projector"]
        argv = native_launch["argv"]
        if (argv.count("--mmproj") != 1 or argv.index("--mmproj") + 1 >= len(argv)
                or argv[argv.index("--mmproj") + 1] != projector["local_path"]
                or argv.count("--no-mmproj-offload") != 1):
            raise ValueError("verified CPU projector launch binding unavailable")
    result["vision_load_witness"] = {
        "reported_modalities": copy.deepcopy(modalities), "reported_media_marker": props["media_marker"],
        "projector_sha256": projector["sha256"] if projector else None,
        "image_encoding_observed": False, "preprocessing_verified": False,
        "vision_dspark_sampled_support": "unknown",
    }
    return result


def decoder_log_witness(raw: bytes, method: str) -> dict:
    """Retain effective flag if the bounded actual log reports it; no admission."""
    if len(raw) > 4 * 1024 * 1024 or method not in METHODS:
        raise ValueError("invalid bounded vision load diagnostic")
    matches = re.findall(rb"common_speculative_impl_draft_dspark: - sample_from_anchor=(true|false), has_markov_context=(true|false)(?:\r?\n|$)", raw)
    observed = method == "dspark" and len(matches) == 1
    return {"status": "observed" if observed else "unknown" if method == "dspark" else "not_applicable",
            "effective_has_markov_context": matches[0][1] == b"true" if observed else None,
            "diagnostic_sha256": hashlib.sha256(raw).hexdigest(),
            "vision_dspark_sampled_support": "unknown", "draft_activity_verified": False}


def observe_fixture(metadata: dict, work: Path, *, spawn, port: int, budget_end: float,
                    sample=supervisor.sample_resources, limits=supervisor.Limits()) -> dict:
    """Owned inert readiness fixture; no native model or encoded image witness."""
    return load.observe_validated_load(
        metadata, work, frozen_plan_sha256=_digest(plan()), template_fixtures=[],
        spawn=spawn, port=port, budget_end=budget_end, sample=sample, limits=limits,
        native_launch=None, properties_witness=properties_witness)


def run_modes(work: Path, runtime: Path, assets: Path, target: dict, end: float) -> dict:
    _require_enabled()
    evidence, home = work / "evidence", work / "private/home"
    for method in METHODS:
        launch = prepare_launch(method, runtime, assets, home)
        checkpoint(evidence / (method + "-launch.json"), launch, exclusive=True)
        checkpoint(evidence / (method + "-start.json"), {"method": method, "controller_invoked": True,
                                                        "launch_sha256": _digest(launch)}, exclusive=True)
        directory = evidence / method

        def spawn():
            with (directory / "server.log").open("xb") as log:
                return subprocess.Popen(launch["argv"], env=launch["environment"], cwd=home,
                                        stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                        start_new_session=True)

        report = load.observe_validated_load(
            target, directory, frozen_plan_sha256=_digest(plan()), template_fixtures=[], spawn=spawn,
            port=9931, budget_end=end, sample=supervisor.sample_resources, limits=supervisor.Limits(),
            native_launch=launch, properties_witness=properties_witness)
        log = directory / "server.log"
        try:
            with log.open("rb") as stream:
                raw = stream.read(4 * 1024 * 1024 + 1)
            report["decoder_runtime_witness"] = decoder_log_witness(raw, method)
        except (OSError, ValueError) as error:
            report["decoder_runtime_witness"] = {
                "status": "unavailable", "effective_has_markov_context": None,
                "diagnostic_sha256": None, "vision_dspark_sampled_support": "unknown",
                "draft_activity_verified": False,
                "reason": type(error).__name__ + ": " + str(error)[:300],
            }
            if report["status"] == "completed":
                report.update(status="failed", reason="bounded_decoder_diagnostic_unavailable")
        checkpoint(directory / "result.json", report)
        result = finalize(work)
        row = next(row for row in result["conditions"] if row["method"] == method)
        if row["status"] != "completed":
            return result
    return result


def finalize(work: Path) -> dict | None:
    path = work / "evidence/receipt.json"
    if not path.exists():
        return None
    receipt = _strict_json(path.read_bytes())
    if (receipt.get("evidence_kind") != "native_vision_load_only_condition_receipt"
            or receipt.get("condition_sha256") != CONDITION_SHA256
            or receipt.get("condition") != read_condition()
            or type(receipt.get("planned_condition_count")) is not int
            or receipt["planned_condition_count"] != 3
            or type(receipt.get("image_encoding_attempts")) is not int
            or receipt["image_encoding_attempts"] != 0
            or type(receipt.get("inference_attempts")) is not int
            or receipt["inference_attempts"] != 0
            or receipt.get("vision_dspark_sampled_support") != "unknown"
            or receipt.get("preprocessing_verified") is not False
            or receipt.get("native_qualification") is not False
            or receipt.get("admission") != "none"):
        raise ValueError("vision load receipt differs from held condition")
    for method in METHODS:
        child = work / "evidence" / method / "result.json"
        if child.exists():
            row = _strict_json(child.read_bytes())
            if row.get("status") == "completed":
                witness = row.get("vision_load_witness", {})
                if (witness.get("reported_modalities", {}).get("vision") is not True
                        or witness.get("image_encoding_observed") is not False
                        or witness.get("preprocessing_verified") is not False
                        or witness.get("projector_sha256") != read_condition()["assets"]["projector"]["sha256"]
                        or row.get("prompt_witnesses") != {}):
                    raise ValueError("complete vision load lacks its bounded properties witness")
    return acquisition.finalize(work)


def finalize_receipt(work: Path) -> dict | None:
    """Bind the existing three-profile result and bounded complete export."""
    report = finalize(work)
    if report is None:
        return None
    condition, evidence = read_condition(), work / "evidence"
    if not isinstance(report.get("context"), dict) or not isinstance(report.get("collector_source_sha256"), dict):
        raise ValueError("vision source and execution context receipt required")
    context = report["context"]
    source, run_id = context.get("checked_out_source_sha"), context.get("run_id")
    if (context.get("scope") != "native_vision_load_only_no_image_encoding_or_inference"
            or context.get("maximum_spend_usd") != 0 or type(context.get("maximum_spend_usd")) is not int
            or context.get("image_encoding_executed") is not False or context.get("inference_executed") is not False
            or context.get("repository") != "edithatogo/models_lang" or context.get("runner_label") != "ubuntu-24.04"
            or type(context.get("run_attempt")) is not int or context["run_attempt"] != 1
            or not isinstance(source, str) or re.fullmatch(r"[0-9a-f]{40}", source) is None
            or not isinstance(run_id, str) or not run_id.isascii() or not run_id.isdecimal()
            or context.get("workflow_ref") != "edithatogo/models_lang/" + admission.WORKFLOW_PATH + "@refs/heads/main"
            or context.get("workflow_sha") != context.get("checked_out_source_sha")):
        raise ValueError("vision execution context differs from its fixed scope")
    paths = [path for path in sorted(evidence.rglob("*"))
             if path.is_file() and path.suffix in (".json", ".log")
             and path not in (evidence / "receipt.json", evidence / "evidence-manifest.json")]
    if any(path.is_symlink() for path in paths):
        raise ValueError("indirect vision evidence entry is not retained")
    files = [_file_identity(path, evidence) for path in paths]
    manifest = {"schema_version": 1, "evidence_kind": "native_vision_load_evidence_manifest",
                "condition_sha256": CONDITION_SHA256, "context": context,
                "collector_source_sha256": report["collector_source_sha256"], "files": files,
                "image_encoding_attempts": 0, "inference_attempts": 0, "admission": "none"}
    manifest_path = evidence / "evidence-manifest.json"
    checkpoint(manifest_path, manifest)
    identity = _file_identity(manifest_path, evidence)
    report["evidence_manifest"] = {"path": identity["path"], "sha256": identity["sha256"]}
    report["source_bindings_unchanged"] = report["collector_source_sha256"] == admission.source_bindings()
    report["evidence_files_stable"] = all(row["stable_bytes"] is True for row in files) and identity["stable_bytes"] is True
    bounds = condition["evidence_bounds"]
    json_sizes = [path.stat().st_size for path in paths if path.suffix == ".json"] + [identity["bytes"]]
    diagnostic_sizes = [path.stat().st_size for path in paths if path.suffix == ".log"]
    report["diagnostic_export"] = {"retention": "exact_raw_base64_chunks", "file_count": len(diagnostic_sizes),
        "total_bytes": sum(diagnostic_sizes), "maximum_file_bytes": bounds["maximum_diagnostic_file_bytes"],
        "maximum_total_bytes": bounds["maximum_exported_diagnostic_bytes"]}
    report["diagnostic_export_within_bound"] = (all(size <= bounds["maximum_diagnostic_file_bytes"] for size in diagnostic_sizes)
        and sum(diagnostic_sizes) <= bounds["maximum_exported_diagnostic_bytes"])
    if not all(report[key] is True for key in ("source_bindings_unchanged", "evidence_files_stable", "diagnostic_export_within_bound")):
        report.update(status="unknown", overall_reason="source_or_complete_evidence_binding_unconfirmed")
    # False is one byte longer than true, so a successful bound remains valid
    # after this field changes. Failed export stays non-complete.
    report["json_export_within_bound"] = False
    receipt_bytes = len(canonical_input(report)) + 1
    report["json_export_within_bound"] = (max([receipt_bytes, *json_sizes]) <= bounds["maximum_json_file_bytes"]
        and sum(json_sizes) + receipt_bytes <= bounds["maximum_exported_json_bytes"])
    if not all(report[key] is True for key in ("source_bindings_unchanged", "evidence_files_stable",
                                              "json_export_within_bound", "diagnostic_export_within_bound")):
        report.update(status="unknown", overall_reason="source_or_complete_evidence_binding_unconfirmed")
    checkpoint(evidence / "receipt.json", report)
    return report


def execute(work: Path) -> int:
    condition = _require_enabled()  # Before context, directory creation, acquisition or spawn.
    if tuple(sys.version_info[:2]) != (3, 12):
        raise ValueError("received Python 3.12 preparation environment required")
    work = work.resolve()
    context = admission.bound_context(work)
    activation = admission.load_activation(condition)
    work.mkdir()
    evidence = work / "evidence"
    evidence.mkdir()
    checkpoint(evidence / "plan.json", plan(), exclusive=True)
    started = time.monotonic()
    end = started + condition["bounds"]["overall_seconds"]
    budget = budget_derivation(condition)
    report = {"evidence_kind": "native_vision_load_only_condition_receipt", "condition": condition,
              "condition_sha256": CONDITION_SHA256, "context": context, "activation": activation,
              "collector_source_sha256": admission.source_bindings(), "budget_derivation": budget,
              "planned_condition_count": 3, "conditions": [{"method": method, "status": "not_attempted"} for method in METHODS],
              "status": "not_attempted", "preparation_status": "not_attempted", "failure": None,
              "temporary_assets_removed": None, "image_encoding_attempts": 0, "inference_attempts": 0,
              "vision_dspark_sampled_support": "unknown", "preprocessing_verified": False,
              "native_qualification": False, "admission": "none"}
    checkpoint(evidence / "receipt.json", report, exclusive=True)
    previous_handler = signal.getsignal(signal.SIGTERM)

    def interrupted(signum, frame):
        raise KeyboardInterrupt("vision load-only workflow interrupted")

    signal.signal(signal.SIGTERM, interrupted)
    try:
        inventory = acquisition.collect_inventory("github-ubuntu-24-vision-load")
        inventory_path = evidence / "device-inventory.json"
        checkpoint(inventory_path, inventory, exclusive=True)
        report["device_inventory"] = {"path": "device-inventory.json",
                                      "sha256": hashlib.sha256(inventory_path.read_bytes()).hexdigest()}
        checkpoint(evidence / "receipt.json", report)
        observed = acquisition.capacity(work, inventory)
        checkpoint(evidence / "capacity.json", observed, exclusive=True)
        if not observed["passed"]:
            raise ValueError("fresh fixed vision runner capacity unavailable or insufficient")
        report["preparation_status"] = "started"
        checkpoint(evidence / "receipt.json", report)
        runtime, assets, target = prepare(work, started + budget["preparation_allowance_seconds"])
        checkpoint(evidence / "rights-review.json", {
            "scope": condition["purpose"], "intended_use_confirmation": condition["intended_use_confirmation"],
            "condition_sha256": CONDITION_SHA256, "source_revision": context["checked_out_source_sha"],
            "assets": {role: {"asset_sha256": row["sha256"], "licence": row["licence"]}
                       for role, row in condition["assets"].items()},
            "basis": "received intended-use declaration and exact per-role licence verification",
            "image_encoding_authorised": False, "inference_authorised": False, "admission": "none"}, exclusive=True)
        report["preparation_status"] = "completed"
        checkpoint(evidence / "receipt.json", report)
        run_modes(work, runtime, assets, target, end - condition["terminal_reserve_seconds"])
    except (Exception, KeyboardInterrupt) as error:
        report = _strict_json((evidence / "receipt.json").read_bytes())
        report["failure"] = type(error).__name__ + ": " + str(error)[:300]
        if report["preparation_status"] != "completed":
            report["preparation_status"] = "unknown" if isinstance(error, KeyboardInterrupt) else "failed"
        checkpoint(evidence / "receipt.json", report)
    finally:
        signal.signal(signal.SIGTERM, previous_handler)
        shutil.rmtree(work / "private", ignore_errors=True)
        report = _strict_json((evidence / "receipt.json").read_bytes())
        report["temporary_assets_removed"] = not (work / "private").exists()
        checkpoint(evidence / "receipt.json", report)
    result = finalize_receipt(work)
    return 0 if result is not None and result["status"] == "completed" else 1


def report_evidence(work: Path) -> bool:
    valid = True
    try:
        result = finalize_receipt(work)
        print(json.dumps({"evidence_kind": "vision_load_summary", "status": result["status"] if result else None,
                          "completed_load_observations": result["completed_load_observations"] if result else None}, sort_keys=True))
    except (OSError, ValueError, RuntimeError) as error:
        valid = False
        print(json.dumps({"evidence_kind": "vision_load_finalization_error", "error": type(error).__name__,
                          "message": str(error)[:300]}, sort_keys=True))
    bounds = read_condition()["evidence_bounds"]
    exported = acquisition.emit_evidence(work, maximum_json_file_bytes=bounds["maximum_json_file_bytes"],
        maximum_exported_json_bytes=bounds["maximum_exported_json_bytes"],
        maximum_diagnostic_file_bytes=bounds["maximum_diagnostic_file_bytes"],
        maximum_exported_diagnostic_bytes=bounds["maximum_exported_diagnostic_bytes"])
    return valid and exported


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "run", "report", "metadata"), nargs="?", default="plan")
    parser.add_argument("--work", type=Path)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--assets", type=Path)
    parser.add_argument("--role", choices=ROLES)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    if args.command == "plan":
        print(json.dumps(plan(), sort_keys=True))
        return 0
    if args.command == "metadata":
        if any(v is None for v in (args.source, args.assets, args.role, args.output)):
            parser.error("metadata requires --source, --assets, --role and --output")
        metadata(args.source, args.assets, args.role, args.output)
        return 0
    if args.work is None:
        parser.error("--work is required")
    if args.command == "run":
        return execute(args.work)
    return 0 if report_evidence(args.work) else 1


if __name__ == "__main__":
    raise SystemExit(main())
