"""Held 32-pair native vision collector; source receiving and activation remain separate."""
from __future__ import annotations

import argparse
import base64
from collections import Counter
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

from . import paired_decoder_native_condition as native
from . import paired_decoder_vision_admission as admission
from . import paired_decoder_vision_greedy as vision
from . import paired_decoder_vision_ledger as vision_ledger
from . import paired_decoder_vision_runtime as image_runtime
from .freeze_paired_decoder_canary import _digest, canonical_input
from .paired_decoder_receipt import ARMS, STATUSES, _object, validate_and_summarize
from .runner_policy import verify_github_context

ROOT = native.ROOT
MODULE = __package__ + ".paired_decoder_vision_native_condition"
MODULE_PATH = "training/decision_models/paired_decoder_vision_native_condition.py"
CONDITION_FILE = Path(__file__).with_suffix(".json")
CONDITION_SHA256 = "4eec5f1ef0cff813c832aaffc5f97b41a65d8f302c28c99843a55176ae6546e2"
NATIVE_VISION_GREEDY_ENABLED = False
WORKFLOW_PATH = ".github/workflows/paired-decoder-vision-greedy.yml"
OBSERVATION_KIND = "native_vision_greedy_arm_observation"
SUPERVISION_KIND = "native_vision_greedy_process_supervision"
ACTIVATION_PROFILE = "paired-vision-greedy-activation-v1"
ACTIVATION_SCOPE = "fixed_public_cpu_32_pair_greedy_image_text_only"
ledger, acquisition, adapter = native.ledger, native.acquisition, native.adapter


def read_condition(path: Path = CONDITION_FILE) -> dict:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CONDITION_SHA256:
        raise ValueError("vision greedy condition differs from reviewed source")
    condition = native._strict_json(raw)
    inherited = vision.vision_load.read_condition()
    if (condition["vision_load_condition_sha256"] != vision.vision_load.CONDITION_SHA256
            or condition["vision_source_plan_sha256"] != _digest(vision.build_plan())
            or condition["frozen_vision_plan_sha256"] != vision.FROZEN_PLAN_SHA256
            or (condition["planned_pairs"], condition["planned_arm_slots"]) != (32, 64)
            or any(condition["bounds"][key] != value for key, value in inherited["bounds"].items()
                   if key != "overall_seconds")
            or condition["original_frozen_protocol_execution_enabled"] is not False
            or condition["qualification_admission"] != "none"
            or condition["intended_use_confirmation"] != inherited["intended_use_confirmation"]):
        raise ValueError("vision source, full denominator, rights or lifecycle bounds differ")
    return condition


def source_bindings() -> dict:
    paths = {*(ROOT / path for path in admission.SOURCE_PATHS), Path(__file__), CONDITION_FILE,
             Path(vision.__file__), Path(vision_ledger.__file__), Path(image_runtime.__file__),
             Path(native.isolation.__file__), ROOT / WORKFLOW_PATH}
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(paths)}


def helper_bindings() -> dict:
    return {key: value for key, value in source_bindings().items()
            if key not in (MODULE_PATH, str(CONDITION_FILE.relative_to(ROOT)))}


def load_readiness(condition: dict) -> dict:
    reference = condition["received_load_readiness"]
    value = native._strict_json(admission.reference_bytes(reference, "received vision load readiness"))
    old = value.get("condition", {})
    if (value.get("evidence_kind") != "native_vision_load_only_condition_receipt"
            or value.get("status") != "completed" or value.get("completed_load_observations") != 3
            or value.get("preparation_status") != "completed" or value.get("temporary_assets_removed") is not True
            or value.get("native_qualification") is not False or value.get("admission") != "none"
            or value.get("inference_attempts") != 0 or value.get("image_encoding_attempts") != 0
            or value.get("preprocessing_verified") is not False
            or any(value.get(key) is not True for key in ("source_bindings_unchanged", "evidence_files_stable",
                                                        "diagnostic_export_within_bound", "json_export_within_bound"))
            or old.get("assets") != vision.vision_load.read_condition()["assets"]
            or old.get("bounds") != vision.vision_load.read_condition()["bounds"]
            or [(row.get("method"), row.get("status"), row.get("cleanup_confirmed"), row.get("ready_observed"))
                for row in value.get("conditions", [])] != [(method, "completed", True, True) for method in vision.vision_load.METHODS]
            or value.get("context", {}).get("run_id") != "52557389537"
            or value["context"].get("checked_out_source_sha") != "35af8227bc62824fd2170e3965dbfaaa98e7fe7c"):
        raise ValueError("received vision load-only facts or exact assets differ")
    return {"receipt": reference, "run_id": value["context"]["run_id"],
            "source_revision": value["context"]["checked_out_source_sha"], "image_encoding_verified": False,
            "preprocessing_verified": False, "native_qualification": False, "admission": "none"}


def load_activation(condition: dict) -> dict:
    reference = condition["received_activation"]
    value = native._strict_json(admission.reference_bytes(reference, "vision greedy activation"))
    _object(value, "schema_version profile decision execution_scope preserved_condition_sha256 reviewed_disabled_source "
            "reviewed_unchanged_helper_sha256 load_readiness fixture_review image_encoding_authorised inference_authorised "
            "limits_changed earlier_failed_outcomes_preserved native_qualification admission", "vision greedy activation")
    if (type(value["schema_version"]) is not int or value["schema_version"] != 1
            or value["profile"] != ACTIVATION_PROFILE or value["decision"] != "manual_condition_admitted"
            or value["execution_scope"] != ACTIVATION_SCOPE
            or value["preserved_condition_sha256"] != admission.preserved_condition_sha256(condition)
            or value["reviewed_unchanged_helper_sha256"] != helper_bindings()
            or value["load_readiness"] != load_readiness(condition)["receipt"]
            or value["image_encoding_authorised"] is not True or value["inference_authorised"] is not True
            or value["limits_changed"] is not False or value["earlier_failed_outcomes_preserved"] is not True
            or value["native_qualification"] is not False or value["admission"] != "none"):
        raise ValueError("separate vision activation scope, retained limits or source binding differs")
    fixture_raw = admission.reference_bytes(value["fixture_review"], "actual image and reference review")
    if admission._git("show", "HEAD:" + value["fixture_review"]["path"]) != fixture_raw:
        raise ValueError("image review bytes are not received at the current source")
    return admission.verify_received_source(condition, reference, value["reviewed_disabled_source"],
        value["reviewed_unchanged_helper_sha256"], module_path=MODULE_PATH,
        condition_path=str(CONDITION_FILE.relative_to(ROOT)), enabled_literal="NATIVE_VISION_GREEDY_ENABLED")


def budget_derivation(condition: dict) -> dict:
    bounds = condition["bounds"]
    arm = sum(bounds[key] for key in ("ready_seconds", "task_seconds", "cleanup_seconds", "rest_seconds"))
    return {"per_arm_phase_allowance_seconds": arm, "all_arm_phase_seconds": arm * 64,
            "preparation_allowance_seconds": bounds["preparation_seconds"],
            "terminal_reserve_seconds": bounds["terminal_reserve_seconds"],
            "remaining_overhead_allowance_seconds": bounds["overall_seconds"] - arm * 64
                - bounds["preparation_seconds"] - bounds["terminal_reserve_seconds"], "completion_guaranteed": False}


def plan() -> dict:
    condition = read_condition()
    readiness = load_readiness(condition)
    activation = None if condition["received_activation"] is None else load_activation(condition)
    return {"evidence_kind": "prospective_native_vision_greedy_condition", "admission": "none", "native_qualification": False,
            "condition": condition, "condition_sha256": CONDITION_SHA256, "source_contract": vision.build_plan(),
            "collector_source_sha256": source_bindings(), "budget_derivation": budget_derivation(condition),
            "execution_enabled": NATIVE_VISION_GREEDY_ENABLED is True and condition["execution_enabled"] is True and activation is not None,
            "activation_received": activation is not None, "activation": activation, "load_readiness_received": readiness is not None,
            "planned_pairs": 32, "planned_arm_slots": 64, "observations": []}


def _require_enabled() -> dict:
    if NATIVE_VISION_GREEDY_ENABLED is not True:
        raise ValueError("native vision greedy execution is held")
    condition = read_condition()
    if condition["execution_enabled"] is not True or condition["received_activation"] is None:
        raise ValueError("separate received vision greedy activation is absent")
    load_activation(condition)
    return condition


def github_context(event: dict, environment: dict, source: str) -> dict:
    context = verify_github_context(event, environment)
    required = {"GITHUB_REPOSITORY": "edithatogo/models_lang", "GITHUB_REPOSITORY_ID": "1255096671",
        "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/heads/main", "GITHUB_RUN_ATTEMPT": "1",
        "RUNNER_OS": "Linux", "RUNNER_ARCH": "X64", "GITHUB_WORKFLOW_SHA": source,
        "GITHUB_WORKFLOW_REF": "edithatogo/models_lang/" + WORKFLOW_PATH + "@refs/heads/main"}
    repository = event.get("repository", {})
    if (any(environment.get(key) != expected for key, expected in required.items())
            or repository.get("id") != 1255096671 or repository.get("fork") is not False
            or repository.get("archived") is not False or repository.get("default_branch") != "main"
            or not (event.get("inputs", {}).get("execute_vision_greedy") is True
                    or event.get("inputs", {}).get("execute_vision_greedy") == "true")
            or not isinstance(source, str) or re.fullmatch(r"[0-9a-f]{40}", source) is None
            or environment.get("GITHUB_SHA") != source):
        raise ValueError("explicit first-attempt received-main vision greedy dispatch required")
    return {**{key: value for key, value in context.items() if key != "inference_executed"},
            "scope": ACTIVATION_SCOPE, "checked_out_source_sha": source,
            "workflow_ref": environment["GITHUB_WORKFLOW_REF"], "workflow_sha": source,
            "run_id": environment["GITHUB_RUN_ID"], "run_attempt": 1}


def bound_context(work: Path, *, existing=False) -> dict:
    source = admission._git("rev-parse", "HEAD").strip().decode("ascii")
    if admission._git("status", "--porcelain"):
        raise ValueError("received clean vision greedy checkout required")
    environment = dict(os.environ)
    event_path = Path(environment["GITHUB_EVENT_PATH"])
    if not 0 < event_path.stat().st_size <= admission.MAX_REFERENCE_BYTES:
        raise ValueError("bounded GitHub event required")
    context = github_context(native._json(event_path), environment, source)
    if (work.is_symlink() or work.resolve().parent != Path(environment["RUNNER_TEMP"]).resolve()
            or work.name != "paired-vision-greedy-" + context["run_id"] or work.exists() is not existing):
        raise ValueError("owned vision greedy work directory required")
    return context


def remaining_arm_allowance(evidence: Path, condition: dict, end: float, now: float) -> dict:
    if any(type(value) not in (int, float) or not math.isfinite(value) for value in (end, now)):
        raise ValueError("finite monotonic budget required")
    bounds, budget = condition["bounds"], condition["evidence"]
    files = [path for path in evidence.rglob("*.json") if path.is_file()]
    logs = [path for path in evidence.rglob("*.log") if path.is_file()]
    used, diagnostic = sum(path.stat().st_size for path in files), sum(path.stat().st_size for path in logs)
    needed = sum(bounds[key] for key in ("ready_seconds", "task_seconds", "cleanup_seconds", "rest_seconds"))
    reason = None
    if any(path.stat().st_size > budget["maximum_json_file_bytes"] for path in files):
        reason = "vision_existing_json_exceeds_per_file_bound"
    elif used + budget["next_arm_json_reserve_bytes"] + budget["terminal_json_reserve_bytes"] > budget["maximum_exported_json_bytes"]:
        reason = "vision_complete_denominator_and_next_arm_json_reserve"
    elif any(path.stat().st_size > budget["maximum_diagnostic_file_bytes"] for path in logs):
        reason = "vision_existing_diagnostic_exceeds_per_file_bound"
    elif diagnostic + budget["next_arm_diagnostic_reserve_bytes"] > budget["maximum_exported_diagnostic_bytes"]:
        reason = "vision_next_arm_diagnostic_reserve"
    elif end - now < needed + bounds["terminal_reserve_seconds"]:
        reason = "vision_terminal_and_next_arm_time_reserve"
    return {"may_start": reason is None, "reason": reason, "existing_json_bytes": used,
            "existing_diagnostic_bytes": diagnostic, "remaining_seconds": max(0, end - now)}


class VisionJournal(native.DurableJournal):
    PATHS = vision.STEPS

    def __init__(self, directory, metadata, launch, *, source, ordinal, owner_check=lambda: True):
        super().__init__(directory, metadata, launch, owner_check=owner_check)
        self.source, self.ordinal, self.result = source, ordinal, None

    def validate_properties(self, props):
        return vision.vision_load.properties_witness(props, self.metadata, self.launch)

    def before_completion(self):
        with (self.directory / "server.log").open("rb") as stream:
            raw = stream.read(image_runtime.MAX_LOG_BYTES + 1)
        if not 0 < len(raw) <= image_runtime.MAX_LOG_BYTES:
            raise ValueError("bounded pre-completion native log required")
        ledger._put(self.directory / "pre-completion-log.json", {
            "offset": len(raw), "prefix_sha256": hashlib.sha256(raw).hexdigest()})

    def after_collection(self, result):
        self.result = result
        ledger._put(self.directory / "transaction-witness.json", result["witness"])

    def after_cleanup(self, record):
        if self.result is None or self.result["record"] != record:
            raise ValueError("vision completed transaction witness unavailable")
        with (self.directory / "server.log").open("rb") as stream:
            raw = stream.read(image_runtime.MAX_LOG_BYTES + 1)
        witness = image_runtime.image_processing_witness(raw,
            native._json(self.directory.parent.parent / "metadata-projector.json"),
            self.source["arm_slots"][self.ordinal]["image"],
            native._json(self.directory / "pre-completion-log.json"),
            full_prompt_tokens=self.result["witness"]["full_prompt_tokens"])
        ledger._put(self.directory / "image-processing.json", witness)

    def partial_record(self, arm, status, reason):
        record = super().partial_record(arm, status, reason)
        prompt = record["rendered_prompt"]
        if prompt is not None:
            markers = vision.RANDOM_MEDIA.findall(prompt)
            if len(markers) == 1 and prompt.count("<__media_") == 1 and vision.MEDIA_MARKER not in prompt:
                record["rendered_prompt"] = prompt.replace(markers[0], vision.MEDIA_MARKER)
            else:
                record.update(rendered_prompt=None, prompt_ids=None)
        return record


def arm_plan(source: dict, ordinal: int) -> dict:
    return vision._slot(source, ordinal)["request"]


def collect_transaction(source, ordinal, metadata, *, port, deadline, retained, prior_prompt=None):
    if not isinstance(retained, VisionJournal):
        raise ValueError("owned durable vision journal required")
    return vision.collect_transaction(source, ordinal, metadata, port=port, deadline=deadline,
        retained=retained, prior_prompt=prior_prompt, before_completion=retained.before_completion)


def decoder_metadata(source: Path, assets: Path, evidence: Path, output: Path) -> None:
    """Fresh pinned reader values, never model loading or an inference request."""
    import gguf
    import numpy
    import yaml
    if (list(sys.version_info[:2]) != [3, 12] or numpy.__version__ != "2.5.5" or yaml.__version__ != "6.0.5"
            or not Path(gguf.__file__).resolve().is_relative_to((source / "gguf-py").resolve())):
        raise ValueError("pinned vision decoder metadata environment differs")
    rows = {}
    for role in ("target", "dflash2", "dspark"):
        identity = vision.vision_load.read_condition()["assets"][role]
        asset = assets / identity["path"]
        adapter.verify_file(asset, identity["size_bytes"], identity["sha256"])
        adapter.verify_file(assets / (role + "-LICENSE"), identity["licence"]["bytes"], identity["licence"]["sha256"])
        reader = gguf.GGUFReader(str(asset), mode="r")
        witness = adapter.tokenizer_witness(reader.fields)
        original = (evidence / ("metadata-" + role + ".json")).read_bytes()
        if witness != native._strict_json(original)["tokenizer_witness"]:
            raise ValueError("fresh vision decoder fields differ from retained metadata")
        rows[role] = {**native.decoded_tokenizer_fields(reader.fields, drafter=role != "target"),
            "asset": identity, "tokenizer_sha256": witness["tokenizer_sha256"],
            "raw_metadata_receipt_sha256": hashlib.sha256(original).hexdigest()}
    ledger._put(output, {"evidence_kind": "observed_read_only_vision_decoder_metadata", "admission": "none",
        "model_loaded": False, "inference_attempts": 0, "reader_revision": adapter.RUNTIME_REVISION,
        "reader_source_sha256": _digest(native._json(evidence / "reader-source.json")),
        "reader_wheels_sha256": _digest(native._json(evidence / "reader-wheels.json")), "roles": rows})


def validated_decoder_metadata(evidence: Path) -> dict:
    value = native._json(evidence / "native-vision-decoder-metadata.json")
    if (value.get("evidence_kind") != "observed_read_only_vision_decoder_metadata"
            or value.get("model_loaded") is not False or value.get("inference_attempts") != 0
            or value.get("reader_revision") != adapter.RUNTIME_REVISION
            or value.get("reader_source_sha256") != _digest(native._json(evidence / "reader-source.json"))
            or value.get("reader_wheels_sha256") != _digest(native._json(evidence / "reader-wheels.json"))
            or set(value.get("roles", {})) != {"target", "dflash2", "dspark"}):
        raise ValueError("fresh vision decoder provenance differs")
    rows = value["roles"]
    for role, row in rows.items():
        raw = (evidence / ("metadata-" + role + ".json")).read_bytes()
        witness = native._strict_json(raw)["tokenizer_witness"]
        if (row.get("asset") != vision.vision_load.read_condition()["assets"][role]
                or row.get("raw_metadata_receipt_sha256") != hashlib.sha256(raw).hexdigest()
                or row.get("tokenizer_sha256") != witness["tokenizer_sha256"]
                or witness["tokenizer_sha256"] != _digest(witness["fields"])
                or type(row.get("vocabulary_count")) is not int or row["vocabulary_count"] <= 0):
            raise ValueError("fresh vision decoder asset and vocabulary witness differs")
        if role == "target":
            if row.get("mask_token_id") is not None:
                raise ValueError("vision target unexpectedly declares a mask token")
        else:
            mask = next((field for field in witness["fields"] if field["key"] == "tokenizer.ggml.mask_token_id"), None)
            if (type(row.get("mask_token_id")) is not int or not 0 <= row["mask_token_id"] < row["vocabulary_count"]
                    or mask is None or row.get("mask_field") != {"bytes": mask["size_bytes"], "sha256": mask["sha256"]}
                    or type(row.get("expected_runtime_block_size")) is not int or row["expected_runtime_block_size"] <= 0):
                raise ValueError("fresh vision drafter mask and block witness unavailable")
    if (rows["dflash2"]["mask_token_id"] != rows["dspark"]["mask_token_id"]
            or len({row["vocabulary_count"] for row in rows.values()}) != 1):
        raise ValueError("vision target and drafter vocabulary relationship differs")
    return rows


def prepare_decoder_metadata(work: Path, end: float) -> None:
    private, evidence = work / "private", work / "evidence"
    environment = {"PATH": "/usr/bin:/bin", "HOME": str(private / "home"), "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONPATH": str(private / "source/gguf-py") + os.pathsep + str(ROOT) + os.pathsep + str(ROOT / "src")}
    acquisition._command([str(private / "reader-venv/bin/python"), "-B", "-m", MODULE, "decoder-metadata",
        "--source", str(private / "source"), "--assets", str(private / "assets"), "--evidence", str(evidence),
        "--output", str(evidence / "native-vision-decoder-metadata.json")],
        evidence / "native-vision-decoder-metadata.log", end, 55, env=environment)
    validated_decoder_metadata(evidence)
    image_runtime._metadata(native._json(evidence / "metadata-projector.json"))


def prior_prompt(evidence: Path, source: dict, ordinal: int) -> dict | None:
    fixture_id = source["arm_slots"][ordinal]["fixture_id"]
    for slot in source["arm_slots"][:ordinal]:
        if slot["fixture_id"] == fixture_id:
            witness = native._json(evidence / "arms" / f"{slot['ordinal']:03d}" / "transaction-witness.json")
            return {key: witness[key] for key in vision.PROMPT_WITNESS_KEYS}
    return None


def worker(work: Path, ordinal: int, budget_end: float) -> int:
    condition = _require_enabled()
    bound_context(work, existing=True)
    if (type(budget_end) not in (int, float) or not math.isfinite(budget_end)
            or not 0 < budget_end - time.monotonic() <= condition["bounds"]["overall_seconds"]):
        raise ValueError("finite vision worker deadline unavailable")
    source, evidence = vision.build_plan(), work / "evidence"
    request = arm_plan(source, ordinal)
    _, _, states = ledger._state(evidence / "ledger", source, contract=vision_ledger.CONTRACT)
    if states[ordinal] != "started":
        raise ValueError("vision worker lacks its durable frozen start")
    decoded = validated_decoder_metadata(evidence)
    directory = evidence / "arms" / f"{ordinal:03d}"
    launch = vision.prepare_launch(source, ordinal, work / "private/runtime/llama-b13358",
                                   work / "private/assets", work / "private" / f"home-{ordinal:03d}")
    if native._json(directory / "launch.json") != launch:
        raise ValueError("prepared vision launch changed")
    metadata = native._json(evidence / "metadata-target.json")["tokenizer_witness"]
    result = native.worker_core(source, ordinal, metadata, launch, directory, budget_end=budget_end,
        prior_prompt=prior_prompt(evidence, source, ordinal), decoded=decoded[request["method"]],
        arm_plan=arm_plan, collect_transaction=collect_transaction, observation_kind=OBSERVATION_KIND,
        journal_factory=lambda *args, **kwargs: VisionJournal(*args, **kwargs, source=source, ordinal=ordinal))
    return 0 if result["record"]["status"] == "completed" else 1


def run_arms(work: Path, source: dict, runtime: Path, assets: Path, end: float) -> dict | None:
    condition = read_condition()
    evidence, arms = work / "evidence", work / "evidence/arms"
    arms.mkdir()
    arm_end = end - condition["bounds"]["terminal_reserve_seconds"]
    for ordinal in range(64):
        allowance = remaining_arm_allowance(evidence, condition, end, time.monotonic())
        if not allowance["may_start"]:
            return {"status": "not_attempted", "ordinal": ordinal, **allowance}
        directory = arms / f"{ordinal:03d}"
        directory.mkdir()
        home = work / "private" / f"home-{ordinal:03d}"
        home.mkdir()
        ledger._put(directory / "launch.json", vision.prepare_launch(source, ordinal, runtime, assets, home))

        def spawn():
            environment = {"PATH": "/usr/bin:/bin", "HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1",
                "PYTHONPATH": str(ROOT) + os.pathsep + str(ROOT / "src")}
            names = ("GITHUB_ACTIONS", "GITHUB_REPOSITORY", "GITHUB_REPOSITORY_ID", "GITHUB_EVENT_NAME",
                "GITHUB_REF", "GITHUB_RUN_ATTEMPT", "GITHUB_SHA", "GITHUB_EVENT_PATH", "GITHUB_RUN_ID",
                "GITHUB_WORKFLOW_REF", "GITHUB_WORKFLOW_SHA", "RUNNER_TEMP", "RUNNER_OS", "RUNNER_ARCH",
                "RUNNER_ENVIRONMENT", "DECISION_RUNNER_LABEL")
            environment.update({name: os.environ[name] for name in names if name in os.environ})
            with (directory / "worker.log").open("xb") as stream:
                return subprocess.Popen([sys.executable, "-B", "-m", MODULE, "worker", "--work", str(work),
                    "--ordinal", str(ordinal), "--budget-end", str(arm_end)], cwd=ROOT, env=environment,
                    stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)

        result = native.supervise_native_arm(evidence / "ledger", source, ordinal, directory,
            spawn=spawn, budget_end=arm_end, ledger_contract=vision_ledger.CONTRACT,
            observation_kind=OBSERVATION_KIND, supervision_kind=SUPERVISION_KIND)
        if result["status"] != "completed":
            return result
    return None


def retained_files(evidence: Path) -> list[dict]:
    excluded = {"receipt.json", "evidence-manifest.json", "vision-summary.json", "dflash2-receipt.json", "dspark-receipt.json"}
    paths = list(evidence.rglob("*"))
    if any(path.is_symlink() for path in paths):
        raise ValueError("indirect vision evidence is not retained")
    return [native._file_identity(path, evidence) for path in sorted(paths) if path.is_file()
            and path.suffix in (".json", ".log") and not (path.parent == evidence and path.name in excluded)]


def saved_transaction(directory: Path) -> list[dict]:
    transaction = []
    for index in range(5):
        saved = native._json(directory / f"step-{index:03d}.json")
        raw = base64.b64decode(saved["raw_response_base64"], validate=True)
        if (len(raw), hashlib.sha256(raw).hexdigest()) != (saved["response_bytes"], saved["response_sha256"]):
            raise ValueError("original native vision response bytes differ")
        transaction.append({"path": saved["path"], "request": saved["request"], "response": raw})
    return transaction


def _completed_arm_witness(evidence: Path, source: dict, ordinal: int, record: dict,
                           metadata: dict, decoded: dict, previous: dict | None) -> dict:
    directory = evidence / "arms" / f"{ordinal:03d}"
    tx = saved_transaction(directory)
    result = vision.replay_saved_transaction(source, ordinal, metadata, tx, record["whole_task_ms"], prior_prompt=previous)
    observation, proof, launch, finished, ack, ready = (native._json(directory / name) for name in
        ("worker-result.json", "supervision.json", "launch.json", "task-finished.json", "resource-ack.json", "ready.json"))
    request = arm_plan(source, ordinal)
    assets = launch["assets"]
    roles = {"target", "projector"} | ({"drafter"} if request["drafter"] is not None else set())
    if set(assets) != roles or any(any(assets[role].get(key) != value for key, value in request[role].items()) for role in roles):
        raise ValueError("completed vision asset identities differ")
    argv = [launch["executable"]["local_path"], *request["common_args"], "--model", assets["target"]["local_path"], *request["draft_args"]]
    if request["drafter"] is not None:
        argv += ["--model-draft", assets["drafter"]["local_path"]]
    argv += ["--mmproj", assets["projector"]["local_path"], *request["projector_args"], *request["diagnostic_args"]]
    environment = launch.get("environment", {})
    properties = vision.vision_load.properties_witness(native._strict_json(tx[0]["response"]), metadata, launch)
    libraries = observation.get("mapped_libraries")
    valid_libraries = (isinstance(libraries, list) and bool(libraries) and all(isinstance(row, dict)
        and isinstance(row.get("path"), str) and bool(row["path"]) and type(row.get("size_bytes")) is int and row["size_bytes"] > 0
        and isinstance(row.get("sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) is not None for row in libraries))
    finite = lambda value: type(value) in (int, float) and math.isfinite(value) and value >= 0
    terminal = proof.get("terminal_resource_observation") or {}
    affinity = observation.get("process_affinity")
    valid_affinity = (isinstance(affinity, list) and len(affinity) == 4
        and all(type(cpu) is int and cpu >= 0 for cpu in affinity) and len(set(affinity)) == 4)
    if (result["record"] != record or native._decoded_record(observation) != record
            or native._json(directory / "transaction-witness.json") != result["witness"]
            or observation.get("evidence_kind") != OBSERVATION_KIND or type(observation.get("ordinal")) is not int
            or observation["ordinal"] != ordinal or observation.get("admission") != "none" or observation.get("native_qualification") is not False
            or observation.get("launch_sha256") != _digest(launch) or observation.get("properties") != properties
            or launch.get("arm_plan_sha256") != _digest(request) or launch.get("vision_source_plan_sha256") != _digest(source)
            or launch.get("argv") != argv or launch.get("runtime_revision") != adapter.RUNTIME_REVISION
            or launch["executable"].get("sha256") != adapter.BINARY_SHA256
            or set(environment) != {"PATH", "HOME", "LD_LIBRARY_PATH", "LLAMA_MEDIA_MARKER"}
            or environment.get("PATH") != "/usr/bin:/bin" or environment.get("LLAMA_MEDIA_MARKER") != vision.MEDIA_MARKER
            or environment.get("LD_LIBRARY_PATH") != str(Path(argv[0]).parent)
            or not isinstance(environment.get("HOME"), str) or not Path(environment["HOME"]).is_absolute()
            or Path(environment["HOME"]).name != f"home-{ordinal:03d}"
            or observation.get("server_cleanup_confirmed") is not True or observation.get("terminal_resource_acknowledged") is not True
            or type(observation.get("completion_attempts")) is not int or observation["completion_attempts"] != 1
            or any(type(observation.get(name)) is not int or observation[name] <= 0 for name in ("worker_pid", "server_pid"))
            or observation["worker_pid"] == observation["server_pid"]
            or not finite(observation.get("startup_seconds")) or observation["startup_seconds"] > 45
            or not valid_affinity or not valid_libraries
            or observation.get("mapped_libraries_sha256") != _digest(libraries)
            or observation.get("decoder_startup") != native.decoder_startup(directory / "server.log", request["decoder_mode"], decoded)
            or finished.get("record_sha256") != _digest(native._encoded_record(record))
            or type(finished.get("ordinal")) is not int or finished["ordinal"] != ordinal
            or not finite(finished.get("finished_at")) or not finite(ready.get("ready_at"))
            or not ready["ready_at"] <= finished["finished_at"] <= ready["ready_at"] + 90
            or ready.get("server_pid") != observation.get("server_pid")
            or ack.get("task_finished_sha256") != _digest(finished) or ack.get("resource_limits_passed") is not True
            or type(ack.get("ordinal")) is not int or ack["ordinal"] != ordinal
            or type(terminal.get("rss_bytes")) is not int or not 0 <= terminal["rss_bytes"] <= 8 * native.supervisor.GIB
            or type(terminal.get("available_bytes")) is not int or terminal["available_bytes"] < 2 * native.supervisor.GIB
            or not finite(terminal.get("observed_at")) or terminal["observed_at"] < finished["finished_at"]
            or proof.get("evidence_kind") != SUPERVISION_KIND or proof.get("ready_observed") is not True
            or type(proof.get("child_exit_code")) is not int or proof["child_exit_code"] != 0
            or proof.get("status") != "completed" or proof.get("cleanup_confirmed") is not True or proof.get("rest_completed") is not True
            or proof.get("parent_failure") is not None or proof.get("terminal_evidence_error") is not None):
        raise ValueError("completed vision arm lacks matching original transaction or lifecycle proof")
    samples = proof.get("resource_samples")
    if (not isinstance(samples, list) or not samples or any(not isinstance(row, list) or len(row) != 3
            or not finite(row[0]) or type(row[1]) is not int or not 0 <= row[1] <= 8 * native.supervisor.GIB
            or type(row[2]) is not int or row[2] < 2 * native.supervisor.GIB for row in samples)
            or any(not 0 <= b[0] - a[0] <= 1 for a, b in zip(samples, samples[1:]))
            or proof.get("sample_interval_seconds") != 0.25 or not finite(proof.get("rest_seconds_observed"))
            or proof["rest_seconds_observed"] < 2
            or type(proof.get("observed_peak_rss_bytes")) is not int
            or not max(row[1] for row in samples) <= proof["observed_peak_rss_bytes"] <= 8 * native.supervisor.GIB
            or type(proof.get("minimum_observed_available_bytes")) is not int
            or not 2 * native.supervisor.GIB <= proof["minimum_observed_available_bytes"] <= min(row[2] for row in samples)):
        raise ValueError("vision retained resource monitoring or rest condition differs")
    exit_proof = proof.get("cleanup_exit_observation")
    if exit_proof is not None and (not isinstance(exit_proof, dict)
            or type(exit_proof.get("child_exit_code")) is not int or exit_proof["child_exit_code"] != 0
            or not finite(exit_proof.get("observed_at")) or exit_proof["observed_at"] < terminal["observed_at"]
            or type(exit_proof.get("available_bytes")) is not int or exit_proof["available_bytes"] < 2 * native.supervisor.GIB):
        raise ValueError("vision cleanup-exit proof differs")
    resource_error = proof.get("resource_observation_error")
    if resource_error is not None and (not isinstance(resource_error, dict) or exit_proof is None
            or resource_error.get("phase") != "cleanup"):
        raise ValueError("missing required vision resource observation remains a failure")
    with (directory / "server.log").open("rb") as stream:
        raw = stream.read(image_runtime.MAX_LOG_BYTES + 1)
    image = image_runtime.image_processing_witness(raw, native._json(evidence / "metadata-projector.json"),
        source["arm_slots"][ordinal]["image"], native._json(directory / "pre-completion-log.json"),
        full_prompt_tokens=result["witness"]["full_prompt_tokens"])
    if native._json(directory / "image-processing.json") != image:
        raise ValueError("completed vision image-processing witness differs from original log")
    return {"ordinal": ordinal, "pair_id": record["pair_id"], "arm": record["arm"],
            "image_tokens": image["image_tokens"], "processed_dimensions": image["processed_dimensions"],
            "image_processing_sha256": _digest(image), "transaction_witness": result["witness"],
            "pixel_tensor_replay_verified": False, "native_qualification": False}


def _observed_headers(evidence: Path, source: dict, report: dict, manifest: dict) -> list[dict]:
    identity = native._observed_runtime_identity(evidence, manifest)
    inventory, prior = identity["inventory"], identity["prior"]
    assets = vision.vision_load.read_condition()["assets"]
    records = {role: native._json(evidence / ("metadata-" + role + ".json")) for role in assets}
    for role, record in records.items():
        if (record.get("evidence_kind") != "observed_read_only_vision_gguf_metadata" or record.get("asset") != assets[role]
                or record.get("licence_sha256") != assets[role]["licence"]["sha256"]
                or record.get("reader_revision") != adapter.RUNTIME_REVISION or record.get("model_loaded") is not False
                or type(record.get("inference_attempts")) is not int or record["inference_attempts"] != 0
                or type(record.get("image_encoding_attempts")) is not int or record["image_encoding_attempts"] != 0):
            raise ValueError("observed vision asset, licence or reader identity differs")
    target = records["target"]["tokenizer_witness"]
    adapter.template_projection(target, required=True)
    preprocessing = image_runtime._metadata(records["projector"])
    rights = native._json(evidence / "rights-review.json")
    if (rights.get("condition_sha256") != CONDITION_SHA256
            or rights.get("intended_use_confirmation") != read_condition()["intended_use_confirmation"]
            or rights.get("source_revision") != report["context"]["checked_out_source_sha"]
            or rights.get("assets") != {role: {"asset_sha256": row["sha256"], "licence": row["licence"]} for role, row in assets.items()}):
        raise ValueError("vision exact per-role rights and source binding differs")
    frozen, headers = source["frozen_vision_plan"], []
    for condition in frozen["conditions"]:
        method = condition["method"]
        configs = {arm: [slot["request"] for slot in source["arm_slots"] if slot["method"] == method and slot["arm"] == arm] for arm in ARMS}
        headers.append({"profile": "paired-decoder-qualification", "schema_version": 1, "evidence_kind": "observed",
            "admission": "none", "data_class": "synthetic", "task_id": frozen["protocol_id"],
            "target": {"id": frozen["target"]["id"], "revision": frozen["target"]["revision"], "representation": "gguf",
                "quantisation": frozen["target"]["quantisation"], "asset_manifest_sha256": _digest(assets["target"]),
                "licence_sha256": records["target"]["licence_sha256"], "tokenizer_sha256": target["tokenizer_sha256"],
                "chat_template_sha256": target["chat_template_sha256"]},
            "hardware": {"os": inventory["os"]["name"], "os_version": inventory["os"]["version"]["value"],
                "architecture": inventory["cpu"]["architecture"]["value"], "device_class": "github_standard_public_cpu",
                "accelerator": "cpu_only_condition", "driver_version": None,
                "memory_bytes": inventory["memory"]["os_visible_total_bytes"]["value"], "gpu_memory_bytes": None,
                "device_observation_sha256": identity["inventory_sha256"]},
            "runtime": {"name": "llama.cpp", "version": prior["runtime"]["observed_version"],
                "source_revision": adapter.RUNTIME_REVISION, "build_sha256": adapter.BINARY_SHA256,
                "environment_sha256": _digest({"device": identity["inventory_sha256"], "manifest": identity["manifest_sha256"]})},
            "conditions": {"mode": "greedy", "context_tokens": 2048, "max_output_tokens": 128, "batch_size": 1,
                "shared_config_sha256": _digest({"args": adapter.COMMON_ARGS, "projector": assets["projector"],
                    "preprocessing": preprocessing, "diagnostic_args": image_runtime.LOG_ARGS}),
                "sampling_config_sha256": _digest(adapter.COMPLETION), "fidelity_protocol_sha256": frozen["input_sha256"]["protocol"]},
            "baseline": {"decoder": "standard", "config_sha256": _digest(configs["baseline"])},
            "accelerated": {"decoder": method, "verifier": condition["verifier"], "config_sha256": _digest(configs["accelerated"]),
                "drafter": {"id": condition["drafter_id"], "revision": condition["drafter_revision"],
                    "target_id": frozen["target"]["id"], "target_revision": frozen["target"]["revision"], "representation": "gguf",
                    "quantisation": condition["drafter_quantisation"], "asset_manifest_sha256": _digest(assets[method]),
                    "licence_sha256": records[method]["licence_sha256"]}},
            "provenance": {"source_revision": report["context"]["checked_out_source_sha"],
                "protocol_sha256": frozen["input_sha256"]["protocol"],
                "fixture_manifest_sha256": _digest({key: frozen["input_sha256"][key] for key in ("vision_fixtures", "vision_references")}),
                "evidence_manifest_sha256": identity["manifest_sha256"],
                "rights_review_sha256": hashlib.sha256((evidence / "rights-review.json").read_bytes()).hexdigest(),
                "collector_version": "paired-decoder-native-vision-greedy/v1", "evaluated_at": report["evaluated_at"]},
            "schedule": condition["schedule"]})
    return headers


def bind_observed_receipts(evidence: Path, source: dict, report: dict, manifest: dict) -> dict:
    """Bind all original bytes and complete proof; failed arms stay failed."""
    vision.validate_plan(source)
    if (manifest.get("condition_sha256") != CONDITION_SHA256 or manifest.get("source_plan_sha256") != _digest(source)
            or manifest.get("collector_source_sha256") != source_bindings() or native._json(evidence / "plan.json") != plan()
            or report.get("condition_sha256") != CONDITION_SHA256):
        raise ValueError("vision source, held contract or collector provenance differs")
    retained = retained_files(evidence)
    if manifest.get("files") != retained or any(row["stable_bytes"] is not True for row in retained):
        raise ValueError("vision manifest must bind exact complete stable retained files")
    records = ledger.recover(evidence / "ledger", source, contract=vision_ledger.CONTRACT)
    derived = vision_ledger.summarize(source, records)
    decoded = validated_decoder_metadata(evidence)
    metadata = native._json(evidence / "metadata-target.json")["tokenizer_witness"]
    witnesses, prompts = [], {}
    for ordinal, record in enumerate(records):
        directory = evidence / "arms" / f"{ordinal:03d}"
        if record["status"] == "not_attempted" and directory.exists() and any(path.name.startswith("step-")
                or path.name in ("ready.json", "worker-result.json") for path in directory.iterdir()):
            raise ValueError("unattempted vision slot carries native execution evidence")
        proof_path = directory / "supervision.json"
        if proof_path.exists() and native._json(proof_path).get("status") != record["status"]:
            raise ValueError("vision ledger and parent supervision outcomes differ")
        if record["status"] == "completed":
            slot = source["arm_slots"][ordinal]
            witness = _completed_arm_witness(evidence, source, ordinal, record, metadata,
                                            decoded[slot["method"]], prompts.get(slot["fixture_id"]))
            witnesses.append(witness)
            prompts[slot["fixture_id"]] = {key: witness["transaction_witness"][key] for key in vision.PROMPT_WITNESS_KEYS}
    receipts = []
    for header in _observed_headers(evidence, source, report, manifest):
        selected = {(row["pair_id"], row["arm"]): row for row in derived["observations"] if row["method"] == header["accelerated"]["decoder"]}
        observations = []
        for pair in header["schedule"]:
            output = {"pair_id": pair["pair_id"]}
            for arm in ARMS:
                row = selected[pair["pair_id"], arm]
                portable = ledger._portable(row)
                path = evidence / "ledger" / f"{row['ordinal']:03d}.result.json"
                portable["receipt_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
                proof = evidence / "arms" / f"{row['ordinal']:03d}" / "supervision.json"
                if row["status"] != "not_attempted" and proof.exists():
                    portable["metrics"]["peak_ram_bytes"] = native._json(proof)["observed_peak_rss_bytes"]
                output[arm] = portable
            observations.append(output)
        header["observations"] = observations
        validate_and_summarize(header)
        receipts.append(header)
    return {"receipts": receipts, "image_processing_witnesses": witnesses, "native_qualification": False,
            "pixel_tensor_replay_verified": False, "admission": "none"}


def finalize(work: Path) -> dict | None:
    """Retain every frozen outcome after success, failure or a finite-bound stop."""
    evidence = work / "evidence"
    if not (evidence / "receipt.json").exists():
        return None
    report = native._json(evidence / "receipt.json")
    condition, source = read_condition(), vision.build_plan()
    if report.get("condition_sha256") != CONDITION_SHA256:
        raise ValueError("refuse to finalize another vision condition")
    records = ledger.recover(evidence / "ledger", source, contract=vision_ledger.CONTRACT)
    counts = dict(Counter({status: 0 for status in STATUSES}) + Counter(row["status"] for row in records))
    counts = {status: counts.get(status, 0) for status in STATUSES}
    completed = counts["completed"]
    report.update(evaluated_at=report.get("evaluated_at") or datetime.now(timezone.utc).isoformat(),
        planned_pairs=32, planned_arm_slots=64, completed_arm_slots=completed, status_counts=counts,
        native_qualification=False, admission="none", pixel_tensor_replay_verified=False)
    known, unknown = 0, 0
    for ordinal, record in enumerate(records):
        if record["status"] == "not_attempted":
            continue
        try:
            attempts = native._json(evidence / "arms" / f"{ordinal:03d}" / "worker-result.json").get("completion_attempts")
        except (OSError, ValueError):
            attempts = None
        known += type(attempts) is int and attempts == 1
        unknown += type(attempts) is not int or attempts not in (0, 1)
    report.update(completion_requests_with_received_response=known, completion_dispatches_unknown=unknown,
                  inference_executed=True if completed else None if known or unknown else False)
    if counts["unknown"] or report.get("temporary_assets_removed") is not True:
        report["status"] = "unknown"
    elif report.get("failure") is not None or any(counts[status] for status in ("failed", "timed_out", "cancelled")):
        report["status"] = "failed"
    elif completed == 64 and report.get("preparation_status") == "completed":
        report["status"] = "completed"
    else:
        report["status"] = "incomplete"
    files = retained_files(evidence)
    manifest = {"evidence_kind": "native_vision_greedy_evidence_manifest", "admission": "none", "native_qualification": False,
        "condition_sha256": CONDITION_SHA256, "source_plan_sha256": _digest(source),
        "collector_source_sha256": source_bindings(), "files": files,
        "transport_retention": "successful HTTP bodies and canonical requests; failures retain bounded original logs",
        "resources": "process-tree samples and terminal observation; no true-peak or unsampled-interval claim",
        "image_processing": "source-bound metadata and actual encoder geometry/output; no pixel-tensor replay"}
    native.checkpoint(evidence / "evidence-manifest.json", manifest)
    report["evidence_manifest_sha256"] = hashlib.sha256((evidence / "evidence-manifest.json").read_bytes()).hexdigest()
    report["source_bindings_unchanged"] = report.get("collector_source_sha256") == source_bindings()
    report["evidence_files_stable"] = all(row["stable_bytes"] is True for row in files)
    report.update(portable_receipts=[], portable_receipt_failure=None, image_processing_witnesses=[])
    rows = [{"ordinal": index, "status": record["status"], "reason": record["reason"],
             "whole_task_ms": record["whole_task_ms"], "transaction": None} for index, record in enumerate(records)]
    try:
        for ordinal, record in enumerate(records):
            if record["status"] == "completed":
                rows[ordinal]["transaction"] = saved_transaction(evidence / "arms" / f"{ordinal:03d}")
        metadata = native._json(evidence / "metadata-target.json")["tokenizer_witness"] if completed else None
        summary = vision.summarize_outcomes(source, metadata, rows)
        native.checkpoint(evidence / "vision-summary.json", summary)
        report["visual_correctness"] = {key: summary[key] for key in
            ("complete_pairs", "correct_arms", "greedy_token_agreement_pairs", "contrast_groups", "contrast_groups_correct")}
        if report.get("preparation_status") == "completed":
            bound = bind_observed_receipts(evidence, source, report, manifest)
            report["image_processing_witnesses"] = bound["image_processing_witnesses"]
            for receipt in bound["receipts"]:
                path = evidence / (receipt["accelerated"]["decoder"] + "-receipt.json")
                native.checkpoint(path, receipt)
                report["portable_receipts"].append(native._file_identity(path, evidence))
    except (OSError, ValueError, TypeError, KeyError) as error:
        report["portable_receipt_failure"] = type(error).__name__ + ": " + str(error)[:240]
    report["image_encoding_verified_arms"] = len(report["image_processing_witnesses"])
    budget = condition["evidence"]
    json_paths = [path for path in evidence.rglob("*.json") if path.is_file() and path != evidence / "receipt.json"]
    logs = [path.stat().st_size for path in evidence.rglob("*.log") if path.is_file()]
    report["diagnostic_export"] = {"retention": "exact_raw_base64_chunks", "file_count": len(logs), "total_bytes": sum(logs)}
    report["diagnostic_export_within_bound"] = (all(size <= budget["maximum_diagnostic_file_bytes"] for size in logs)
        and sum(logs) <= budget["maximum_exported_diagnostic_bytes"])
    report["json_export_within_bound"] = False
    receipt_bytes = len(canonical_input(report)) + 1
    report["json_export_within_bound"] = (receipt_bytes <= budget["maximum_json_file_bytes"]
        and all(path.stat().st_size <= budget["maximum_json_file_bytes"] for path in json_paths)
        and sum(path.stat().st_size for path in json_paths) + receipt_bytes <= budget["maximum_exported_json_bytes"])
    if report["portable_receipt_failure"] is not None or not all(report[key] is True for key in
            ("source_bindings_unchanged", "evidence_files_stable", "diagnostic_export_within_bound", "json_export_within_bound")):
        report["status"] = "unknown"
    native.checkpoint(evidence / "receipt.json", report)
    return report


def execute(work: Path) -> int:
    condition = _require_enabled()
    if tuple(sys.version_info[:2]) != (3, 12):
        raise ValueError("received Python 3.12 preparation environment required")
    context = bound_context(work)
    readiness = load_readiness(condition)
    source = vision.build_plan()
    work.mkdir()
    evidence = work / "evidence"
    evidence.mkdir()
    ledger.initialize(evidence / "ledger", source, contract=vision_ledger.CONTRACT)
    ledger._put(evidence / "plan.json", plan())
    start = time.monotonic()
    end = start + condition["bounds"]["overall_seconds"]
    report = {"evidence_kind": "native_vision_greedy_condition_observation", "admission": "none", "native_qualification": False,
        "condition_sha256": CONDITION_SHA256, "context": context, "load_readiness": readiness["receipt"],
        "collector_source_sha256": source_bindings(), "status": "not_attempted", "preparation_status": "not_attempted",
        "failure": None, "stop_reason": None, "temporary_assets_removed": None, "budget_derivation": budget_derivation(condition)}
    native.checkpoint(evidence / "receipt.json", report)
    previous = signal.getsignal(signal.SIGTERM)

    def interrupted(signum, frame):
        raise KeyboardInterrupt("vision greedy condition interrupted")

    signal.signal(signal.SIGTERM, interrupted)
    try:
        inventory = native.collect_inventory("github-ubuntu-24-vision-greedy")
        ledger._put(evidence / "device-inventory.json", inventory)
        capacity = acquisition.capacity(work, inventory)
        ledger._put(evidence / "capacity.json", capacity)
        if not capacity["passed"]:
            raise ValueError("fresh fixed vision runner capacity unavailable")
        report["preparation_status"] = "started"
        native.checkpoint(evidence / "receipt.json", report)
        preparation_end = min(end, start + condition["bounds"]["preparation_seconds"])
        runtime, assets, _ = vision.vision_load.prepare(work, preparation_end)
        prepare_decoder_metadata(work, preparation_end)
        ledger._put(evidence / "rights-review.json", {
            "scope": condition["purpose"], "intended_use_confirmation": condition["intended_use_confirmation"],
            "condition_sha256": CONDITION_SHA256, "source_revision": context["checked_out_source_sha"],
            "assets": {role: {"asset_sha256": row["sha256"], "licence": row["licence"]}
                       for role, row in vision.vision_load.read_condition()["assets"].items()},
            "basis": "received intended-use declaration and exact per-role licence verification", "admission": "none"})
        report["preparation_status"] = "completed"
        native.checkpoint(evidence / "receipt.json", report)
        stopped = run_arms(work, source, runtime, assets, end)
        if stopped is not None:
            report["stop_reason" if stopped["status"] == "not_attempted" else "failure"] = stopped["reason"] or "vision_arm_incomplete"
    except (Exception, KeyboardInterrupt) as error:
        report["failure"] = type(error).__name__ + ": " + str(error)[:240]
        if report["preparation_status"] != "completed":
            report["preparation_status"] = "unknown" if isinstance(error, KeyboardInterrupt) else "failed"
    finally:
        shutil.rmtree(work / "private", ignore_errors=True)
        report["temporary_assets_removed"] = not (work / "private").exists()
        native.checkpoint(evidence / "receipt.json", report)
        signal.signal(signal.SIGTERM, previous)
    result = finalize(work)
    return 0 if result is not None and result["status"] == "completed" else 1


def report_evidence(work: Path) -> bool:
    valid = True
    try:
        report = finalize(work)
        print(json.dumps({"evidence_kind": "vision_greedy_summary", "status": report["status"] if report else None,
                          "completed_arm_slots": report["completed_arm_slots"] if report else None}, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError) as error:
        valid = False
        print(json.dumps({"evidence_kind": "vision_greedy_finalization_error", "error": type(error).__name__,
                          "message": str(error)[:240]}, sort_keys=True))
    budget = read_condition()["evidence"]
    exported = acquisition.emit_evidence(work, maximum_json_file_bytes=budget["maximum_json_file_bytes"],
        maximum_exported_json_bytes=budget["maximum_exported_json_bytes"],
        maximum_diagnostic_file_bytes=budget["maximum_diagnostic_file_bytes"],
        maximum_exported_diagnostic_bytes=budget["maximum_exported_diagnostic_bytes"])
    return valid and exported


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("plan")
    for name in ("run", "worker", "report"):
        command = commands.add_parser(name)
        command.add_argument("--work", type=Path, required=True)
        if name == "worker":
            command.add_argument("--ordinal", type=int, required=True)
            command.add_argument("--budget-end", type=float, required=True)
    metadata_command = commands.add_parser("decoder-metadata")
    for name in ("source", "assets", "evidence", "output"):
        metadata_command.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "plan":
        print(json.dumps(plan(), sort_keys=True, allow_nan=False))
        return 0
    if args.command == "decoder-metadata":
        decoder_metadata(args.source, args.assets, args.evidence, args.output)
        return 0
    if args.command == "run":
        return execute(args.work)
    if args.command == "worker":
        return worker(args.work, args.ordinal, args.budget_end)
    return 0 if report_evidence(args.work) else 1


if __name__ == "__main__":
    raise SystemExit(main())
