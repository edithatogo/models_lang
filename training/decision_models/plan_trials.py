#!/usr/bin/env python3
"""Resolve the decision trial queue without downloads, inference or dispatch."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from pathlib import Path

try:
    from .runner_policy import validate_policy, verify_github_context
except ImportError:  # Direct documented script invocation.
    from runner_policy import validate_policy, verify_github_context

ROOT = Path(__file__).resolve().parents[2]


def build_plan(catalog: dict, queue: dict, model_id: str | None = None) -> dict:
    """Join requested trials to immutable discovery records and task owners."""
    if queue.get("schema_version") != 1 or queue.get("protocol") != "systemone-decisions":
        raise ValueError("unsupported trial queue")
    if queue.get("execution_enabled") is not False:
        raise ValueError("this planner cannot authorize execution")
    runner_policy = validate_policy(queue.get("runner_policy"))
    models = catalog.get("models", [])
    by_id = {model["hf_model_id"]: model for model in models}
    if len(models) != len(by_id):
        raise ValueError("duplicate catalogue model identity")
    candidates = queue["candidate_ids"]
    if not candidates or len(candidates) != len(set(candidates)):
        raise ValueError("empty or duplicate trial candidates")
    if model_id is not None and model_id not in candidates:
        raise ValueError("model is not enrolled in this trial queue")
    for identity in candidates + queue["baseline_candidate_ids"]:
        candidate = by_id.get(identity)
        if candidate is None or not re.fullmatch(r"[0-9a-f]{40}", candidate.get("revision") or ""):
            raise ValueError(f"missing immutable catalogue revision: {identity}")
        if candidate.get("candidate_role") != "typed_decision":
            raise ValueError(f"candidate does not declare the decision role: {identity}")

    conditions = queue["comparison_conditions"]
    rows = []
    for identity in candidates:
        if model_id is not None and identity != model_id:
            continue
        candidate = by_id[identity]
        if candidate.get("output_contract") != "systemone-decisions":
            raise ValueError(f"native decision contract missing: {identity}")
        limit = conditions["common_input_limit_tokens"]
        if type(limit) is not int or not 0 < limit <= candidate["max_input_tokens"]:
            raise ValueError(f"comparison exceeds input limit: {identity}")
        rows.append({
            "candidate_id": identity,
            "checkpoint_revision": candidate["revision"],
            "precision": candidate["precision"],
            "status": "queued_for_qualification",
            "execution_enabled": False,
            "runtime_requirements": candidate["runtime_requirements"],
            "task_owners": queue["task_owners"],
            "required_before_inference": queue["required_before_inference"],
        })
    return {
        "schema_version": 1,
        "evidence_kind": "trial_plan_only",
        "protocol": "systemone-decisions",
        "execution_enabled": False,
        "runner_policy": runner_policy,
        "comparison_conditions": conditions,
        "baselines": [{"candidate_id": identity, "checkpoint_revision": by_id[identity]["revision"]}
                      for identity in queue["baseline_candidate_ids"]],
        "rows": rows,
        "result_contract": queue["result_contract"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=ROOT / "catalog/candidates.json")
    parser.add_argument("--queue", type=Path, default=ROOT / "catalog/decision-trials.json")
    parser.add_argument("--model", help="Exact enrolled Hugging Face model ID")
    parser.add_argument("--require-free-public-ci", action="store_true",
                        help="Verify the fixed standard public GitHub runner context; no inference")
    args = parser.parse_args()
    catalog_bytes, queue_bytes = args.catalog.read_bytes(), args.queue.read_bytes()
    result = build_plan(json.loads(catalog_bytes), json.loads(queue_bytes), args.model)
    if args.require_free_public_ci:
        event_path = os.environ.get("GITHUB_EVENT_PATH")
        if not event_path:
            raise ValueError("GitHub event path is missing")
        result["execution_environment"] = verify_github_context(
            json.loads(Path(event_path).read_text()), os.environ)
    result["inputs"] = {
        "catalog_sha256": hashlib.sha256(catalog_bytes).hexdigest(),
        "queue_sha256": hashlib.sha256(queue_bytes).hexdigest(),
    }
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
