#!/usr/bin/env python3
"""Prepare frozen native canaries and a never-dispatched ledger offline.

Repository evidence is checked without contacting a provider. This command
cannot establish current quota, admit execution or dispatch an inference call.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import re

try:
    from . import freeze_canary
    from .plan_trials import build_plan
except ImportError:  # Direct documented script invocation.
    import freeze_canary
    from plan_trials import build_plan

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = Path("conductor/tracks/local-model-qualification_20261108/evidence/pinned-native-canaries-20261216")
ALIASES = {
    "baselabs/mammoth-1": "mammoth",
    "baselabs/elephant-1": "elephant",
    "nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16": "nemotron",
}
PREVIOUS_SOURCE_RECOVERY = ARCHIVE / "research/dependency-source-reconciliation-20261223.json"
PREVIOUS_SOURCE_RECOVERY_SHA256 = "5c5e50babb44c49177dc37b9c031f06c151ad195c8d5c3bea0f68bf4e6ead76a"
SOURCE_RECOVERY = ARCHIVE / "research/dependency-source-reconciliation-20261225.json"
SOURCE_RECOVERY_SHA256 = "1a06ee12be64a5106524f6463cff7ed41938256e473ae1d139655cfa1230b529"
RECOVERED_PATHS = {"elephant/requirements.txt", "nemotron/requirements.txt"}
CANARY_DIGESTS = {
    "protocol.json": "a4ef922ecf9352a38ec9058294ce1f95fb6d126bc593de91d9feedcd9819c838",
    "fixtures.json": "a1f186f6f809356634de8317088875724cf5554941787c7be19de18ce956f9f9",
}


def encode(value: object) -> bytes:
    """Preserve question and option order in frozen output bundles."""
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def ordered_bytes(value: object) -> bytes:
    """Match the historical runtime's compact, order-preserving JSON digest."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def safe_path(value: str) -> bool:
    path = PurePosixPath(value)
    return bool(path.parts) and not path.is_absolute() and ".." not in path.parts and "\\" not in value


def build_preparation(experiment_id: str, *, created_at: str | None = None) -> dict[str, bytes]:
    """Return all five output files with every prospective request unattempted."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", experiment_id):
        raise ValueError("invalid_experiment_id")
    inputs: dict[str, str] = {}

    def read_raw(path: Path, expected_digest: str | None = None) -> bytes:
        location = ROOT / path
        if not location.resolve().is_relative_to(ROOT.resolve()):
            raise ValueError("input_outside_repository")
        raw = location.read_bytes()
        digest = sha256(raw)
        if expected_digest is not None and digest != expected_digest:
            raise ValueError("historical_evidence_digest_mismatch: " + str(path))
        inputs[path.as_posix()] = digest
        return raw

    def read(path: Path, expected_digest: str | None = None):
        return json.loads(read_raw(path, expected_digest))

    # Verify the exact historical bytes separately from the later maintained
    # files. This is a fixed, source-bound evidence disposition, not a generic
    # alternate-hash policy or permission to install the original packages.
    previous_recovery = read(PREVIOUS_SOURCE_RECOVERY, PREVIOUS_SOURCE_RECOVERY_SHA256)
    recovery = read(SOURCE_RECOVERY, SOURCE_RECOVERY_SHA256)
    if (recovery.get("prior_recovery_record") != PREVIOUS_SOURCE_RECOVERY.as_posix()
            or recovery.get("prior_recovery_sha256") != PREVIOUS_SOURCE_RECOVERY_SHA256
            or recovery["original_source_commit"] != previous_recovery["original_source_commit"]):
        raise ValueError("invalid_historical_source_recovery_chain")
    previous_rows = {row["path"]: row for row in previous_recovery["files"]}
    for row in recovery["files"]:
        original_fields = ("original_text_utf8", "original_sha256", "original_bytes", "original_git_blob")
        if row["path"] not in previous_rows or any(
                row[field] != previous_rows[row["path"]][field] for field in original_fields):
            raise ValueError("invalid_historical_source_recovery_chain")
    if (recovery["schema_version"] != 1
            or recovery["evidence_kind"] != "historical_source_recovery"
            or len(recovery["files"]) != len(RECOVERED_PATHS)
            or {row["path"] for row in recovery["files"]} != RECOVERED_PATHS):
        raise ValueError("invalid_historical_source_recovery")
    recovered = {row["path"]: row for row in recovery["files"]}
    reconciliations = []

    def verify_historical_source(source_dir: Path, entry: dict) -> None:
        path = source_dir / entry["path"]
        relative = path.relative_to(ARCHIVE).as_posix()
        if relative not in RECOVERED_PATHS:
            read_raw(path, entry["sha256"])
            return
        record = recovered[relative]
        historical = record["original_text_utf8"].encode("utf-8")
        if (len(historical) != record["original_bytes"]
                or sha256(historical) != record["original_sha256"]
                or sha256(historical) != entry["sha256"]):
            raise ValueError("historical_evidence_digest_mismatch: " + str(path))
        # The current archive-path bytes have their own exact recorded identity.
        # Further maintenance drift must fail until an explicit reviewed
        # reconciliation is received. Neither dependency file is executed here.
        observed = read_raw(path, record["observed_sha256"])
        if (len(observed) != record["observed_bytes"] or observed == historical):
            raise ValueError("historical_evidence_digest_mismatch: " + str(path))
        for raw, git_blob in ((historical, record["original_git_blob"]),
                              (observed, record["observed_git_blob"])):
            header = f"blob {len(raw)}\0".encode("ascii")
            if hashlib.sha1(header + raw, usedforsecurity=False).hexdigest() != git_blob:
                raise ValueError("historical_evidence_digest_mismatch: " + str(path))
        reconciliations.append({
            "path": relative,
            "original_source_commit": recovery["original_source_commit"],
            "maintenance_commit": recovery["maintenance_commit"],
            "observed_base_commit": recovery["observed_base_commit"],
            "original_sha256": record["original_sha256"],
            "observed_sha256": record["observed_sha256"],
            "original_git_blob": record["original_git_blob"],
            "observed_git_blob": record["observed_git_blob"],
            "historical_bytes_verified_against_original_lock": True,
            "current_path_differs_from_historical": True,
            "current_runtime_qualified": False,
            "recovery_record": SOURCE_RECOVERY.as_posix(),
        })

    catalog = read(Path("catalog/candidates.json"))
    queue = read(Path("catalog/decision-trials.json"))
    plan = build_plan(catalog, queue)
    if set(queue["candidate_ids"]) != set(ALIASES):
        raise ValueError("expected_three_requested_candidates")
    protocol = read(Path("training/decision_models/canary/protocol.json"), CANARY_DIGESTS["protocol.json"])
    read(Path("training/decision_models/canary/fixtures.json"), CANARY_DIGESTS["fixtures.json"])
    if (protocol["conditions"] != ["original_order", "reversed_choice_order"]
            or protocol["attention_layout"] != "state_sees_own_question"
            or protocol["data_class"] != "synthetic"
            or protocol["expected_requests_per_candidate"] != 4):
        raise ValueError("frozen_canary_semantics_changed")
    historical = read(ARCHIVE / "summary.json")
    old_ledger = read(ARCHIVE / "research/external-attempt-ledger.json")
    if historical["experiment_id"] != old_ledger["experiment_id"] or old_ledger.get("halted") is not True:
        raise ValueError("historical_ledger_not_halted_or_mismatched")
    if experiment_id in (historical["experiment_id"], protocol["protocol_id"]):
        raise ValueError("separate_experiment_id_required")
    history = {row["model_id"]: row for row in historical["models"]}
    if len(history) != len(historical["models"]) or set(history) != set(ALIASES):
        raise ValueError("historical_candidate_set_mismatch")
    if any(row["model_id"] not in ALIASES for row in old_ledger["attempts"]):
        raise ValueError("historical_attempt_candidate_mismatch")
    files: dict[str, bytes] = {}
    rows = []
    planned = []
    for candidate in plan["rows"]:
        identity = candidate["candidate_id"]
        alias = ALIASES[identity]
        bundle = freeze_canary.build_bundle(identity)
        previous = history[identity]
        revision = candidate["checkpoint_revision"]
        if revision != bundle["checkpoint_revision"] or revision != previous["checkpoint_revision"]:
            raise ValueError("candidate_checkpoint_mismatch: " + identity)
        if candidate["precision"] != "bf16":
            raise ValueError("native_precision_changed")
        if alias == "nemotron" and candidate["runtime_requirements"]["attention_layout"] != protocol["attention_layout"]:
            raise ValueError("nemotron_attention_layout_changed")
        if bundle["protocol_sha256"] != inputs["training/decision_models/canary/protocol.json"]:
            raise ValueError("prospective_protocol_mismatch")
        if bundle["fixture_sha256"] != inputs["training/decision_models/canary/fixtures.json"]:
            raise ValueError("prospective_fixture_mismatch")
        if len(bundle["requests"]) != protocol["expected_requests_per_candidate"]:
            raise ValueError("planned_request_count_mismatch")
        bundle_name = alias + "-bundle.json"
        files[bundle_name] = encode(bundle)
        attempts = [row for row in old_ledger["attempts"] if row["model_id"] == identity]
        responses = [row for row in attempts if row["outcome"] == "response"]
        if len(attempts) != previous["transport_dispatches"] or len(responses) != previous["native_responses"]:
            raise ValueError("historical_outcome_count_mismatch: " + identity)
        if any(row["checkpoint_revision"] != revision for row in attempts):
            raise ValueError("historical_attempt_checkpoint_mismatch")
        if len({row["call_id"] for row in attempts}) != len(attempts):
            raise ValueError("duplicate_historical_attempt")
        historical_protocol_sha = None
        raw_model_echoes = []
        if alias in ("elephant", "nemotron"):
            status = read(ARCHIVE / "evidence" / alias / "preflight-status.json")
            if status["checkpoint_revision"] != revision:
                raise ValueError("historical_preflight_checkpoint_mismatch")
            source_dir = ARCHIVE / alias
            source_lock = read(source_dir / "sources.lock.json", status["sources_lock_sha256"])
            names = [entry["path"] for entry in source_lock]
            if len(names) != len(set(names)):
                raise ValueError("duplicate_historical_source")
            for entry in source_lock:
                if not safe_path(entry["path"]):
                    raise ValueError("invalid_historical_source_path")
                verify_historical_source(source_dir, entry)
            spec = read(source_dir / "candidate.json")
            if spec["model_id"] != identity or spec["revision"] != revision:
                raise ValueError("historical_spec_identity_mismatch")
            historical_protocol_sha = inputs[(source_dir / "protocol.json").as_posix()]
            if historical_protocol_sha != status["protocol_sha256"]:
                raise ValueError("historical_protocol_mismatch")
            old_protocol = read(source_dir / "protocol.json")
            schedule = old_protocol["call_schedule"]
            if [row["call_id"] for row in attempts] != [row["call_id"] for row in schedule[:len(attempts)]]:
                raise ValueError("historical_attempt_schedule_mismatch")
            cases = {row["case_id"]: row["request"] for row in old_protocol["cases"]}
            if len(cases) != len(old_protocol["cases"]):
                raise ValueError("duplicate_historical_case")
            assets = read(ARCHIVE / "evidence" / alias / "preflight-assets.json")
            # The runtime hashed compact, ordered JSON; its exported receipt
            # is pretty-printed. Bind both representations explicitly.
            if sha256(ordered_bytes(assets)) != status["assets_sha256"]:
                raise ValueError("historical_asset_digest_mismatch")
            environment = read(ARCHIVE / "evidence" / alias / "preflight-environment.json")
            if sha256(ordered_bytes(environment)) != status["environment_sha256"]:
                raise ValueError("historical_environment_digest_mismatch")
            asset_status = "verified_in_historical_container_only"
            if any(attempt["boot_id"] != status["boot_id"] for attempt in attempts):
                raise ValueError("historical_attempt_boot_mismatch")
            for attempt in responses:
                receipt = read(ARCHIVE / "evidence" / alias / (attempt["call_id"] + "-receipt.json"))
                slot = next(row for row in schedule if row["call_id"] == attempt["call_id"])
                expected = {"call_id": attempt["call_id"], "model_id": identity,
                            "checkpoint_revision": revision, "protocol_sha256": historical_protocol_sha,
                            "case_id": slot["case_id"], "repetition": slot["repetition"], "status": "response"}
                if any(receipt.get(key) != value for key, value in expected.items()):
                    raise ValueError("historical_response_identity_mismatch")
                bindings = ("assets_sha256", "sources_lock_sha256", "environment_sha256",
                            "boot_id", "observed_space_source_revision")
                if any(receipt.get(key) != status[key] for key in bindings):
                    raise ValueError("historical_response_execution_mismatch")
                request_raw = ordered_bytes(receipt["request"])
                if sha256(request_raw) != receipt["request_sha256"]:
                    raise ValueError("historical_request_digest_mismatch")
                if request_raw != ordered_bytes(cases[slot["case_id"]]):
                    raise ValueError("historical_scheduled_request_mismatch")
                raw_model_echoes.append(receipt["response"].get("model"))
        else:
            assets = read(ARCHIVE / "research/mammoth-assets.json")
            asset_status = "publisher_metadata_only_not_downloaded"
        asset_names = [entry["path"] for entry in assets]
        if not assets or len(asset_names) != len(set(asset_names)):
            raise ValueError("empty_or_duplicate_asset_inventory")
        for entry in assets:
            if (not safe_path(entry["path"]) or type(entry.get("bytes")) is not int
                    or entry["bytes"] <= 0):
                raise ValueError("invalid_asset_path_or_size")
            git_digest = entry.get("publisher_git_blob", entry.get("git_blob", ""))
            if not re.fullmatch(r"[0-9a-f]{40}", git_digest):
                raise ValueError("invalid_asset_git_digest")
            if alias != "mammoth" and not re.fullmatch(r"[0-9a-f]{64}", entry.get("sha256", "")):
                raise ValueError("invalid_asset_sha256")
        weight_bytes = sum(a["bytes"] for a in assets if a["path"].endswith(".safetensors"))
        expected_weight_bytes = candidate["runtime_requirements"].get("stored_weight_bytes")
        if expected_weight_bytes is not None and weight_bytes != expected_weight_bytes:
            raise ValueError("asset_weight_inventory_mismatch")
        reasons = ["free_quota_not_established", "current_host_capacity_unverified",
                   "current_local_assets_unverified", "new_runtime_source_not_admitted",
                   "new_workload_licence_disposition_missing", "consumer_admission_missing",
                   "native_responses_missing", "comparison_cohort_incomplete"]
        reasons.append("last_recorded_public_runtime_not_deployed" if alias == "mammoth"
                       else "last_recorded_public_runtime_sealed")
        incompatibilities = []
        if historical_protocol_sha is not None and historical_protocol_sha != bundle["protocol_sha256"]:
            incompatibilities.append("different_historical_and_prospective_protocols")
        if any(echo != identity for echo in raw_model_echoes):
            incompatibilities.append("historical_response_model_echo_mismatch")
        inventory = []
        for request in bundle["requests"]:
            item = {"candidate_id": identity, "checkpoint_revision": revision,
                    "case_id": request["case_id"], "request_sha256": request["request_sha256"],
                    "bundle_file": bundle_name, "bundle_sha256": sha256(files[bundle_name]),
                    "status": "not_dispatched", "attempts": 0, "response": None}
            planned.append(item)
            inventory.append({key: item[key] for key in ("case_id", "request_sha256")})
        rows.append({
            "candidate_id": identity, "checkpoint_revision": revision,
            "precision": candidate["precision"], "runtime_requirements": candidate["runtime_requirements"],
            "native_execution_readiness": "deferred", "execution_enabled": False,
            "dispatch_authorized": False, "inference_executed": False,
            "qualification_status": "unqualified", "maximum_spend_usd": 0,
            "report_validation": "frozen_bundle_and_evidence_bindings_validated_offline",
            "bundle_file": bundle_name, "bundle_sha256": sha256(files[bundle_name]),
            "protocol_sha256": bundle["protocol_sha256"], "fixture_sha256": bundle["fixture_sha256"],
            "planned_requests": inventory, "prospective_responses": 0,
            "historical_evidence": {"experiment_id": historical["experiment_id"],
                                    "transport_dispatches": len(attempts), "native_responses": len(responses),
                                    "failed_or_uncertain_dispatches": len(attempts) - len(responses),
                                    "protocol_sha256": historical_protocol_sha,
                                    "raw_model_echoes": raw_model_echoes,
                                    "reusable_as_prospective_responses": False,
                                    "incompatibilities": incompatibilities},
            "asset_inventory": {"selected_files": len(assets), "declared_selected_bytes": sum(a["bytes"] for a in assets),
                                "evidence_status": asset_status, "current_local_assets_verified": False,
                                "bytes_are_runtime_memory_requirement": False},
            "current_resources": {"free_quota": "unknown", "quota_reset_at": None,
                                  "zero_cost_verified": False, "cuda_available": "unknown", "gpu_memory_bytes": None,
                                  "host_memory_available_bytes": None, "disk_free_bytes": None,
                                  "time_elapsed_establishes_quota": False},
            "execution_admission": "not_granted", "deferral_reasons": reasons,
        })
    if {row["path"] for row in reconciliations} != RECOVERED_PATHS:
        raise ValueError("missing_historical_source_reconciliation")
    timestamp = created_at or datetime.now(timezone.utc).isoformat()
    if datetime.fromisoformat(timestamp.replace("Z", "+00:00")).utcoffset() is None:
        raise ValueError("timezone_required")
    ledger = {"schema_version": 1, "evidence_kind": "prospective_native_attempt_ledger",
              "experiment_id": experiment_id, "created_at": timestamp, "status": "never_dispatched",
              "execution_enabled": False, "dispatch_authorized": False, "inference_executed": False,
              "maximum_spend_usd": 0, "planned_request_count": len(planned), "dispatch_count": 0,
              "response_count": 0, "attempts": [], "planned_requests": planned,
              "previous_experiment": {"experiment_id": historical["experiment_id"], "halted": True,
                                      "ledger_sha256": inputs[(ARCHIVE / "research/external-attempt-ledger.json").as_posix()]}}
    files["attempt-ledger.json"] = encode(ledger)
    report = {"schema_version": 1, "evidence_kind": "free_native_readiness_preflight", "report_mode": "offline",
              "experiment_id": experiment_id, "created_at": timestamp, "status": "deferred",
              "report_validation": "passed", "execution_enabled": False, "dispatch_authorized": False,
              "inference_executed": False, "qualification_status": "unqualified", "maximum_spend_usd": 0,
              "runner_policy": plan["runner_policy"], "rows": rows,
              "planned_request_count": len(planned), "prospective_response_count": 0,
              "paired_comparison_ready": False, "ledger_sha256": sha256(files["attempt-ledger.json"]),
              "source_file_sha256": inputs,
              "historical_source_reconciliations": reconciliations,
              "generator_sha256": sha256(Path(__file__).read_bytes()),
              "limit": "Offline preparation only. No provider quota, live capacity, runtime admission or model quality is established."}
    files["readiness.json"] = encode(report)  # Completion marker, written last.
    return files


def prepare(output: Path, experiment_id: str) -> dict:
    """Validate before writing; reserve a new directory and never overwrite it."""
    files = build_preparation(experiment_id)
    output.mkdir(exist_ok=False)
    for name, raw in files.items():
        with (output / name).open("xb") as handle:
            handle.write(raw)
    return json.loads(files["readiness.json"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment-id", required=True, help="New identifier distinct from historical experiments")
    parser.add_argument("--output", type=Path, required=True, help="New directory under an existing parent")
    args = parser.parse_args()
    try:
        report = prepare(args.output, args.experiment_id)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, "Preparation failed: " + str(error) + "\n")
    print(json.dumps({"experiment_id": report["experiment_id"], "status": report["status"],
                      "planned_requests": report["planned_request_count"], "dispatches": 0,
                      "inference_executed": False, "maximum_spend_usd": 0}))


if __name__ == "__main__":
    main()
