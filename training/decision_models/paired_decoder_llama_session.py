"""Held local llama.cpp launch preparation and bounded transaction collection.

No live entrypoint or model-launch authorization. Launch preparation verifies
local bytes and returns an inert descriptor; the HTTP collector is exercised
only against an owned inert loopback fixture. Actual native use must be bound
to the reviewed, separately admitted owned-process supervisor and evidence.
"""
from __future__ import annotations

import hashlib
import http.client
import math
import os
from pathlib import Path
import time

from . import paired_decoder_llama_adapter as adapter
from .freeze_paired_decoder_canary import canonical_input, _digest
from .paired_decoder_ledger import MAX_RAW_BYTES
from .paired_decoder_receipt import _string
from .score_paired_decoder_native import CONTEXT, MAX_OUTPUT, _ids, _strict_json


def _directory(path: Path) -> Path:
    path = path.resolve(strict=True)
    if not path.is_dir():
        raise ValueError("expected existing local directory")
    return path


def _file(root: Path, name: str) -> Path:
    path = root / name
    if path.parent != root or path.is_symlink() or not path.is_file():
        raise ValueError("expected direct regular local asset")
    return path


def prepare_launch(inputs: dict, ordinal: int, runtime: Path,
                   assets: Path, home: Path) -> dict:
    """Prepare only the exact frozen local command; never launch a process.

    Archive attestation, dynamic-library identity, reader provenance, actual
    device and four-CPU affinity are independent prerequisites. Recheck the
    files at the eventual admitted launch; this is a point-in-time witness.
    """
    return prepare_validated_arm_launch(adapter.arm_plan(inputs, ordinal), runtime, assets, home)


def prepare_validated_arm_launch(plan: dict, runtime: Path, assets: Path, home: Path) -> dict:
    """Prepare inert local bytes for a caller-validated frozen arm contract.

    The condition-specific caller owns plan validation and execution admission.
    This helper performs the same file/argument preparation as the greedy path;
    accepting a plan here never grants permission to launch its executable.
    """
    runtime, assets, home = map(_directory, (runtime, assets, home))
    binary = _file(runtime, "llama-server")
    if not os.access(binary, os.X_OK):
        raise ValueError("verified binary is not executable")
    executable = adapter.verify_file(binary, binary.stat().st_size, plan["binary_sha256"])
    paths = {}
    witnesses = {}
    for role in ("target", "drafter"):
        identity = plan[role]
        if identity is None:
            continue
        path = _file(assets, identity["path"])
        witnesses[role] = {
            **identity, **adapter.verify_file(path, identity["size_bytes"], identity["sha256"]),
            "local_path": str(path),
        }
        paths[role] = str(path)
    argv = [str(binary), *plan["common_args"], "--model", paths["target"], *plan["draft_args"]]
    if "drafter" in paths:
        argv += ["--model-draft", paths["drafter"]]
    return {
        "evidence_kind": "prospective_native_launch", "admission": "none",
        "execution_enabled": False, "arm_plan_sha256": _digest(plan),
        "runtime_revision": plan["runtime_revision"],
        "executable": {**executable, "local_path": str(binary)},
        "assets": witnesses, "argv": argv,
        "environment": {"PATH": "/usr/bin:/bin", "HOME": str(home),
                        "LD_LIBRARY_PATH": str(runtime)},
        "requires_separate_admission": True,
    }


def _remaining(deadline: float) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("local transaction deadline exhausted")
    return remaining


def _read_local(port: int, path: str, request: dict | None, deadline: float) -> bytes:
    # No proxy, redirect handler, arbitrary host, credentials or retry.
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=_remaining(deadline))
    try:
        body = None if request is None else canonical_input(request)
        if body is not None and len(body) > MAX_RAW_BYTES:
            raise ValueError("local request exceeds bound")
        connection.request("GET" if request is None else "POST", path, body=body,
                           headers={"Accept": "application/json",
                                    "Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError("local native HTTP response is not successful")
        raw = response.read(MAX_RAW_BYTES + 1)
        if len(raw) > MAX_RAW_BYTES:
            raise ValueError("local native response exceeds bound")
        return raw
    finally:
        connection.close()


def collect_transaction(inputs: dict, ordinal: int, metadata: dict, *,
                        port: int, deadline: float, retained: list,
                        prior_prompt: dict | None = None) -> dict:
    """Collect the four fixed API steps and reuse the existing replay validator.

    The caller owns the loopback service. Retain each bounded successful HTTP
    body before decoding, including a response that later fails validation.
    A supplied prior prompt witness must match before completion is requested.
    Socket timeouts and monotonic checks are not a hard whole-process deadline;
    eventual native collection must run in the separately reviewed supervisor.
    The return value remains a synthetic fixture record, never an observed
    model receipt. No server or model is launched here.
    """
    plan = adapter.arm_plan(inputs, ordinal)
    return collect_validated_arm_transaction(
        plan, metadata, port=port, deadline=deadline, retained=retained,
        prior_prompt=prior_prompt,
        replay=lambda journal, duration: adapter.replay_fixture_arm(
            inputs, ordinal, metadata, journal, duration))


def collect_validated_arm_transaction(plan: dict, metadata: dict, *, port: int,
                                      deadline: float, retained: list, replay,
                                      prior_prompt: dict | None = None, validate_properties=None) -> dict:
    """Reuse fixed transport and pre-completion checks for a validated arm.

    ``replay`` is a trusted local condition validator, never input-selected
    code. It must bind the supplied journal and return the existing arm record.
    Owned-process supervision and source admission remain caller obligations.
    """
    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError("invalid owned loopback port")
    if type(deadline) not in (int, float) or not math.isfinite(deadline):
        raise ValueError("invalid local transaction deadline")
    if deadline - time.monotonic() > 90:
        raise ValueError("local transaction exceeds task budget")
    if not isinstance(retained, list) or retained:
        raise ValueError("fresh transaction journal required")
    if (not isinstance(metadata, dict) or not metadata.get("fields")
            or metadata.get("tokenizer_sha256") != _digest(metadata["fields"])
            or not metadata.get("chat_template_sha256")):
        raise ValueError("missing target tokenizer/template witness")

    def read(path, request):
        raw = _read_local(port, path, request, deadline)
        retained.append({"path": path, "request": request, "response": raw})
        _remaining(deadline)
        value = _strict_json(raw)
        if not isinstance(value, dict):
            raise ValueError("local native response must be an object")
        return value

    # The props/template/context check must precede any completion request;
    # replay repeats it to validate retained evidence independently.
    props = read("/props", None)
    template = props.get("chat_template")
    adapter.validate_runtime_chat_template(template, metadata)
    settings = props.get("default_generation_settings")
    if (not isinstance(settings, dict) or type(settings.get("n_ctx")) is not int
            or settings["n_ctx"] != CONTEXT):
        raise ValueError("reported template or context differs from held condition")
    if validate_properties is not None:
        validate_properties(props)
    started = time.monotonic()
    rendered = read("/apply-template", plan["template_request"]).get("prompt")
    _string(rendered, "rendered prompt")
    ids = _ids(read("/tokenize", {"content": rendered, "add_special": True,
                                 "parse_special": True, "with_pieces": False}).get("tokens"),
               CONTEXT - MAX_OUTPUT, allow_empty=False)
    witness = {"rendered_prompt_sha256": hashlib.sha256(rendered.encode("utf-8")).hexdigest(),
               "prompt_ids_sha256": _digest(ids)}
    if prior_prompt is not None and prior_prompt != witness:
        raise ValueError("prompt witness differs from earlier frozen arm")
    read("/completion", {**plan["completion_settings"], "prompt": ids})
    result = replay(retained, (time.monotonic() - started) * 1000)
    if (result["record"]["pair_id"], result["record"]["arm"]) != (plan["pair_id"], plan["arm"]):
        raise ValueError("validated transaction differs from its requested arm")
    # Include strict local validation in the measured fixture transaction time.
    result["record"]["whole_task_ms"] = (time.monotonic() - started) * 1000
    _remaining(deadline)
    return result
