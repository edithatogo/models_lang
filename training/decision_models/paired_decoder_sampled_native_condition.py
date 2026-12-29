"""Sampled-text native supplement with explicit source-bound manual admission.

The exact sampled contract, pure replay, durable ledger, native worker and
resource lifecycle are reused. Only DFlash2's 128 prospective arms can start;
all 256 frozen slots remain in recovery and reports. DSpark baselines are held
and its exact accelerated probabilistic path remains unsupported.

The new 21,000-second, 32-MiB JSON and 16-MiB exact diagnostic allowances are
prospective stop limits, not runtime estimates or completion guarantees.
The manual workflow remains held
until both source switches and an exact received activation are admitted.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import math
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import signal
import subprocess
import sys
import time

from . import paired_decoder_native_condition as native
from . import paired_decoder_sampled_contract as sampled
from . import paired_decoder_sampled_ledger as sampled_ledger
from . import paired_decoder_sampled_replay as replay
from .freeze_paired_decoder_canary import _digest, canonical_input
from .paired_decoder_receipt import ARMS, validate_and_summarize
from .runner_policy import verify_github_context

ledger, session, acquisition, adapter = native.ledger, native.session, native.acquisition, native.adapter
ROOT = native.ROOT
CONDITION_FILE = Path(__file__).with_suffix(".json")
CONDITION_SHA256 = "d67213cdd8d807d2b8c0aad13f10afadffb44e98818da4ed3db84045077f7ee8"
NATIVE_SAMPLED_ENABLED = False
SOURCE_MODULE = "training.decision_models.paired_decoder_sampled_native_condition"
OBSERVATION_KIND = "native_sampled_arm_observation"
SUPERVISION_KIND = "native_sampled_process_supervision"
WORKFLOW_PATH = ".github/workflows/paired-decoder-native-sampled.yml"
ACTIVATION_PROFILE = "paired-sampled-native-activation-v1"
ACTIVATION_SCOPE = "fixed_public_cpu_dflash2_sampled_text_only"
# Already observed parent facts, not future receiving or activation identities.
PARENT_RUNS = {
    "prior_complete_run": {"run_id": "52502286928", "source_revision": "0c6921281761e7c4829e18a3548d3aaa5ddd3b8c",
        "receipt_sha256": "9a69998b9acce0e15ae5cb7a9d5b3e16cab6dacc1ac494827a8b86bd05bbadfd",
        "status": "completed", "completed_arm_slots": 64, "canary_fidelity_complete": True},
    "failed_run": {"run_id": "52505309411", "source_revision": "a821010dd77dd107ccb457929ac8157a6c85b5dc",
        "receipt_sha256": "8e28588052b8a754e8d3ea66fa5e5379af63000cf328ab4c30c1b99896209c20",
        "status": "failed", "completed_arm_slots": 38, "canary_fidelity_complete": False},
}


def read_condition(path: Path = CONDITION_FILE) -> dict:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CONDITION_SHA256:
        raise ValueError("sampled native condition differs from reviewed source")
    value = native._strict_json(raw)
    source = sampled.build_plan()
    previous = acquisition.read_condition()
    fixed = ("maximum_spend_usd", "logical_cpus", "minimum_effective_available_memory_bytes",
             "minimum_disk_free_bytes", "ready_seconds", "task_seconds", "cleanup_seconds", "rest_seconds",
             "poll_seconds", "maximum_observed_rss_bytes", "minimum_observed_available_bytes")
    if (value["acquisition_condition_sha256"] != acquisition.CONDITION_SHA256
            or value["sampled_source_plan_sha256"] != _digest(source)
            or value["frozen_sampled_text_plan_sha256"] != _digest(source["frozen_sampled_text_plan"])
            or (value["planned_pairs"], value["planned_arm_slots"], value["prospective_dflash2_pairs"],
                value["prospective_dflash2_arm_slots"], value["held_dspark_baselines"],
                value["unsupported_dspark_accelerated"]) != (128, 256, 64, 128, 64, 64)
            or any(value["bounds"][key] != previous["bounds"][key] for key in fixed)
            or value["qualification_admission"] != "none"
            or value["original_frozen_protocol_execution_enabled"] is not False):
        raise ValueError("sampled condition differs from frozen identities, denominator or lifecycle bounds")
    return value


def budget_derivation(condition: dict) -> dict:
    bounds, evidence = condition["bounds"], condition["evidence"]
    arm_seconds = sum(bounds[key] for key in ("ready_seconds", "task_seconds", "cleanup_seconds", "rest_seconds"))
    arm_total = arm_seconds * condition["prospective_dflash2_arm_slots"]
    preparation_calls = (25 * len(acquisition.read_condition()["reader"]["files"])
                         + 60 + 120 + 30 + 90 + 60 + 30 + 40 + 3 * (25 + 100 + 55) + 55)
    return {"per_arm_phase_allowance_seconds": arm_seconds, "all_dflash2_arm_phase_seconds": arm_total,
            "bounded_preparation_subprocess_and_transfer_seconds": preparation_calls,
            "preparation_reserve_seconds": bounds["preparation_seconds"],
            "terminal_reserve_seconds": bounds["terminal_reserve_seconds"],
            "remaining_overhead_allowance_seconds": bounds["overall_seconds"] - arm_total
                - bounds["preparation_seconds"] - bounds["terminal_reserve_seconds"],
            "next_arm_json_file_reservations": evidence["next_arm_json_reserve_bytes"]
                // evidence["maximum_json_file_bytes"],
            "maximum_existing_json_bytes_before_another_arm": evidence["maximum_exported_json_bytes"]
                - evidence["terminal_json_reserve_bytes"] - evidence["next_arm_json_reserve_bytes"],
            "maximum_diagnostic_file_bytes": evidence["maximum_diagnostic_file_bytes"],
            "maximum_exported_diagnostic_bytes": evidence["maximum_exported_diagnostic_bytes"],
            "next_arm_diagnostic_file_reservations": evidence["next_arm_diagnostic_reserve_bytes"]
                // evidence["maximum_diagnostic_file_bytes"],
            "maximum_existing_diagnostic_bytes_before_another_arm": evidence["maximum_exported_diagnostic_bytes"]
                - evidence["next_arm_diagnostic_reserve_bytes"],
            "diagnostic_retention": "exact base64 chunks; independent finite budget; no terminal log creation",
            "completion_guaranteed": False,
            "limitations": "local hashing, validation and scheduling use the finite overall allowance; "
                "unexpected response size or any stop retains all missing outcomes; per-file overflow invalidates complete export"}


def source_bindings() -> dict:
    paths = (Path(__file__), CONDITION_FILE, Path(sampled.__file__), Path(sampled_ledger.__file__),
             Path(replay.__file__), Path(native.__file__), Path(acquisition.__file__), Path(session.__file__),
             Path(adapter.__file__), Path(ledger.__file__), Path(native.supervisor.__file__),
             Path(native.isolation.__file__), Path(sampled.extension.__file__), Path(replay.response.__file__),
             ROOT / "training/decision_models/probe_public_cpu.py",
             ROOT / "training/decision_models/device_inventory.py",
             ROOT / "training/decision_models/paired_decoder_receipt.py",
             ROOT / "training/decision_models/liquid_cpu_canary.py",
             ROOT / "training/decision_models/runner_policy.py",
             ROOT / "src/models_lang_decisions/contract.py")
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}


def preserved_condition_sha256(condition: dict) -> str:
    """Bind every condition field except the two deliberate activation edits."""
    return _digest({key: value for key, value in condition.items()
                    if key not in ("execution_enabled", "received_sampled_activation")})


def activation_helper_bindings() -> dict:
    excluded = {"training/decision_models/paired_decoder_sampled_native_condition.py",
                "training/decision_models/paired_decoder_sampled_native_condition.json"}
    helpers = {name: digest for name, digest in source_bindings().items() if name not in excluded}
    helpers[WORKFLOW_PATH] = hashlib.sha256((ROOT / WORKFLOW_PATH).read_bytes()).hexdigest()
    return helpers


def _activation_reference(reference: dict, label: str) -> bytes:
    ledger._object(reference, "path sha256", label)
    name, digest = reference["path"], reference["sha256"]
    if (not isinstance(name, str) or not name or len(name) > 512 or "\\" in name
            or not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None):
        raise ValueError(label + ": relative path and exact digest required")
    relative = PurePosixPath(name)
    if (relative.is_absolute() or ".." in relative.parts or relative.as_posix() != name
            or relative.parts[:3] != ("conductor", "tracks", "qualification-system_20261229")):
        raise ValueError(label + ": qualification track path required")
    candidate = ROOT.joinpath(*relative.parts)
    if (any(ROOT.joinpath(*relative.parts[:index]).is_symlink() for index in range(1, len(relative.parts) + 1))
            or not candidate.resolve().is_relative_to(ROOT.resolve() / "conductor/tracks/qualification-system_20261229")
            or not candidate.is_file() or not 0 < candidate.stat().st_size <= native.MAX_JSON_BYTES):
        raise ValueError(label + ": bounded retained file required")
    raw = candidate.read_bytes()
    if not raw.strip() or len(raw) > native.MAX_JSON_BYTES or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(label + ": retained bytes differ")
    return raw


def load_activation(condition: dict) -> dict:
    """Validate retained admission assertions; hashes do not authenticate review."""
    reference = condition["received_sampled_activation"]
    value = native._strict_json(_activation_reference(reference, "sampled activation reference"))
    ledger._object(value, "schema_version profile decision execution_scope preserved_condition_sha256 "
                   "reviewed_disabled_source reviewed_unchanged_helper_sha256 load_readiness "
                   "parent_greedy_disposition native_qualification admission", "sampled activation")
    if (type(value["schema_version"]) is not int or value["schema_version"] != 1
            or value["profile"] != ACTIVATION_PROFILE or value["decision"] != "manual_condition_admitted"
            or value["execution_scope"] != ACTIVATION_SCOPE
            or value["preserved_condition_sha256"] != preserved_condition_sha256(condition)
            or value["reviewed_unchanged_helper_sha256"] != activation_helper_bindings()
            or value["load_readiness"] != condition["received_load_readiness"]
            or value["native_qualification"] is not False or value["admission"] != "none"):
        raise ValueError("sampled activation scope, preserved condition or helper binding differs")
    reviewed = ledger._object(value["reviewed_disabled_source"],
        "repository revision tree review_path review_sha256", "reviewed disabled source")
    if (reviewed["repository"] != "edithatogo/models_lang"
            or any(not isinstance(reviewed[key], str) or re.fullmatch(r"[0-9a-f]{40}", reviewed[key]) is None
                   or reviewed[key] == "0" * 40 for key in ("revision", "tree"))):
        raise ValueError("actual received source revision and tree required")
    _activation_reference({"path": reviewed["review_path"], "sha256": reviewed["review_sha256"]}, "source review")
    disposition = ledger._object(value["parent_greedy_disposition"],
        "prior_complete_run failed_run review observed_failure underlying_cause decision limits_changed "
        "original_outcomes_preserved", "parent greedy disposition")
    if (disposition["observed_failure"] != "cleanup_rss_unavailable_headroom_known"
            or disposition["underlying_cause"] != "not_established"
            or disposition["decision"] != "one_bounded_dflash2_sampled_diagnostic"
            or disposition["limits_changed"] is not False or disposition["original_outcomes_preserved"] is not True):
        raise ValueError("reviewed diagnostic-only parent disposition required")
    _activation_reference(disposition["review"], "parent disposition review")
    for role, expected in PARENT_RUNS.items():
        row = ledger._object(disposition[role], "run_id source_revision receipt", role)
        if (row["run_id"] != expected["run_id"] or row["source_revision"] != expected["source_revision"]
                or not isinstance(row["receipt"], dict) or row["receipt"].get("sha256") != expected["receipt_sha256"]):
            raise ValueError("received parent run identity differs")
        receipt = native._strict_json(_activation_reference(row["receipt"], role + " receipt"))
        if (not isinstance(receipt, dict) or not isinstance(receipt.get("context"), dict)
                or receipt["context"].get("run_id") != expected["run_id"]
                or receipt["context"].get("checked_out_source_sha") != expected["source_revision"]
                or receipt.get("condition_sha256") != native.CONDITION_SHA256
                or type(receipt.get("planned_arm_slots")) is not int or receipt["planned_arm_slots"] != 64
                or type(receipt.get("completed_arm_slots")) is not int
                or receipt["completed_arm_slots"] != expected["completed_arm_slots"]
                or receipt.get("status") != expected["status"]
                or receipt.get("canary_fidelity_complete") is not expected["canary_fidelity_complete"]
                or receipt.get("native_qualification") is not False or receipt.get("admission") != "none"):
            raise ValueError("retained parent run facts differ")
    readiness = native.load_readiness(condition)
    if readiness["receipt"] != value["load_readiness"]:
        raise ValueError("sampled activation load readiness differs")
    return {"receipt": reference, "reviewed_disabled_source": reviewed,
            "review_identity_semantics": "retained byte-bound assertions; review independence is not authenticated"}


def _retained_files(evidence: Path) -> list[dict]:
    """The same complete input inventory for finalization and receipt binding."""
    excluded = {"receipt.json", "evidence-manifest.json", "sampled-summary.json",
                "dflash2-receipt.json", "dspark-receipt.json"}
    return [native._file_identity(path, evidence) for path in sorted(evidence.rglob("*"))
            if path.is_file() and not path.is_symlink() and path.suffix in (".json", ".log")
            and not (path.parent == evidence and path.name in excluded)]


def plan() -> dict:
    condition = read_condition()
    readiness = native.load_readiness(condition)
    activation = None if condition["received_sampled_activation"] is None else load_activation(condition)
    return {"evidence_kind": "prospective_native_sampled_condition", "admission": "none",
            "execution_enabled": NATIVE_SAMPLED_ENABLED is True and condition["execution_enabled"] is True and activation is not None,
            "activation_received": activation is not None, "activation": activation,
            "load_readiness_received": readiness["receipt"] == condition["received_load_readiness"],
            "native_qualification": False, "direct_verifier_branch_observed": False,
            "condition": condition, "condition_sha256": CONDITION_SHA256,
            "source_contract": sampled.build_plan(), "collector_source_sha256": source_bindings(),
            "budget_derivation": budget_derivation(condition), "observations": []}


def arm_plan(source: dict, ordinal: int) -> dict:
    sampled.validate_plan(source)
    if type(ordinal) is not int or not 0 <= ordinal < 128:
        raise ValueError("only the 128 prospective DFlash2 sampled slots can start")
    slot = source["arm_slots"][ordinal]
    if slot["method"] != "dflash2" or slot["request"] is None:
        raise ValueError("sampled native arm is outside the reviewed prospective method")
    return slot["request"]


def prepare_launch(source: dict, ordinal: int, runtime: Path, assets: Path, home: Path) -> dict:
    return session.prepare_validated_arm_launch(arm_plan(source, ordinal), runtime, assets, home)


def collect_transaction(source: dict, ordinal: int, metadata: dict, *, port: int, deadline: float,
                        retained: list, prior_prompt: dict | None = None) -> dict:
    request = arm_plan(source, ordinal)
    adapter.template_projection(metadata, required=True)
    return session.collect_validated_arm_transaction(
        request, metadata, port=port, deadline=deadline, retained=retained, prior_prompt=prior_prompt,
        validate_properties=lambda props: native.load.load_properties_witness(props, metadata),
        replay=lambda journal, duration: replay.replay_saved_transaction(
            source, ordinal, metadata, journal, duration, prior_prompt=prior_prompt))


def _require_enabled() -> dict:
    if NATIVE_SAMPLED_ENABLED is not True:
        raise ValueError("native sampled execution is held")
    condition = read_condition()
    if condition["execution_enabled"] is not True or condition["received_sampled_activation"] is None:
        raise ValueError("separate received sampled activation is absent")
    load_activation(condition)
    return condition


def github_context(event: dict, environment: dict, source: str) -> dict:
    context = verify_github_context(event, environment)
    repository = event.get("repository", {})
    required = {"GITHUB_REPOSITORY": "edithatogo/models_lang", "GITHUB_REPOSITORY_ID": "1255096671",
                "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/heads/main",
                "GITHUB_RUN_ATTEMPT": "1", "RUNNER_OS": "Linux", "RUNNER_ARCH": "X64",
                "GITHUB_WORKFLOW_REF": "edithatogo/models_lang/" + WORKFLOW_PATH + "@refs/heads/main",
                "GITHUB_WORKFLOW_SHA": source}
    if (any(environment.get(key) != value for key, value in required.items())
            or repository.get("id") != 1255096671 or repository.get("fork") is not False
            or repository.get("archived") is not False or repository.get("default_branch") != "main"
            or not (event.get("inputs", {}).get("execute_native_sampled") is True
                    or event.get("inputs", {}).get("execute_native_sampled") == "true")
            or not isinstance(source, str) or re.fullmatch(r"[0-9a-f]{40}", source) is None
            or environment.get("GITHUB_SHA") != source):
        raise ValueError("explicit first-attempt received-main sampled dispatch required")
    return {**{key: item for key, item in context.items() if key != "inference_executed"},
            "scope": "frozen_native_sampled_development_canary", "checked_out_source_sha": source,
            "workflow_ref": environment["GITHUB_WORKFLOW_REF"], "workflow_sha": environment["GITHUB_WORKFLOW_SHA"],
            "run_id": environment["GITHUB_RUN_ID"], "run_attempt": 1}


def _bound_context(work: Path) -> dict:
    source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT):
        raise ValueError("received clean sampled checkout required")
    environment = dict(os.environ)
    context = github_context(native._json(Path(environment["GITHUB_EVENT_PATH"])), environment, source)
    if (work.resolve().parent != Path(environment["RUNNER_TEMP"]).resolve()
            or work.name != "paired-sampled-" + context["run_id"]):
        raise ValueError("fresh owned sampled work path required")
    return context


def worker(work: Path, ordinal: int, budget_end: float) -> int:
    condition = _require_enabled()
    _bound_context(work)
    if (type(budget_end) not in (int, float) or not math.isfinite(budget_end)
            or not 0 < budget_end - time.monotonic() <= condition["bounds"]["overall_seconds"]):
        raise ValueError("sampled worker overall deadline unavailable")
    source = sampled.build_plan()
    request = arm_plan(source, ordinal)
    evidence = work / "evidence"
    _, _, states = ledger._state(evidence / "ledger", source, contract=sampled_ledger.CONTRACT)
    if states[ordinal] != "started":
        raise ValueError("sampled worker lacks its durable frozen start")
    readiness = native.load_readiness(condition)
    decoded = native.validated_decoder_metadata(evidence)
    directory = evidence / "arms" / f"{ordinal:03d}"
    launch = prepare_launch(source, ordinal, work / "private/runtime/llama-b13358",
                            work / "private/assets", work / "private" / f"home-{ordinal:03d}")
    if native._json(directory / "launch.json") != launch:
        raise ValueError("sampled prepared launch changed")
    metadata = native._json(evidence / "metadata-target.json")["tokenizer_witness"]
    prior = {key: readiness["prompt_witnesses"][request["fixture_id"]][key]
             for key in ("rendered_prompt_sha256", "prompt_ids_sha256")}
    value = native.worker_core(source, ordinal, metadata, launch, directory, budget_end=budget_end,
                               prior_prompt=prior, decoded=decoded["dflash2"], arm_plan=arm_plan,
                               collect_transaction=collect_transaction, observation_kind=OBSERVATION_KIND)
    return 0 if value["record"]["status"] == "completed" else 1


def remaining_arm_allowance(evidence: Path, condition: dict, budget_end: float, now: float) -> dict:
    if any(type(value) not in (int, float) or not math.isfinite(value) for value in (budget_end, now)):
        raise ValueError("finite sampled monotonic budget observations required")
    limits, budget = condition["bounds"], condition["evidence"]
    files = [path for path in evidence.rglob("*.json") if path.is_file()]
    used = sum(path.stat().st_size for path in files)
    diagnostics = [path for path in evidence.rglob("*.log") if path.is_file()]
    diagnostic_used = sum(path.stat().st_size for path in diagnostics)
    needed = sum(limits[key] for key in ("ready_seconds", "task_seconds", "cleanup_seconds", "rest_seconds"))
    if any(path.stat().st_size > budget["maximum_json_file_bytes"] for path in files):
        reason = "sampled_existing_json_exceeds_per_file_bound"
    elif used + budget["next_arm_json_reserve_bytes"] + budget["terminal_json_reserve_bytes"] > budget["maximum_exported_json_bytes"]:
        reason = "sampled_complete_denominator_and_next_arm_evidence_reserve"
    elif any(path.stat().st_size > budget["maximum_diagnostic_file_bytes"] for path in diagnostics):
        reason = "sampled_existing_diagnostic_exceeds_per_file_bound"
    elif diagnostic_used + budget["next_arm_diagnostic_reserve_bytes"] > budget["maximum_exported_diagnostic_bytes"]:
        reason = "sampled_next_arm_diagnostic_evidence_reserve"
    elif budget_end - now < needed + limits["terminal_reserve_seconds"]:
        reason = "sampled_terminal_and_next_arm_time_reserve"
    else:
        reason = None
    return {"may_start": reason is None, "reason": reason, "existing_json_bytes": used,
            "existing_diagnostic_bytes": diagnostic_used,
            "remaining_seconds": max(0, budget_end - now)}


def run_arms(work: Path, source: dict, runtime: Path, assets: Path, budget_end: float) -> dict | None:
    condition = read_condition()
    evidence, arms = work / "evidence", work / "evidence/arms"
    arms.mkdir()
    arm_end = budget_end - condition["bounds"]["terminal_reserve_seconds"]
    for ordinal in range(condition["prospective_dflash2_arm_slots"]):
        allowance = remaining_arm_allowance(evidence, condition, budget_end, time.monotonic())
        if not allowance["may_start"]:
            return {"status": "not_attempted", "ordinal": ordinal, **allowance}
        directory = arms / f"{ordinal:03d}"
        directory.mkdir()
        home = work / "private" / f"home-{ordinal:03d}"
        home.mkdir()
        launch = prepare_launch(source, ordinal, runtime, assets, home)
        ledger._put(directory / "launch.json", launch)

        def spawn():
            environment = {"PATH": "/usr/bin:/bin", "HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1",
                           "PYTHONPATH": str(ROOT) + os.pathsep + str(ROOT / "src")}
            names = ("GITHUB_ACTIONS", "GITHUB_REPOSITORY", "GITHUB_REPOSITORY_ID", "GITHUB_EVENT_NAME",
                     "GITHUB_REF", "GITHUB_RUN_ATTEMPT", "GITHUB_SHA", "GITHUB_EVENT_PATH", "GITHUB_RUN_ID",
                     "GITHUB_WORKFLOW_REF", "GITHUB_WORKFLOW_SHA",
                     "RUNNER_TEMP", "RUNNER_OS", "RUNNER_ARCH", "RUNNER_ENVIRONMENT", "DECISION_RUNNER_LABEL")
            environment.update({name: os.environ[name] for name in names if name in os.environ})
            with (directory / "worker.log").open("xb") as stream:
                return subprocess.Popen([sys.executable, "-B", "-m", SOURCE_MODULE, "worker", "--work", str(work),
                                         "--ordinal", str(ordinal), "--budget-end", str(arm_end)], cwd=ROOT,
                                        env=environment, stdin=subprocess.DEVNULL, stdout=stream,
                                        stderr=subprocess.STDOUT, start_new_session=True)

        result = native.supervise_native_arm(evidence / "ledger", source, ordinal, directory,
            spawn=spawn, budget_end=arm_end, ledger_contract=sampled_ledger.CONTRACT,
            observation_kind=OBSERVATION_KIND, supervision_kind=SUPERVISION_KIND)
        if result["status"] != "completed":
            return result
    return None


def _completed_arm_witness(evidence: Path, source: dict, ordinal: int, record: dict,
                           prior_prompt: dict, decoded: dict) -> dict:
    """Bind retained completed bytes to the same actual lifecycle proofs.

    Failed/unknown arms are never passed here or promoted by a valid response.
    Matching actual launch/settings/activity supports source inference only;
    the runtime exposes no direct probabilistic verifier-branch witness.
    """
    directory = evidence / "arms" / f"{ordinal:03d}"
    observation = native._json(directory / "worker-result.json")
    proof, launch = (native._json(directory / name) for name in ("supervision.json", "launch.json"))
    transaction = []
    for index in range(4):
        step = native._json(directory / f"step-{index:03d}.json")
        raw = base64.b64decode(step["raw_response_base64"], validate=True)
        if (len(raw), hashlib.sha256(raw).hexdigest()) != (step["response_bytes"], step["response_sha256"]):
            raise ValueError("sampled native transaction bytes differ")
        transaction.append({"path": step["path"], "request": step["request"], "response": raw})
    metadata = native._json(evidence / "metadata-target.json")["tokenizer_witness"]
    checked = replay.replay_saved_transaction(source, ordinal, metadata, transaction,
                                               record["whole_task_ms"], prior_prompt=prior_prompt)
    expected = arm_plan(source, ordinal)
    properties = native.load.load_properties_witness(native._strict_json(transaction[0]["response"]), metadata, launch)
    argv = [launch["executable"]["local_path"], *expected["common_args"], "--model",
            launch["assets"]["target"]["local_path"], *expected["draft_args"]]
    if expected["drafter"] is not None:
        argv += ["--model-draft", launch["assets"]["drafter"]["local_path"]]
    for role in ("target", "drafter"):
        identity = expected[role]
        if identity is not None and any(launch["assets"][role].get(key) != item for key, item in identity.items()):
            raise ValueError("sampled launch asset identity differs")
    finished, ack = (native._json(directory / name) for name in ("task-finished.json", "resource-ack.json"))
    terminal = proof.get("terminal_resource_observation") or {}
    libraries = observation.get("mapped_libraries")
    valid_libraries = (isinstance(libraries, list) and bool(libraries) and all(
        isinstance(row, dict) and isinstance(row.get("path"), str) and bool(row["path"])
        and type(row.get("size_bytes")) is int and row["size_bytes"] > 0
        and isinstance(row.get("sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) is not None
        for row in libraries))
    if (checked["record"] != record or native._decoded_record(observation) != record
            or observation.get("evidence_kind") != OBSERVATION_KIND or observation.get("ordinal") != ordinal
            or observation.get("admission") != "none" or observation.get("native_qualification") is not False
            or observation.get("launch_sha256") != _digest(launch) or observation.get("properties") != properties
            or launch.get("arm_plan_sha256") != _digest(expected) or launch.get("argv") != argv
            or launch.get("runtime_revision") != adapter.RUNTIME_REVISION
            or launch["executable"].get("sha256") != adapter.BINARY_SHA256
            or observation.get("server_cleanup_confirmed") is not True
            or observation.get("terminal_resource_acknowledged") is not True
            or type(observation.get("completion_attempts")) is not int or observation["completion_attempts"] != 1
            or len(observation.get("process_affinity") or []) != 4
            or not valid_libraries or observation.get("mapped_libraries_sha256") != _digest(libraries)
            or observation.get("decoder_startup") != native.decoder_startup(directory / "server.log",
                    expected["decoder_mode"], decoded)
            or finished.get("record_sha256") != _digest(native._encoded_record(record))
            or type(finished.get("ordinal")) is not int or finished["ordinal"] != ordinal
            or type(finished.get("finished_at")) not in (int, float)
            or not math.isfinite(finished["finished_at"]) or finished["finished_at"] < 0
            or ack.get("task_finished_sha256") != _digest(finished)
            or ack.get("resource_limits_passed") is not True
            or type(ack.get("ordinal")) is not int or ack["ordinal"] != ordinal
            or type(terminal.get("rss_bytes")) is not int or not 0 <= terminal["rss_bytes"] <= 8 * native.supervisor.GIB
            or type(terminal.get("available_bytes")) is not int or terminal["available_bytes"] < 2 * native.supervisor.GIB
            or type(terminal.get("observed_at")) not in (int, float)
            or not math.isfinite(terminal["observed_at"])
            or not terminal["observed_at"] >= finished["finished_at"]
            or proof.get("evidence_kind") != SUPERVISION_KIND or proof.get("ready_observed") is not True
            or type(proof.get("child_exit_code")) is not int or proof["child_exit_code"] != 0
            or proof.get("status") != "completed" or proof.get("cleanup_confirmed") is not True
            or proof.get("rest_completed") is not True):
        raise ValueError("completed sampled arm lacks matching process/transaction proof")
    samples = proof.get("resource_samples")
    if (not isinstance(samples, list) or not samples or any(
            not isinstance(row, list) or len(row) != 3 or type(row[0]) not in (int, float)
            or not math.isfinite(row[0]) or row[0] < 0 or type(row[1]) is not int
            or not 0 <= row[1] <= 8 * native.supervisor.GIB or type(row[2]) is not int
            or row[2] < 2 * native.supervisor.GIB for row in samples)
            or any(not 0 <= b[0] - a[0] <= 1 for a, b in zip(samples, samples[1:]))
            or proof.get("sample_interval_seconds") != 0.25
            or type(proof.get("rest_seconds_observed")) not in (int, float)
            or not math.isfinite(proof["rest_seconds_observed"])
            or proof["rest_seconds_observed"] < 2):
        raise ValueError("sampled retained resource monitoring or rest condition differs")
    exit_proof = proof.get("cleanup_exit_observation")
    if exit_proof is not None and (not isinstance(exit_proof, dict)
            or type(exit_proof.get("child_exit_code")) is not int or exit_proof["child_exit_code"] != 0
            or type(exit_proof.get("observed_at")) not in (int, float)
            or not math.isfinite(exit_proof["observed_at"])
            or exit_proof["observed_at"] < terminal["observed_at"]
            or type(exit_proof.get("available_bytes")) is not int
            or exit_proof["available_bytes"] < 2 * native.supervisor.GIB):
        raise ValueError("sampled cleanup-exit proof differs")
    return {"ordinal": ordinal, "pair_id": record["pair_id"], "arm": record["arm"],
            "seed": expected["seed"], "saved_transaction_witness": checked["witness"],
            "reported_draft_activity": checked["draft_activity"],
            "source_inferred_verifier_path": {**checked["probabilistic_path"],
                "actual_launch_and_settings_bound": True, "direct_branch_observed": False},
            "resource_scope": "retained between-sample gaps only; neither true peak nor unsampled intervals proven"}


def _observed_headers(evidence: Path, source: dict, report: dict, manifest: dict) -> list[dict]:
    identity = native._observed_identity(evidence, manifest, condition_sha256=CONDITION_SHA256,
                                          condition=read_condition())
    inventory, records, target, prior = (identity[key] for key in ("inventory", "records", "target", "prior"))
    frozen, inventory_hash = source["frozen_sampled_text_plan"], identity["inventory_sha256"]
    headers = []
    for condition in frozen["conditions"]:
        method = condition["method"]
        # Every seed/request is bound, including the explicitly unavailable
        # DSpark accelerated slots. No first-seed config substitutes for this.
        configs = {arm: [{"ordinal": slot["ordinal"], "pair_id": slot["pair_id"], "seed": slot["seed"],
                         "request_status": slot["request_status"], "request": slot["request"]}
                        for slot in source["arm_slots"] if slot["method"] == method and slot["arm"] == arm]
                   for arm in ARMS}
        headers.append({
            "profile": "paired-decoder-qualification", "schema_version": 1,
            "evidence_kind": "observed", "admission": "none", "data_class": "synthetic",
            "task_id": frozen["protocol_id"],
            "target": {"id": frozen["target"]["id"], "revision": frozen["target"]["revision"],
                       "representation": "gguf", "quantisation": frozen["target"]["quantisation"],
                       "asset_manifest_sha256": _digest(records["target"]["asset"]),
                       "licence_sha256": records["target"]["licence_sha256"],
                       "tokenizer_sha256": target["tokenizer_sha256"], "chat_template_sha256": target["chat_template_sha256"]},
            "hardware": {"os": inventory["os"]["name"], "os_version": inventory["os"]["version"]["value"],
                         "architecture": inventory["cpu"]["architecture"]["value"],
                         "device_class": "github_standard_public_cpu", "accelerator": "cpu_only_condition",
                         "driver_version": None, "memory_bytes": inventory["memory"]["os_visible_total_bytes"]["value"],
                         "gpu_memory_bytes": None, "device_observation_sha256": inventory_hash},
            "runtime": {"name": "llama.cpp", "version": prior["runtime"]["observed_version"],
                        "source_revision": adapter.RUNTIME_REVISION, "build_sha256": adapter.BINARY_SHA256,
                        "environment_sha256": _digest({"device": inventory_hash, "native_manifest": identity["manifest_sha256"]})},
            "conditions": {"mode": "sampled", "context_tokens": 2048, "max_output_tokens": 128, "batch_size": 1,
                           "shared_config_sha256": _digest(list(adapter.COMMON_ARGS)),
                           "sampling_config_sha256": _digest({"source_plan_sha256": _digest(source), "method_configs": configs}),
                           "fidelity_protocol_sha256": frozen["input_sha256"]["protocol"]},
            "baseline": {"decoder": "standard", "config_sha256": _digest(configs["baseline"])},
            "accelerated": {"decoder": method, "verifier": condition["verifier"],
                            "config_sha256": _digest(configs["accelerated"]),
                            "drafter": {"id": condition["drafter_id"], "revision": condition["drafter_revision"],
                                        "target_id": frozen["target"]["id"], "target_revision": frozen["target"]["revision"],
                                        "representation": "gguf", "quantisation": condition["drafter_quantisation"],
                                        "asset_manifest_sha256": _digest(records[method]["asset"]),
                                        "licence_sha256": records[method]["licence_sha256"]}},
            "provenance": {"source_revision": report["context"]["checked_out_source_sha"],
                           "protocol_sha256": frozen["input_sha256"]["protocol"],
                           "fixture_manifest_sha256": _digest({key: _digest(sampled.extension.read_inputs()["greedy"][key])
                                                               for key in ("fixtures", "references")}),
                           "evidence_manifest_sha256": identity["manifest_sha256"],
                           "rights_review_sha256": hashlib.sha256((evidence / "rights-review.json").read_bytes()).hexdigest(),
                           "collector_version": "paired-decoder-native-sampled/v1", "evaluated_at": report["evaluated_at"]},
            "schedule": condition["schedule"],
        })
    return headers


def bind_observed_receipts(evidence: Path, source: dict, report: dict, manifest: dict) -> dict:
    sampled.validate_plan(source)
    if (manifest.get("condition_sha256") != CONDITION_SHA256
            or manifest.get("source_plan_sha256") != _digest(source)
            or manifest.get("collector_source_sha256") != source_bindings()
            or native._json(evidence / "plan.json") != plan()
            or report.get("condition_sha256") != CONDITION_SHA256):
        raise ValueError("sampled source, condition or plan provenance differs")
    retained = _retained_files(evidence)
    if manifest.get("files") != retained or any(row["stable_bytes"] is not True for row in retained):
        raise ValueError("sampled manifest must bind the exact complete stable retained-file inventory")
    records = ledger.recover(evidence / "ledger", source, contract=sampled_ledger.CONTRACT)
    derived = sampled_ledger.summarize(source, records)
    readiness = native.load_readiness(read_condition())
    decoded = native.validated_decoder_metadata(evidence)
    witnesses = []
    for ordinal, record in enumerate(records):
        directory = evidence / "arms" / f"{ordinal:03d}"
        if record["status"] in ("not_attempted", "unsupported") and directory.exists() and any(
                path.name.startswith("step-") or path.name in ("ready.json", "worker-result.json")
                for path in directory.iterdir()):
            raise ValueError("unexecuted sampled slot has retained execution evidence")
        proof_path = directory / "supervision.json"
        if proof_path.exists() and native._json(proof_path)["status"] != record["status"]:
            raise ValueError("sampled ledger and supervisor outcomes differ")
        if record["status"] == "completed":
            slot = source["arm_slots"][ordinal]
            prior = {key: readiness["prompt_witnesses"][slot["fixture_id"]][key]
                     for key in ("rendered_prompt_sha256", "prompt_ids_sha256")}
            witnesses.append(_completed_arm_witness(evidence, source, ordinal, record, prior, decoded["dflash2"]))
    receipts = []
    for header in _observed_headers(evidence, source, report, manifest):
        method = header["accelerated"]["decoder"]
        selected = {(row["pair_id"], row["arm"]): row for row in derived["observations"] if row["method"] == method}
        observations = []
        for pair in header["schedule"]:
            output = {"pair_id": pair["pair_id"]}
            for arm in ARMS:
                row = selected[pair["pair_id"], arm]
                portable = ledger._portable(row)
                path = evidence / "ledger" / f"{row['ordinal']:03d}.result.json"
                portable["receipt_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
                proof = evidence / "arms" / f"{row['ordinal']:03d}" / "supervision.json"
                if row["status"] not in ("not_attempted", "unsupported") and proof.exists():
                    portable["metrics"]["peak_ram_bytes"] = native._json(proof)["observed_peak_rss_bytes"]
                output[arm] = portable
            observations.append(output)
        header["observations"] = observations
        validate_and_summarize(header)
        receipts.append(header)
    return {"receipts": receipts, "verifier_witnesses": witnesses,
            "direct_verifier_branch_observed": False, "equivalence_established": False, "admission": "none"}


def finalize(work: Path) -> dict | None:
    """Recover the complete schedule after success, a bound stop or interruption."""
    evidence = work / "evidence"
    if not (evidence / "receipt.json").exists():
        return None
    report = native._json(evidence / "receipt.json")
    condition = read_condition()
    if report.get("condition_sha256") != CONDITION_SHA256:
        raise ValueError("refuse to finalize another condition's evidence")
    source = sampled.build_plan()
    records = ledger.recover(evidence / "ledger", source, contract=sampled_ledger.CONTRACT)
    summary = sampled_ledger.summarize(source, records)
    report["evaluated_at"] = report.get("evaluated_at") or datetime.now(timezone.utc).isoformat()
    completed = sum(row["status"] == "completed" for row in records)
    report.update(planned_pairs=128, planned_arm_slots=256, prospective_dflash2_arm_slots=128,
                  completed_arm_slots=completed, conditions=summary["conditions"],
                  native_qualification=False, admission="none", equivalence_established=False,
                  direct_verifier_branch_observed=False)
    known, unknown = 0, 0
    for ordinal, record in enumerate(records):
        if record["status"] in ("not_attempted", "unsupported"):
            continue
        try:
            attempts = native._json(evidence / "arms" / f"{ordinal:03d}" / "worker-result.json").get("completion_attempts")
        except (OSError, ValueError):
            attempts = None
        known += type(attempts) is int and attempts == 1
        unknown += attempts is None or type(attempts) is not int or attempts not in (0, 1)
    report.update(completion_requests_with_received_response=known, completion_dispatches_unknown=unknown,
                  inference_executed=True if completed else None if known or unknown else False)
    if any(row["status"] == "unknown" for row in records) or report.get("temporary_assets_removed") is not True:
        state = "unknown"
    elif (completed == 128 and report.get("preparation_status") == "completed"
            and report.get("failure") is None):
        state = "completed"
    elif report.get("failure") is not None or any(row["status"] in ("failed", "timed_out", "cancelled") for row in records):
        state = "failed"
    else:
        state = "incomplete"
    report["dflash2_collection_status"] = state
    # Even all prospective DFlash2 arms do not complete DSpark's held slots.
    report["status"] = "incomplete" if state == "completed" else state
    report["full_sampled_plan_complete"] = False
    files = _retained_files(evidence)
    manifest = {"evidence_kind": "observed_native_sampled_evidence_manifest", "admission": "none",
                "native_qualification": False, "condition_sha256": CONDITION_SHA256,
                "source_plan_sha256": _digest(source), "collector_source_sha256": source_bindings(), "files": files,
                "verifier_semantics": "pinned source inference; no direct probabilistic branch trace",
                "transport_retention": "successful HTTP bodies only; errors retain reasons and bounded diagnostics",
                "resources": "sampled process-tree RSS/headroom; no true-peak or unsampled-interval claim",
                "template_identity": "raw GGUF identity plus separately bound exact runtime projection"}
    native.checkpoint(evidence / "evidence-manifest.json", manifest)
    native.checkpoint(evidence / "sampled-summary.json", summary)
    report["evidence_manifest_sha256"] = hashlib.sha256((evidence / "evidence-manifest.json").read_bytes()).hexdigest()
    report["native_evidence_files_stable"] = all(row["stable_bytes"] for row in files)
    report["portable_receipts"], report["portable_receipt_failure"], report["verifier_witnesses"] = [], None, []
    if report.get("preparation_status") == "completed":
        try:
            bound = bind_observed_receipts(evidence, source, report, manifest)
            report["verifier_witnesses"] = bound["verifier_witnesses"]
            for receipt in bound["receipts"]:
                path = evidence / (receipt["accelerated"]["decoder"] + "-receipt.json")
                native.checkpoint(path, receipt)
                report["portable_receipts"].append(native._file_identity(path, evidence))
        except (OSError, ValueError, TypeError, KeyError) as error:
            report["portable_receipt_failure"] = type(error).__name__ + ": " + str(error)[:240]
    budget = condition["evidence"]
    json_paths = [path for path in evidence.rglob("*.json") if path.is_file() and path.name != "receipt.json"]
    diagnostic_sizes = [path.stat().st_size for path in evidence.rglob("*.log") if path.is_file()]
    report["diagnostic_export"] = {"retention": "exact_raw_base64_chunks",
        "maximum_file_bytes": budget["maximum_diagnostic_file_bytes"],
        "maximum_total_bytes": budget["maximum_exported_diagnostic_bytes"],
        "file_count": len(diagnostic_sizes), "total_bytes": sum(diagnostic_sizes)}
    report["diagnostic_export_within_bound"] = (all(size <= budget["maximum_diagnostic_file_bytes"]
        for size in diagnostic_sizes) and sum(diagnostic_sizes) <= budget["maximum_exported_diagnostic_bytes"])
    report["json_export_within_bound"] = True
    # Include the actual terminal receipt in the bound, not just pre-finalizer files.
    raw_report = canonical_input(report)
    report["json_export_within_bound"] = (len(raw_report) <= budget["maximum_json_file_bytes"]
        and all(path.stat().st_size <= budget["maximum_json_file_bytes"] for path in json_paths)
        and sum(path.stat().st_size for path in json_paths) + len(raw_report) + 1 <= budget["maximum_exported_json_bytes"])
    if (not report["native_evidence_files_stable"] or report["portable_receipt_failure"] is not None
            or not report["json_export_within_bound"] or not report["diagnostic_export_within_bound"]):
        report["status"] = report["dflash2_collection_status"] = "unknown"
    native.checkpoint(evidence / "receipt.json", report)
    return report


def execute(work: Path) -> int:
    condition = _require_enabled()
    if tuple(sys.version_info[:2]) != (3, 12):
        raise ValueError("received Python 3.12 preparation environment required")
    context = _bound_context(work)
    readiness = native.load_readiness(condition)
    source = sampled.build_plan()
    work.mkdir()
    evidence = work / "evidence"
    evidence.mkdir()
    ledger.initialize(evidence / "ledger", source, contract=sampled_ledger.CONTRACT)
    ledger._put(evidence / "plan.json", plan())
    start = time.monotonic()
    end = start + condition["bounds"]["overall_seconds"]
    report = {"evidence_kind": "native_sampled_condition_observation", "admission": "none",
              "native_qualification": False, "condition_sha256": CONDITION_SHA256,
              "context": context, "load_readiness": readiness["receipt"], "status": "not_attempted",
              "preparation_status": "not_attempted", "failure": None, "stop_reason": None,
              "temporary_assets_removed": None, "budget_derivation": budget_derivation(condition)}
    native.checkpoint(evidence / "receipt.json", report)
    old_handler = signal.getsignal(signal.SIGTERM)

    def interrupted(signum, frame):
        raise KeyboardInterrupt("sampled condition interrupted")

    signal.signal(signal.SIGTERM, interrupted)
    try:
        inventory = native.collect_inventory("github-ubuntu-24-native-sampled")
        ledger._put(evidence / "device-inventory.json", inventory)
        capacity = acquisition.capacity(work, inventory)
        ledger._put(evidence / "capacity.json", capacity)
        if not capacity["passed"]:
            raise ValueError("sampled fixed runner capacity unavailable")
        report["preparation_status"] = "started"
        native.checkpoint(evidence / "receipt.json", report)
        preparation_end = min(end, start + condition["bounds"]["preparation_seconds"])
        runtime, assets, _ = acquisition._prepare(work, acquisition.read_condition(), preparation_end)
        native.prepare_decoder_metadata(work, preparation_end)
        native.validated_decoder_metadata(evidence)
        ledger._put(evidence / "rights-review.json", {
            "scope": condition["purpose"], "intended_use_confirmation": condition["intended_use_confirmation"],
            "licence_sha256": acquisition.read_condition()["licence"]["sha256"],
            "condition_sha256": CONDITION_SHA256, "source_revision": context["checked_out_source_sha"],
            "basis": "received intended-use declaration and exact per-asset licence verification", "admission": "none"})
        report["preparation_status"] = "completed"
        native.checkpoint(evidence / "receipt.json", report)
        terminal = run_arms(work, source, runtime, assets, end)
        if terminal is not None:
            key = "stop_reason" if terminal["status"] == "not_attempted" else "failure"
            report[key] = terminal["reason"] or "sampled_arm_incomplete"
    except (Exception, KeyboardInterrupt) as error:
        report["failure"] = type(error).__name__ + ": " + str(error)[:240]
        if report["preparation_status"] != "completed":
            report["preparation_status"] = "unknown" if isinstance(error, KeyboardInterrupt) else "failed"
    finally:
        shutil.rmtree(work / "private", ignore_errors=True)
        report["temporary_assets_removed"] = not (work / "private").exists()
        native.checkpoint(evidence / "receipt.json", report)
        signal.signal(signal.SIGTERM, old_handler)
    result = finalize(work)
    return 0 if result is not None and result["dflash2_collection_status"] == "completed" else 1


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
    args = parser.parse_args(argv)
    if args.command == "plan":
        import json
        print(json.dumps(plan(), sort_keys=True, allow_nan=False))
        return 0
    if args.command == "run":
        return execute(args.work.resolve())
    if args.command == "worker":
        return worker(args.work.resolve(), args.ordinal, args.budget_end)
    finalize(args.work)
    budget = read_condition()["evidence"]
    return 0 if acquisition.emit_evidence(args.work, maximum_json_file_bytes=budget["maximum_json_file_bytes"],
                 maximum_exported_json_bytes=budget["maximum_exported_json_bytes"],
                 maximum_diagnostic_file_bytes=budget["maximum_diagnostic_file_bytes"],
                 maximum_exported_diagnostic_bytes=budget["maximum_exported_diagnostic_bytes"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
