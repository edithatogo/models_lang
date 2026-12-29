"""Durable ordered-arm ledger for held synthetic supervision and receipt replay.

Single writer in an owned, fresh local directory. No process launch, network
transport, native execution permission, or observed-receipt issuance.
"""
from __future__ import annotations

import base64
import binascii
import copy
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import tempfile
from typing import Callable

from .freeze_paired_decoder_canary import build_plan, canonical_input, _digest
from .paired_decoder_receipt import ARMS, TIMES, COUNTS, _object, validate_and_summarize
from .score_paired_decoder_native import (
    RECORD_KEYS, _strict_json, planned_arms, summarize_evidence,
)

MAX_RAW_BYTES = 1024 * 1024


def _put(path: Path, value: dict) -> None:
    """Publish a complete fsynced file exclusively; retain prior evidence."""
    data = canonical_input(value)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".staging-", delete=False) as handle:
        staging = Path(handle.name)
        try:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        except BaseException:
            staging.unlink(missing_ok=True)
            raise
    try:
        os.link(staging, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        staging.unlink(missing_ok=True)


def _read(path: Path) -> dict:
    value = _strict_json(path.read_bytes())
    if not isinstance(value, dict):
        raise ValueError("ledger record must be an object")
    return value


def _plan(inputs: dict) -> dict:
    return {"evidence_kind": "held_synthetic_supervision_plan",
            "admission": "none", "plan": build_plan(inputs),
            "arms": planned_arms(inputs)}


def initialize(work: Path, inputs: dict, *, contract: LedgerContract | None = None) -> None:
    plan = _plan(inputs) if contract is None else contract.plan(inputs)
    work.mkdir(exist_ok=False)
    _put(work / "schedule.json", plan)
    directory = os.open(work.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def _marker(plan: dict, index: int) -> dict:
    row = plan["arms"][index]
    return {"plan_sha256": _digest(plan), "ordinal": index,
            "pair_id": row["pair_id"], "arm": row["arm"]}


def _paths(work: Path, index: int) -> tuple[Path, Path]:
    return work / f"{index:03d}.start.json", work / f"{index:03d}.result.json"


def _empty(row: dict, started: bool) -> dict:
    return {"pair_id": row["pair_id"], "arm": row["arm"],
            "status": "unknown" if started else "not_attempted",
            "reason": "started_without_terminal_receipt" if started else "no_start_receipt",
            "rendered_prompt": None, "prompt_ids": None, "raw_response": None,
            "whole_task_ms": None}


@dataclass(frozen=True)
class LedgerContract:
    """Trusted condition callbacks; durable ordering and bytes stay shared.

    The plan has the existing ``arms`` inventory. Validation must cover every
    planned row, including non-executable/unsupported slots. Callbacks do not
    select executables and confer no execution or receipt admission.
    """
    plan: Callable[[dict], dict]
    validate: Callable[[dict, list[dict]], object]
    empty: Callable[[dict, bool], dict] = _empty


def _decode(value: dict, marker: dict) -> dict:
    _object(value, "marker record raw_response_base64 raw_response_sha256", "terminal ledger record")
    if value["marker"] != marker:
        raise ValueError("terminal marker differs from frozen arm")
    record = _object(value["record"], RECORD_KEYS.replace(" raw_response", ""),
                     "terminal evidence record")
    encoded = value["raw_response_base64"]
    raw = None
    if encoded is not None:
        if not isinstance(encoded, str) or len(encoded) > 4 * ((MAX_RAW_BYTES + 2) // 3):
            raise ValueError("invalid saved response size")
        try:
            raw = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise ValueError("invalid saved response encoding") from exc
        if len(raw) > MAX_RAW_BYTES:
            raise ValueError("saved response too large")
    if value["raw_response_sha256"] != (hashlib.sha256(raw).hexdigest() if raw is not None else None):
        raise ValueError("saved response digest mismatch")
    if record["status"] in ("not_attempted", "unsupported"):
        raise ValueError("started arm cannot have an unexecuted terminal status")
    return {**record, "raw_response": raw}


def _state(work: Path, inputs: dict, *, contract: LedgerContract | None = None
           ) -> tuple[dict, list[dict], list[str]]:
    plan = _plan(inputs) if contract is None else contract.plan(inputs)
    if _read(work / "schedule.json") != plan:
        raise ValueError("ledger schedule differs from frozen inputs")
    rows, states = [], []
    allowed = {"schedule.json"}
    stopped = False
    for index, arm in enumerate(plan["arms"]):
        start, result = _paths(work, index)
        allowed.update((start.name, result.name))
        started = start.exists()
        finished = result.exists()
        if finished and not started or started and stopped:
            raise ValueError("orphan or out-of-order arm evidence")
        if started and _read(start) != _marker(plan, index):
            raise ValueError("start marker differs from frozen arm")
        empty = _empty if contract is None else contract.empty
        row = _decode(_read(result), _marker(plan, index)) if finished else empty(arm, started)
        rows.append(row)
        states.append("finished" if finished else "started" if started else "unstarted")
        if not finished or row["status"] != "completed":
            stopped = True
    if any(path.name not in allowed and not path.name.startswith(".staging-")
           for path in work.iterdir()):
        raise ValueError("unexpected ledger entry")
    (summarize_evidence if contract is None else contract.validate)(inputs, rows)
    return plan, rows, states


def recover(work: Path, inputs: dict, *, contract: LedgerContract | None = None) -> list[dict]:
    return _state(work, inputs, contract=contract)[1]


def start_arm(work: Path, inputs: dict, index: int, *, contract: LedgerContract | None = None) -> None:
    plan, rows, states = _state(work, inputs, contract=contract)
    if (type(index) is not int or not 0 <= index < len(states)
            or states[index] != "unstarted" or rows[index]["status"] != "not_attempted"
            or any(state != "finished" or row["status"] != "completed"
                   for state, row in zip(states[:index], rows[:index]))):
        raise ValueError("arm cannot be started or replayed")
    if contract is not None:
        # A condition can reject a held slot before its durable start exists.
        contract.empty(plan["arms"][index], True)
    _put(_paths(work, index)[0], _marker(plan, index))


def finish_arm(work: Path, inputs: dict, index: int, record: dict, *,
               contract: LedgerContract | None = None) -> None:
    plan, rows, states = _state(work, inputs, contract=contract)
    if type(index) is not int or not 0 <= index < len(states) or states[index] != "started":
        raise ValueError("arm has no unmatched start receipt")
    _object(record, RECORD_KEYS, "terminal record")
    if record["status"] in ("not_attempted", "unsupported"):
        raise ValueError("started arm cannot be relabelled unexecuted")
    rows[index] = record
    (summarize_evidence if contract is None else contract.validate)(inputs, rows)
    raw = record["raw_response"]
    if raw is not None and len(raw) > MAX_RAW_BYTES:
        raise ValueError("saved response too large")
    _put(_paths(work, index)[1], {
        "marker": _marker(plan, index),
        "record": {key: val for key, val in record.items() if key != "raw_response"},
        "raw_response_base64": base64.b64encode(raw).decode("ascii") if raw is not None else None,
        "raw_response_sha256": hashlib.sha256(raw).hexdigest() if raw is not None else None,
    })


def _portable(row: dict) -> dict:
    return {
        "status": row["status"], "reason": row["reason"],
        "receipt_sha256": _digest(row),
        "output_token_sha256": row["output_token_sha256"],
        "output_tokens": row["output_tokens"], "correct": row["correct"],
        "metrics": {key: row.get(key) for key in TIMES + COUNTS},
    }


def bind_fixture_receipts(work: Path, inputs: dict, headers: list[dict]) -> dict:
    """Derive v1 synthetic receipts from saved evidence, never observed receipts.

    The supplied headers are explicitly fictional identity material. This
    cannot authenticate a device, configuration, licence or executed process.
    """
    plan = build_plan(inputs)
    rows = summarize_evidence(inputs, recover(work, inputs))["observations"]
    manifest = {"evidence_kind": "synthetic_contract_fixture", "admission": "none",
                "frozen_plan_sha256": _digest(plan), "arms": rows}
    if not isinstance(headers, list) or len(headers) != len(plan["conditions"]):
        raise ValueError("one header per frozen condition required")
    receipts = []
    shared_keys = ("target", "hardware", "runtime", "conditions", "baseline", "provenance")
    for header, condition in zip(headers, plan["conditions"]):
        _object(header, "profile schema_version evidence_kind admission data_class task_id "
                "target hardware runtime conditions baseline accelerated provenance", "fixture header")
        if (header["evidence_kind"] != "synthetic_contract_fixture"
                or header["data_class"] != "synthetic" or header["admission"] != "none"
                or header["task_id"] != plan["protocol_id"]):
            raise ValueError("only held synthetic fixture binding is implemented")
        if any(header[key] != headers[0][key] for key in shared_keys):
            raise ValueError("shared fixture identity changed")
        target, accelerated = header["target"], header["accelerated"]
        drafter = accelerated["drafter"]
        if (any(target[key] != plan["target"][key] for key in ("id", "revision", "quantisation"))
                or target["representation"] != "gguf"
                or (accelerated["decoder"], accelerated["verifier"]) !=
                   (condition["method"], condition["verifier"])
                or (drafter["id"], drafter["revision"], drafter["quantisation"]) !=
                   (condition["drafter_id"], condition["drafter_revision"], condition["drafter_quantisation"])
                or any(header["conditions"][key] != plan[key] for key in
                       ("mode", "context_tokens", "max_output_tokens", "batch_size"))):
            raise ValueError("fixture header differs from frozen condition")
        _object(header["provenance"], "source_revision rights_review_sha256 collector_version evaluated_at",
                "fixture provenance")
        receipt = copy.deepcopy(header)
        receipt["provenance"].update(
            protocol_sha256=plan["input_sha256"]["protocol"],
            fixture_manifest_sha256=_digest({k: plan["input_sha256"][k]
                                            for k in ("fixtures", "references")}),
            evidence_manifest_sha256=_digest(manifest))
        receipt["schedule"] = copy.deepcopy(condition["schedule"])
        selected = {(row["pair_id"], row["arm"]): row for row in rows
                    if row["method"] == condition["method"]}
        receipt["observations"] = [
            {"pair_id": pair["pair_id"], **{arm: _portable(selected[pair["pair_id"], arm])
                                            for arm in ARMS}}
            for pair in condition["schedule"]
        ]
        validate_and_summarize(receipt)
        receipts.append(receipt)
    return {"admission": "none", "evidence_manifest": manifest, "receipts": receipts}
