"""Native System One contracts. A valid response is not a qualification."""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Mapping
from typing import cast

MAX_REQUEST_BYTES = 65536
MAX_RESPONSE_BYTES = 1048576
MAX_REQUESTS = 1000
TOLERANCE = 1e-5
IDENTITY_FIELDS = (
    "protocol_id", "protocol_sha256", "fixture_sha256",
    "candidate_id", "checkpoint_revision", "data_class",
)
OPTIONAL_IDENTITY_FIELDS = ("model_alias", "score_semantics")
SCORE_SEMANTICS = ("expectation", "liquid_lfm3_median")


class ContractError(ValueError):
    """A stable reason code without input or provider content."""


def require(condition: object, reason: str) -> None:
    if not condition:
        raise ContractError(reason)


def as_object(value: object, reason: str = "invalid_object") -> dict[str, object]:
    require(isinstance(value, dict), reason)
    result = cast(dict[str, object], value)
    require(all(isinstance(key, str) for key in result), reason)
    return result


def _text(value: object, reason: str = "invalid_text") -> str:
    require(isinstance(value, str) and bool(value), reason)
    return cast(str, value)


def _number(value: object, reason: str = "invalid_number") -> float:
    require(type(value) in (int, float), reason)
    try:
        number = float(cast(float, value))
    except (OverflowError, ValueError):
        raise ContractError(reason) from None
    require(math.isfinite(number), reason)
    return number


def _encode(value: object, *, sort_keys: bool) -> bytes:
    try:
        return json.dumps(
            value, ensure_ascii=False, sort_keys=sort_keys,
            separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeError, RecursionError):
        raise ContractError("invalid_json") from None


def canonical_bytes(metadata: Mapping[str, object]) -> bytes:
    """Canonical metadata only. Never hash order-sensitive requests with this."""
    return _encode(dict(metadata), sort_keys=True)


def request_bytes(request: Mapping[str, object]) -> bytes:
    """Preserve question/option/state insertion order in the exact wire bytes."""
    return _encode(dict(request), sort_keys=False)


def digest_request(request: Mapping[str, object]) -> str:
    return hashlib.sha256(request_bytes(request)).hexdigest()


def _pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        require(key not in result, "duplicate_key")
        result[key] = value
    return result


def _constant(_: str) -> object:
    raise ContractError("nonfinite_number")


def decode_object(raw: bytes | str, maximum_bytes: int = MAX_RESPONSE_BYTES) -> dict[str, object]:
    try:
        payload = raw.encode("utf-8") if isinstance(raw, str) else raw
        require(0 < len(payload) <= maximum_bytes, "invalid_size")
        value: object = json.loads(
            payload, object_pairs_hook=_pairs, parse_constant=_constant,
        )
        result = as_object(value)
        request_bytes(result)
        return result
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise ContractError("invalid_json") from None


def validate_request(request: Mapping[str, object]) -> dict[str, object]:
    result = as_object(dict(request))
    require(set(result) <= {"model", "state", "questions", "read_kwargs"}, "request_fields")
    _text(result.get("model"), "model_required")
    state = result.get("state")
    require((isinstance(state, str) and bool(state)) or isinstance(state, dict), "state_required")
    questions = as_object(result.get("questions"), "questions_required")
    require(0 < len(questions) <= 64, "question_count")
    for name, question in questions.items():
        _text(name, "question_name")
        item = as_object(question, "question_object")
        require(set(item) <= {"type", "instructions", "criteria"}, "question_fields")
        _text(item.get("instructions"), "instructions_required")
        kind = item.get("type")
        criteria = item.get("criteria")
        if kind == "choice":
            options = as_object(criteria, "choice_criteria")
            require(2 <= len(options) <= 26, "option_count")
            for option, description in options.items():
                _text(option, "option_name")
                _text(description, "option_description")
        elif kind == "score":
            require(isinstance(criteria, list), "score_criteria")
            levels = cast(list[object], criteria)
            require(2 <= len(levels) <= 26, "option_count")
            labels = [_text(level, "score_level") for level in levels]
            require(len(set(labels)) == len(labels), "duplicate_score_level")
        elif kind == "noul":
            if criteria is not None:
                options = as_object(criteria, "noul_criteria")
                require(set(options) == {"true", "false"}, "noul_criteria")
                for description in options.values():
                    _text(description, "option_description")
        else:
            raise ContractError("decision_type")
    if "read_kwargs" in result:
        kwargs = as_object(result["read_kwargs"], "read_kwargs")
        require(set(kwargs) == {"decision_attention_layout"}, "read_kwargs")
        require(
            kwargs["decision_attention_layout"] in (
                "state_sees_own_question", "state_sees_no_questions",
            ), "attention_layout",
        )
    require(len(request_bytes(result)) <= MAX_REQUEST_BYTES, "request_too_large")
    return result


def _distribution(value: object, keys: list[str]) -> dict[str, float]:
    source = as_object(value, "probabilities_required")
    require(set(source) == set(keys), "probability_inventory")
    result = {key: _number(source[key], "invalid_probability") for key in keys}
    require(all(0 <= probability <= 1 for probability in result.values()), "invalid_probability")
    require(abs(math.fsum(result.values()) - 1) <= TOLERANCE, "probability_sum")
    return result


def normalize_response(
    request: Mapping[str, object], response: Mapping[str, object],
    *, score_semantics: str = "expectation",
) -> dict[str, object]:
    """Validate the caller's explicit readout; preserve the emitted score.

    Liquid LFM3 reports the first level reaching half the probability mass.
    Its derived expectation is separate. Neither mode verifies model identity
    or grants execution authority; provider fields cannot select the mode.
    """
    require(isinstance(score_semantics, str) and score_semantics in SCORE_SEMANTICS, "score_semantics")
    checked = validate_request(request)
    raw = as_object(dict(response), "response_object")
    require(len(request_bytes(raw)) <= MAX_RESPONSE_BYTES, "response_too_large")
    require(raw.get("model") == checked["model"], "model_mismatch")
    questions = as_object(checked["questions"])
    answers = as_object(raw.get("answers"), "answers_required")
    require(set(answers) == set(questions), "answer_inventory")
    normalized: dict[str, object] = {}
    for name, question in questions.items():
        item = as_object(question)
        answer = as_object(answers[name], "answer_object")
        kind = item["type"]
        require("type" not in answer or answer["type"] == kind, "answer_type")
        confidence = answer.get("confidence")
        if confidence is not None:
            confidence = _number(confidence, "invalid_confidence")
            require(0 <= confidence <= 1, "invalid_confidence")
        output: dict[str, object] = {"type": kind, "provider_confidence": confidence}
        if kind == "choice":
            options = as_object(item["criteria"])
            probabilities = _distribution(answer.get("probabilities"), list(options))
            choice = _text(answer.get("choice"), "choice_required")
            require(choice in options, "unknown_choice")
            require(max(probabilities.values()) - probabilities[choice] <= TOLERANCE, "choice_not_argmax")
            output.update(choice=choice, probabilities=probabilities)
        elif kind == "noul":
            probability = _number(answer.get("noul"), "noul_required")
            require(0 <= probability <= 1, "invalid_probability")
            probabilities = {"true": probability, "false": 1 - probability}
            if "probabilities" in answer:
                reported = _distribution(answer["probabilities"], ["true", "false"])
                require(all(abs(reported[key] - probabilities[key]) <= TOLERANCE for key in probabilities), "noul_distribution_mismatch")
            output.update(noul=probability, probabilities=probabilities)
        else:
            levels = cast(list[str], item["criteria"])
            keys = [str(index) for index in range(len(levels))]
            probabilities = _distribution(answer.get("probabilities"), keys)
            score = _number(answer.get("score"), "score_required")
            expected = math.fsum(index * probabilities[str(index)] for index in range(len(levels)))
            if score_semantics == "expectation":
                require(abs(score - expected) <= TOLERANCE, "score_expectation_mismatch")
            else:
                # Match the pinned LFM3 readout's sequential float addition,
                # numeric rubric order and inclusive 0.5 boundary.
                mass = 0.0
                median = 0
                for median, key in enumerate(keys):
                    mass += probabilities[key]
                    if mass >= 0.5:
                        break
                require(score == median, "score_median_mismatch")
                output.update(score_semantics=score_semantics, derived_expectation=expected)
            legend = dict(zip(keys, levels))
            if "legend" in answer:
                require(answer["legend"] == legend, "score_legend_mismatch")
            output.update(score=score, probabilities=probabilities, legend=legend)
        normalized[name] = output
    usage = as_object(raw.get("usage", {}), "usage_object")
    for key in ("input_tokens", "prompt_tokens", "output_tokens", "completion_tokens", "total_tokens"):
        if key in usage:
            require(type(usage[key]) is int and cast(int, usage[key]) >= 0, "usage_counter")
    return {"model": raw["model"], "answers": normalized, "usage": usage}


def validate_bundle(bundle: Mapping[str, object]) -> dict[str, object]:
    result = as_object(dict(bundle))
    version = result.get("schema_version")
    require(type(version) is int and version in (1, 2), "bundle_schema")
    # Older v1 readers ignore these fields. Keep extended readouts behind a
    # version they reject, including cases where median equals expectation.
    extended = any(key in result for key in OPTIONAL_IDENTITY_FIELDS)
    require(extended == (version == 2), "bundle_profile_schema")
    require(result.get("evidence_kind") == "native_decision_request_bundle", "bundle_kind")
    _text(result.get("protocol_id"), "protocol_id")
    for key in ("protocol_sha256", "fixture_sha256"):
        require(re.fullmatch(r"[0-9a-f]{64}", _text(result.get(key), key)), key)
    require(re.fullmatch(r"[0-9a-f]{40}", _text(result.get("checkpoint_revision"), "checkpoint_revision")), "checkpoint_revision")
    model = _text(result.get("candidate_id"), "candidate_id")
    if "model_alias" in result:
        model = _text(result["model_alias"], "model_alias")
    if "score_semantics" in result:
        semantics = _text(result["score_semantics"], "score_semantics")
        require(semantics in SCORE_SEMANTICS, "score_semantics")
    require(result.get("data_class") in ("synthetic", "public_rights_cleared"), "data_class")
    require(isinstance(result.get("requests"), list), "requests_required")
    requests = cast(list[object], result["requests"])
    require(0 < len(requests) <= MAX_REQUESTS, "request_count")
    seen: set[str] = set()
    for row in requests:
        entry = as_object(row, "request_entry")
        case_id = _text(entry.get("case_id"), "case_id")
        require(case_id not in seen, "duplicate_case_id")
        seen.add(case_id)
        request = validate_request(as_object(entry.get("request")))
        require(request["model"] == model, "bundle_model_mismatch")
        require(entry.get("request_sha256") == digest_request(request), "request_digest_mismatch")
    return result


def validate_run(
    bundle: Mapping[str, object], run: Mapping[str, object],
) -> dict[str, object]:
    frozen = validate_bundle(bundle)
    result = as_object(dict(run))
    require(type(result.get("schema_version")) is int and result["schema_version"] == frozen["schema_version"], "run_schema")
    require(result.get("evidence_kind") == "native_decision_run", "run_kind")
    for key in IDENTITY_FIELDS:
        require(result.get(key) == frozen[key], "run_identity_mismatch")
    for key in OPTIONAL_IDENTITY_FIELDS:
        require((key in result) == (key in frozen) and result.get(key) == frozen.get(key), "run_identity_mismatch")
    mode = result.get("execution_mode")
    require(mode in ("preflight", "replay", "live"), "execution_mode")
    require(type(result.get("inference_executed")) is bool, "inference_flag")
    require(mode == "live" or result["inference_executed"] is False, "nonlive_inference_claim")
    require(result.get("qualification_status") == "unqualified", "qualification_claim")
    as_object(result.get("runtime"), "runtime_required")
    as_object(result.get("provenance"), "provenance_required")
    require(isinstance(result.get("records"), list), "records_required")
    records = cast(list[object], result["records"])
    requests = cast(list[object], frozen["requests"])
    require(len(records) == len(requests), "record_denominator")
    checked_records: list[object] = []
    successes = 0
    for row, source in zip(records, requests):
        record = dict(as_object(row, "record_object"))
        entry = as_object(source)
        require(record.get("case_id") == entry["case_id"], "record_order")
        require(record.get("request_sha256") == entry["request_sha256"], "record_digest_mismatch")
        latency = record.get("latency_ms")
        if latency is not None:
            require(mode == "live" and _number(latency, "invalid_latency") >= 0, "invalid_latency")
        if record.get("status") == "response":
            require(mode != "preflight", "preflight_response")
            require(record.get("error") is None, "response_error")
            normalized = normalize_response(
                as_object(entry["request"]), as_object(record.get("response")),
                score_semantics=cast(str, frozen.get("score_semantics", "expectation")),
            )
            if "normalized" in record:
                require(record["normalized"] == normalized, "normalized_mismatch")
            record["normalized"] = normalized
            successes += 1
        elif record.get("status") == "error":
            _text(record.get("error"), "error_reason")
            require(record.get("response") is None and record.get("normalized") is None, "error_payload")
        else:
            raise ContractError("record_status")
        checked_records.append(record)
    require(result["inference_executed"] == (mode == "live" and successes > 0), "inference_evidence_mismatch")
    result["records"] = checked_records
    return result
