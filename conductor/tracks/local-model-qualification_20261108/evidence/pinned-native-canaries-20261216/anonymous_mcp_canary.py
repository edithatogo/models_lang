"""One-call operator for the public, anonymous, free ZeroGPU MCP route.

No credentials, cookies, account tokens, automatic retries or paid fallback.
The experiment ledger is outside the Space and survives a Space restart.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import urllib.error
import urllib.request


ROOT = Path(__file__).resolve().parent
HEADERS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
           "MCP-Protocol-Version": "2025-03-26"}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".new")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


def decode_rpc(body, request_id):
    messages = []
    for line in body.splitlines():
        if line.startswith("data:"):
            messages.append(json.loads(line[5:].strip()))
    if not messages:
        messages.append(json.loads(body))
    matching = [message for message in messages if message.get("id") == request_id]
    if len(matching) != 1:
        raise ValueError("Expected exactly one matching MCP result; outcome uncertain")
    message = matching[0]
    if "error" in message:
        raise ValueError("MCP error: " + json.dumps(message["error"]))
    return message["result"]


def rpc(url, method, params, evidence_path):
    request = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    record = {"transport": "anonymous_public_mcp", "credentials_sent": False,
              "url": url, "headers": HEADERS, "request": request, "started_at_utc": now()}
    save(evidence_path, record)
    started = time.perf_counter()
    try:
        wire = urllib.request.Request(url, data=json.dumps(request).encode(), headers=HEADERS, method="POST")
        with urllib.request.urlopen(wire, timeout=75) as response:
            raw = response.read(262145)
            if len(raw) > 262144:
                raise ValueError("MCP evidence exceeded bounded response size")
            record.update(http_status=response.status, response_content_type=response.headers.get("Content-Type"),
                          response_body_text=raw.decode("utf-8"))
        result = decode_rpc(record["response_body_text"], 1)
        record["parsed_result"] = result
    except urllib.error.HTTPError as exc:
        record.update(http_status=exc.code, response_body_text=exc.read(262144).decode("utf-8", "replace"),
                      transport_error={"type": type(exc).__name__, "message": str(exc)})
        raise
    except Exception as exc:
        record["transport_error"] = {"type": type(exc).__name__, "message": str(exc)}
        raise
    finally:
        record.update(ended_at_utc=now(), round_trip_ms=(time.perf_counter() - started) * 1000)
        save(evidence_path, record)
    if result.get("isError"):
        raise ValueError("MCP tool error: " + json.dumps(result.get("content")))
    return result


def evidence(url, tool, section, path):
    result = rpc(url, "tools/call", {"name": tool, "arguments": {"section": section}}, path)
    parts = [part["text"] for part in result["content"] if part.get("type") == "text"]
    if len(parts) != 1:
        raise ValueError("Expected one JSON evidence text block")
    return json.loads(parts[0])


def execute(model, call_id):
    route = json.loads((ROOT / "research/operator-routes.json").read_text())[model]
    model_dir = ROOT / model
    output_dir = ROOT / "evidence" / model
    spec = json.loads((model_dir / "candidate.json").read_text())
    protocol = json.loads((model_dir / "protocol.json").read_text())
    expected = json.loads((output_dir / "preflight-status.json").read_text())
    ledger_path = ROOT / "research/external-attempt-ledger.json"
    ledger = json.loads(ledger_path.read_text())
    if ledger.get("halted"):
        raise ValueError("Experiment halted after an error or uncertain response")
    attempts = [row for row in ledger["attempts"] if row["model_id"] == spec["model_id"]]
    schedule = [row["call_id"] for row in protocol["call_schedule"]]
    if len(attempts) >= 4 or call_id != schedule[len(attempts)]:
        raise ValueError("External four-call budget or frozen order would be exceeded")
    url = route["mcp_url"]
    rpc(url, "initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
        "clientInfo": {"name": "pinned-native-synthetic-canary", "version": "1"}},
        output_dir / (call_id + "-initialize.json"))
    status = evidence(url, route["evidence_tool"], "status", output_dir / (call_id + "-preflight.json"))
    for key in ["boot_id", "checkpoint_revision", "protocol_sha256", "sources_lock_sha256", "assets_sha256", "environment_sha256"]:
        if status.get(key) != expected[key]:
            raise ValueError("Container or frozen evidence changed: " + key)
    if status["status"] != "ready" or status["observed_space_source_revision"] != route["source_revision"]:
        raise ValueError("Frozen deployment is not ready")
    calls = evidence(url, route["evidence_tool"], "receipts", output_dir / (call_id + "-prior-receipts.json"))
    if [row["call_id"] for row in calls] != [row["call_id"] for row in attempts]:
        raise ValueError("Server and external journal differ; stop and reconcile")
    row = {"model_id": spec["model_id"], "checkpoint_revision": spec["revision"],
           "call_id": call_id, "boot_id": status["boot_id"], "dispatched_at_utc": now(),
           "operator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "transport": "anonymous_public_mcp", "credentials_sent": False, "outcome": "uncertain"}
    ledger["attempts"].append(row)
    save(ledger_path, ledger)  # Consume the slot before sending the GPU request.
    try:
        result = rpc(url, "tools/call", {"name": route["canary_tool"], "arguments": {"call_id": call_id}},
                     output_dir / (call_id + "-raw.json"))
        parts = [part["text"] for part in result["content"] if part.get("type") == "text"]
        if len(parts) != 1:
            raise ValueError("Expected one native receipt text block")
        receipt = json.loads(parts[0])
        save(output_dir / (call_id + "-receipt.json"), receipt)
        if receipt.get("boot_id") != status["boot_id"] or receipt.get("call_id") != call_id:
            raise ValueError("Receipt boot or call identity mismatch")
        if receipt.get("status") != "response":
            raise ValueError("Native call returned an error: " + json.dumps(receipt.get("error")))
        row.update(outcome="response", ended_at_utc=now())
    except Exception as exc:
        row.update(outcome="error_or_uncertain", ended_at_utc=now(), error=type(exc).__name__ + ": " + str(exc))
        ledger["halted"] = True
        save(ledger_path, ledger)
        raise
    save(ledger_path, ledger)
    print(json.dumps({"model": model, "call_id": call_id, "status": receipt["status"],
                      "hardware": receipt["hardware"], "native_latency_ms": receipt["native_latency_ms"],
                      "response": receipt["response"]}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=["elephant", "nemotron", "mammoth"])
    parser.add_argument("call_id", choices=["call-01", "call-02", "call-03", "call-04"])
    args = parser.parse_args()
    execute(args.model, args.call_id)
