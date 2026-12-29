"""Sampled schedule projection over the existing durable ordered-arm ledger.

No process, transport, execution admission or alternate scoring engine. The
existing completion validator and sampled summarizer own their calculations;
native transaction/configuration provenance is a separate receipt obligation.
"""
from __future__ import annotations

from . import paired_decoder_ledger as ledger
from . import paired_decoder_sampled_contract as sampled
from . import score_paired_decoder_native as response
from .freeze_paired_decoder_canary import _digest
from .paired_decoder_receipt import ARMS, STATUSES, _number, _object, _string


def empty(arm: dict, started: bool) -> dict:
    if arm["method"] == "dspark":
        if started:
            raise ValueError("DSpark sampled slots are unsupported or held, never started")
        row = ledger._empty(arm, False)
        row.update(status="unsupported" if arm["arm"] == "accelerated" else "not_attempted",
                   reason=arm["reason"] if arm["arm"] == "accelerated" else "dspark_sampled_baseline_held")
        return row
    return ledger._empty(arm, started)


def plan(value: dict) -> dict:
    sampled.validate_plan(value)
    return {"evidence_kind": "held_sampled_supervision_plan", "admission": "none",
            "source_plan_sha256": _digest(value), "plan": value["frozen_sampled_text_plan"],
            "arms": [{key: item for key, item in arm.items() if key != "request"}
                     for arm in value["arm_slots"]]}


def summarize(value: dict, records: list[dict]) -> dict:
    """Keep all 256 outcomes; score only structurally completed responses.

    This is the sampled counterpart of the existing ledger's greedy evidence
    derivation. Applied settings, owned transport and native provenance are
    checked by the sampled replay/binder, not inferred from a ledger status.
    """
    sampled.validate_plan(value)
    slots = value["arm_slots"]
    if not isinstance(records, list) or len(records) != len(slots):
        raise ValueError("sampled outcome denominator differs from the frozen 256 slots")
    references = {row["id"]: row["expected"] for row in
                  sampled.extension.read_inputs()["greedy"]["references"]["answers"]}
    observations, prompts = [], {}
    for slot, record in zip(slots, records):
        row = _object(record, response.RECORD_KEYS, "sampled evidence")
        if (row["pair_id"], row["arm"]) != (slot["pair_id"], slot["arm"]):
            raise ValueError("missing, duplicate or reordered sampled arm")
        status = row["status"]
        if status not in STATUSES:
            raise ValueError("unknown sampled outcome status")
        if slot["method"] == "dspark" and row != empty(slot, False):
            raise ValueError("DSpark sampled accounting differs from its held/unsupported source condition")
        witness = response._prompt_witness(row)
        if witness is not None:
            previous = prompts.setdefault(slot["fixture_id"], witness)
            if witness != previous:
                raise ValueError("sampled prompt identity changed across paired arms or repetitions")
        if row["raw_response"] is not None and not isinstance(row["raw_response"], bytes):
            raise ValueError("saved sampled response must be bytes")
        if row["whole_task_ms"] is not None:
            _number(row["whole_task_ms"], "sampled task duration")
        if status == "completed":
            if row["reason"] is not None or witness is None:
                raise ValueError("completed sampled arm lacks its prompt or has a failure reason")
            derived = response._completed(row, references[slot["fixture_id"]])
        else:
            _string(row["reason"], "non-completion reason")
            derived = dict.fromkeys(("output_token_sha256", "output_tokens", "stop_type", "valid_json",
                                     "correct", "prefill_ms", "decode_ms", "proposed_draft_tokens",
                                     "accepted_draft_tokens"))
        observations.append({**{key: item for key, item in slot.items() if key != "request"},
                             "status": status, "reason": row["reason"],
                             "whole_task_ms": row["whole_task_ms"], **derived})
    conditions = []
    for condition in value["frozen_sampled_text_plan"]["conditions"]:
        selected = {(row["pair_id"], row["arm"]): row for row in observations
                    if row["method"] == condition["method"]}
        pairs = [{"pair_id": pair["pair_id"], **{arm: {
                    key: selected[pair["pair_id"], arm][key]
                    for key in ("status", "valid_json", "correct", "output_tokens")}
                    for arm in ARMS}} for pair in condition["schedule"]]
        conditions.append({"method": condition["method"],
                           **sampled.extension.summarize_sampled(condition["schedule"], pairs)})
    return {"evidence_kind": "offline_sampled_ledger_derivation", "admission": "none",
            "native_qualification": False, "execution_verified": False,
            "planned_pairs": value["planned_pairs"], "planned_arm_slots": len(slots),
            "source_plan_sha256": _digest(value), "conditions": conditions,
            "observations": observations}


CONTRACT = ledger.LedgerContract(plan=plan, validate=summarize, empty=empty)
