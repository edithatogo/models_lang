#!/usr/bin/env python3
"""Freeze a synthetic, text-only paired-decoder plan without native execution."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
CANARY = Path(__file__).resolve().parent / "paired_decoder_canary"
INPUTS = {
    "protocol": CANARY / "protocol.json",
    "fixtures": CANARY / "fixtures.json",
    "references": CANARY / "references.json",
    "catalogue": ROOT / "catalog/candidates.json",
    "receipt_schema": ROOT / "contracts/paired-decoder-qualification.schema.json",
}


def canonical_input(value: object) -> bytes:
    """Canonical compact UTF-8 JSON for the prospective input identity."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(canonical_input(value)).hexdigest()


def _unique_object(pairs: list[tuple]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def read_inputs() -> dict:
    return {name: json.loads(path.read_bytes(), object_pairs_hook=_unique_object)
            for name, path in INPUTS.items()}


def _index(rows: list, key: str) -> dict:
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected nonempty rows")
    result = {}
    for row in rows:
        identity = row.get(key)
        if not isinstance(identity, str) or not identity.strip() or identity in result:
            raise ValueError("invalid or duplicate row identity")
        result[identity] = row
    return result


def _candidate(spec: dict, index: dict) -> dict:
    row = index.get(spec["id"])
    revision = spec["revision"]
    if (row is None or not re.fullmatch(r"[0-9a-f]{40}", revision or "")
            or row["revision"] != revision or row["representation"] != "gguf"):
        raise ValueError("candidate identity or representation mismatch")
    assets = [a for a in row["assets"] if a["path"] == spec["asset_path"]]
    if len(assets) != 1 or not spec["asset_path"].endswith("-" + spec["quantisation"] + ".gguf"):
        raise ValueError("candidate asset or quantisation mismatch")
    if row.get("asset_verification") != "publisher_metadata_only":
        raise ValueError("discovery evidence state changed; review plan revision")
    return row


def build_plan(inputs: dict) -> dict:
    """Produce only schedules and immutable references, never observations."""
    if set(inputs) != set(INPUTS):
        raise ValueError("unexpected preparation inputs")
    p, f, refs, catalogue, schema = (inputs[k] for k in INPUTS)
    if (p.get("schema_version") != 1
            or p.get("protocol_id") != "lfm3-text-greedy-paired-canary-20261223"
            or p.get("evidence_kind") != "prospective_plan_only"
            or p.get("execution_enabled") is not False
            or p.get("admission") != "none"
            or type(p.get("maximum_spend_usd")) is not int or p["maximum_spend_usd"] != 0
            or p.get("mode") != "greedy"
            or p.get("modality") != "text" or p.get("data_class") != "synthetic"
            or type(p.get("batch_size")) is not int or p["batch_size"] != 1
            or type(p.get("repetitions")) is not int or p["repetitions"] != 2
            or p.get("context_tokens") != 2048 or p.get("max_output_tokens") != 128
            or p.get("order") != "repeat_0_fixture_order_repeat_1_reverse_fixture_order_alternating_first_arm"
            or p.get("input_serialization") != "utf8_sorted_keys_compact_json_v1"):
        raise ValueError("frozen no-execution protocol changed")
    rt = p["runtime_candidate"]
    if (rt.get("build_admitted") is not False or rt.get("device_admitted") is not False
            or rt.get("name") != "llama.cpp"
            or not re.fullmatch(r"[0-9a-f]{40}", rt.get("reference_revision") or "")):
        raise ValueError("runtime discovery cannot establish admission")
    if (schema["properties"]["profile"]["const"] != "paired-decoder-qualification"
            or schema["properties"]["schema_version"]["const"] != 1
            or schema["properties"]["admission"]["const"] != "none"):
        raise ValueError("receipt contract mismatch")
    if (f.get("schema_version") != 1 or refs.get("schema_version") != 1
            or f.get("data_class") != "synthetic" or f.get("modality") != "text"
            or refs.get("data_class") != "synthetic"
            or refs.get("scoring") != "exact_json_object_keys_values_and_types"):
        raise ValueError("fixture or scoring scope changed")
    cases = _index(f["cases"], "id")
    answers = _index(refs["answers"], "id")
    if (len(cases) != 8 or list(cases) != p["fixture_ids"]
            or set(cases) != set(answers)):
        raise ValueError("fixture/reference denominator mismatch")
    for identity, case in cases.items():
        request = case.get("request")
        if (set(case) != {"id", "request"} or not isinstance(request, dict)
                or set(request) != {"messages"} or not isinstance(request["messages"], list)
                or len(request["messages"]) != 1):
            raise ValueError("unexpected request shape")
        message = request["messages"][0]
        if (not isinstance(message, dict) or set(message) != {"role", "content"}
                or message["role"] != "user" or not isinstance(message["content"], str)
                or not message["content"].strip()):
            raise ValueError("unexpected message shape")
        answer = answers[identity]
        if set(answer) != {"id", "expected"} or not isinstance(answer["expected"], dict):
            raise ValueError("reference must be a separate JSON object")
    targets = _index(catalogue["models"], "hf_model_id")
    drafters = _index(catalogue["speculative_drafters"], "hf_model_id")
    target = _candidate(p["target"], targets)
    if target["hf_model_id"] != "LiquidAI/LFM3-1.7B-GGUF" or target["target_family"] != "LFM3-1.7B":
        raise ValueError("text target changed")
    decoders = _index(p["decoders"], "method")
    if list(decoders) != ["dflash2", "dspark"]:
        raise ValueError("decoder conditions changed")
    conditions = []
    for method, spec in decoders.items():
        drafter = _candidate(spec, drafters)
        if (drafter.get("role") != "speculative_drafter" or drafter.get("method") != method
                or drafter.get("target_id") != target["hf_model_id"]
                or drafter.get("target_revision") != target["revision"]
                or drafter.get("target_family") != target["target_family"]
                or spec["verifier"] != "single_path"):
            raise ValueError("drafter/target pairing changed")
        schedule = []
        for repetition, sequence in enumerate((list(cases), list(reversed(cases)))):
            for identity in sequence:
                index = p["fixture_ids"].index(identity)
                first_arm = "baseline" if (index + repetition) % 2 == 0 else "accelerated"
                schedule.append({
                    "pair_id": f"{method}:{identity}:{repetition}",
                    "fixture_id": identity,
                    "repetition": repetition,
                    "seed": None,
                    "input_sha256": _digest(cases[identity]["request"]),
                    "first_arm": first_arm,
                })
        conditions.append({
            "method": method, "verifier": spec["verifier"],
            "drafter_id": drafter["hf_model_id"], "drafter_revision": drafter["revision"],
            "drafter_asset_path": spec["asset_path"], "drafter_quantisation": spec["quantisation"],
            "schedule": schedule,
        })
    planned = sum(len(c["schedule"]) for c in conditions)
    return {
        "schema_version": 1, "evidence_kind": "prospective_plan_only",
        "protocol_id": p["protocol_id"], "data_class": "synthetic",
        "execution_enabled": False, "admission": "none", "maximum_spend_usd": 0,
        "input_serialization": p["input_serialization"],
        "input_sha256": {name: _digest(value) for name, value in inputs.items()},
        "target": dict(p["target"]), "runtime_candidate": dict(rt),
        "mode": p["mode"], "context_tokens": p["context_tokens"],
        "max_output_tokens": p["max_output_tokens"], "batch_size": p["batch_size"],
        "conditions": conditions, "planned_pairs": planned,
        "planned_arm_attempts": 2 * planned, "observations": [],
        "status": "held_pending_review_and_native_prerequisites",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    plan = build_plan(read_inputs())
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(plan, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


if __name__ == "__main__":
    main()
