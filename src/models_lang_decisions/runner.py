"""Record a bounded native trial. Default mode is offline preflight."""
from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import os
import re
import time
import urllib.request
from collections.abc import Callable, Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import cast
from urllib.parse import urlsplit

from . import __version__
from .cpu_admission import validate_cpu_ready
from .liquid_admission import (
    CONDITION as LIQUID_CONDITION, ENDPOINT as LIQUID_ENDPOINT, D03_CONDITION,
    validate_liquid_cpu_ready, validate_liquid_d03_cpu_ready,
)
from .contract import (
    IDENTITY_FIELDS, OPTIONAL_IDENTITY_FIELDS, MAX_RESPONSE_BYTES, ContractError, as_object,
    decode_object, normalize_response, request_bytes, require,
    validate_bundle, validate_run,
)

Invoke = Callable[[Mapping[str, object]], dict[str, object]]


def validate_admission(
    bundle: Mapping[str, object], admission: Mapping[str, object],
) -> dict[str, object]:
    """Bind reviewed evidence declarations; this does not verify their substance."""
    result = dict(admission)
    if (type(result.get("schema_version")) is int and result["schema_version"] == 3
            and result.get("execution_condition") == LIQUID_CONDITION):
        return validate_liquid_cpu_ready(bundle, result)
    if (type(result.get("schema_version")) is int and result["schema_version"] == 3
            and result.get("execution_condition") == D03_CONDITION):
        return validate_liquid_d03_cpu_ready(bundle, result)
    # Other response/alias profiles remain preflight/replay only. They must
    # not inherit a legacy CUDA or Nemotron live admission.
    require(not any(key in bundle for key in OPTIONAL_IDENTITY_FIELDS),
            "response_profile_not_admitted")
    if type(result.get("schema_version")) is int and result["schema_version"] == 2:
        return validate_cpu_ready(bundle, result)
    require(type(result.get("schema_version")) is int and result["schema_version"] == 1, "admission_schema")
    require(result.get("purpose") == "synthetic_native_canary", "admission_purpose")
    require(bundle.get("data_class") == "synthetic", "synthetic_only")
    for key in IDENTITY_FIELDS:
        require(result.get(key) == bundle[key], "admission_identity")
    for key in ("asset_manifest_sha256", "runtime_review_sha256"):
        value = result.get(key)
        require(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value), key)
    require(result.get("licence_disposition") == "synthetic_research_permitted", "licence_disposition")
    hardware = as_object(result.get("hardware"), "hardware_required")
    require(hardware.get("cuda_available") is True, "cuda_unavailable")
    memory = hardware.get("gpu_memory_bytes")
    require(type(memory) is int and memory > 0, "gpu_memory_required")
    require(result.get("runtime_ready") is True, "runtime_not_ready")
    return result


def run_bundle(
    bundle: Mapping[str, object],
    invoke: Invoke | None = None,
    *,
    execution_mode: str = "preflight",
    runtime: Mapping[str, object] | None = None,
    admission: Mapping[str, object] | None = None,
    provenance: Mapping[str, object] | None = None,
    max_elapsed_seconds: float = 300,
) -> dict[str, object]:
    frozen = validate_bundle(bundle)
    require(execution_mode in ("preflight", "replay", "live"), "execution_mode")
    require(0 < max_elapsed_seconds <= 3600, "elapsed_budget")
    if execution_mode != "preflight":
        require(invoke is not None, "invoker_required")
    if execution_mode == "live":
        admitted = validate_admission(frozen, admission or {})
        if admitted.get("schema_version") == 3:
            require(max_elapsed_seconds <= 480, "liquid_elapsed_budget")
    records: list[object] = []
    attempted = 0
    valid = 0
    live_halted = False
    started = time.monotonic()
    for row in cast(list[object], frozen["requests"]):
        entry = as_object(row)
        record: dict[str, object] = {
            "case_id": entry["case_id"],
            "request_sha256": entry["request_sha256"],
            "status": "error", "response": None, "raw_response": None,
            "error": "preflight_only", "latency_ms": None, "normalized": None,
        }
        if execution_mode == "preflight":
            records.append(record)
            continue
        if live_halted:
            record["error"] = "not_attempted_after_live_error"
            records.append(record)
            continue
        if time.monotonic() - started >= max_elapsed_seconds:
            record["error"] = "elapsed_budget_exhausted"
            records.append(record)
            continue
        call_started = time.monotonic()
        try:
            attempted += 1
            raw = cast(Invoke, invoke)(as_object(entry["request"]))
            # Only retain a raw object if it is bounded, valid JSON.
            require(len(request_bytes(raw)) <= MAX_RESPONSE_BYTES, "response_too_large")
            record["raw_response"] = raw
            normalized = normalize_response(
                as_object(entry["request"]), raw,
                score_semantics=cast(str, frozen.get("score_semantics", "expectation")),
            )
            record.update(status="response", response=raw, normalized=normalized, error=None)
            valid += 1
        except ContractError as error:
            record["error"] = str(error)
        except (OSError, TimeoutError):
            record["error"] = "transport_unavailable"
        except (ValueError, TypeError, RuntimeError):
            record["error"] = "response_invalid"
        if execution_mode == "live":
            record["latency_ms"] = (time.monotonic() - call_started) * 1000
            # A failed call may have executed remotely or exhausted free quota.
            # Preserve later planned rows without dispatching more work.
            live_halted = record["status"] != "response"
        records.append(record)
    source = dict(provenance or {})
    source.update(
        recorded_at=datetime.now(timezone.utc).isoformat(),
        recorder_version=__version__,
    )
    result: dict[str, object] = {
        "schema_version": frozen["schema_version"], "evidence_kind": "native_decision_run",
        **{key: frozen[key] for key in IDENTITY_FIELDS},
        **{key: frozen[key] for key in OPTIONAL_IDENTITY_FIELDS if key in frozen},
        "execution_mode": execution_mode,
        "inference_executed": execution_mode == "live" and valid > 0,
        "qualification_status": "unqualified",
        "runtime": dict(runtime or {}), "provenance": source,
        "admission": dict(admission or {}),
        "attempted_requests": attempted, "valid_responses": valid,
        "records": records,
    }
    return validate_run(frozen, result)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self, req: urllib.request.Request, fp: object, code: int,
        msg: str, headers: object, newurl: str,
    ) -> None:
        raise ContractError("redirect_rejected")


def local_transport(endpoint: str, timeout_seconds: float = 60) -> Invoke:
    """An explicit loopback-only native endpoint; no proxies, auth or retries."""
    try:
        parsed = urlsplit(endpoint)
        address = ipaddress.ip_address(parsed.hostname or "")
        port = parsed.port
    except ValueError:
        raise ContractError("loopback_endpoint_required") from None
    require(
        parsed.scheme == "http" and address.is_loopback
        and port is not None and 1024 <= port <= 65535
        and parsed.path == "/v1/systemone"
        and parsed.username is None and parsed.password is None
        and not parsed.query and not parsed.fragment,
        "loopback_endpoint_required",
    )
    require(0 < timeout_seconds <= 120, "timeout_budget")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())

    def invoke(request: Mapping[str, object]) -> dict[str, object]:
        message = urllib.request.Request(
            endpoint, data=request_bytes(request),
            headers={"Content-Type": "application/json"}, method="POST",
        )
        with opener.open(message, timeout=timeout_seconds) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
        return decode_object(raw)

    return invoke


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=("preflight", "replay", "live"), default="preflight")
    parser.add_argument("--responses", type=Path)
    parser.add_argument("--endpoint")
    parser.add_argument("--admission", type=Path)
    parser.add_argument("--timeout-seconds", type=float, default=60)
    parser.add_argument("--max-elapsed-seconds", type=float, default=300)
    args = parser.parse_args(argv)
    try:
        raw_bundle = args.bundle.read_bytes()
        bundle = validate_bundle(decode_object(raw_bundle, maximum_bytes=16 * 1048576))
        invoke: Invoke | None = None
        admission: dict[str, object] = {}
        if args.mode == "replay":
            require(args.responses is not None, "responses_required")
            responses = decode_object(args.responses.read_bytes(), maximum_bytes=16 * 1048576)
            ids = iter(as_object(row)["case_id"] for row in cast(list[object], bundle["requests"]))

            def replay(_: Mapping[str, object]) -> dict[str, object]:
                case_id = cast(str, next(ids))
                require(case_id in responses, "missing_response")
                return as_object(responses[case_id], "response_object")

            invoke = replay
        elif args.mode == "live":
            require(args.endpoint is not None and args.admission is not None, "live_configuration_required")
            admission = decode_object(args.admission.read_bytes())
            validate_admission(bundle, admission)
            if admission.get("schema_version") == 3:
                require(args.max_elapsed_seconds <= 480, "liquid_elapsed_budget")
                require(args.timeout_seconds <= 60, "liquid_request_timeout_budget")
                require(args.endpoint == LIQUID_ENDPOINT, "liquid_endpoint_binding")
            invoke = local_transport(args.endpoint, args.timeout_seconds)
        runtime = as_object(admission.get("runtime", {}))
        require(0 < args.max_elapsed_seconds <= 3600, "elapsed_budget")
        bundle_digest = hashlib.sha256(raw_bundle).hexdigest()
        # Retain an incomplete marker after an interruption. Reusing its path
        # must not repeat a call whose remote outcome is unknown.
        with args.output.open("x", encoding="utf-8") as handle:
            reservation = {
                "schema_version": bundle["schema_version"],
                "evidence_kind": "native_decision_run_reservation",
                "status": "incomplete", "qualification_status": "unqualified",
                "execution_mode": args.mode, "bundle_sha256": bundle_digest,
                **{key: bundle[key] for key in IDENTITY_FIELDS},
                **{key: bundle[key] for key in OPTIONAL_IDENTITY_FIELDS if key in bundle},
                "reserved_at": datetime.now(timezone.utc).isoformat(),
            }
            json.dump(reservation, handle, ensure_ascii=False, indent=2, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
            run = run_bundle(
                bundle, invoke, execution_mode=args.mode, admission=admission,
                runtime=runtime, provenance={"bundle_sha256": bundle_digest},
                max_elapsed_seconds=args.max_elapsed_seconds,
            )
            completed = json.dumps(run, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
            handle.seek(0)
            handle.write(completed)
            handle.truncate()
            handle.flush()
            os.fsync(handle.fileno())
        return 0 if args.mode == "preflight" or run["valid_responses"] == len(cast(list[object], bundle["requests"])) else 1
    except (ContractError, OSError) as error:
        reason = str(error) if isinstance(error, ContractError) else "file_io_error"
        parser.exit(2, reason + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
