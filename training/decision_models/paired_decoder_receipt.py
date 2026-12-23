#!/usr/bin/env python3
"""Validate and summarize a portable paired-decoder receipt, offline.

The JSON Schema is the portable shape contract. This standard-library reference
checks the required shape and cross-record invariants without loading models,
accessing evidence URLs, or granting execution/admission. It cannot attest that
external evidence, timing, hashes, or rights assertions are authentic.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re

STATUSES = (
    "completed", "failed", "timed_out", "cancelled", "unsupported",
    "not_attempted", "unknown",
)
ARMS = ("baseline", "accelerated")
TIMES = ("load_ms", "prefill_ms", "decode_ms", "whole_task_ms", "energy_joules")
COUNTS = ("peak_ram_bytes", "peak_vram_bytes", "proposed_draft_tokens",
          "accepted_draft_tokens")
REPRESENTATIONS = ("gguf", "safetensors", "other")


def _object(value: object, keys: str, where: str) -> dict:
    expected = set(keys.split())
    if not isinstance(value, dict) or set(value) != expected:
        raise ValueError(f"{where}: missing or extra fields")
    return value


def _string(value: object, where: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{where}: nonempty string required")


def _enum(value: object, allowed: tuple, where: str) -> None:
    if not isinstance(value, str) or value not in allowed:
        raise ValueError(f"{where}: unsupported value")


def _digest(value: object, where: str, *, revision: bool = False) -> None:
    pattern = r"(?:[0-9a-f]{40}|[0-9a-f]{64})" if revision else r"[0-9a-f]{64}"
    if not isinstance(value, str) or re.fullmatch(pattern, value) is None:
        raise ValueError(f"{where}: immutable hexadecimal identity required")


def _integer(value: object, where: str, minimum: int = 0) -> None:
    if type(value) is not int or value < minimum:
        raise ValueError(f"{where}: invalid integer")


def _number(value: object, where: str) -> None:
    if (type(value) not in (int, float)
            or (type(value) is float and not math.isfinite(value))
            or value < 0):
        raise ValueError(f"{where}: finite nonnegative number required")


def _strings(row: dict, keys: str, where: str) -> None:
    for key in keys.split():
        _string(row[key], f"{where}.{key}")


def _hashes(row: dict, keys: str, where: str) -> None:
    for key in keys.split():
        _digest(row[key], f"{where}.{key}")


def _array(value: object, where: str) -> list:
    if not isinstance(value, list) or not value:
        raise ValueError(f"{where}: nonempty array required")
    return value


def _timestamp(value: object) -> None:
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
        r"(?:\.[0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})", value
    ):
        raise ValueError("evaluated_at: timestamp with offset required")
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("evaluated_at: invalid date/time") from exc


def _validate_outcome(value: object, arm: str, max_output: int) -> dict:
    row = _object(value, "status reason receipt_sha256 output_token_sha256 "
                  "output_tokens correct metrics", arm)
    _enum(row["status"], STATUSES, f"{arm}.status")
    for key in ("receipt_sha256", "output_token_sha256"):
        if row[key] is not None:
            _digest(row[key], f"{arm}.{key}")
    if row["correct"] is not None and type(row["correct"]) is not bool:
        raise ValueError(f"{arm}: correctness must be boolean or unknown")
    if row["output_tokens"] is not None:
        _integer(row["output_tokens"], f"{arm}.output_tokens")
        if row["output_tokens"] > max_output:
            raise ValueError(f"{arm}: output exceeds frozen limit")

    metrics = _object(row["metrics"], " ".join(TIMES + COUNTS), f"{arm}.metrics")
    for key in TIMES + COUNTS:
        if metrics[key] is not None:
            (_integer if key in COUNTS else _number)(metrics[key], f"{arm}.{key}")

    proposed, accepted = metrics["proposed_draft_tokens"], metrics["accepted_draft_tokens"]
    if arm == "baseline" and (proposed is not None or accepted is not None):
        raise ValueError("baseline cannot report draft counts")
    if accepted is not None and (proposed is None or accepted > proposed):
        raise ValueError("accepted draft count requires a sufficient proposed count")
    if row["status"] == "completed":
        if (row["reason"] is not None or row["receipt_sha256"] is None
                or row["output_token_sha256"] is None or row["output_tokens"] is None
                or metrics["whole_task_ms"] is None or metrics["whole_task_ms"] <= 0):
            raise ValueError(f"{arm}: incomplete completed outcome")
    else:
        _string(row["reason"], f"{arm}.reason")
        if row["output_token_sha256"] is not None or row["correct"] is not None:
            raise ValueError(f"{arm}: incomplete outcome cannot assert final output/correctness")
        if row["status"] in ("not_attempted", "unsupported"):
            if row["output_tokens"] is not None or any(v is not None for v in metrics.values()):
                raise ValueError(f"{arm}: unexecuted outcome cannot report measurements")
    return row


def validate_and_summarize(receipt: object) -> dict:
    """Return a denominator-complete, non-admitting summary; never mutate input."""
    r = _object(receipt, "profile schema_version evidence_kind admission data_class "
                "task_id target hardware runtime conditions baseline accelerated "
                "provenance schedule observations", "receipt")
    if (r["profile"] != "paired-decoder-qualification"
            or type(r["schema_version"]) is not int or r["schema_version"] != 1
            or r["admission"] != "none"):
        raise ValueError("unsupported profile or admission")
    _enum(r["evidence_kind"], ("synthetic_contract_fixture", "observed"), "evidence_kind")
    _enum(r["data_class"], ("synthetic", "public_rights_cleared", "controlled_local"), "data_class")
    if r["evidence_kind"] == "synthetic_contract_fixture" and r["data_class"] != "synthetic":
        raise ValueError("fictional contract fixture must be synthetic")
    _string(r["task_id"], "task_id")

    t = _object(r["target"], "id revision representation quantisation asset_manifest_sha256 "
                "licence_sha256 tokenizer_sha256 chat_template_sha256", "target")
    _strings(t, "id quantisation", "target")
    _digest(t["revision"], "target.revision", revision=True)
    _enum(t["representation"], REPRESENTATIONS, "target.representation")
    _hashes(t, "asset_manifest_sha256 licence_sha256 tokenizer_sha256 chat_template_sha256", "target")

    h = _object(r["hardware"], "os os_version architecture device_class accelerator "
                "driver_version memory_bytes gpu_memory_bytes device_observation_sha256", "hardware")
    _enum(h["os"], ("windows", "linux", "macos", "android", "ios"), "hardware.os")
    _enum(h["architecture"], ("x86_64", "arm64"), "hardware.architecture")
    _strings(h, "os_version device_class accelerator", "hardware")
    if h["driver_version"] is not None:
        _string(h["driver_version"], "hardware.driver_version")
    _integer(h["memory_bytes"], "hardware.memory_bytes", 1)
    if h["gpu_memory_bytes"] is not None:
        _integer(h["gpu_memory_bytes"], "hardware.gpu_memory_bytes")
    _digest(h["device_observation_sha256"], "hardware.device_observation_sha256")

    rt = _object(r["runtime"], "name version source_revision build_sha256 environment_sha256", "runtime")
    _strings(rt, "name version", "runtime")
    _digest(rt["source_revision"], "runtime.source_revision", revision=True)
    _hashes(rt, "build_sha256 environment_sha256", "runtime")

    c = _object(r["conditions"], "mode context_tokens max_output_tokens batch_size "
                "shared_config_sha256 sampling_config_sha256 fidelity_protocol_sha256", "conditions")
    _enum(c["mode"], ("greedy", "sampled"), "conditions.mode")
    for key in ("context_tokens", "max_output_tokens", "batch_size"):
        _integer(c[key], f"conditions.{key}", 1)
    _hashes(c, "shared_config_sha256 sampling_config_sha256 fidelity_protocol_sha256", "conditions")

    b = _object(r["baseline"], "decoder config_sha256", "baseline")
    _enum(b["decoder"], ("standard",), "baseline.decoder")
    _digest(b["config_sha256"], "baseline.config_sha256")
    a = _object(r["accelerated"], "decoder verifier config_sha256 drafter", "accelerated")
    _enum(a["decoder"], ("dflash2", "dspark"), "accelerated.decoder")
    _enum(a["verifier"], ("tree", "single_path", "other"), "accelerated.verifier")
    _digest(a["config_sha256"], "accelerated.config_sha256")
    d = _object(a["drafter"], "id revision target_id target_revision representation "
                "quantisation asset_manifest_sha256 licence_sha256", "drafter")
    _strings(d, "id target_id quantisation", "drafter")
    for key in ("revision", "target_revision"):
        _digest(d[key], f"drafter.{key}", revision=True)
    _enum(d["representation"], REPRESENTATIONS, "drafter.representation")
    _hashes(d, "asset_manifest_sha256 licence_sha256", "drafter")
    if (d["id"] == t["id"] or d["target_id"] != t["id"]
            or d["target_revision"] != t["revision"] or d["representation"] != t["representation"]):
        raise ValueError("drafter target identity/representation mismatch")

    p = _object(r["provenance"], "source_revision protocol_sha256 fixture_manifest_sha256 "
                "evidence_manifest_sha256 rights_review_sha256 collector_version evaluated_at", "provenance")
    _digest(p["source_revision"], "provenance.source_revision", revision=True)
    _hashes(p, "protocol_sha256 fixture_manifest_sha256 evidence_manifest_sha256", "provenance")
    _string(p["collector_version"], "provenance.collector_version")
    _timestamp(p["evaluated_at"])
    if p["rights_review_sha256"] is not None or r["evidence_kind"] == "observed":
        _digest(p["rights_review_sha256"], "provenance.rights_review_sha256")

    planned: dict[str, dict] = {}
    repetitions = set()
    inputs: dict[str, str] = {}
    for value in _array(r["schedule"], "schedule"):
        row = _object(value, "pair_id fixture_id repetition seed input_sha256 first_arm", "schedule")
        _strings(row, "pair_id fixture_id", "schedule")
        _integer(row["repetition"], "schedule.repetition")
        if row["seed"] is not None or c["mode"] == "sampled":
            _integer(row["seed"], "schedule.seed")
        _digest(row["input_sha256"], "schedule.input_sha256")
        _enum(row["first_arm"], ARMS, "schedule.first_arm")
        pair, fixture = row["pair_id"], row["fixture_id"]
        repetition = (fixture, row["repetition"])
        if pair in planned or repetition in repetitions:
            raise ValueError("duplicate scheduled pair or fixture repetition")
        if fixture in inputs and inputs[fixture] != row["input_sha256"]:
            raise ValueError("fixture input differs across scheduled repetitions")
        planned[pair] = row
        repetitions.add(repetition)
        inputs[fixture] = row["input_sha256"]

    seen = set()
    statuses = {arm: Counter({status: 0 for status in STATUSES}) for arm in ARMS}
    assessed = dict.fromkeys(ARMS, 0)
    correct = dict.fromkeys(ARMS, 0)
    complete_pairs = matching_pairs = 0
    for value in _array(r["observations"], "observations"):
        row = _object(value, "pair_id baseline accelerated", "observation")
        _string(row["pair_id"], "observation.pair_id")
        pair = row["pair_id"]
        if pair not in planned or pair in seen:
            raise ValueError("unplanned or duplicate pair observation")
        seen.add(pair)
        result = {arm: _validate_outcome(row[arm], arm, c["max_output_tokens"]) for arm in ARMS}
        for arm, outcome in result.items():
            statuses[arm][outcome["status"]] += 1
            if outcome["correct"] is not None:
                assessed[arm] += 1
                correct[arm] += int(outcome["correct"])
        plain, accelerated = result["baseline"], result["accelerated"]
        if plain["status"] == accelerated["status"] == "completed":
            complete_pairs += 1
            if c["mode"] == "greedy" and (
                plain["output_token_sha256"], plain["output_tokens"]
            ) == (accelerated["output_token_sha256"], accelerated["output_tokens"]):
                matching_pairs += 1
    if seen != set(planned):
        raise ValueError("observation denominator does not cover the schedule")

    return {
        "profile": "paired-decoder-summary",
        "schema_version": 1,
        "evidence_kind": r["evidence_kind"],
        "admission": "none",
        "status": "complete" if complete_pairs == len(planned) else "incomplete",
        "scheduled_pairs": len(planned),
        "complete_pairs": complete_pairs,
        "arm_status_counts": {arm: dict(counter) for arm, counter in statuses.items()},
        "assessed_completed_tasks": assessed,
        "correct_completed_tasks": correct,
        "greedy_agreement": (
            {"compared_pairs": complete_pairs, "matching_pairs": matching_pairs}
            if c["mode"] == "greedy" else None
        ),
    }


def _unique_keys(pairs: list[tuple]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _invalid_constant(value: str) -> None:
    raise ValueError(f"non-JSON numeric constant: {value}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    raw = args.receipt.read_bytes()
    data = json.loads(raw, object_pairs_hook=_unique_keys, parse_constant=_invalid_constant)
    result = validate_and_summarize(data)
    result["input_sha256"] = hashlib.sha256(raw).hexdigest()
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
