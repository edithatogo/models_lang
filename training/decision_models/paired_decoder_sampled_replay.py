"""Offline replay of one saved four-step sampled-text transaction.

The caller retains the original journal. This validates its internal bindings
and derives the existing completion scores; it does not render a template,
retokenize text, authenticate a runtime or clock, execute a model, or create an
observed receipt. Results retain the synthetic-contract evidence label even
when a caller supplies bytes that it asserts came from a real runtime.
"""
from __future__ import annotations

import hashlib

from . import paired_decoder_llama_adapter as adapter
from . import paired_decoder_load_only as properties
from . import paired_decoder_sampled_contract as sampled
from . import score_paired_decoder_native as response
from .freeze_paired_decoder_canary import _digest, canonical_input
from .paired_decoder_receipt import _object, _string


def replay_saved_transaction(plan: dict, ordinal: int, metadata: dict,
                             transaction: list[dict], whole_task_ms: float, *,
                             prior_prompt: dict | None = None) -> dict:
    """Validate saved requests/responses; supplied timing and provenance stay unverified.

    ``metadata`` is the existing tokenizer/template witness format.
    ``prior_prompt``, when supplied, has the same two hashes accepted by the
    existing session collector. Neither supplied witness proves its origin.
    Malformed completions raise without rewriting or discarding caller bytes.
    """
    binding = sampled.validate_plan(plan)
    if type(ordinal) is not int or not 0 <= ordinal < len(plan["arm_slots"]):
        raise ValueError("unknown frozen sampled arm ordinal")
    slot = plan["arm_slots"][ordinal]
    arm = slot["request"]
    if arm is None:
        raise ValueError("exact sampled DSpark accelerated condition is unsupported")
    if (not isinstance(metadata, dict) or not isinstance(metadata.get("fields"), list)
            or not metadata["fields"] or metadata.get("tokenizer_sha256") != _digest(metadata["fields"])
            or not metadata.get("chat_template_sha256")):
        raise ValueError("missing target tokenizer/template witness")
    adapter.template_projection(metadata, required=True)
    if not isinstance(transaction, list) or len(transaction) != 4:
        raise ValueError("exactly four saved native steps required")
    steps = []

    def read(index: int, path: str, request: dict | None) -> dict:
        row = _object(transaction[index], "path request response", "saved sampled step")
        raw = row["response"]
        request_bytes = canonical_input(row["request"])
        if (row["path"] != path or len(request_bytes) > adapter.MAX_RAW_BYTES
                or request_bytes != canonical_input(request)
                or not isinstance(raw, bytes) or len(raw) > adapter.MAX_RAW_BYTES):
            raise ValueError("saved sampled request or response bound mismatch")
        value = response._strict_json(raw)
        if not isinstance(value, dict):
            raise ValueError("saved native response must be an object")
        steps.append({"path": path, "request_sha256": _digest(request),
                      "response_sha256": hashlib.sha256(raw).hexdigest(), "response_bytes": len(raw)})
        return value

    props = read(0, "/props", None)
    # Reuse the pinned slot/context/template checks. Without a verified launch
    # descriptor, the default props mode cannot prove a configured draft mode.
    props_witness = properties.load_properties_witness(props, metadata)
    rendered = read(1, "/apply-template", arm["template_request"]).get("prompt")
    _string(rendered, "rendered prompt")
    token_request = {"content": rendered, "add_special": True,
                     "parse_special": True, "with_pieces": False}
    ids = response._ids(read(2, "/tokenize", token_request).get("tokens"),
                        response.CONTEXT - response.MAX_OUTPUT, allow_empty=False)
    prompt_witness = {"rendered_prompt_sha256": hashlib.sha256(rendered.encode("utf-8")).hexdigest(),
                      "prompt_ids_sha256": _digest(ids)}
    if prior_prompt is not None:
        _object(prior_prompt, "rendered_prompt_sha256 prompt_ids_sha256", "prior prompt witness")
        if prior_prompt != prompt_witness:
            raise ValueError("prompt witness differs from the supplied prior arm")
    read(3, "/completion", {**arm["completion_settings"], "prompt": ids})
    raw_completion = transaction[3]["response"]
    settings_witness = sampled.validate_saved_completion_settings(raw_completion, plan, ordinal)
    record = {"pair_id": slot["pair_id"], "arm": slot["arm"], "status": "completed", "reason": None,
              "rendered_prompt": rendered, "prompt_ids": ids, "raw_response": raw_completion,
              "whole_task_ms": whole_task_ms}
    reference = next(row["expected"] for row in sampled.extension.read_inputs()["greedy"]["references"]["answers"]
                     if row["id"] == slot["fixture_id"])
    derived = response._completed(record, reference)
    proposed, accepted = derived["proposed_draft_tokens"], derived["accepted_draft_tokens"]
    if slot["arm"] == "baseline":
        activity = "not_applicable"
    else:
        activity = "unknown" if proposed is None else "positive" if proposed > 0 else "zero"
    candidate = slot["method"] == "dflash2" and slot["arm"] == "accelerated"
    return {
        "evidence_kind": "synthetic_contract_fixture", "admission": "none",
        "execution_enabled": False, "execution_verified": False, "native_qualification": False,
        "completion_validated": True, "timing_verified": False, "provenance_verified": False,
        "record": record, "derived": derived,
        "sampled_outcome": {"status": "completed", **{key: derived[key]
                            for key in ("valid_json", "correct", "output_tokens")}},
        "draft_activity": {"status": activity, "basis": "supplied_response_counters",
                           "proposed_tokens": proposed, "accepted_tokens": accepted,
                           "native_execution_verified": False},
        "probabilistic_path": {
            "basis": "pinned_source_inference" if candidate else "not_applicable",
            "source_supports_candidate": candidate,
            "reported_positive_draft_activity": proposed > 0 if proposed is not None else None,
            "runtime_path_verified": False, "direct_branch_observed": False,
            "unverified_prerequisites": ["actual_pinned_runtime_and_assets", "actual_probabilistic_launch_arguments",
                                         "owned_native_process_and_transport", "runtime_verifier_branch_trace"]
                                        if candidate else [],
        },
        "witness": {
            "plan_sha256": binding["plan_sha256"], "arm_plan_sha256": _digest(arm),
            "ordinal": ordinal, "pair_id": slot["pair_id"], "fixture_id": slot["fixture_id"],
            "method": slot["method"], "arm": slot["arm"], "seed": slot["seed"],
            "input_sha256": slot["input_sha256"], "reference_sha256": _digest(reference),
            "tokenizer_sha256": metadata["tokenizer_sha256"],
            "chat_template_sha256": metadata["chat_template_sha256"],
            "properties": props_witness, **prompt_witness,
            "echoed_settings_sha256": settings_witness["echoed_settings_sha256"], "steps": steps,
        },
    }
