#!/usr/bin/env python3
"""Freeze the prospective synthetic native canary without downloading a model."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path

from models_lang_decisions.contract import decode_object, digest_request, validate_bundle

CANARY = Path(__file__).resolve().parent / "canary"


def build_bundle(model_id: str) -> dict:
    protocol_raw = (CANARY / "protocol.json").read_bytes()
    fixture_raw = (CANARY / "fixtures.json").read_bytes()
    protocol = decode_object(protocol_raw)
    fixture = decode_object(fixture_raw)
    if model_id not in protocol["candidates"]:
        raise ValueError("model_not_enrolled")
    requests = []
    for case in fixture["cases"]:
        for condition in protocol["conditions"]:
            questions = copy.deepcopy(fixture["questions"])
            if condition == "reversed_choice_order":
                questions["route"]["criteria"] = dict(reversed(list(questions["route"]["criteria"].items())))
            request = {"model": model_id, "state": case["state"], "questions": questions}
            if model_id.startswith("nvidia/"):
                request["read_kwargs"] = {"decision_attention_layout": protocol["attention_layout"]}
            requests.append({
                "case_id": case["case_id"] + ":" + condition,
                "request_sha256": digest_request(request), "request": request,
            })
    return validate_bundle({
        "schema_version": 1, "evidence_kind": "native_decision_request_bundle",
        "protocol_id": protocol["protocol_id"],
        "protocol_sha256": hashlib.sha256(protocol_raw).hexdigest(),
        "fixture_sha256": hashlib.sha256(fixture_raw).hexdigest(),
        "candidate_id": model_id, "checkpoint_revision": protocol["candidates"][model_id],
        "data_class": protocol["data_class"], "requests": requests,
    })


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    bundle = build_bundle(args.model)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(bundle, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


if __name__ == "__main__":
    main()
