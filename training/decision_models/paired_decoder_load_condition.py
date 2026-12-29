"""Source-bound manual public-CPU load readiness; no inference or admission.

The offline plan and three fixed load profiles reuse the existing controller.
Acquisition uses the previously observed runtime, reader and wheel identities.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time

from . import paired_decoder_llama_adapter as adapter
from . import paired_decoder_llama_session as session
from . import paired_decoder_load_only as load
from . import paired_decoder_supervisor as supervisor
from .device_inventory import collect_inventory
from .freeze_paired_decoder_canary import _digest, read_inputs
from .liquid_cpu_canary import acquire_asset, checkpoint
from .runner_policy import verify_github_context
from .score_paired_decoder_native import _strict_json

ROOT = Path(__file__).resolve().parents[2]
CONDITION_FILE = Path(__file__).with_suffix(".json")
CONDITION_SHA256 = "71dc9978ba80e33bb6b320540fd43f38998fc1c1abed96652c860e3a112ab087"
METHODS = ("standard", "dflash2", "dspark")
STATUSES = {"completed", "failed", "timed_out", "cancelled", "unsupported", "not_attempted", "unknown"}


def read_condition(path: Path = CONDITION_FILE) -> dict:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CONDITION_SHA256:
        raise ValueError("load-only condition differs from reviewed source")
    value = _strict_json(raw)
    if (value["methods"] != list(METHODS)
            or value["runtime"]["revision"] != adapter.RUNTIME_REVISION
            or value["runtime"]["server_sha256"] != adapter.BINARY_SHA256):
        raise ValueError("load-only source identities differ")
    return value


def plan() -> dict:
    condition = read_condition()
    inputs = read_inputs()
    return {
        "evidence_kind": "paired_decoder_load_only_plan",
        "condition_id": condition["condition_id"], "condition_sha256": CONDITION_SHA256,
        "execution_enabled": load.NATIVE_LOAD_ONLY_ENABLED,
        "planned_load_conditions": list(METHODS), "planned_condition_count": 3,
        "launch_ordinals": load.load_ordinals(inputs),
        "frozen_paired_plan_sha256": _digest(adapter.build_plan(inputs)),
        "original_paired_inference_enabled": False,
        "assets": {key: adapter._asset(key) for key in adapter.ASSETS},
        "bounds": condition["bounds"], "inference_attempts": 0,
        "native_qualification": False, "admission": "none",
    }


def _remaining(end: float, maximum: float) -> float:
    remaining = min(maximum, end - time.monotonic())
    if remaining <= 0:
        raise TimeoutError("load-only overall preparation budget exhausted")
    return remaining


def _command(argv: list[str], log: Path, end: float, maximum: float, *, env=None) -> None:
    with log.open("xb") as stream:
        subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT,
                       check=True, timeout=_remaining(end, maximum), env=env, cwd=ROOT)


def github_context(event: dict, environment: dict, source: str) -> dict:
    context = verify_github_context(event, environment)
    required = {
        "GITHUB_REPOSITORY": "edithatogo/models_lang", "GITHUB_REPOSITORY_ID": "1255096671",
        "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/heads/main",
        "GITHUB_RUN_ATTEMPT": "1", "RUNNER_OS": "Linux", "RUNNER_ARCH": "X64",
    }
    repository = event.get("repository", {})
    if (any(environment.get(key) != value for key, value in required.items())
            or repository.get("id") != 1255096671 or repository.get("fork") is not False
            or repository.get("archived") is not False or repository.get("default_branch") != "main"
            or not (event.get("inputs", {}).get("execute_load_only") is True
                    or event.get("inputs", {}).get("execute_load_only") == "true")
            or re.fullmatch(r"[0-9a-f]{40}", source) is None
            or environment.get("GITHUB_SHA") != source):
        raise ValueError("received main first-attempt explicit load-only dispatch required")
    return {**context, "scope": "native_load_only_no_inference", "checked_out_source_sha": source,
            "run_id": environment["GITHUB_RUN_ID"], "run_attempt": 1}


def capacity(path: Path, inventory: dict) -> dict:
    _, available = supervisor.sample_resources(None)
    architecture = inventory["cpu"]["architecture"]["value"]
    affinity = inventory["cpu"]["affinity_count"]["value"]
    disk = shutil.disk_usage(path)
    report = {
        "architecture": architecture, "affinity_count": affinity,
        "effective_available_memory_bytes": available, "working_disk_free_bytes": disk.free,
        "energy_joules": None, "temperature_celsius": None,
        "measurement": "existing Linux host/cgroup capacity and process-tree RSS sampler",
    }
    report["passed"] = (architecture == "x86_64" and type(affinity) is int and affinity == 4
                        and type(available) is int and available >= 12 * supervisor.GIB
                        and disk.free >= 4 * supervisor.GIB)
    return report


def reader_wheels(condition: dict) -> list[dict]:
    reader = condition["reader"]
    raw = (ROOT / reader["wheel_lock_path"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != reader["wheel_lock_sha256"]:
        raise ValueError("received reader wheel lock differs")
    rows = [row for row in _strict_json(raw)["wheels"] if row["name"] in reader["versions"]]
    if ({row["name"]: row["version"] for row in rows} != reader["versions"] or len(rows) != 2):
        raise ValueError("reader requires the two previously observed wheels")
    return rows


def _reader_source(source: Path, condition: dict, end: float) -> list[dict]:
    observed = []
    for row in condition["reader"]["files"]:
        destination = source / row["path"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        seconds = _remaining(end, 25)
        subprocess.run([
            "curl", "--fail", "--silent", "--show-error", "--proto", "=https", "--retry", "0",
            "--connect-timeout", "20", "--max-time", str(seconds), "--max-filesize", str(row["bytes"]),
            "https://raw.githubusercontent.com/ggml-org/llama.cpp/" + adapter.RUNTIME_REVISION + "/" + row["path"],
            "--output", str(destination),
        ], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=seconds, check=True)
        raw = destination.read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        if len(raw) != row["bytes"] or blob != row["git_blob"]:
            raise ValueError("pinned reader source differs: " + row["path"])
        observed.append({**row, "sha256": hashlib.sha256(raw).hexdigest()})
    return observed


def metadata(source: Path, assets: Path, role: str, output: Path) -> None:
    """Read verified metadata in the isolated pinned reader environment."""
    import gguf
    import numpy
    import yaml

    condition = read_condition()
    if (list(sys.version_info[:2]) != condition["reader"]["python_version"]
            or numpy.__version__ != "2.5.5" or yaml.__version__ != "6.0.5"
            or not Path(gguf.__file__).resolve().is_relative_to((source / "gguf-py").resolve())):
        raise ValueError("actual GGUF reader environment differs")
    identity = adapter._asset(role)
    asset = assets / identity["path"]
    adapter.verify_file(asset, identity["size_bytes"], identity["sha256"])
    licence = condition["licence"]
    adapter.verify_file(assets / (role + "-LICENSE"), licence["bytes"], licence["sha256"])
    reader = gguf.GGUFReader(str(asset), mode="r")
    witness = adapter.tokenizer_witness(reader.fields)
    if witness is None:
        raise ValueError("target tokenizer witness unavailable")
    architecture = reader.get_field("general.architecture")
    checkpoint(output, {
        "evidence_kind": "observed_read_only_gguf_metadata", "asset": identity,
        "licence_sha256": licence["sha256"], "reader_revision": adapter.RUNTIME_REVISION,
        "python": sys.version, "numpy": numpy.__version__, "pyyaml": yaml.__version__,
        "architecture": architecture.contents() if architecture else None,
        "tensor_count": len(reader.tensors), "tokenizer_witness": witness,
        "model_loaded": False, "inference_attempts": 0, "admission": "none",
    }, exclusive=True)


def prepare_runtime_reader(work: Path, condition: dict, end: float) -> tuple[Path, Path, str, dict]:
    """Prepare the fixed attested runtime and isolated reader, without models.

    Trusted condition callers supply the already validated runtime/reader pins.
    The original text preparation continues below with unchanged asset checks.
    """
    private, evidence = work / "private", work / "evidence"
    private.mkdir()
    source, assets, home = private / "source", private / "assets", private / "home"
    for directory in (source, assets, home):
        directory.mkdir()
    source_rows = _reader_source(source, condition, end)
    checkpoint(evidence / "reader-source.json", {"revision": adapter.RUNTIME_REVISION,
                                               "files": source_rows}, exclusive=True)
    wheels = reader_wheels(condition)
    requirements = private / "reader-wheels.txt"
    requirements.write_text("".join(row["name"] + " @ " + row["url"] + " --hash=sha256:"
                                    + row["sha256"] + "\n" for row in wheels), encoding="utf-8")
    clean = {"PATH": "/usr/bin:/bin", "HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1"}
    venv = private / "reader-venv"
    _command([sys.executable, "-m", "venv", str(venv)], evidence / "reader-venv.log", end, 60, env=clean)
    python = str(venv / "bin/python")
    _command([python, "-m", "pip", "install", "--disable-pip-version-check", "--no-cache-dir",
              "--no-index", "--no-deps", "--only-binary=:all:", "--require-hashes", "--retries", "0",
              "--timeout", "30", "-r", str(requirements)], evidence / "reader-install.log", end, 120, env=clean)
    _command([python, "-m", "pip", "check"], evidence / "reader-check.log", end, 30, env=clean)
    checkpoint(evidence / "reader-wheels.json", {"lock_sha256": condition["reader"]["wheel_lock_sha256"],
                                               "wheels": wheels}, exclusive=True)
    runtime = condition["runtime"]
    archive = private / runtime["filename"]
    acquire_asset(runtime["url"], archive, runtime, min(end, time.monotonic() + 90))
    _command(["gh", "attestation", "verify", str(archive), "--repo", runtime["repository"],
              "--signer-workflow", runtime["signer_workflow"], "--source-digest", runtime["revision"],
              "--deny-self-hosted-runners"], evidence / "runtime-attestation.log", end, 60)
    extracted = private / "runtime"
    extracted.mkdir()
    _command(["tar", "--extract", "--gzip", "--file", str(archive), "--directory", str(extracted),
              "--no-same-owner", "--no-same-permissions"], evidence / "runtime-extraction.log", end, 30)
    runtime_path = extracted / "llama-b13358"
    binary = runtime_path / "llama-server"
    adapter.verify_file(binary, binary.stat().st_size, adapter.BINARY_SHA256)
    runtime_environment = {**clean, "LD_LIBRARY_PATH": str(runtime_path)}
    for option in ("version", "help"):
        _command([str(binary), "--" + option], evidence / ("runtime-" + option + ".log"),
                 end, 20, env=runtime_environment)
    if ("1.1.1-dev" not in (evidence / "runtime-version.log").read_text()
            or any(mode not in (evidence / "runtime-help.log").read_text()
                   for mode in ("draft-dflash2", "draft-dspark"))):
        raise ValueError("observed executable version or declared mode availability differs")
    checkpoint(evidence / "runtime.json", {**runtime, "archive_verified": True,
                                          "attestation_command_passed": True}, exclusive=True)
    reader_environment = {**clean, "PYTHONPATH": str(source / "gguf-py") + os.pathsep
                          + str(ROOT) + os.pathsep + str(ROOT / "src")}
    return runtime_path, assets, python, reader_environment


def _prepare(work: Path, condition: dict, end: float) -> tuple[Path, Path, dict]:
    runtime_path, assets, python, reader_environment = prepare_runtime_reader(work, condition, end)
    source, evidence = work / "private/source", work / "evidence"
    records = {}
    for role in adapter.ASSETS:
        identity = adapter._asset(role)
        base = "https://huggingface.co/" + identity["id"] + "/resolve/" + identity["revision"] + "/"
        acquire_asset(base + "LICENSE", assets / (role + "-LICENSE"), condition["licence"],
                      min(end, time.monotonic() + 25))
        acquire_asset(base + identity["path"], assets / identity["path"],
                      {"bytes": identity["size_bytes"], "sha256": identity["sha256"]},
                      min(end, time.monotonic() + 100))
        output = evidence / ("metadata-" + role + ".json")
        _command([python, "-B", "-m", __package__ + ".paired_decoder_load_condition", "metadata",
                  "--source", str(source), "--assets", str(assets), "--role", role, "--output", str(output)],
                 evidence / ("metadata-" + role + ".log"), end, 55, env=reader_environment)
        records[role] = _strict_json(output.read_bytes())
    target = records["target"]["tokenizer_witness"]
    common = {row["key"]: row for row in target["fields"]}
    extras = []
    for role in ("dflash2", "dspark"):
        witness = records[role]["tokenizer_witness"]
        fields = {row["key"]: row for row in witness["fields"]}
        if (any(fields.get(key) != row for key, row in common.items())
                or set(fields) - set(common) != {"tokenizer.ggml.mask_token_id"}
                or witness["chat_template_sha256"] != target["chat_template_sha256"]):
            raise ValueError("observed target/drafter tokenizer metadata differs from prior receipt")
        extras.append(fields["tokenizer.ggml.mask_token_id"])
    if extras[0] != extras[1]:
        raise ValueError("drafter mask metadata differs")
    return runtime_path, assets, target


def finalize(work: Path) -> dict | None:
    """Retain all three slots, including interrupted and unstarted conditions."""
    evidence = work / "evidence"
    receipt = evidence / "receipt.json"
    if not receipt.exists():
        return None
    report = _strict_json(receipt.read_bytes())
    rows, observations = [], {}
    for method in METHODS:
        row = {"method": method, "status": "not_attempted", "reason": "no_invocation_receipt",
               "observation_sha256": None, "cleanup_confirmed": None, "ready_observed": None}
        start, result = evidence / (method + "-start.json"), evidence / method / "result.json"
        if start.exists():
            row.update(status="unknown", reason="invoked_without_terminal_load_receipt")
        if result.exists():
            raw = result.read_bytes()
            value = _strict_json(raw)
            launch = _strict_json((evidence / (method + "-launch.json")).read_bytes())
            if (not start.exists() or value.get("status") not in STATUSES
                    or value.get("evidence_kind") != "native_load_only_observation"
                    or type(value.get("inference_attempts")) is not int or value["inference_attempts"] != 0
                    or value.get("native_qualification") is not False
                    or value.get("admission") != "none"
                    or value.get("launch_descriptor_sha256") != _digest(launch)):
                raise ValueError("load observation differs from the recorded condition")
            row.update(status=value["status"], reason=value["reason"],
                       observation_sha256=hashlib.sha256(raw).hexdigest(),
                       cleanup_confirmed=value["cleanup_confirmed"], ready_observed=value["ready_observed"])
            if row["status"] == "completed" and (row["cleanup_confirmed"] is not True
                                                     or row["ready_observed"] is not True):
                row.update(status="unknown", reason="complete_readiness_or_cleanup_unconfirmed")
            observations[method] = value
        rows.append(row)
    baseline = observations.get("standard", {})
    for row in rows[1:]:
        if (row["status"] == "completed" and baseline.get("status") == "completed"
                and observations[row["method"]]["prompt_witnesses"] != baseline["prompt_witnesses"]):
            row.update(status="failed", reason="native_prompt_witnesses_differ", observation_status="completed")
    report["conditions"] = rows
    report["completed_load_observations"] = sum(row["status"] == "completed" for row in rows)
    report["temporary_assets_removed"] = report.get("temporary_assets_removed")
    all_ready = (report["completed_load_observations"] == 3
                 and report.get("preparation_status") == "completed" and report.get("failure") is None)
    if all_ready:
        report["status"] = "completed" if report["temporary_assets_removed"] is True else "unknown"
        report["overall_reason"] = (None if report["temporary_assets_removed"] is True
                                    else "temporary_asset_cleanup_unconfirmed")
    else:
        uncertain = any(row["status"] == "unknown" for row in rows) or report.get("preparation_status") == "unknown"
        report["status"] = "unknown" if uncertain else "failed"
        report["overall_reason"] = report.get("failure") or "load_conditions_incomplete"
    checkpoint(receipt, report)
    return report


def run_modes(work: Path, inputs: dict, runtime: Path, assets: Path, target: dict,
              event: dict, environment: dict, end: float) -> dict:
    evidence = work / "evidence"
    home = work / "private/home"
    for method, ordinal in load.load_ordinals(inputs).items():
        launch = session.prepare_launch(inputs, ordinal, runtime, assets, home)
        checkpoint(evidence / (method + "-launch.json"), launch, exclusive=True)
        checkpoint(evidence / (method + "-start.json"), {"method": method, "controller_invoked": True,
                                                        "launch_sha256": _digest(launch)}, exclusive=True)
        load.run_native_load_only(inputs, method, runtime, assets, home, evidence / method, target,
                                  event=event, environment=environment, budget_end=end)
        report = finalize(work)
        row = next(row for row in report["conditions"] if row["method"] == method)
        if row["status"] != "completed":
            return report
    return report


def execute(work: Path) -> int:
    condition = read_condition()
    if not load.NATIVE_LOAD_ONLY_ENABLED:
        raise ValueError("native load-only execution is held")
    if tuple(sys.version_info[:2]) != (3, 12):
        raise ValueError("previously observed Python 3.12 reader environment required")
    source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT):
        raise ValueError("received clean checkout required")
    environment = dict(os.environ)
    event = _strict_json(Path(environment["GITHUB_EVENT_PATH"]).read_bytes())
    context = github_context(event, environment, source)
    work = work.resolve()
    if (work.parent != Path(environment["RUNNER_TEMP"]).resolve()
            or work.name != "paired-load-" + context["run_id"]):
        raise ValueError("fresh owned load-only work directory required")
    end = time.monotonic() + 3300
    work.mkdir()
    evidence = work / "evidence"
    evidence.mkdir()
    checkpoint(evidence / "plan.json", plan(), exclusive=True)
    report = {
        "evidence_kind": "native_load_only_condition_receipt", "condition": condition,
        "condition_sha256": CONDITION_SHA256, "context": context, "status": "not_attempted",
        "preparation_status": "not_attempted", "failure": None, "planned_condition_count": 3,
        "conditions": [{"method": method, "status": "not_attempted"} for method in METHODS],
        "inference_attempts": 0, "native_qualification": False, "admission": "none",
        "original_paired_inference_enabled": False,
    }
    checkpoint(evidence / "receipt.json", report, exclusive=True)
    previous_handler = signal.getsignal(signal.SIGTERM)

    def interrupted(signum, frame):
        raise KeyboardInterrupt("load-only workflow interrupted")

    signal.signal(signal.SIGTERM, interrupted)
    try:
        inventory = collect_inventory("github-ubuntu-24-load-only")
        inventory_path = evidence / "device-inventory.json"
        checkpoint(inventory_path, inventory, exclusive=True)
        report["device_inventory"] = {"path": "device-inventory.json",
                                      "sha256": hashlib.sha256(inventory_path.read_bytes()).hexdigest()}
        checkpoint(evidence / "receipt.json", report)
        observed = capacity(work, inventory)
        checkpoint(evidence / "capacity.json", observed, exclusive=True)
        if not observed["passed"]:
            raise ValueError("fresh fixed runner capacity unavailable or insufficient")
        report["preparation_status"] = "started"
        checkpoint(evidence / "receipt.json", report)
        runtime, assets, target = _prepare(work, condition, end)
        report["preparation_status"] = "completed"
        checkpoint(evidence / "receipt.json", report)
        run_modes(work, read_inputs(), runtime, assets, target, event, environment, end)
    except (Exception, KeyboardInterrupt) as error:
        report = _strict_json((evidence / "receipt.json").read_bytes())
        report["failure"] = type(error).__name__ + ": " + str(error)[:300]
        if report["preparation_status"] != "completed":
            report["preparation_status"] = "unknown" if isinstance(error, KeyboardInterrupt) else "failed"
        checkpoint(evidence / "receipt.json", report)
    finally:
        signal.signal(signal.SIGTERM, previous_handler)
        shutil.rmtree(work / "private", ignore_errors=True)
        report = _strict_json((evidence / "receipt.json").read_bytes())
        report["temporary_assets_removed"] = not (work / "private").exists()
        checkpoint(evidence / "receipt.json", report)
    result = finalize(work)
    return 0 if result is not None and result["status"] == "completed" else 1


def emit_evidence(work: Path, *, maximum_json_file_bytes: int = 1024 * 1024,
                  maximum_exported_json_bytes: int = 4 * 1024 * 1024,
                  maximum_diagnostic_file_bytes: int | None = None,
                  maximum_exported_diagnostic_bytes: int | None = None) -> bool:
    """Emit bounded, reconstructable JSON and diagnostic excerpts to job logs.

    Only the evidence directory is read. The private model/runtime/reader
    directory is never uploaded, cached or printed. Default excerpts are
    labelled. Two explicit diagnostic limits opt into exact raw log chunks;
    any omitted log then makes the full evidence export incomplete.
    """
    if (type(maximum_json_file_bytes) is not int or maximum_json_file_bytes <= 0
            or type(maximum_exported_json_bytes) is not int
            or maximum_exported_json_bytes < maximum_json_file_bytes):
        raise ValueError("explicit finite JSON export bounds required")
    exact_diagnostics = maximum_diagnostic_file_bytes is not None or maximum_exported_diagnostic_bytes is not None
    if exact_diagnostics and (type(maximum_diagnostic_file_bytes) is not int
            or maximum_diagnostic_file_bytes <= 0
            or type(maximum_exported_diagnostic_bytes) is not int
            or maximum_exported_diagnostic_bytes < maximum_diagnostic_file_bytes):
        raise ValueError("both explicit finite diagnostic export bounds required")
    evidence = work / "evidence"
    complete, used = True, 0
    diagnostics_complete, diagnostic_used = True, 0
    for path in sorted(evidence.rglob("*")):
        if not path.is_file() or path.is_symlink() or path.suffix not in (".json", ".log"):
            continue
        size = path.stat().st_size
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        row = {"evidence_kind": "paired_load_evidence_file", "path": str(path.relative_to(evidence)),
               "size_bytes": size, "sha256": digest}
        if (path.suffix == ".json" and size <= maximum_json_file_bytes
                and used + size <= maximum_exported_json_bytes):
            raw = path.read_bytes()
            chunks = [raw[index:index + 24576] for index in range(0, len(raw), 24576)] or [b""]
            for index, chunk in enumerate(chunks):
                print(json.dumps({**row, "chunk_index": index, "chunk_count": len(chunks),
                                  "raw_base64": base64.b64encode(chunk).decode("ascii")}, sort_keys=True),
                      flush=True)
            used += size
            continue
        elif path.suffix == ".log":
            if exact_diagnostics:
                if (size <= maximum_diagnostic_file_bytes
                        and diagnostic_used + size <= maximum_exported_diagnostic_bytes):
                    with path.open("rb") as stream:
                        raw = stream.read(maximum_diagnostic_file_bytes + 1)
                    if len(raw) == size and hashlib.sha256(raw).hexdigest() == digest:
                        chunks = [raw[index:index + 24576] for index in range(0, len(raw), 24576)] or [b""]
                        for index, chunk in enumerate(chunks):
                            print(json.dumps({**row, "chunk_index": index, "chunk_count": len(chunks),
                                              "raw_base64": base64.b64encode(chunk).decode("ascii")}, sort_keys=True),
                                  flush=True)
                        diagnostic_used += size
                        continue
                    row["omitted_due_to_unstable_bytes"] = True
                else:
                    row["omitted_due_to_export_bound"] = True
                diagnostics_complete = False
            else:
                with path.open("rb") as stream:
                    raw = stream.read(8192)
                row["diagnostic_excerpt_utf8"] = raw.decode("utf-8", errors="replace")
                row["excerpt_truncated"] = size > len(raw)
        else:
            row["omitted_due_to_export_bound"] = True
            complete = False
        print(json.dumps(row, sort_keys=True), flush=True)
    summary = {"evidence_kind": "paired_load_log_export", "json_bytes": used,
               "all_json_exported": complete, "artifact_uploads": 0, "weight_bytes_exported": 0}
    if exact_diagnostics:
        summary.update(diagnostic_bytes=diagnostic_used, all_diagnostics_exported=diagnostics_complete,
                       all_evidence_exported=complete and diagnostics_complete)
    print(json.dumps(summary, sort_keys=True), flush=True)
    return complete and diagnostics_complete


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "run", "report", "metadata"), nargs="?", default="plan")
    parser.add_argument("--work", type=Path)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--assets", type=Path)
    parser.add_argument("--role", choices=tuple(adapter.ASSETS))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    if args.command == "plan":
        print(json.dumps(plan(), sort_keys=True))
        return 0
    if args.command == "metadata":
        if any(value is None for value in (args.source, args.assets, args.role, args.output)):
            parser.error("metadata requires --source, --assets, --role and --output")
        metadata(args.source, args.assets, args.role, args.output)
        return 0
    if args.work is None:
        parser.error("--work is required")
    if args.command == "report":
        try:
            result = finalize(args.work)
            print(json.dumps({"evidence_kind": "paired_load_summary", "result": result}, sort_keys=True))
        except (ValueError, OSError, KeyError, TypeError) as error:
            print(json.dumps({"evidence_kind": "paired_load_summary_error", "error": str(error)[:300]}))
        return 0 if emit_evidence(args.work) else 1
    return execute(args.work)


if __name__ == "__main__":
    raise SystemExit(main())
