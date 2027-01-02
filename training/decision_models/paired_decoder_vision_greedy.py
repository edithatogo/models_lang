"""Held image-text request preparation, bounded transport and saved-byte replay.

This reconstructs preparation from received contracts. The sibling held
paired_decoder_vision_native_condition module owns native orchestration and
separate source admission. Neither module supplies an observed native result
or recovers the earlier unpublished source and reviews. Offline transport
tests use an owned inert loopback fixture.
"""
from __future__ import annotations

import argparse
from collections import Counter
import copy
import hashlib
import json
import math
from pathlib import Path
import re
import time

from . import freeze_paired_decoder_extensions as extension
from . import paired_decoder_llama_adapter as adapter
from . import paired_decoder_llama_session as session
from . import paired_decoder_vision_admission as admission
from . import paired_decoder_vision_load_condition as vision_load
from . import paired_decoder_vision_runtime as image_runtime
from . import score_paired_decoder_native as response
from .freeze_paired_decoder_canary import _digest, canonical_input
from .paired_decoder_receipt import STATUSES, _integer, _number, _object, _string

PROFILE = "lfm3-vision-greedy-source-preparation-v1"
INPUTS_SHA256 = "3e1ba326b98803d1d89ee7fed22bdc68c06ddf19b6bbed8882985dfc0ce6eb85"
FROZEN_PLAN_SHA256 = "99611b6cd5c9963ae039a7e6d4132c07fd820cff08c74c7e658d40dc304e91b5"
MEDIA_MARKER = "<__models_lang_image_v1__>"
RANDOM_MEDIA = re.compile(r"<__media_[0-9A-Za-z]{32}__>")
PROMPT_WITNESS_KEYS = ("rendered_prompt_sha256", "prompt_ids_sha256", "image_sha256", "full_prompt_tokens")
STEPS = ("/props", "/apply-template", "/tokenize", "/chat/completions/input_tokens", "/completion")
_NO_METADATA = object()
UPSTREAM_BLOBS = {
    "tools/server/server-common.cpp": "70af684ced49af59ddf39b7c6afeafbc0585d9db",
    "tools/server/server-context.cpp": "5fddbbf48eae3efc10135ff545a0d01578a783d7",
    "tools/server/server.cpp": "73762ddcb0cfa48f276feb254a0433007529f438",
    "tools/mtmd/mtmd.cpp": "f9dbfad28243db6cc20a3001da6259ce2bc663d1",
}


def build_plan() -> dict:
    """Preserve the eight existing PNGs and all 32 pairs / 64 held arm slots."""
    inputs = extension.read_inputs()
    frozen = extension.build_plans(inputs)[1]
    if _digest(inputs) != INPUTS_SHA256 or _digest(frozen) != FROZEN_PLAN_SHA256:
        raise ValueError("frozen vision inputs or schedule differ")
    cases = {row["id"]: row for row in inputs["vision_fixtures"]["cases"]}
    images = {row["fixture_id"]: row for row in frozen["images"]}
    templates = {method: vision_load.launch_plan(method) for method in vision_load.METHODS}
    slots = []
    for condition in frozen["conditions"]:
        for pair in condition["schedule"]:
            other = "accelerated" if pair["first_arm"] == "baseline" else "baseline"
            for arm in (pair["first_arm"], other):
                case = cases[pair["fixture_id"]]
                request = copy.deepcopy(templates[condition["method"] if arm == "accelerated" else "standard"])
                request.update(pair, method=condition["method"], arm=arm)
                request["template_request"] = {
                    "messages": [{"role": "user", "content": [
                        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + case["image_png_base64"]}},
                        {"type": "text", "text": case["prompt"]},
                    ]}],
                    "add_generation_prompt": True, "chat_template_kwargs": {"enable_thinking": False},
                }
                request["completion_settings"] = copy.deepcopy(adapter.COMPLETION)
                request["diagnostic_args"] = list(image_runtime.LOG_ARGS)
                slots.append({"ordinal": len(slots), **pair, "method": condition["method"], "arm": arm,
                              "group": case["group"], "image": copy.deepcopy(images[case["id"]]),
                              "image_png_base64": case["image_png_base64"], "request": request})
    groups = {}
    for case in cases.values():
        groups.setdefault(case["group"], []).append(case["id"])
    sources = admission.source_bindings()
    sources[str(Path(__file__).relative_to(admission.ROOT))] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    for path in (Path(image_runtime.__file__), admission.ROOT / "training/decision_models/liquid_cpu_isolation.py"):
        sources[str(path.relative_to(admission.ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return {
        "schema_version": 1, "profile": PROFILE, "evidence_kind": "prospective_plan_only",
        "execution_enabled": False, "received_activation": None, "admission": "none",
        "native_qualification": False, "observations": [], "planned_pairs": 32, "planned_arm_slots": 64,
        "frozen_vision_plan": frozen, "arm_slots": slots, "contrast_groups": groups,
        "bounds": copy.deepcopy(vision_load.read_condition()["bounds"]),
        "source_contract": {"runtime_revision": adapter.RUNTIME_REVISION,
            "upstream_git_blobs": {**UPSTREAM_BLOBS, **image_runtime.UPSTREAM_BLOBS}, "local_source_sha256": sources,
            "marker_normalization": "one per-request 32-character marker replaced by the pinned process marker; raw bytes retained",
            "full_context": "count endpoint uses image placeholders; completed native tokens_evaluated must match; image encoding is separate",
            "image_tokens": "not exposed separately by the count endpoint; never infer by subtracting text-only tokenization",
            "references": "existing authored development references, not independent adjudication"},
        "requires_before_native_execution": [
            "independent_source_review_and_receiving",
            "receive_held_native_controller_then_separate_source_bound_activation",
            "exact_current_assets_runtime_reader_and_projector_verification",
            "image_encoding_and_applied_preprocessing_witnesses",
            "owned_process_resource_terminal_cleanup_and_rest_evidence",
            "complete_original_byte_receiving_and_all_slot_accounting",
        ],
    }


def validate_plan(value: object) -> dict:
    expected = build_plan()
    if canonical_input(value) != canonical_input(expected):
        raise ValueError("vision plan differs from current held source contract")
    return {"plan_sha256": _digest(expected), "execution_enabled": False,
            "admission": "none", "planned_pairs": 32, "planned_arm_slots": 64}


def _slot(plan: dict, ordinal: int, metadata=_NO_METADATA) -> dict:
    validate_plan(plan)
    if type(ordinal) is not int or not 0 <= ordinal < 64:
        raise ValueError("unknown frozen vision arm ordinal")
    if metadata is not _NO_METADATA:
        if (not isinstance(metadata, dict) or not metadata.get("fields")
                or metadata.get("tokenizer_sha256") != _digest(metadata["fields"])
                or not metadata.get("chat_template_sha256")):
            raise ValueError("target tokenizer/template witness required")
        adapter.template_projection(metadata, required=True)
    return plan["arm_slots"][ordinal]


def prepare_launch(plan: dict, ordinal: int, runtime: Path, assets: Path, home: Path) -> dict:
    """Reuse exact four-file verification; return a descriptor, never launch it."""
    slot = _slot(plan, ordinal)
    method = slot["method"] if slot["arm"] == "accelerated" else "standard"
    launch = vision_load.prepare_launch(method, runtime, assets, home)
    launch["argv"] += slot["request"]["diagnostic_args"]
    launch["environment"]["LLAMA_MEDIA_MARKER"] = MEDIA_MARKER
    launch["arm_plan_sha256"] = _digest(slot["request"])
    launch["vision_source_plan_sha256"] = _digest(plan)
    return launch


def _prefix(slot: dict, metadata: dict, read, prior_prompt: dict | None) -> dict:
    props = read("/props", None)
    property_witness = vision_load.properties_witness(props, metadata, None)
    if props["media_marker"] != MEDIA_MARKER:
        raise ValueError("process media marker differs from the held launch")
    raw_rendered = read("/apply-template", slot["request"]["template_request"]).get("prompt")
    _string(raw_rendered, "raw rendered image prompt")
    markers = RANDOM_MEDIA.findall(raw_rendered)
    if len(markers) != 1 or raw_rendered.count("<__media_") != 1 or MEDIA_MARKER in raw_rendered:
        raise ValueError("exactly one pinned-source per-request image marker required")
    rendered = raw_rendered.replace(markers[0], MEDIA_MARKER)
    ids = response._ids(read("/tokenize", {"content": rendered, "add_special": True,
        "parse_special": True, "with_pieces": False}).get("tokens"), 1920, allow_empty=False)
    counted = _object(read("/chat/completions/input_tokens", slot["request"]["template_request"]),
                      "input_tokens object", "full image-text count")
    full = counted["input_tokens"]
    _integer(full, "full image-text prompt count", minimum=1)
    if counted["object"] != "response.input_tokens" or full > response.CONTEXT - response.MAX_OUTPUT:
        raise ValueError("full multimodal context exceeds the frozen limit or count route differs")
    witness = {
        "raw_rendered_prompt_sha256": hashlib.sha256(raw_rendered.encode()).hexdigest(),
        "rendered_prompt_sha256": hashlib.sha256(rendered.encode()).hexdigest(),
        "prompt_ids_sha256": _digest(ids), "image_sha256": slot["image"]["sha256"],
        "full_prompt_tokens": full, "text_only_prompt_tokens": len(ids), "image_tokens": None,
        "media_marker_normalization": {"original": markers[0], "replacement": MEDIA_MARKER},
        "properties": property_witness,
    }
    if prior_prompt is not None:
        _object(prior_prompt, " ".join(PROMPT_WITNESS_KEYS), "prior vision prompt")
        if prior_prompt != {key: witness[key] for key in PROMPT_WITNESS_KEYS}:
            raise ValueError("image, normalized prompt or full count differs from prior arm")
    return {"rendered": rendered, "ids": ids, "witness": witness,
            "completion_request": {**slot["request"]["completion_settings"], "prompt": {
                "prompt_string": rendered, "multimodal_data": [slot["image_png_base64"]]}}}


def replay_saved_transaction(plan: dict, ordinal: int, metadata: dict,
                             transaction: list[dict], whole_task_ms: float, *,
                             prior_prompt: dict | None = None) -> dict:
    """Validate supplied original bodies without treating them as authenticated execution."""
    slot = _slot(plan, ordinal, metadata)
    if not isinstance(transaction, list) or len(transaction) != 5:
        raise ValueError("exactly five ordered image-text transaction steps required")
    steps = []

    def read(path, request):
        row = _object(transaction[len(steps)], "path request response", "saved vision step")
        raw = row["response"]
        if (row["path"] != path or canonical_input(row["request"]) != canonical_input(request)
                or len(canonical_input(request)) > adapter.MAX_RAW_BYTES
                or not isinstance(raw, bytes) or len(raw) > adapter.MAX_RAW_BYTES):
            raise ValueError("saved image-text request or response binding differs")
        value = response._strict_json(raw)
        if not isinstance(value, dict):
            raise ValueError("saved image-text response must be an object")
        steps.append({"path": path, "request_sha256": _digest(request),
                      "response_sha256": hashlib.sha256(raw).hexdigest(), "response_bytes": len(raw)})
        return value

    prefix = _prefix(slot, metadata, read, prior_prompt)
    completed = read("/completion", prefix["completion_request"])
    adapter.validate_generation_settings(completed.get("generation_settings"), slot["request"])
    expected = next(row["expected"] for row in extension.read_inputs()["vision_references"]["answers"]
                    if row["id"] == slot["fixture_id"])
    derived = response.score_completed_response(transaction[-1]["response"], slot["arm"],
                    prefix["witness"]["full_prompt_tokens"], whole_task_ms, expected)
    record = {"pair_id": slot["pair_id"], "arm": slot["arm"], "status": "completed", "reason": None,
              "rendered_prompt": prefix["rendered"], "prompt_ids": prefix["ids"],
              "raw_response": transaction[-1]["response"], "whole_task_ms": whole_task_ms}
    return {"evidence_kind": "synthetic_contract_fixture", "admission": "none",
            "execution_enabled": False, "execution_verified": False, "native_qualification": False,
            "image_encoding_verified": False, "preprocessing_verified": False,
            "timing_verified": False, "provenance_verified": False,
            "record": record, "derived": derived,
            "witness": {"plan_sha256": _digest(plan), "arm_plan_sha256": _digest(slot["request"]),
                "ordinal": ordinal, "fixture_id": slot["fixture_id"], "input_sha256": slot["input_sha256"],
                "reference_sha256": _digest(expected), "tokenizer_sha256": metadata["tokenizer_sha256"],
                "chat_template_sha256": metadata["chat_template_sha256"], **prefix["witness"],
                "echoed_settings_sha256": _digest(completed["generation_settings"]), "steps": steps}}


def collect_transaction(plan: dict, ordinal: int, metadata: dict, *, port: int,
                        deadline: float, retained: list, prior_prompt: dict | None = None,
                        before_completion=None) -> dict:
    """Collect on an already owned loopback service; retain bodies before decoding.

    This does not start or supervise a process. Native use is held until the
    separately reviewed controller supplies ownership and hard resource bounds.
    """
    slot = _slot(plan, ordinal, metadata)
    if (type(port) is not int or not 1024 <= port <= 65535
            or type(deadline) not in (int, float) or not math.isfinite(deadline)
            or deadline - time.monotonic() > 90 or not isinstance(retained, list) or retained):
        raise ValueError("fresh bounded owned-loopback transaction required")
    session._remaining(deadline)
    started = time.monotonic()

    def read(path, request):
        raw = session._read_local(port, path, request, deadline)
        retained.append({"path": path, "request": request, "response": raw})
        session._remaining(deadline)
        value = response._strict_json(raw)
        if not isinstance(value, dict):
            raise ValueError("image-text response must be an object")
        return value

    prefix = _prefix(slot, metadata, read, prior_prompt)
    if before_completion is not None:
        before_completion()
    read("/completion", prefix["completion_request"])
    result = replay_saved_transaction(plan, ordinal, metadata, retained,
                                     (time.monotonic() - started) * 1000, prior_prompt=prior_prompt)
    result["record"]["whole_task_ms"] = (time.monotonic() - started) * 1000
    session._remaining(deadline)
    return result


def summarize_outcomes(plan: dict, metadata: dict, rows: list[dict]) -> dict:
    """Keep every planned arm and distinguish token agreement from visual correctness."""
    validate_plan(plan)
    if not isinstance(rows, list) or len(rows) != 64:
        raise ValueError("vision outcome denominator differs from all 64 frozen slots")
    counts = Counter({status: 0 for status in STATUSES})
    scores, prompts = {}, {}
    for ordinal, (slot, supplied) in enumerate(zip(plan["arm_slots"], rows)):
        row = _object(supplied, "ordinal status reason transaction whole_task_ms", "vision outcome")
        if type(row["ordinal"]) is not int or row["ordinal"] != ordinal or row["status"] not in STATUSES:
            raise ValueError("missing, reordered or invalid vision outcome")
        counts[row["status"]] += 1
        if row["status"] == "completed":
            if row["reason"] is not None:
                raise ValueError("completed vision outcome cannot have a failure reason")
            result = replay_saved_transaction(plan, ordinal, metadata, row["transaction"], row["whole_task_ms"],
                                              prior_prompt=prompts.get(slot["fixture_id"]))
            prompts[slot["fixture_id"]] = {key: result["witness"][key] for key in PROMPT_WITNESS_KEYS}
            scores[slot["pair_id"], slot["arm"]] = result["derived"]
        else:
            _string(row["reason"], "non-completion reason")
            if row["whole_task_ms"] is not None:
                _number(row["whole_task_ms"], "partial duration")
            transaction = row["transaction"]
            if transaction is not None and (not isinstance(transaction, list) or len(transaction) > 5):
                raise ValueError("bounded partial vision transcript required")
            if row["status"] in ("not_attempted", "unsupported") and (
                    transaction is not None or row["whole_task_ms"] is not None):
                raise ValueError("unattempted vision outcome cannot carry observations")
    paired, agreement = 0, 0
    for condition in plan["frozen_vision_plan"]["conditions"]:
        for pair in condition["schedule"]:
            both = [scores.get((pair["pair_id"], arm)) for arm in ("baseline", "accelerated")]
            if all(value is not None for value in both):
                paired += 1
                agreement += both[0]["output_token_sha256"] == both[1]["output_token_sha256"]
    contrasts = []
    for method in ("dflash2", "dspark"):
        for repetition in (0, 1):
            for arm in ("baseline", "accelerated"):
                for group, fixtures in plan["contrast_groups"].items():
                    values = [scores.get((f"greedy-vision:{method}:{fixture}:{repetition}", arm)) for fixture in fixtures]
                    contrasts.append({"method": method, "repetition": repetition, "arm": arm, "group": group,
                        "both_images_completed": all(value is not None for value in values),
                        "both_images_correct": all(value["correct"] for value in values)
                            if all(value is not None for value in values) else None})
    return {"evidence_kind": "offline_supplied_vision_outcome_summary", "admission": "none",
            "native_qualification": False, "image_encoding_verified": False,
            "planned_pairs": 32, "planned_arm_slots": 64, "complete_pairs": paired,
            "status_counts": dict(counts), "correct_arms": sum(value["correct"] for value in scores.values()),
            "greedy_token_agreement_pairs": agreement, "contrast_groups": contrasts,
            "contrast_groups_correct": sum(row["both_images_correct"] is True for row in contrasts),
            "limitations": "authored references; supplied bytes and timings; no native provenance, image-processing, resource or cleanup admission"}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("plan").add_argument("--output", type=Path)
    commands.add_parser("validate").add_argument("plan", type=Path)
    args = parser.parse_args(argv)
    if args.command == "validate":
        raw = args.plan.read_bytes()
        if len(raw) > 2 * 1024 * 1024:
            raise ValueError("bounded held plan required")
        value = validate_plan(response._strict_json(raw))
    else:
        value = build_plan()
    encoded = json.dumps(value, indent=2, allow_nan=False) + "\n"
    if args.command == "plan" and args.output is not None:
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(encoded)
    else:
        print(encoded, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
