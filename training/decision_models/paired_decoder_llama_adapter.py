"""Source-bound offline adapter for the held LFM3 greedy text condition.

Construct the fixed native request plan and validate saved fictional
transactions. No launcher, HTTP transport, model load, observed execution
receipt or admission. Actual runtime/configuration, reader provenance,
transport order and timing require independent evidence.
"""
from __future__ import annotations

import copy
import hashlib
import os
from pathlib import Path
import stat

from .freeze_paired_decoder_canary import build_plan, canonical_input, _digest
from .paired_decoder_ledger import MAX_RAW_BYTES
from .paired_decoder_receipt import _hashes, _integer, _number, _object, _string
from .score_paired_decoder_native import (
    CONTEXT, MAX_OUTPUT, _completed, _ids, _strict_json, planned_arms,
)

RUNTIME_REVISION = "08c00f2becc85024ef5cb4d705e402bf9a65b0a0"
BINARY_SHA256 = "742960b859e995b141a47d3f6e41112aaad3077f3ed9f7708a99741e16e56f0f"
TEMPLATE_PROJECTION = {
    "profile": "llama_cpp_jinja_lexer_template_v1",
    "runtime_revision": RUNTIME_REVISION,
    "source_blobs": {
        "common/jinja/lexer.cpp": "8007631534cecace322beb5a794111454a14e854",
        "common/chat.cpp": "6420652ef3b2eca3d99fa830eaf3b1215c553a2d",
        "tools/server/server-context.cpp": "5fddbbf48eae3efc10135ff545a0d01578a783d7",
    },
}
# The observed byte-verification receipt received in #39, not mutable hub refs.
ASSETS = {
    "target": (
        "LiquidAI/LFM3-1.7B-GGUF", "cd0c74c575b5c416f3011b5b4c298077f26ca8c2",
        "LFM3-1.7B-QAD-Q4_0.gguf", 1049615680,
        "43a7d09a0e9cba91b63eb7052488b9564569bddfd65754d2e426465e572a7452",
    ),
    "dflash2": (
        "LiquidAI/LFM3-1.7B-DFlash2-GGUF", "d061c25fbbc1c516a1e0ff077e0195bf860d2277",
        "LFM3-1.7B-DFlash2-Q4_0.gguf", 231948000,
        "21f902addbb3c402f022a63fc2b06f94393eccc091de3c9da7f61451ddd63707",
    ),
    "dspark": (
        "LiquidAI/LFM3-1.7B-DSpark-GGUF", "b97c93b75ee67b3dc0d59aa81f30026581e99475",
        "LFM3-1.7B-DSpark-Q4_0.gguf", 192662304,
        "808008c748bb4f50b29c455ea4320cab1de84a5bda283e0c16d3a415161a4710",
    ),
}
COMMON_ARGS = (
    "--device", "none", "--n-gpu-layers", "0", "--threads", "4",
    "--threads-batch", "4", "--ctx-size", "2048", "--parallel", "1",
    "--batch-size", "512", "--ubatch-size", "512", "--no-cont-batching",
    "--no-context-shift", "--no-cache-prompt", "--cache-ram", "0",
    "--cache-type-k", "f16", "--cache-type-v", "f16", "--flash-attn", "on",
    "--fit", "off", "--load-mode", "mmap", "--no-warmup", "--jinja",
    "--reasoning", "off", "--offline", "--host", "127.0.0.1",
    "--port", "9931", "--no-webui", "--no-agent",
)
COMPLETION = {
    "temperature": 0, "dynatemp_range": 0, "samplers": ["temperature"],
    "n_probs": 0, "mirostat": 0, "repeat_penalty": 1, "presence_penalty": 0,
    "frequency_penalty": 0, "dry_multiplier": 0, "grammar": "", "logit_bias": [],
    "lora": [], "n_predict": 128, "n_cmpl": 1, "seed": 0, "ignore_eos": False,
    "stop": [], "stream": False, "return_tokens": True, "cache_prompt": False,
    "n_cache_reuse": 0,
}
# task_params::to_json at the exact runtime revision does not echo every
# request field. Check what it actually serializes, never invent witnesses.
ECHO_KEYS = (
    "seed", "temperature", "dynatemp_range", "samplers", "n_probs",
    "mirostat", "repeat_penalty", "presence_penalty", "frequency_penalty",
    "dry_multiplier", "n_predict", "ignore_eos", "stop", "stream",
    "logit_bias", "grammar", "lora",
)


def _asset(key: str) -> dict:
    return dict(zip(("id", "revision", "path", "size_bytes", "sha256"), ASSETS[key]))


def arm_plan(inputs: dict, ordinal: int) -> dict:
    """Return a held symbolic argument/request plan, never execute it."""
    frozen = build_plan(inputs)
    arms = planned_arms(inputs)
    if type(ordinal) is not int or not 0 <= ordinal < len(arms):
        raise ValueError("unknown frozen arm ordinal")
    if frozen["runtime_candidate"]["reference_revision"] != RUNTIME_REVISION:
        raise ValueError("runtime revision differs from received specification")
    target = _asset("target")
    if (frozen["target"]["id"], frozen["target"]["revision"], frozen["target"]["asset_path"]) != (
            target["id"], target["revision"], target["path"]):
        raise ValueError("target differs from observed asset identity")
    for condition in frozen["conditions"]:
        expected = _asset(condition["method"])
        if (condition["drafter_id"], condition["drafter_revision"], condition["drafter_asset_path"]) != (
                expected["id"], expected["revision"], expected["path"]):
            raise ValueError("drafter differs from observed asset identity")
    row = arms[ordinal]
    drafter = _asset(row["method"]) if row["arm"] == "accelerated" else None
    mode = "draft-" + row["method"] if drafter else "none"
    draft_args = ["--spec-type", mode]
    if drafter:
        draft_args += [
            "--spec-draft-n-max", "15" if row["method"] == "dflash2" else "9",
            "--spec-draft-n-min", "0", "--spec-draft-p-min", "0",
            "--spec-draft-sampling", "greedy", "--spec-draft-threads", "4",
            "--spec-draft-threads-batch", "4", "--spec-draft-device", "none",
            "--spec-draft-ngl", "0", "--cache-type-k-draft", "f16",
            "--cache-type-v-draft", "f16",
        ]
    fixture = next(x for x in inputs["fixtures"]["cases"] if x["id"] == row["fixture_id"])
    return {
        **row, "execution_enabled": False, "admission": "none",
        "runtime_revision": RUNTIME_REVISION, "binary_sha256": BINARY_SHA256,
        "target": target, "drafter": drafter, "decoder_mode": mode,
        # The separately admitted launcher must bind the exact verified
        # binary/model paths and CPU affinity; these are not an argv launcher.
        "common_args": list(COMMON_ARGS), "draft_args": draft_args,
        "template_request": copy.deepcopy(fixture["request"]),
        "completion_settings": copy.deepcopy(COMPLETION),
    }


def verify_file(path: Path, size: int, expected_sha256: str) -> dict:
    """Stream and compare exact local bytes; no downloads or model parsing."""
    _integer(size, "expected asset size", minimum=1)
    with path.open("rb") as handle:
        before = os.fstat(handle.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size != size:
            raise ValueError("local asset size or type mismatch")
        digest = hashlib.sha256()
        count = 0
        while block := handle.read(1024 * 1024):
            count += len(block)
            if count > size:
                raise ValueError("local asset exceeded frozen size")
            digest.update(block)
        after = os.fstat(handle.fileno())
    if (count != size or digest.hexdigest() != expected_sha256
            or (before.st_size, before.st_mtime_ns, before.st_ctime_ns) !=
               (after.st_size, after.st_mtime_ns, after.st_ctime_ns)):
        raise ValueError("local asset digest or stable-file check failed")
    return {"size_bytes": count, "sha256": digest.hexdigest()}


def runtime_chat_template_witness(raw_template: str) -> dict:
    """Project the pinned lexer's source transformation, preserving raw identity.

    lexer.cpp normalizes CRLF and CR, then tests the ORIGINAL final byte to
    remove one LF. common_chat_template stores that source, returned by props.
    Other whitespace and template content remain unchanged. This does not
    render Jinja or establish prompt equivalence.
    """
    if not isinstance(raw_template, str):
        raise ValueError("raw chat template must be a string")
    effective = raw_template.replace("\r\n", "\n").replace("\r", "\n")
    if raw_template.endswith("\n"):
        effective = effective[:-1]
    raw, projected = raw_template.encode("utf-8"), effective.encode("utf-8")
    return {
        **copy.deepcopy(TEMPLATE_PROJECTION),
        "raw_sha256": hashlib.sha256(raw).hexdigest(), "raw_utf8_bytes": len(raw),
        "effective_sha256": hashlib.sha256(projected).hexdigest(),
        "effective_utf8_bytes": len(projected),
    }


def template_projection(metadata: dict, *, required: bool = False) -> dict | None:
    value = metadata.get("runtime_chat_template")
    if value is None:
        if required:
            raise ValueError("native template requires the pinned runtime projection")
        return None
    _object(value, "profile runtime_revision source_blobs raw_sha256 raw_utf8_bytes "
            "effective_sha256 effective_utf8_bytes", "runtime template projection")
    if any(value[key] != expected for key, expected in TEMPLATE_PROJECTION.items()):
        raise ValueError("runtime template projection source differs")
    _hashes(value, "raw_sha256 effective_sha256", "runtime template projection")
    for key in ("raw_utf8_bytes", "effective_utf8_bytes"):
        _integer(value[key], "runtime template " + key)
    if (value["raw_sha256"] != metadata.get("chat_template_sha256")
            or value["effective_utf8_bytes"] > value["raw_utf8_bytes"]):
        raise ValueError("runtime template projection does not bind the raw GGUF identity")
    return copy.deepcopy(value)


def validate_runtime_chat_template(template: str, metadata: dict, *, required: bool = False) -> dict | None:
    _string(template, "reported runtime chat template")
    raw = template.encode("utf-8")
    projection = template_projection(metadata, required=required)
    expected = projection["effective_sha256"] if projection else metadata.get("chat_template_sha256")
    if (hashlib.sha256(raw).hexdigest() != expected
            or projection is not None and len(raw) != projection["effective_utf8_bytes"]):
        raise ValueError("reported runtime template differs from the exact pinned projection")
    return projection


def tokenizer_witness(fields) -> dict | None:
    """Consume pinned GGUFReader field parts, not a separate GGUF parser.

    This hashes supplied raw key/type/value parts; caller must separately
    establish the reader source and actual verified asset. Equal hashes are
    not a substitute for native tokenizer compatibility review.
    """
    rows = []
    for key in sorted(fields):
        if not key.startswith("tokenizer."):
            continue
        digest = hashlib.sha256()
        size = 0
        for part in fields[key].parts:
            raw = part.tobytes()
            size += len(raw)
            digest.update(raw)
        rows.append({"key": key, "size_bytes": size, "sha256": digest.hexdigest()})
    if not rows:
        return None
    template = None
    if "tokenizer.chat_template" in fields:
        template = fields["tokenizer.chat_template"].contents()
        _string(template, "GGUF chat template")
    return {
        "fields": rows, "tokenizer_sha256": _digest(rows),
        "chat_template_sha256": (
            hashlib.sha256(template.encode("utf-8")).hexdigest() if template is not None else None
        ),
        "runtime_chat_template": runtime_chat_template_witness(template) if template is not None else None,
    }


def _same_setting(actual, expected) -> bool:
    if type(expected) in (int, float):
        return type(actual) in (int, float) and actual == expected
    return type(actual) is type(expected) and actual == expected


def validate_generation_settings(effective: object, plan: dict) -> None:
    """Check the pinned settings echo only, without admitting an arm outcome."""
    expected = {key: plan["completion_settings"][key] for key in ECHO_KEYS}
    # At RUNTIME_REVISION, common/common.h initializes types with NONE and
    # common/arg.cpp appends --spec-type. server-schema.cpp copies the vector;
    # server-task.cpp serializes its ordered comma join from common/speculative.cpp.
    expected.update({"speculative.types": "none," + plan["decoder_mode"], "backend_sampling": False})
    if not isinstance(effective, dict) or any(
        key not in effective or not _same_setting(effective[key], value)
        for key, value in expected.items()
    ):
        raise ValueError("effective echoed generation settings differ from held condition")


def replay_fixture_arm(inputs: dict, ordinal: int, metadata: dict,
                       transaction: list[dict], whole_task_ms: float) -> dict:
    """Validate a saved fictional transaction and derive the existing arm record.

    The ordered raw request/response transcript is supplied evidence, not
    proof of a real call. Actual transport and applied process settings are
    deliberately outside this fixture-only adapter.
    """
    plan = arm_plan(inputs, ordinal)
    if (not isinstance(metadata, dict) or not metadata.get("fields")
            or metadata.get("tokenizer_sha256") != _digest(metadata["fields"])
            or not metadata.get("chat_template_sha256")):
        raise ValueError("missing target tokenizer/template witness")
    if not isinstance(transaction, list) or len(transaction) != 4:
        raise ValueError("exactly four saved native steps required")
    steps = []

    def read(index, path, request):
        row = _object(transaction[index], "path request response", "saved native step")
        raw = row["response"]
        if (row["path"] != path or canonical_input(row["request"]) != canonical_input(request)
                or not isinstance(raw, bytes) or len(raw) > MAX_RAW_BYTES):
            raise ValueError("saved native request or response bound mismatch")
        value = _strict_json(raw)
        if not isinstance(value, dict):
            raise ValueError("native response must be an object")
        steps.append({"path": path, "request_sha256": _digest(request),
                      "response_sha256": hashlib.sha256(raw).hexdigest(),
                      "response_bytes": len(raw)})
        return value

    props = read(0, "/props", None)
    template = props.get("chat_template")
    projection = validate_runtime_chat_template(template, metadata)
    settings = props.get("default_generation_settings")
    if (not isinstance(settings, dict) or type(settings.get("n_ctx")) is not int
            or settings["n_ctx"] != CONTEXT):
        raise ValueError("reported template or context differs from held condition")
    rendered = read(1, "/apply-template", plan["template_request"]).get("prompt")
    _string(rendered, "rendered prompt")
    token_request = {"content": rendered, "add_special": True,
                     "parse_special": True, "with_pieces": False}
    ids = _ids(read(2, "/tokenize", token_request).get("tokens"),
               CONTEXT - MAX_OUTPUT, allow_empty=False)
    response = read(3, "/completion", {**plan["completion_settings"], "prompt": ids})
    effective = response.get("generation_settings")
    validate_generation_settings(effective, plan)
    _number(whole_task_ms, "fixture whole task duration")
    record = {
        "pair_id": plan["pair_id"], "arm": plan["arm"], "status": "completed",
        "reason": None, "rendered_prompt": rendered, "prompt_ids": ids,
        "raw_response": transaction[3]["response"], "whole_task_ms": whole_task_ms,
    }
    reference = next(x["expected"] for x in inputs["references"]["answers"]
                     if x["id"] == plan["fixture_id"])
    _completed(record, reference)
    return {
        "evidence_kind": "synthetic_contract_fixture", "admission": "none",
        "native_qualification": False, "record": record,
        "witness": {
            "plan_sha256": _digest(plan), "tokenizer_sha256": metadata["tokenizer_sha256"],
            "chat_template_sha256": metadata["chat_template_sha256"],
            **({"runtime_chat_template": projection} if projection is not None else {}),
            "rendered_prompt_sha256": hashlib.sha256(rendered.encode("utf-8")).hexdigest(),
            "prompt_ids_sha256": _digest(ids), "echoed_settings_sha256": _digest(effective),
            "steps": steps,
        },
    }
