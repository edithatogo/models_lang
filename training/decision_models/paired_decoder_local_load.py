"""Held Debian 13 CPU load-readiness condition; no completion or qualification.

Reuse the exact attested runtime, asset reader and owned-process load observer.
Source receiving and a separately reviewed activation precede owner execution.
Returned evidence is byte-bound and review-only, never self-authenticating.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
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

from . import device_inventory as inventory_module
from . import paired_decoder_llama_adapter as adapter
from . import paired_decoder_llama_session as session
from . import paired_decoder_load_condition as acquisition
from . import paired_decoder_load_only as load
from . import paired_decoder_supervisor as supervisor
from . import paired_decoder_vision_admission as references
from .device_inventory import collect_inventory, validate_inventory
from .freeze_paired_decoder_canary import INPUTS, _digest, read_inputs
from .liquid_cpu_canary import checkpoint
from .paired_decoder_native_condition import _file_identity
from .score_paired_decoder_native import CONTEXT, MAX_OUTPUT, _ids, _strict_json

ROOT = acquisition.ROOT
CONDITION_FILE = Path(__file__).with_suffix(".json")
CONDITION_SHA256 = "4177c72ff6bbffea461d2c80a0807d1c813c90b2ce22a9049952823b832512bf"
NATIVE_LOCAL_LOAD_ENABLED = False
METHODS = acquisition.METHODS
PROFILE = "paired-decoder-local-load-v1"
SCOPE = "debian13_x86_64_cpu_three_profile_load_only"
MODULE_PATH = "training/decision_models/paired_decoder_local_load.py"
CONDITION_PATH = "training/decision_models/paired_decoder_local_load.json"
SOURCE_PATHS = tuple(dict.fromkeys((
    MODULE_PATH, CONDITION_PATH, "training/decision_models/paired_decoder_vision_admission.py",
    "training/decision_models/paired_decoder_load_condition.py",
    "training/decision_models/paired_decoder_load_condition.json",
    "training/decision_models/paired_decoder_load_only.py",
    "training/decision_models/paired_decoder_llama_adapter.py",
    "training/decision_models/paired_decoder_llama_session.py",
    "training/decision_models/paired_decoder_supervisor.py",
    "training/decision_models/paired_decoder_native_condition.py",
    "training/decision_models/paired_decoder_ledger.py",
    "training/decision_models/paired_decoder_receipt.py",
    "training/decision_models/score_paired_decoder_native.py",
    "training/decision_models/freeze_paired_decoder_canary.py",
    "training/decision_models/liquid_cpu_canary.py",
    "training/decision_models/liquid_cpu_isolation.py",
    "training/decision_models/nemotron_cpu_canary.py",
    "training/decision_models/probe_public_cpu.py",
    "training/decision_models/device_inventory.py",
    "training/decision_models/device_evidence_intake.py",
    "training/decision_models/runner_policy.py", "src/models_lang_decisions/contract.py",
    *(str(path.relative_to(ROOT)) for path in INPUTS.values()),
)))


def need(value, reason):
    if not value:
        raise ValueError(reason)


def decode(raw):
    need(isinstance(raw, bytes) and 0 < len(raw) <= 16 * 1024 ** 2, "bounded original JSON required")
    value = _strict_json(raw)
    need(isinstance(value, dict), "original JSON object required")
    return value


def source_bindings():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCE_PATHS}


def preserved_condition(condition):
    return _digest({key: value for key, value in condition.items()
                    if key not in ("execution_enabled", "received_activation")})


def read_condition(path=CONDITION_FILE):
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == CONDITION_SHA256, "local condition differs from reviewed source")
    value, parent = decode(raw), acquisition.read_condition()
    need(value["schema_version"] == 1 and type(value["execution_enabled"]) is bool
         and value["methods"] == list(METHODS) and value["bounds"] == parent["bounds"]
         and value["purpose"] == parent["purpose"]
         and value["intended_use_confirmation"] == parent["intended_use_confirmation"]
         and value["acquisition_condition_sha256"] == acquisition.CONDITION_SHA256
         and value["frozen_plan_sha256"] == _digest(adapter.build_plan(read_inputs()))
         and value["inference_attempts"] == 0 and value["native_qualification"] is False
         and value["admission"] == "none", "local scope, frozen inputs or inherited bounds differ")
    return value


def _projection(raw):
    values, lines = [], raw.splitlines(keepends=True)
    for pattern, replacement in (
        (rb'^NATIVE_LOCAL_LOAD_ENABLED = (False|True)\n$', b'NATIVE_LOCAL_LOAD_ENABLED = False\n'),
        (rb'^CONDITION_SHA256 = "([0-9a-f]{64})"\n$', b'CONDITION_SHA256 = "' + b'0' * 64 + b'"\n'),
    ):
        matches = [(i, re.fullmatch(pattern, line)) for i, line in enumerate(lines) if re.fullmatch(pattern, line)]
        need(len(matches) == 1, "exact local activation literals required")
        index, match = matches[0]
        values.append(match.group(1))
        lines[index] = replacement
    return b"".join(lines), values


def load_activation(condition):
    """Reuse retained-reference and actual Git checks; no user-supplied switch."""
    raw = references.reference_bytes(condition["received_activation"], "local activation")
    value = decode(raw)
    expected = {"schema_version", "profile", "decision", "execution_scope", "preserved_condition_sha256",
                "reviewed_disabled_source", "reviewed_unchanged_helper_sha256", "inference_authorised",
                "native_qualification", "admission"}
    helpers = {name: digest for name, digest in source_bindings().items()
               if name not in (MODULE_PATH, CONDITION_PATH)}
    need(set(value) == expected and type(value["schema_version"]) is int and value["schema_version"] == 1
         and value["profile"] == "paired-local-load-activation-v1"
         and value["decision"] == "manual_local_load_admitted" and value["execution_scope"] == SCOPE
         and value["preserved_condition_sha256"] == preserved_condition(condition)
         and value["reviewed_unchanged_helper_sha256"] == helpers
         and value["inference_authorised"] is False and value["native_qualification"] is False
         and value["admission"] == "none", "local activation scope or helper identity differs")
    reviewed = value["reviewed_disabled_source"]
    need(isinstance(reviewed, dict) and set(reviewed) == {"repository", "revision", "tree", "review_path", "review_sha256"}
         and reviewed["repository"] == "edithatogo/models_lang"
         and all(isinstance(reviewed[k], str) and re.fullmatch(r"[0-9a-f]{40}", reviewed[k])
                 and reviewed[k] != "0" * 40 for k in ("revision", "tree")), "received local source identity required")
    review = references.reference_bytes({"path": reviewed["review_path"], "sha256": reviewed["review_sha256"]},
                                        "local source review")
    revision = reviewed["revision"]
    git = references._git
    need(git("cat-file", "-t", revision).strip() == b"commit"
         and git("rev-parse", revision + "^{tree}").strip().decode() == reviewed["tree"], "received local tree differs")
    git("merge-base", "--is-ancestor", revision, "HEAD")
    for name, digest in helpers.items():
        need(hashlib.sha256(git("show", revision + ":" + name)).hexdigest() == digest,
             "local helper differs from received source")
    old_raw = git("show", revision + ":" + CONDITION_PATH)
    old = decode(old_raw)
    need(old.get("execution_enabled") is False and old.get("received_activation") is None
         and preserved_condition(old) == preserved_condition(condition), "local condition differs beyond activation")
    current_raw = CONDITION_FILE.read_bytes()
    old_module, old_values = _projection(git("show", revision + ":" + MODULE_PATH))
    current_module, current_values = _projection((ROOT / MODULE_PATH).read_bytes())
    need(decode(current_raw) == condition and old_values[0] == b"False" and old_module == current_module
         and old_values[1].decode() == hashlib.sha256(old_raw).hexdigest()
         and current_values[1].decode() == hashlib.sha256(current_raw).hexdigest(), "local module differs beyond activation")
    for path, content in ((condition["received_activation"]["path"], raw), (reviewed["review_path"], review)):
        need(git("show", "HEAD:" + path) == content, "local activation or review is not retained at HEAD")
    return {"receipt": condition["received_activation"], "reviewed_disabled_source": reviewed,
            "local_source_ancestry_verified": True, "receiving_and_review_authenticated": False}


def plan():
    condition = read_condition()
    activation = None if condition["received_activation"] is None else load_activation(condition)
    return {"evidence_kind": "prospective_local_load_plan", "condition": condition,
            "condition_sha256": CONDITION_SHA256, "activation_received": activation is not None,
            "execution_enabled": NATIVE_LOCAL_LOAD_ENABLED is True and condition["execution_enabled"] is True and activation is not None,
            "planned_load_conditions": list(METHODS), "planned_condition_count": 3,
            "runtime": acquisition.read_condition()["runtime"], "bounds": condition["bounds"],
            "assets": {role: adapter._asset(role) for role in adapter.ASSETS},
            "collector_source_sha256": source_bindings(), "observations": [],
            "inference_attempts": 0, "native_qualification": False, "admission": "none"}


def host_requirements(inventory, libc):
    inventory = validate_inventory(inventory)
    fields = {"os": inventory["os"]["name"],
              "distribution_id": inventory["os"]["distribution_id"]["value"],
              "version": inventory["os"]["version"]["value"],
              "architecture": inventory["cpu"]["architecture"]["value"]}
    expected = read_condition()["host"]
    reasons = ["unsupported_" + key for key, value in fields.items() if value != expected[key]]
    if inventory["cpu"]["affinity_count"]["value"] != 4:
        reasons.append("affinity_not_four")
    available = inventory["memory"]["effective_available_bytes"]["value"]
    if type(available) is not int or available < 12 * supervisor.GIB:
        reasons.append("effective_memory_unavailable_or_insufficient")
    if not isinstance(libc, str) or not re.fullmatch(r"glibc [0-9]+\.[0-9]+(?:\.[0-9]+)?", libc):
        reasons.append("glibc_unavailable")
    return {**fields, "libc": libc, "eligible": not reasons, "reasons": reasons,
            "runtime_compatibility_verified": False, "physical_device_authenticated": False}


def _source_identity():
    return tuple(references._git("rev-parse", ref).strip().decode() for ref in ("HEAD", "HEAD^{tree}"))


def local_context(work):
    need(os.environ.get("GITHUB_ACTIONS") != "true", "local condition is not a hosted dispatch")
    git = references._git
    source, tree = _source_identity()
    need(not git("status", "--porcelain", "--untracked-files=all"), "received clean local checkout required")
    need(work.is_absolute() and work == work.resolve() and not work.exists() and not work.is_symlink()
         and work.parent.is_dir() and work.parent.stat().st_uid == os.geteuid()
         and not work.is_relative_to(ROOT.resolve()), "fresh owner-controlled work directory required")
    return {"execution_scope": SCOPE, "device_class": "local_owner_controlled_environment",
            "checked_out_source_sha": source, "checked_out_tree_sha": tree,
            "collector_source_sha256": source_bindings(), "physical_device_authenticated": False,
            "receiving_authenticated": False, "inference_executed": False}


def run_modes(work, runtime, assets, target, end):
    inputs, evidence = read_inputs(), work / "evidence"
    home = work / "private/home"
    for method, ordinal in load.load_ordinals(inputs).items():
        launch = session.prepare_launch(inputs, ordinal, runtime, assets, home)
        checkpoint(evidence / (method + "-launch.json"), launch, exclusive=True)
        checkpoint(evidence / (method + "-start.json"),
                   {"method": method, "controller_invoked": True, "launch_sha256": _digest(launch)}, exclusive=True)
        directory = evidence / method

        def spawn():
            with (directory / "server.log").open("xb") as stream:
                return subprocess.Popen(launch["argv"], env=launch["environment"], cwd=home,
                                        stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT,
                                        start_new_session=True)

        observed = load.observe_validated_load(
            target, directory, frozen_plan_sha256=_digest(adapter.build_plan(inputs)),
            template_fixtures=inputs["fixtures"]["cases"], spawn=spawn, port=9931, budget_end=end,
            sample=supervisor.sample_resources, limits=supervisor.Limits(), native_launch=launch)
        retained = acquisition.finalize(work)
        row = next(row for row in retained["conditions"] if row["method"] == method)
        if observed["status"] != "completed" or row["status"] != "completed":
            break


def _library_proof(rows):
    need(isinstance(rows, list) and rows, "local library identity incomplete")
    names = set()
    for row in rows:
        need(isinstance(row, dict) and isinstance(row.get("path"), str) and row["path"].startswith("/")
             and row["path"] not in names and type(row.get("size_bytes")) is int and row["size_bytes"] > 0
             and isinstance(row.get("sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", row["sha256"]),
             "local library identity incomplete")
        names.add(row["path"])


def _complete_proof(files, method, value, launch):
    """Check original load evidence; never score content or authenticate a host."""
    metadata = decode(files["metadata-target.json"])["tokenizer_witness"]
    start = decode(files[method + "-start.json"])
    need(start == {"method": method, "controller_invoked": True, "launch_sha256": _digest(launch)},
         "local original start identity differs")
    expected = adapter.arm_plan(read_inputs(), load.load_ordinals(read_inputs())[method])
    need(launch["runtime_revision"] == adapter.RUNTIME_REVISION and launch["executable"]["sha256"] == adapter.BINARY_SHA256
         and launch["arm_plan_sha256"] == _digest(expected), "local launch identity differs")
    argv = [launch["executable"]["local_path"], *expected["common_args"], "--model", launch["assets"]["target"]["local_path"], *expected["draft_args"]]
    for role in ("target", "drafter"):
        if expected[role] is not None:
            need(all(launch["assets"][role].get(k) == v for k, v in expected[role].items()), "local launch asset differs")
    if expected["drafter"] is not None:
        argv += ["--model-draft", launch["assets"]["drafter"]["local_path"]]
    need(launch["argv"] == argv, "local launch arguments differ")
    need(value["ready_observed"] is True and value["cleanup_confirmed"] is True
         and type(value["child_exit_code"]) is int
         and isinstance(value["process_affinity"], list) and len(value["process_affinity"]) == 4
         and len(set(value["process_affinity"])) == 4
         and all(type(cpu) is int and cpu >= 0 for cpu in value["process_affinity"])
         and type(value["observed_peak_rss_bytes"]) is int and 0 <= value["observed_peak_rss_bytes"] <= 8 * supervisor.GIB
         and type(value["minimum_observed_available_bytes"]) is int and value["minimum_observed_available_bytes"] >= 2 * supervisor.GIB
         and value["mapped_libraries"], "local process, resource or cleanup proof incomplete")
    need(all(type(value[key]) in (int, float) and math.isfinite(value[key]) and value[key] >= 0
             for key in ("startup_seconds", "elapsed_seconds"))
         and value["startup_seconds"] <= value["elapsed_seconds"], "local original timing unavailable")
    _library_proof(value["mapped_libraries"])
    fixtures = read_inputs()["fixtures"]["cases"]
    need(len(value["steps"]) == 2 + 2 * len(fixtures), "local metadata request denominator differs")
    transcript = []
    for index, step in enumerate(value["steps"]):
        saved = decode(files[f"{method}/step-{index:03d}.json"])
        raw = base64.b64decode(saved["raw_response_base64"], validate=True)
        need({k: saved[k] for k in step} == step and len(raw) == step["response_bytes"]
             and hashlib.sha256(raw).hexdigest() == step["response_sha256"], "local original response bytes differ")
        transcript.append((step["path"], step["request"], decode(raw)))
    need(transcript[0][0:2] == ("/health", None) and transcript[0][2].get("status") == "ok"
         and transcript[1][0:2] == ("/props", None), "local readiness request differs")
    properties = load.load_properties_witness(transcript[1][2], metadata, launch)
    need(all(value.get(k) == v for k, v in properties.items()), "local original runtime properties differ")
    witnesses = {}
    for index, fixture in enumerate(fixtures):
        applied, tokenized = transcript[2 + 2 * index:4 + 2 * index]
        prompt = applied[2].get("prompt")
        need(applied[0:2] == ("/apply-template", fixture["request"]) and isinstance(prompt, str) and prompt.strip()
             and tokenized[0:2] == ("/tokenize", {"content": prompt, "add_special": True, "parse_special": True, "with_pieces": False}),
             "local frozen metadata request differs")
        ids = _ids(tokenized[2].get("tokens"), CONTEXT - MAX_OUTPUT, allow_empty=False)
        witnesses[fixture["id"]] = {"rendered_prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                                    "prompt_ids_sha256": _digest(ids), "prompt_token_count": len(ids)}
    need(value["prompt_witnesses"] == witnesses, "local original prompt witnesses differ")


def summarize_load_files(files):
    rows, observations = [], {}
    try:
        for method in METHODS:
            start, result = method + "-start.json", method + "/result.json"
            row = {"method": method, "status": "unknown" if start in files else "not_attempted",
                   "reason": "invoked_without_terminal_load_receipt" if start in files else "no_invocation_receipt",
                   "observation_sha256": None, "cleanup_confirmed": None, "ready_observed": None}
            if result in files:
                value, launch = decode(files[result]), decode(files[method + "-launch.json"])
                need(start in files and value["status"] in acquisition.STATUSES
                     and value["evidence_kind"] == "native_load_only_observation"
                     and type(value["inference_attempts"]) is int and value["inference_attempts"] == 0
                     and value["admission"] == "none" and value["native_qualification"] is False
                     and value["launch_descriptor_sha256"] == _digest(launch), "local original load identity differs")
                if value["status"] == "completed":
                    _complete_proof(files, method, value, launch)
                row.update(status=value["status"], reason=value["reason"], observation_sha256=hashlib.sha256(files[result]).hexdigest(),
                           cleanup_confirmed=value["cleanup_confirmed"], ready_observed=value["ready_observed"])
                observations[method] = value
            rows.append(row)
        baseline = observations.get("standard", {})
        for row in rows[1:]:
            if (row["status"] == "completed" and baseline.get("status") == "completed"
                    and observations[row["method"]]["prompt_witnesses"] != baseline["prompt_witnesses"]):
                row.update(status="failed", reason="native_prompt_witnesses_differ", observation_status="completed")
    except (KeyError, TypeError, IndexError) as error:
        raise ValueError("local original load proof incomplete") from error
    return {"planned_condition_count": 3, "conditions": rows,
            "completed_load_observations": sum(row["status"] == "completed" for row in rows)}


def return_receipt(files, manifest_raw):
    """Derive a review-only summary from originals, not a claimed final status."""
    report = decode(files["receipt.json"])
    inventory_raw = files["device-inventory.json"]
    inventory = validate_inventory(decode(inventory_raw))
    condition = read_condition()
    manifest = decode(manifest_raw)
    need(manifest.get("evidence_kind") == "observed_local_load_evidence_manifest"
         and manifest.get("condition_sha256") == CONDITION_SHA256
         and manifest.get("native_qualification") is False and manifest.get("admission") == "none",
         "local original manifest identity differs")
    need(NATIVE_LOCAL_LOAD_ENABLED is True and condition["execution_enabled"] is True
         and condition["received_activation"] is not None, "native local return condition is held")
    activation = load_activation(condition)
    source, tree = _source_identity()
    need(report["evidence_kind"] == "local_load_only_condition_receipt"
         and report["condition_sha256"] == CONDITION_SHA256 and report["condition"] == condition
         and report["context"]["execution_scope"] == SCOPE
         and report["context"]["device_class"] == "local_owner_controlled_environment"
         and report["context"]["collector_source_sha256"] == source_bindings()
         and (report["context"].get("checked_out_source_sha"), report["context"].get("checked_out_tree_sha")) == (source, tree)
         and report["activation"] == activation
         and all(isinstance(report["context"].get(key), str)
                 and re.fullmatch(r"[0-9a-f]{40}", report["context"][key])
                 and report["context"][key] != "0" * 40
                 for key in ("checked_out_source_sha", "checked_out_tree_sha"))
         and report["context"]["inference_executed"] is False
         and type(report["inference_attempts"]) is int and report["inference_attempts"] == 0
         and report["native_qualification"] is False and report["admission"] == "none", "local receipt scope or source differs")
    summary = summarize_load_files(files)
    need(report["preparation_status"] in ("not_attempted", "started", "failed", "unknown", "completed")
         and (report["preparation_status"] == "completed"
              or all(row["status"] == "not_attempted" for row in summary["conditions"])),
         "local load invocation lacks completed preparation")
    if report["preparation_status"] == "completed":
        host = decode(files["host.json"])
        need(host == host_requirements(inventory, host["libc"]) and host["eligible"], "local observed host differs")
        _library_proof(decode(files["controller-libraries.json"])["mapped_libraries"])
        capacity = decode(files["capacity.json"])
        need(capacity["passed"] is True and capacity["architecture"] == "x86_64" and capacity["affinity_count"] == 4
             and type(capacity["effective_available_memory_bytes"]) is int and capacity["effective_available_memory_bytes"] >= 12 * supervisor.GIB
             and type(capacity["working_disk_free_bytes"]) is int and capacity["working_disk_free_bytes"] >= 4 * supervisor.GIB,
             "local observed capacity incomplete")
        runtime, parent = decode(files["runtime.json"]), acquisition.read_condition()
        need(all(runtime.get(k) == v for k, v in parent["runtime"].items())
             and runtime["archive_verified"] is True and runtime["attestation_command_passed"] is True
             and files["runtime-attestation.log"].strip() and b"1.1.1-dev" in files["runtime-version.log"]
             and all(mode in files["runtime-help.log"] for mode in (b"draft-dflash2", b"draft-dspark")),
             "local observed runtime identity incomplete")
        reader = decode(files["reader-source.json"])
        need(reader["revision"] == parent["reader"]["revision"] and isinstance(reader["files"], list)
             and len(reader["files"]) == len(parent["reader"]["files"])
             and all(isinstance(actual, dict) and set(actual) == set(expected) | {"sha256"}
                     and all(actual.get(key) == value for key, value in expected.items())
                     and isinstance(actual["sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", actual["sha256"])
                     for actual, expected in zip(reader["files"], parent["reader"]["files"])),
             "local original reader source differs")
        need(decode(files["reader-wheels.json"]) == {
            "lock_sha256": parent["reader"]["wheel_lock_sha256"], "wheels": acquisition.reader_wheels(parent)},
            "local original reader wheel identity differs")
        rights = decode(files["rights-review.json"])
        need(rights["scope"] == condition["purpose"] and rights["condition_sha256"] == CONDITION_SHA256
             and rights["intended_use_confirmation"] == condition["intended_use_confirmation"]
             and rights["licence_sha256"] == parent["licence"]["sha256"], "local original rights binding differs")
        witnesses = {}
        for role in adapter.ASSETS:
            metadata = decode(files["metadata-" + role + ".json"])
            need(metadata["asset"] == adapter._asset(role) and metadata["reader_revision"] == adapter.RUNTIME_REVISION
                 and metadata["licence_sha256"] == parent["licence"]["sha256"]
                 and metadata["evidence_kind"] == "observed_read_only_gguf_metadata"
                 and isinstance(metadata["python"], str) and re.match(r"3\.12\.[0-9]+(?:\s|$)", metadata["python"])
                 and metadata["numpy"] == "2.5.5" and metadata["pyyaml"] == "6.0.5"
                 and metadata["model_loaded"] is False and type(metadata["inference_attempts"]) is int
                 and metadata["inference_attempts"] == 0 and metadata["admission"] == "none"
                 and type(metadata["tensor_count"]) is int and metadata["tensor_count"] > 0,
                 "local original asset or reader identity differs")
            witnesses[role] = metadata["tokenizer_witness"]
        common = {row["key"]: row for row in witnesses["target"]["fields"]}
        masks = []
        for role in ("dflash2", "dspark"):
            fields = {row["key"]: row for row in witnesses[role]["fields"]}
            need(all(fields.get(key) == row for key, row in common.items())
                 and set(fields) - set(common) == {"tokenizer.ggml.mask_token_id"}
                 and witnesses[role]["chat_template_sha256"] == witnesses["target"]["chat_template_sha256"],
                 "local original drafter tokenizer differs")
            masks.append(fields["tokenizer.ggml.mask_token_id"])
        need(masks[0] == masks[1], "local original drafter mask differs")
    completed = (report.get("status") == "completed" and summary["completed_load_observations"] == 3
                 and report["preparation_status"] == "completed"
                 and report.get("failure") is None and report.get("temporary_assets_removed") is True)
    need(report.get("status") != "completed" or completed, "local claimed completion lacks original proofs")
    return {"schema_version": 1, "profile": PROFILE, "evidence_kind": "observed_local_load_receipt",
            "status": "completed" if completed else "incomplete", "summary": summary,
            "condition_sha256": CONDITION_SHA256, "inventory_sha256": hashlib.sha256(inventory_raw).hexdigest(),
            "original_receipt_sha256": hashlib.sha256(files["receipt.json"]).hexdigest(),
            "evidence_manifest_sha256": hashlib.sha256(manifest_raw).hexdigest(),
            "inference_attempts": 0, "native_qualification": False, "admission": "none",
            "measurements_authenticated": False, "rights_authenticated": False, "deployment_authorised": False}


def seal(work):
    """Retain complete originals; the final return receipt is written last."""
    from .device_evidence_intake import MAX_FILES, MAX_FILE_BYTES, MAX_TOTAL_BYTES
    evidence = work / "evidence"
    need(not (evidence / "evidence-manifest.json").exists() and not (evidence / "local-load-receipt.json").exists(),
         "local evidence is already sealed")
    files, rows = {}, []
    for path in sorted(evidence.rglob("*")):
        need(not path.is_symlink(), "local evidence symlink")
        if path.is_file():
            row = _file_identity(path, evidence)
            need(row["stable_bytes"] and row["bytes"] <= MAX_FILE_BYTES and len(rows) < MAX_FILES,
                 "local evidence return bound exceeded")
            raw = path.read_bytes()
            need(hashlib.sha256(raw).hexdigest() == row["sha256"], "local evidence changed while sealing")
            files[row["path"]] = raw
            rows.append(row)
    need(sum(row["bytes"] for row in rows) <= MAX_TOTAL_BYTES, "local evidence return total exceeded")
    manifest = {"evidence_kind": "observed_local_load_evidence_manifest", "admission": "none",
                "native_qualification": False, "condition_sha256": CONDITION_SHA256, "files": rows}
    raw = (json.dumps(manifest, sort_keys=True, allow_nan=False) + "\n").encode()
    receipt = return_receipt(files, raw)
    with (evidence / "evidence-manifest.json").open("xb") as stream:
        stream.write(raw)
    checkpoint(evidence / "local-load-receipt.json", receipt, exclusive=True)
    return receipt


def execute(work, device_id):
    need(NATIVE_LOCAL_LOAD_ENABLED is True, "native local load execution is held")
    condition = read_condition()
    need(condition["execution_enabled"] is True and condition["received_activation"] is not None,
         "native local load execution is held")
    activation = load_activation(condition)
    need(tuple(sys.version_info[:2]) == (3, 12), "pinned Python 3.12 reader required")
    context = local_context(work)
    end = time.monotonic() + condition["bounds"]["overall_seconds"]
    work.mkdir()
    evidence = work / "evidence"
    evidence.mkdir()
    report = {"evidence_kind": "local_load_only_condition_receipt", "condition": condition,
              "condition_sha256": CONDITION_SHA256, "context": context, "activation": activation,
              "observed_at_utc": datetime.now(timezone.utc).isoformat(), "status": "not_attempted",
              "preparation_status": "not_attempted", "failure": None, "planned_condition_count": 3,
              "conditions": [{"method": method, "status": "not_attempted"} for method in METHODS],
              "inference_attempts": 0, "native_qualification": False, "admission": "none"}
    checkpoint(evidence / "receipt.json", report, exclusive=True)
    previous_handler = signal.getsignal(signal.SIGTERM)

    def interrupted(signum, frame):
        raise KeyboardInterrupt("local load interrupted")

    signal.signal(signal.SIGTERM, interrupted)
    try:
        inventory = collect_inventory(device_id)
        checkpoint(evidence / "device-inventory.json", inventory, exclusive=True)
        try:
            libc = os.confstr("CS_GNU_LIBC_VERSION")
        except (AttributeError, OSError, ValueError):
            libc = None
        host = host_requirements(inventory, libc)
        checkpoint(evidence / "host.json", host, exclusive=True)
        need(host["eligible"], "local host is unsupported or required observations are unavailable")
        checkpoint(evidence / "controller-libraries.json", {"mapped_libraries": load.mapped_libraries(os.getpid())}, exclusive=True)
        capacity = acquisition.capacity(work, inventory)
        checkpoint(evidence / "capacity.json", capacity, exclusive=True)
        need(capacity["passed"], "local fixed resource capacity unavailable or insufficient")
        report["preparation_status"] = "started"
        checkpoint(evidence / "receipt.json", report)
        reserve = condition["terminal_reserve_seconds"]
        phases = sum(condition["bounds"][key] for key in ("ready_seconds", "task_seconds", "cleanup_seconds", "rest_seconds"))
        runtime, assets, target = acquisition._prepare(work, acquisition.read_condition(), end - 3 * phases - reserve)
        checkpoint(evidence / "rights-review.json", {
            "scope": condition["purpose"], "intended_use_confirmation": condition["intended_use_confirmation"],
            "licence_sha256": acquisition.read_condition()["licence"]["sha256"], "condition_sha256": CONDITION_SHA256,
            "source_revision": context["checked_out_source_sha"], "admission": "none"}, exclusive=True)
        report["preparation_status"] = "completed"
        checkpoint(evidence / "receipt.json", report)
        run_modes(work, runtime, assets, target, end - reserve)
    except (Exception, KeyboardInterrupt) as error:
        report["failure"] = type(error).__name__ + ": " + str(error)[:240]
        if report["preparation_status"] != "completed":
            report["preparation_status"] = "unknown" if isinstance(error, KeyboardInterrupt) else "failed"
    finally:
        shutil.rmtree(work / "private", ignore_errors=True)
        report["temporary_assets_removed"] = not (work / "private").exists()
        checkpoint(evidence / "receipt.json", report)
        signal.signal(signal.SIGTERM, previous_handler)
    acquisition.finalize(work)
    result = seal(work)
    return 0 if result["status"] == "completed" else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("plan")
    run = commands.add_parser("run")
    run.add_argument("--work", required=True, type=Path)
    run.add_argument("--device-id", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            print(json.dumps(plan(), sort_keys=True, allow_nan=False))
            return 0
        return execute(args.work, args.device_id)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"status": "rejected", "reason": str(error)[:240], "admission": "none"}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
