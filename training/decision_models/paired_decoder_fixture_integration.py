"""Compose the held fixture adapter, process supervisor and portable receipts.

The only invoker is a trusted inert fixture callback. No native launcher,
HTTP client, model loading, observed model receipt or execution admission.
"""
from __future__ import annotations

import base64
import hashlib
from pathlib import Path

from . import paired_decoder_ledger as ledger
from . import paired_decoder_llama_adapter as adapter
from . import paired_decoder_supervisor as supervisor
from .freeze_paired_decoder_canary import _digest
from .paired_decoder_receipt import _object, validate_and_summarize


def _transaction_path(work: Path, index: int) -> Path:
    return work.parent / f"{work.name}-{index:03d}.transaction.json"


def supervise_transaction_fixture(
    work: Path, inputs: dict, index: int, metadata: dict, *, spawn, ready,
    read_transaction, budget_end: float, sample=supervisor.sample_resources,
    limits: supervisor.Limits = supervisor.Limits(),
) -> dict:
    """Connect existing inert child supervision to saved-response validation.

    read_transaction returns the fictional ordered transcript and duration.
    The process measurements are separate from the fictional task metrics.
    """
    path = _transaction_path(work, index)
    if path.exists():
        raise ValueError("transaction evidence already exists")

    def read_record():
        transaction, duration = read_transaction()
        replay = adapter.replay_fixture_arm(inputs, index, metadata, transaction, duration)
        encoded = [
            {**step, "response": base64.b64encode(step["response"]).decode("ascii")}
            for step in transaction
        ]
        ledger._put(path, {
            "evidence_kind": "synthetic_contract_fixture", "admission": "none",
            "metadata": metadata, "transaction": encoded,
            "fictional_whole_task_ms": duration, "witness": replay["witness"],
        })
        return replay["record"]

    return supervisor.supervise_fixture_arm(
        work, inputs, index, spawn=spawn, ready=ready, read_record=read_record,
        budget_end=budget_end, sample=sample, limits=limits,
    )


def _verify_transaction(path: Path, inputs: dict, index: int) -> dict:
    saved = _object(ledger._read(path),
                    "evidence_kind admission metadata transaction fictional_whole_task_ms witness",
                    "integrated transaction")
    if saved["evidence_kind"] != "synthetic_contract_fixture" or saved["admission"] != "none":
        raise ValueError("not a held fixture transaction")
    steps = saved["transaction"]
    if not isinstance(steps, list) or len(steps) != 4:
        raise ValueError("invalid saved transaction length")
    decoded = []
    for step in steps:
        _object(step, "path request response", "encoded fixture step")
        encoded = step["response"]
        if not isinstance(encoded, str) or len(encoded) > 4 * ((ledger.MAX_RAW_BYTES + 2) // 3):
            raise ValueError("encoded response exceeds bound")
        decoded.append({**step, "response": base64.b64decode(encoded, validate=True)})
    replay = adapter.replay_fixture_arm(inputs, index, saved["metadata"], decoded,
                                        saved["fictional_whole_task_ms"])
    if saved["witness"] != replay["witness"]:
        raise ValueError("saved adapter witness differs from derived evidence")
    return replay["record"]


def bind_integrated_fixture_receipts(work: Path, inputs: dict, headers: list[dict]) -> dict:
    """Bind local process/transaction evidence to existing synthetic receipts.

    The original portable schema and complete denominator are unchanged.
    Each completed arm must replay to the ledger record and have confirmed
    cleanup. Interrupted arms stay unknown, regardless of a partial sidecar.
    """
    plan, records, _ = ledger._state(work, inputs)
    bundle = ledger.bind_fixture_receipts(work, inputs, headers)
    linked = []
    for index, record in enumerate(records):
        supervision = supervisor._sidecar(work, index)
        transaction = _transaction_path(work, index)
        status = record["status"]
        if status == "not_attempted":
            if supervision.exists() or transaction.exists():
                raise ValueError("unstarted arm has integration evidence")
            continue
        if status == "completed" and not (supervision.exists() and transaction.exists()):
            raise ValueError("completed fixture lacks process or transaction evidence")
        item = {"ordinal": index, "pair_id": record["pair_id"], "arm": record["arm"],
                "ledger_status": status, "supervision_sha256": None, "transaction_sha256": None}
        if supervision.exists():
            report = ledger._read(supervision)
            if (report.get("evidence_kind") != "held_fixture_process_supervision"
                    or report.get("admission") != "none"
                    or report.get("marker") != ledger._marker(plan, index)
                    or (status != "unknown" and report.get("status") != status)
                    or (status == "completed" and report.get("cleanup_confirmed") is not True)):
                raise ValueError("invalid fixture supervision binding")
            item["supervision_sha256"] = hashlib.sha256(supervision.read_bytes()).hexdigest()
        if transaction.exists():
            replayed = _verify_transaction(transaction, inputs, index)
            if status == "completed" and replayed != record:
                raise ValueError("replayed transaction differs from terminal ledger")
            item["transaction_sha256"] = hashlib.sha256(transaction.read_bytes()).hexdigest()
        linked.append(item)
    manifest = bundle["evidence_manifest"]
    manifest["integrated_fixture_evidence"] = linked
    for receipt in bundle["receipts"]:
        receipt["provenance"]["evidence_manifest_sha256"] = _digest(manifest)
        validate_and_summarize(receipt)
    return bundle
