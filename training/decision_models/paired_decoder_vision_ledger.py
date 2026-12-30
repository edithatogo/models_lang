"""All 64 vision outcomes in the shared durable ledger; no native admission."""
from __future__ import annotations

from . import paired_decoder_ledger as ledger
from . import paired_decoder_vision_greedy as vision
from .freeze_paired_decoder_canary import _digest
from .paired_decoder_receipt import STATUSES, _number, _object, _string


def plan(source: dict) -> dict:
    vision.validate_plan(source)
    return {"evidence_kind": "held_vision_supervision_plan", "admission": "none",
            "source_plan_sha256": _digest(source), "plan": source["frozen_vision_plan"],
            "arms": [{key: value for key, value in row.items() if key not in ("request", "image_png_base64")}
                     for row in source["arm_slots"]]}


def summarize(source: dict, records: list[dict]) -> dict:
    """Validate ledger structure; complete native receiving must replay all steps.

    The completion count here comes from the response itself. A structural
    ledger record cannot independently bind the multimodal count endpoint or
    image encoding. The native binder separately requires both before issuing
    an observed receipt. No text-only count substitutes for the image count.
    """
    vision.validate_plan(source)
    if not isinstance(records, list) or len(records) != 64:
        raise ValueError("full 64-slot vision ledger denominator required")
    references = {row["id"]: row["expected"] for row in vision.extension.read_inputs()["vision_references"]["answers"]}
    prompts, observations = {}, []
    for slot, record in zip(source["arm_slots"], records):
        row = _object(record, vision.response.RECORD_KEYS, "vision ledger record")
        if ((row["pair_id"], row["arm"]) != (slot["pair_id"], slot["arm"])
                or row["status"] not in STATUSES or row["status"] == "unsupported"):
            raise ValueError("missing, reordered or unsupported vision ledger row")
        if row["status"] == "not_attempted" and row != ledger._empty(slot, False):
            raise ValueError("unstarted vision slot cannot carry evidence")
        prompt = vision.response._prompt_witness(row)
        if prompt is not None:
            if prompts.setdefault(slot["fixture_id"], prompt) != prompt:
                raise ValueError("normalized vision prompt changed across arms")
        raw = row["raw_response"]
        if raw is not None and (not isinstance(raw, bytes) or len(raw) > ledger.MAX_RAW_BYTES):
            raise ValueError("bounded original vision response bytes required")
        if row["whole_task_ms"] is not None:
            _number(row["whole_task_ms"], "vision task duration")
        if row["status"] == "completed":
            if row["reason"] is not None or prompt is None:
                raise ValueError("completed vision ledger record lacks prompt or has failure reason")
            response = vision.response._strict_json(raw)
            if not isinstance(response, dict):
                raise ValueError("completed vision response object required")
            derived = vision.response.score_completed_response(raw, slot["arm"], response.get("tokens_evaluated"),
                row["whole_task_ms"], references[slot["fixture_id"]])
        else:
            _string(row["reason"], "non-completion reason")
            derived = dict.fromkeys(("output_token_sha256", "output_tokens", "stop_type", "valid_json", "correct",
                                    "prefill_ms", "decode_ms", "proposed_draft_tokens", "accepted_draft_tokens"))
        observations.append({**{key: value for key, value in slot.items() if key not in ("request", "image_png_base64")},
            "status": row["status"], "reason": row["reason"], "whole_task_ms": row["whole_task_ms"], **derived})
    return {"evidence_kind": "offline_vision_ledger_derivation", "admission": "none", "native_qualification": False,
            "image_encoding_verified": False, "full_prompt_count_independently_verified": False,
            "planned_pairs": 32, "planned_arm_slots": 64, "source_plan_sha256": _digest(source),
            "observations": observations}


CONTRACT = ledger.LedgerContract(plan=plan, validate=summarize)
