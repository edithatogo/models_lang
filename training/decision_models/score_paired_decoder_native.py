"""Offline evidence derivation for the held greedy paired-decoder canary.

Inputs are saved response bytes and explicit ordered outcome records. This
module does not launch a runtime, prove source/clock/order authenticity, check
the complete applied configuration, create a portable receipt, or admit a run.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json

from .freeze_paired_decoder_canary import build_plan, canonical_input, _digest
from .paired_decoder_receipt import (
    ARMS, STATUSES, _integer, _number, _object, _string, _unique_keys,
    _invalid_constant,
)

MAX_OUTPUT = 128
CONTEXT = 2048
RECORD_KEYS = (
    "pair_id arm status reason rendered_prompt prompt_ids raw_response whole_task_ms"
)


def _strict_json(value: str | bytes) -> object:
    if isinstance(value, bytes):
        value = value.decode("utf-8")
    parsed = json.loads(value, object_pairs_hook=_unique_keys,
                        parse_constant=_invalid_constant)
    # Reject overflowed floats and strings that cannot be encoded as UTF-8.
    canonical_input(parsed)
    return parsed


def score_output(content: str, expected: dict) -> tuple[bool, bool]:
    """Return strict object validity and exact reference correctness separately."""
    if not isinstance(content, str):
        return False, False
    try:
        obj = _strict_json(content)
    except (ValueError, UnicodeError, RecursionError):
        return False, False
    if not isinstance(obj, dict):
        return False, False
    return True, set(obj) == set(expected) and all(
        type(obj[key]) is type(value) and obj[key] == value
        for key, value in expected.items()
    )


def planned_arms(inputs: dict) -> list[dict]:
    """Derive the original schedule order without creating observations."""
    plan = build_plan(inputs)
    return [
        {**pair, "method": condition["method"], "arm": arm}
        for condition in plan["conditions"]
        for pair in condition["schedule"]
        for arm in (pair["first_arm"],
                    "accelerated" if pair["first_arm"] == "baseline" else "baseline")
    ]


def _ids(value: object, maximum: int, *, allow_empty: bool) -> list[int]:
    if not isinstance(value, list) or len(value) > maximum or (not allow_empty and not value):
        raise ValueError("invalid token sequence length")
    for item in value:
        _integer(item, "token id")
    return value


def _prompt_witness(record: dict) -> tuple[str, str] | None:
    rendered, ids = record["rendered_prompt"], record["prompt_ids"]
    if rendered is None and ids is None:
        return None
    _string(rendered, "rendered prompt")
    _ids(ids, CONTEXT - MAX_OUTPUT, allow_empty=False)
    return hashlib.sha256(rendered.encode("utf-8")).hexdigest(), _digest(ids)


def _completed(record: dict, expected: dict) -> dict:
    return score_completed_response(record["raw_response"], record["arm"],
                                    len(record["prompt_ids"]), record["whole_task_ms"], expected)


def score_completed_response(raw: bytes, arm: str, prompt_tokens: int,
                             whole_task_ms: float, expected: dict) -> dict:
    """Validate saved completion bytes against an explicit full prompt count.

    Text callers supply the length of their witnessed token sequence. Image
    callers must supply a separately witnessed multimodal count; this helper
    neither infers image tokens from text nor authenticates that observation.
    """
    _integer(prompt_tokens, "evaluated prompt tokens", minimum=1)
    if prompt_tokens > CONTEXT - MAX_OUTPUT or arm not in ARMS:
        raise ValueError("full prompt context or arm differs from held condition")
    if not isinstance(raw, bytes):
        raise ValueError("completed response requires saved raw bytes")
    try:
        obj = _strict_json(raw)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ValueError("invalid saved native response") from exc
    if not isinstance(obj, dict):
        raise ValueError("native response must be an object")
    ids = _ids(obj.get("tokens"), MAX_OUTPUT, allow_empty=True)
    for key in ("id_slot", "tokens_predicted", "tokens_evaluated"):
        _integer(obj.get(key), key)
    if (obj["id_slot"] != 0 or obj["tokens_predicted"] != len(ids)
            or obj["tokens_evaluated"] != prompt_tokens
            or obj.get("stop") is not True or obj.get("truncated") is not False
            or obj.get("stop_type") not in ("eos", "limit")
            or obj.get("stopping_word") != ""
            or (obj["stop_type"] == "limit" and len(ids) != MAX_OUTPUT)
            or not isinstance(obj.get("content"), str)):
        raise ValueError("invalid completed native response or stopping convention")
    timings = obj.get("timings")
    if not isinstance(timings, dict):
        raise ValueError("missing native timings")
    _integer(timings.get("cache_n"), "prompt cache count")
    if timings["cache_n"] != 0:
        raise ValueError("unexpected reused prompt cache")
    for key in ("prompt_ms", "predicted_ms"):
        _number(timings.get(key), key)
    _number(whole_task_ms, "whole task duration")
    if whole_task_ms <= 0:
        raise ValueError("completed duration must be positive")
    has_draft = "draft_n" in timings or "draft_n_accepted" in timings
    proposed = accepted = None
    if has_draft:
        if arm == "baseline":
            raise ValueError("baseline must not report draft counts")
        proposed, accepted = timings.get("draft_n"), timings.get("draft_n_accepted")
        _integer(proposed, "proposed draft tokens")
        _integer(accepted, "accepted draft tokens")
        if accepted > proposed:
            raise ValueError("accepted count exceeds proposed count")
    valid, correct = score_output(obj["content"], expected)
    return {
        "output_token_sha256": _digest(ids), "output_tokens": len(ids),
        "stop_type": obj["stop_type"], "valid_json": valid, "correct": correct,
        "prefill_ms": timings["prompt_ms"], "decode_ms": timings["predicted_ms"],
        "proposed_draft_tokens": proposed, "accepted_draft_tokens": accepted,
    }


def summarize_evidence(inputs: dict, records: list[dict]) -> dict:
    """Derive descriptive evidence, not independent run or source acceptance.

    Every planned arm must be supplied in schedule order, including explicitly
    failed/unattempted rows. The supplied order is not proof of execution order.
    Malformed claimed completions are rejected; the caller must preserve their
    raw evidence and record an appropriate non-completion, never trim tokens.
    """
    schedule = planned_arms(inputs)
    if not isinstance(records, list) or len(records) != len(schedule):
        raise ValueError("outcome denominator differs from frozen schedule")
    references = {a["id"]: a["expected"] for a in inputs["references"]["answers"]}
    prompts = {}
    derived = []
    for planned, value in zip(schedule, records):
        row = _object(value, RECORD_KEYS, "native evidence")
        if (row["pair_id"], row["arm"]) != (planned["pair_id"], planned["arm"]):
            raise ValueError("missing, duplicate or reordered arm evidence")
        status = row["status"]
        if status not in STATUSES:
            raise ValueError("unknown arm status")
        witness = _prompt_witness(row)
        if witness is not None:
            previous = prompts.setdefault(planned["fixture_id"], witness)
            if witness != previous:
                raise ValueError("rendered prompt or prompt-token identity changed")
        raw = row["raw_response"]
        if raw is not None and not isinstance(raw, bytes):
            raise ValueError("raw response must be bytes")
        duration = row["whole_task_ms"]
        if duration is not None:
            _number(duration, "whole task duration")
        observation = {
            **planned, "status": status, "reason": row["reason"],
            "rendered_prompt_sha256": witness[0] if witness else None,
            "prompt_ids_sha256": witness[1] if witness else None,
            "raw_response_sha256": hashlib.sha256(raw).hexdigest() if raw is not None else None,
            "whole_task_ms": duration,
            "output_token_sha256": None, "output_tokens": None,
            "stop_type": None, "valid_json": None, "correct": None,
            "prefill_ms": None, "decode_ms": None,
            "proposed_draft_tokens": None, "accepted_draft_tokens": None,
        }
        if status == "completed":
            if row["reason"] is not None or witness is None:
                raise ValueError("completed arm requires prompt witness and no failure reason")
            observation.update(_completed(row, references[planned["fixture_id"]]))
        else:
            _string(row["reason"], "non-completion reason")
            if status in ("not_attempted", "unsupported") and any(
                x is not None for x in (witness, raw, duration)
            ):
                raise ValueError("unexecuted arm cannot claim measurements")
        derived.append(observation)

    conditions = []
    for method in ("dflash2", "dspark"):
        subset = [x for x in derived if x["method"] == method]
        arms = {}
        for arm in ARMS:
            rows = [x for x in subset if x["arm"] == arm]
            counts = Counter(x["status"] for x in rows)
            completed = [x for x in rows if x["status"] == "completed"]
            arms[arm] = {
                "scheduled": len(rows),
                "status_counts": {s: counts[s] for s in STATUSES},
                "completed_scored": len(completed),
                "valid_json": sum(x["valid_json"] is True for x in completed),
                "correct": sum(x["correct"] is True for x in completed),
                "draft_activity_observed": (
                    sum(x["proposed_draft_tokens"] is not None and x["proposed_draft_tokens"] > 0
                        for x in completed)
                    if arm == "accelerated" else None
                ),
                "draft_activity_zero": (
                    sum(x["proposed_draft_tokens"] == 0 for x in completed)
                    if arm == "accelerated" else None
                ),
                "draft_activity_unknown": (
                    sum(x["proposed_draft_tokens"] is None for x in completed)
                    if arm == "accelerated" else None
                ),
            }
        pairs = list(zip(subset[::2], subset[1::2]))
        complete = [(a, b) for a, b in pairs if a["status"] == b["status"] == "completed"]
        matching = sum((a["output_token_sha256"], a["output_tokens"]) ==
                       (b["output_token_sha256"], b["output_tokens"]) for a, b in complete)
        stop_matches = sum(a["stop_type"] == b["stop_type"] for a, b in complete)
        conditions.append({
            "method": method, "planned_pairs": len(pairs),
            "complete_pairs": len(complete), "matching_token_pairs": matching,
            "matching_stop_type_pairs": stop_matches,
            "token_fidelity_complete": matching == len(pairs),
            "all_accelerated_completed_with_draft_activity":
                arms["accelerated"]["draft_activity_observed"] == len(pairs),
            "arms": arms,
        })
    return {
        "evidence_kind": "offline_greedy_evidence_summary",
        "admission": "none", "native_qualification": False,
        "planned_arm_slots": len(schedule), "conditions": conditions,
        "observations": derived,
        "limitations": "saved evidence only; execution order, config, runtime, rights, "
                       "resource/clock measurements and source authenticity require separate review",
    }
