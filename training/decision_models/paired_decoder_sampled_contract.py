"""Build and validate a held, source-bound sampled-text request contract.

This prospective supplement fixes choices left open by the frozen extension:
sampler order, inactive settings, and their exact native float32 echo. It has
no launcher, transport, model loader, observed receipt or execution admission.
Saved settings checks do not establish completion, draft rejection, timing or
the provenance of a supplied response.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import struct

from . import freeze_paired_decoder_extensions as extension
from . import paired_decoder_llama_adapter as parent
from . import paired_decoder_receipt as receipt
from . import score_paired_decoder_native as response
from .freeze_paired_decoder_canary import _digest, canonical_input

ROOT = Path(__file__).resolve().parents[2]
PROFILE = "lfm3-sampled-text-source-contract-draft-v1"
INPUTS_SHA256 = "3e1ba326b98803d1d89ee7fed22bdc68c06ddf19b6bbed8882985dfc0ce6eb85"
PLANS_SHA256 = "0a794e93f6bbe3add6ad2a6cd3e95a0a574a29ea5beaa4a13e82224bb6d59079"
PARENT_CONTRACT_SHA256 = "ac72ad0559275690ad117502adda57942d19803437a2767b9979d347efcca831"
DSPARK_REVIEW = Path("conductor/tracks/qualification-system_20261229/evidence/native-compatibility-20261229/compatibility-review.json")
DSPARK_REVIEW_SHA256 = "5834e93f1048b2a643261da46b1919d11d144cb70c85e4845370b4752c1f9318"
SOURCE_BLOBS = {
    "common/common.h": "84b507d8d7e4c71c74e80492b8c1f35058dc61d9",
    "common/arg.cpp": "84c413878fa306855e5e4dcc774c18443322bb5d",
    "common/sampling.cpp": "078bfd984f424573199841633a7fb419ea5d5591",
    "common/speculative.cpp": "6c3536279086c754786af717a98d83a2ce1ca1ff",
    "src/llama-sampler.cpp": "d8cd441a55838e9b5b53ecf23a0f2be901787504",
    "tools/server/server-schema.h": "542136a97534367d599681537ac2451d98011df2",
    "tools/server/server-schema.cpp": "e111e983de6f86e8d1053b0d8b7d132828b559f4",
    "tools/server/server-task.cpp": "34963a62c4486bfe26040a7c30c758dc0ba87bfd",
    "tools/server/server-context.cpp": "5fddbbf48eae3efc10135ff545a0d01578a783d7",
    "tools/server/server-common.cpp": "70af684ced49af59ddf39b7c6afeafbc0585d9db",
}
# These are new explicit supplement choices, not additions to the frozen file.
SAMPLING_SUPPLEMENT = {
    "samplers": ["top_k", "top_p", "temperature"], "min_keep": 0,
    "backend_sampling": False, "adaptive_target": -1, "adaptive_decay": 0.9,
    "min_p": 0, "typical_p": 1, "top_n_sigma": -1,
    "xtc_probability": 0, "xtc_threshold": 0.1, "dynatemp_exponent": 1,
    "mirostat_tau": 5, "mirostat_eta": 0.1, "repeat_last_n": 64,
    "dry_base": 1.75, "dry_allowed_length": 2, "dry_penalty_last_n": 64,
    "dry_sequence_breakers": ["\n", ":", "\"", "*"], "post_sampling_probs": False,
    "grammar_lazy": False, "grammar_triggers": [], "preserved_tokens": [],
    "n_keep": 0, "n_discard": 0, "n_indent": 0,
    "return_progress": False, "timings_per_token": False, "response_fields": [],
    "reasoning_format": "deepseek", "reasoning_budget_tokens": -1, "reasoning_control": False,
    "t_max_predict_ms": -1,
}
FLOAT32_SETTINGS = {
    "temperature", "top_p", "dynatemp_range", "dynatemp_exponent",
    "repeat_penalty", "presence_penalty", "frequency_penalty", "dry_multiplier",
    "adaptive_target", "adaptive_decay", "min_p", "typical_p", "top_n_sigma",
    "xtc_probability", "xtc_threshold", "mirostat_tau", "mirostat_eta", "dry_base",
}
# The full task_params serializer omits these request-only controls.
UNEMITTED_SUPPLEMENT_KEYS = {
    "n_indent", "return_progress", "response_fields", "reasoning_budget_tokens",
    "reasoning_control", "t_max_predict_ms",
}
EXTRA_ECHO_KEYS = tuple(dict.fromkeys(("top_k", "top_p", *(
    key for key in SAMPLING_SUPPLEMENT if key not in UNEMITTED_SUPPLEMENT_KEYS))))
MAX_PLAN_BYTES = 2 * 1024 * 1024
REQUIRES_BEFORE_EXECUTION = [
    "independent_review_and_receiving_of_this_prospective_source_contract",
    "separate_sampled_execution_condition_and_authorisation",
    "received_native_software_and_device_prequalification",
    "fresh_exact_runtime_asset_reader_tokenizer_template_and_launch_bindings",
    "source_bound_probabilistic_draft_and_rejection_path_evidence",
    "owned_fresh_process_rng_reset_resource_and_cleanup_observations",
    "complete_raw_transport_and_outcome_receipts_for_every_planned_slot",
    "full_denominator_reporting_through_the_existing_sampled_summarizer",
]


def _checked_inputs(inputs: dict | None) -> tuple[dict, list[dict]]:
    inputs = extension.read_inputs() if inputs is None else inputs
    plans = extension.build_plans(inputs)
    if _digest(inputs) != INPUTS_SHA256 or _digest(plans) != PLANS_SHA256:
        raise ValueError("frozen extension inputs or plans differ")
    contract = {"runtime_revision": parent.RUNTIME_REVISION, "binary_sha256": parent.BINARY_SHA256,
                "assets": parent.ASSETS, "common_args": parent.COMMON_ARGS,
                "completion": parent.COMPLETION, "echo_keys": parent.ECHO_KEYS}
    if _digest(contract) != PARENT_CONTRACT_SHA256:
        raise ValueError("received parent request contract differs")
    review = (ROOT / DSPARK_REVIEW).read_bytes()
    if hashlib.sha256(review).hexdigest() != DSPARK_REVIEW_SHA256:
        raise ValueError("received DSpark compatibility review differs")
    response._strict_json(review)
    return inputs, plans


def build_plan(inputs: dict | None = None) -> dict:
    """Retain the frozen denominator and construct only held symbolic requests."""
    inputs, plans = _checked_inputs(inputs)
    frozen = plans[0]
    # Reuse the received greedy adapter for assets, template requests, and
    # common/decoder arguments. No copy of its launch or transport machinery.
    templates = {}
    for ordinal, row in enumerate(parent.planned_arms(inputs["greedy"])):
        key = row["method"], row["fixture_id"], row["arm"]
        if key not in templates:
            templates[key] = parent.arm_plan(inputs["greedy"], ordinal)
    slots = []
    for condition in frozen["conditions"]:
        method = condition["method"]
        for pair in condition["schedule"]:
            arms = (pair["first_arm"], "accelerated" if pair["first_arm"] == "baseline" else "baseline")
            for arm in arms:
                unsupported = method == "dspark" and arm == "accelerated"
                request = None
                if not unsupported:
                    request = copy.deepcopy(templates[method, pair["fixture_id"], arm])
                    request.update(pair, method=method, arm=arm)
                    request["completion_settings"].update(
                        copy.deepcopy(frozen["sampling"]), **copy.deepcopy(SAMPLING_SUPPLEMENT), seed=pair["seed"])
                    if arm == "accelerated":
                        index = request["draft_args"].index("--spec-draft-sampling") + 1
                        if request["draft_args"][index] != "greedy":
                            raise ValueError("received draft argument contract differs")
                        request["draft_args"][index] = "probabilistic"
                slots.append({"ordinal": len(slots), **pair, "method": method, "arm": arm,
                              "request_status": "unsupported" if unsupported else "held",
                              "reason": "received_exact_text_head_has_markov_context_false"
                                        if unsupported else "sampled_execution_prerequisites_unverified",
                              "request": request})
    return {
        "schema_version": 1, "profile": PROFILE, "evidence_kind": "prospective_plan_only",
        "execution_enabled": False, "admission": "none", "native_qualification": False,
        "sampling_distribution_verified": False, "maximum_spend_usd": 0,
        "scope": "descriptive_canary_not_equivalence", "observations": [],
        "source_contract": {
            "status": "draft_pending_independent_review",
            "runtime_revision": parent.RUNTIME_REVISION, "binary_sha256": parent.BINARY_SHA256,
            "upstream_git_blobs": copy.deepcopy(SOURCE_BLOBS),
            "parent_request_contract_sha256": PARENT_CONTRACT_SHA256,
            "frozen_inputs_sha256": INPUTS_SHA256, "frozen_plans_sha256": PLANS_SHA256,
            "dspark_compatibility_review": {"path": DSPARK_REVIEW.as_posix(), "sha256": DSPARK_REVIEW_SHA256},
            "local_source_sha256": {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                                    for path in (Path(__file__), Path(extension.__file__), Path(parent.__file__),
                                                 Path(receipt.__file__), Path(response.__file__))},
            "float_echo": "exact binary32 sampling parameter promoted to the JSON number; no numeric tolerance",
            "target_rng": "std::mt19937(pair seed); active CPU distribution uses uniform_real_distribution<double>",
            "draft_rng": "std::mt19937(pair seed XOR 0x85ebca6b); DFlash2 uniform_real_distribution<double>",
            "rejection_rng": "std::mt19937(pair seed XOR 0x9e3779b9); uniform_real_distribution<float>",
            "rng_scope": "fresh per-arm reset required; no cross-build or cross-standard-library seedwise equivalence claim",
            "draft_verifier_witness": "source-inferred candidate path; HTTP settings do not directly echo draft sampling or rejection",
        },
        "all_extensions": {"planned_pairs": sum(p["planned_pairs"] for p in plans),
                           "planned_arm_slots": sum(p["planned_arm_attempts"] for p in plans),
                           "plans": [{"protocol_id": p["protocol_id"], "sha256": _digest(p),
                                      "planned_pairs": p["planned_pairs"],
                                      "planned_arm_slots": p["planned_arm_attempts"]} for p in plans]},
        "frozen_sampled_text_plan": frozen,
        "planned_pairs": frozen["planned_pairs"], "planned_arm_slots": len(slots),
        "method_counts": [{"method": c["method"], "planned_pairs": len(c["schedule"]),
                           "planned_arm_slots": 2 * len(c["schedule"]),
                           "accelerated_request_status": "held" if c["method"] == "dflash2" else "unsupported"}
                          for c in frozen["conditions"]],
        "arm_slots": slots,
        "requires_before_execution": list(REQUIRES_BEFORE_EXECUTION),
    }


def validate_plan(value: object, inputs: dict | None = None) -> dict:
    """Require the exact current held contract, including all planned slots."""
    expected = build_plan(inputs)
    if canonical_input(value) != canonical_input(expected):
        raise ValueError("sampled plan differs from the exact held source contract")
    return {"profile": PROFILE, "plan_sha256": _digest(expected), "execution_enabled": False,
            "admission": "none", "planned_pairs": expected["planned_pairs"],
            "planned_arm_slots": expected["planned_arm_slots"]}


def validate_saved_completion_settings(raw: bytes, plan: dict, ordinal: int) -> dict:
    """Check saved setting bytes only; never validate or admit an arm outcome."""
    validated = validate_plan(plan)
    if type(ordinal) is not int or not 0 <= ordinal < len(plan["arm_slots"]):
        raise ValueError("unknown frozen sampled arm ordinal")
    slot = plan["arm_slots"][ordinal]
    if slot["request"] is None:
        raise ValueError("exact sampled DSpark accelerated condition is unsupported")
    if not isinstance(raw, bytes) or len(raw) > parent.MAX_RAW_BYTES:
        raise ValueError("saved response byte bound differs")
    value = response._strict_json(raw)
    if not isinstance(value, dict):
        raise ValueError("saved native response must be an object")
    projected = copy.deepcopy(slot["request"])
    settings = projected["completion_settings"]
    for key in FLOAT32_SETTINGS:
        settings[key] = struct.unpack("!f", struct.pack("!f", settings[key]))[0]
    effective = value.get("generation_settings")
    parent.validate_generation_settings(effective, projected)
    expected = {key: settings[key] for key in (*parent.ECHO_KEYS, *EXTRA_ECHO_KEYS)}
    expected.update({"max_tokens": settings["n_predict"], "chat_format": "Content-only",
                     "generation_prompt": "", "reasoning_in_content": False,
                     "speculative.types": "none," + projected["decoder_mode"]})
    if set(effective) != set(expected):
        raise ValueError("echoed sampled settings fields differ from pinned serializer")
    for key, expected_value in expected.items():
        if key not in effective or not parent._same_setting(effective[key], expected_value):
            raise ValueError("effective echoed sampled settings differ from held contract")
        # C++ integer fields serialize as integers. Preserve that distinction
        # instead of accepting a floating or Boolean representation of a seed.
        if type(expected_value) is int:
            receipt._integer(effective[key], "echoed " + key)
    return {"evidence_kind": "offline_saved_sampling_settings_check", "admission": "none",
            "native_qualification": False, "execution_verified": False,
            "completion_validated": False, "probabilistic_rejection_verified": False,
            "plan_sha256": validated["plan_sha256"], "ordinal": ordinal,
            "response_sha256": hashlib.sha256(raw).hexdigest(), "response_bytes": len(raw),
            "echoed_settings_sha256": _digest(effective)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("plan", help="write the held contract; no model execution")
    build.add_argument("--output", required=True, type=Path)
    check = commands.add_parser("validate", help="validate an exact saved held contract")
    check.add_argument("path", type=Path)
    args = parser.parse_args(argv)
    if args.command == "plan":
        value = build_plan()
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
    else:
        with args.path.open("rb") as stream:
            raw = stream.read(MAX_PLAN_BYTES + 1)
        if len(raw) > MAX_PLAN_BYTES:
            raise ValueError("saved plan exceeds bounded JSON size")
        value = response._strict_json(raw)
    print(json.dumps(validate_plan(value), sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
