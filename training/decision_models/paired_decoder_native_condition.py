"""Source-bound native greedy condition for the frozen 64 arm slots.

The public entrypoint binds received load readiness and requires an explicit
first-attempt main-branch dispatch. Offline tests use only owned inert processes.
No fixture header is promoted to an observed model receipt.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time

from . import paired_decoder_ledger as ledger
from . import paired_decoder_llama_adapter as adapter
from . import paired_decoder_llama_session as session
from . import paired_decoder_load_condition as acquisition
from . import paired_decoder_load_only as load
from . import paired_decoder_supervisor as supervisor
from . import liquid_cpu_isolation as isolation
from .device_inventory import collect_inventory, validate_inventory
from .freeze_paired_decoder_canary import _digest, canonical_input, read_inputs
from .liquid_cpu_canary import checkpoint
from .paired_decoder_receipt import ARMS, validate_and_summarize
from .runner_policy import verify_github_context
from .score_paired_decoder_native import _ids, _strict_json, summarize_evidence

ROOT = acquisition.ROOT
CONDITION_FILE = Path(__file__).with_suffix(".json")
CONDITION_SHA256 = "25cedcee77c622b842b7fa0d0cedef446d21615944f48d668323b50921762dd1"
NATIVE_GREEDY_ENABLED = True
NATIVE_PORT = 9931
MAX_JSON_BYTES = 1024 * 1024
MAX_EVIDENCE_BYTES = 4 * MAX_JSON_BYTES
SOURCE_MODULE = "training.decision_models.paired_decoder_native_condition"


def read_condition(path: Path = CONDITION_FILE) -> dict:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CONDITION_SHA256:
        raise ValueError("native greedy condition differs from reviewed source")
    value = _strict_json(raw)
    received = acquisition.read_condition()
    if (value["acquisition_condition_sha256"] != acquisition.CONDITION_SHA256
            or value["bounds"] != received["bounds"]
            or value["frozen_plan_sha256"] != _digest(adapter.build_plan(read_inputs()))
            or value["planned_pairs"] != 32 or value["planned_arm_slots"] != 64):
        raise ValueError("native condition differs from frozen inputs or bounds")
    return value


def load_readiness(condition: dict) -> dict:
    reference = condition["received_load_readiness"]
    if not isinstance(reference, dict) or set(reference) != {"path", "sha256"}:
        raise ValueError("received three-profile load readiness required")
    path = (ROOT / reference["path"]).resolve()
    if not path.is_relative_to(ROOT / "conductor") or path.is_symlink():
        raise ValueError("received load receipt path differs")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != reference["sha256"]:
        raise ValueError("received load receipt bytes differ")
    value = _strict_json(raw)
    if (value.get("condition_sha256") != acquisition.CONDITION_SHA256
            or value.get("status") != "completed"
            or value.get("completed_load_observations") != 3
            or value.get("temporary_assets_removed") is not True
            or type(value.get("inference_attempts")) is not int or value["inference_attempts"] != 0
            or value.get("admission") != "none"
            or value.get("native_qualification") is not False
            or [row.get("method") for row in value.get("conditions", [])] != list(acquisition.METHODS)
            or any(row.get("status") != "completed" or row.get("cleanup_confirmed") is not True
                   or row.get("ready_observed") is not True for row in value["conditions"])):
        raise ValueError("received three-profile load readiness incomplete")
    prompts = None
    for row in value["conditions"]:
        observation_path = path.parent / row["method"] / "result.json"
        if hashlib.sha256(observation_path.read_bytes()).hexdigest() != row["observation_sha256"]:
            raise ValueError("received load observation bytes differ")
        observation = _json(observation_path)
        launch = _json(path.parent / (row["method"] + "-launch.json"))
        if (observation.get("evidence_kind") != "native_load_only_observation"
                or observation.get("status") != "completed" or observation.get("cleanup_confirmed") is not True
                or observation.get("ready_observed") is not True or observation.get("inference_attempts") != 0
                or observation.get("launch_descriptor_sha256") != _digest(launch)):
            raise ValueError("received load observation provenance differs")
        current = observation["prompt_witnesses"]
        if set(current) != {row["id"] for row in read_inputs()["fixtures"]["cases"]}:
            raise ValueError("received load prompt denominator differs")
        if prompts is not None and current != prompts:
            raise ValueError("received load prompt identities differ")
        prompts = current
    return {"receipt": reference, "prompt_witnesses": prompts}


def plan() -> dict:
    value = read_condition()
    return {"evidence_kind": "prospective_native_greedy_condition", "admission": "none",
            "native_qualification": False, "execution_enabled": NATIVE_GREEDY_ENABLED,
            "condition": value, "condition_sha256": CONDITION_SHA256,
            "frozen_plan": adapter.build_plan(read_inputs()),
            "load_readiness_received": value["received_load_readiness"] is not None}


def github_context(event: dict, environment: dict, source: str) -> dict:
    context = verify_github_context(event, environment)
    repository = event.get("repository", {})
    expected = {"GITHUB_REPOSITORY": "edithatogo/models_lang", "GITHUB_REPOSITORY_ID": "1255096671",
                "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/heads/main",
                "GITHUB_RUN_ATTEMPT": "1", "RUNNER_OS": "Linux", "RUNNER_ARCH": "X64"}
    if (any(environment.get(key) != value for key, value in expected.items())
            or repository.get("id") != 1255096671 or repository.get("fork") is not False
            or repository.get("archived") is not False or repository.get("default_branch") != "main"
            or not (event.get("inputs", {}).get("execute_native_greedy") is True
                    or event.get("inputs", {}).get("execute_native_greedy") == "true")
            or not isinstance(source, str) or re.fullmatch(r"[0-9a-f]{40}", source) is None
            or environment.get("GITHUB_SHA") != source):
        raise ValueError("explicit first-attempt received-main native dispatch required")
    return {**{key: value for key, value in context.items() if key != "inference_executed"},
            "scope": "frozen_native_greedy_development_canary",
            "checked_out_source_sha": source, "run_id": environment["GITHUB_RUN_ID"], "run_attempt": 1}


def _json(path: Path) -> dict:
    raw = path.read_bytes()
    if len(raw) > MAX_JSON_BYTES:
        raise ValueError("bounded native JSON evidence exceeded")
    value = _strict_json(raw)
    if not isinstance(value, dict):
        raise ValueError("native evidence object required")
    return value


def _file_identity(path: Path, root: Path) -> dict:
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        size = stream.tell()
        after = os.fstat(stream.fileno())
    stable = (before.st_size, before.st_mtime_ns, before.st_ctime_ns) == (
        after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    return {"path": str(path.relative_to(root)), "bytes": size, "sha256": digest, "stable_bytes": stable}


def telemetry(root: Path = Path("/sys")) -> dict:
    """Read only exposed numerical sensors; never infer energy or physical identity."""
    def values(pattern, maximum):
        result = []
        for path in sorted(root.glob(pattern))[:256]:
            try:
                value = int(path.read_text().strip())
            except (OSError, ValueError):
                continue
            if 0 <= value <= maximum:
                result.append(value)
        return result or None
    return {"cpu_frequency_khz": values("devices/system/cpu/cpu*/cpufreq/scaling_cur_freq", 10000000),
            "temperature_millidegrees_c": values("class/thermal/thermal_zone*/temp", 150000),
            "energy_joules": None, "method": "read_only_exposed_linux_sysfs_numeric_snapshots"}


def _owned_listener(child: subprocess.Popen, port: int) -> bool:
    """Server must remain a direct child in this worker's freshly owned group."""
    try:
        owner = os.getpid()
        if (child.poll() is not None or os.getpgrp() != owner or os.getsid(0) != owner
                or os.getpgid(child.pid) != owner or os.getsid(child.pid) != owner):
            return False
        proc = Path("/proc") / str(child.pid)
        status = dict(line.split(":", 1) for line in (proc / "status").read_text().splitlines()
                      if ":" in line)
        if int(status["PPid"].strip()) != owner:
            return False
        sockets = set()
        for fd in (proc / "fd").iterdir():
            try:
                match = re.fullmatch(r"socket:\[(\d+)\]", os.readlink(fd))
            except FileNotFoundError:
                continue
            if match:
                sockets.add(match.group(1))
        address = f"0100007F:{port:04X}"
        return any(len(parts) > 9 and parts[1] == address and parts[3] == "0A" and parts[9] in sockets
                   for parts in (line.split() for line in (proc / "net/tcp").read_text().splitlines()[1:]))
    except (OSError, ValueError, KeyError):
        return False


class DurableJournal(list):
    """Persist the existing session's append-before-decode transcript contract."""
    PATHS = ("/props", "/apply-template", "/tokenize", "/completion")

    def __init__(self, directory: Path, metadata: dict, launch: dict, *, owner_check=lambda: True):
        super().__init__()
        self.directory, self.metadata, self.launch = directory, metadata, launch
        self.owner_check = owner_check
        self.properties = None

    def append(self, row):
        paths = self.PATHS
        if (len(self) >= len(paths) or set(row) != {"path", "request", "response"}
                or row["path"] != paths[len(self)] or not isinstance(row["response"], bytes)):
            name = "four" if len(paths) == 4 else "five"
            raise ValueError("native journal differs from fixed " + name + "-step sequence")
        raw = row["response"]
        saved = {"path": row["path"], "request": row["request"], "response_bytes": len(raw),
                 "response_sha256": hashlib.sha256(raw).hexdigest(),
                 "raw_response_base64": base64.b64encode(raw).decode("ascii")}
        if len(canonical_input(saved)) > MAX_JSON_BYTES:
            ledger._put(self.directory / (f"step-{len(self):03d}-omitted.json"), {
                "path": row["path"], "response_bytes": len(raw),
                "response_sha256": saved["response_sha256"], "raw_response_retained": False,
                "reason": "fixed_json_export_bound_exceeded"})
            raise ValueError("native response cannot be retained within fixed evidence bound")
        ledger._put(self.directory / f"step-{len(self):03d}.json", saved)
        super().append(row)
        if not self.owner_check():
            raise ValueError("owned native listener no longer established")
        if row["path"] == "/props":
            props = _strict_json(raw)
            if not isinstance(props, dict):
                raise ValueError("native props object required")
            self.properties = self.validate_properties(props)

    def validate_properties(self, props: dict) -> dict:
        return load.load_properties_witness(props, self.metadata, self.launch)

    def partial_record(self, arm: dict, status: str, reason: str) -> dict:
        return _partial_record(arm, self, status, reason, completion_steps=len(self.PATHS))

    def after_collection(self, result: dict) -> None:
        """Trusted condition hook; no additional requests or default behavior."""

    def after_cleanup(self, record: dict) -> None:
        """Trusted condition hook for stable diagnostics after owned reaping."""

    def completion_attempts(self) -> tuple[int | None, str]:
        completed = len(self) == len(self.PATHS)
        ambiguous = len(self) == len(self.PATHS) - 1
        return (1 if completed else None if ambiguous else 0,
                "response_received" if completed else "dispatch_or_pre_dispatch_failure_unknown"
                if ambiguous else "completion_step_not_reached")


def _encoded_record(record: dict) -> dict:
    raw = record["raw_response"]
    return {"record": {key: value for key, value in record.items() if key != "raw_response"},
            "raw_response_base64": base64.b64encode(raw).decode("ascii") if raw is not None else None,
            "raw_response_sha256": hashlib.sha256(raw).hexdigest() if raw is not None else None}


def _decoded_record(value: dict) -> dict:
    encoded = value["raw_response_base64"]
    raw = base64.b64decode(encoded, validate=True) if encoded is not None else None
    if (raw is not None and len(raw) > ledger.MAX_RAW_BYTES
            or value["raw_response_sha256"] != (hashlib.sha256(raw).hexdigest() if raw is not None else None)):
        raise ValueError("worker response digest or byte bound differs")
    return {**value["record"], "raw_response": raw}


def _partial_record(arm: dict, journal: list, status: str, reason: str, *, completion_steps: int = 4) -> dict:
    record = ledger._empty(arm, True)
    record.update(status=status, reason=reason)
    if len(journal) == completion_steps:
        record["raw_response"] = journal[-1]["response"]
    # Preserve a usable prompt only if both native template/tokenizer steps
    # finished. Malformed partial witnesses stay in their raw journal files.
    if len(journal) >= 3:
        try:
            prompt = _strict_json(journal[1]["response"])["prompt"]
            ids = _ids(_strict_json(journal[2]["response"])["tokens"], 1920, allow_empty=False)
            if isinstance(prompt, str) and prompt.strip():
                record.update(rendered_prompt=prompt, prompt_ids=ids)
        except (ValueError, TypeError, KeyError):
            pass
    return record


def decoded_tokenizer_fields(fields, *, drafter: bool) -> dict:
    """Interpret only the pinned ReaderField API; raw parts still bind identity."""
    tokens = fields.get("tokenizer.ggml.tokens")
    if tokens is None or [kind.name for kind in tokens.types] != ["ARRAY", "STRING"]:
        raise ValueError("decoded tokenizer vocabulary array unavailable")
    count = len(tokens.data)
    if not 0 < count <= 2 ** 31 - 1:
        raise ValueError("decoded tokenizer vocabulary count invalid")

    def scalar(key, required):
        field = fields.get(key)
        if field is None:
            if required:
                raise ValueError("decoded drafter metadata field missing: " + key)
            return None, None
        value = field.contents()
        if (len(field.types) != 1 or field.types[0].name not in ("UINT32", "INT32")
                or type(value) is not int or not 0 <= value <= 2 ** 31 - 1):
            raise ValueError("decoded integer metadata differs: " + key)
        raw = b"".join(part.tobytes() for part in field.parts)
        return value, {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

    mask, mask_field = scalar("tokenizer.ggml.mask_token_id", drafter)
    if mask is not None and not 0 <= mask < count:
        raise ValueError("decoded mask ID is outside the observed vocabulary")
    block, block_field = scalar("dflash.block_size", False)
    if drafter and block == 0:
        raise ValueError("decoded drafter block size must be positive")
    return {"vocabulary_count": count, "mask_token_id": mask, "mask_field": mask_field,
            "block_size_metadata": block, "block_field": block_field,
            "expected_runtime_block_size": (16 if block is None else block) if drafter else None,
            "block_default_source": "pinned common/speculative.cpp:1058-1064" if drafter and block is None else None}


def decoder_metadata(source: Path, assets: Path, evidence: Path, output: Path) -> None:
    """Run inside the existing pinned reader venv; no native model loading."""
    import gguf
    import numpy
    import yaml

    prior = acquisition.read_condition()
    if (list(sys.version_info[:2]) != [3, 12] or numpy.__version__ != "2.5.5" or yaml.__version__ != "6.0.5"
            or not Path(gguf.__file__).resolve().is_relative_to((source / "gguf-py").resolve())):
        raise ValueError("decoded metadata reader environment differs from received pins")
    rows = {}
    for role in adapter.ASSETS:
        identity = adapter._asset(role)
        asset = assets / identity["path"]
        adapter.verify_file(asset, identity["size_bytes"], identity["sha256"])
        adapter.verify_file(assets / (role + "-LICENSE"), prior["licence"]["bytes"], prior["licence"]["sha256"])
        reader = gguf.GGUFReader(str(asset), mode="r")
        witness = adapter.tokenizer_witness(reader.fields)
        received = _json(evidence / ("metadata-" + role + ".json"))
        if witness != received["tokenizer_witness"]:
            raise ValueError("fresh decoded metadata no longer matches the retained raw field manifest")
        rows[role] = {**decoded_tokenizer_fields(reader.fields, drafter=role != "target"),
                      "asset": identity, "tokenizer_sha256": witness["tokenizer_sha256"],
                      "raw_metadata_receipt_sha256": hashlib.sha256(
                          (evidence / ("metadata-" + role + ".json")).read_bytes()).hexdigest()}
    if (rows["target"]["mask_token_id"] is not None
            or rows["dflash2"]["mask_token_id"] != rows["dspark"]["mask_token_id"]
            or len({row["vocabulary_count"] for row in rows.values()}) != 1):
        raise ValueError("decoded target/drafter tokenizer relationship differs from received raw manifests")
    ledger._put(output, {"evidence_kind": "observed_read_only_decoder_metadata", "admission": "none",
                        "model_loaded": False, "inference_attempts": 0, "reader_revision": adapter.RUNTIME_REVISION,
                        "reader_source_sha256": _digest(_json(evidence / "reader-source.json")),
                        "reader_wheels_sha256": _digest(_json(evidence / "reader-wheels.json")), "roles": rows})


def prepare_decoder_metadata(work: Path, end: float) -> None:
    private, evidence = work / "private", work / "evidence"
    environment = {"PATH": "/usr/bin:/bin", "HOME": str(private / "home"), "PYTHONDONTWRITEBYTECODE": "1",
                   "PYTHONPATH": str(private / "source/gguf-py") + os.pathsep + str(ROOT) + os.pathsep + str(ROOT / "src")}
    acquisition._command([str(private / "reader-venv/bin/python"), "-B", "-m", SOURCE_MODULE, "decoder-metadata",
                          "--source", str(private / "source"), "--assets", str(private / "assets"),
                          "--evidence", str(evidence), "--output", str(evidence / "native-decoder-metadata.json")],
                         evidence / "native-decoder-metadata.log", end, 55, env=environment)


def validated_decoder_metadata(evidence: Path) -> dict:
    value = _json(evidence / "native-decoder-metadata.json")
    if (value.get("evidence_kind") != "observed_read_only_decoder_metadata"
            or value.get("reader_revision") != adapter.RUNTIME_REVISION
            or value.get("model_loaded") is not False or value.get("inference_attempts") != 0
            or value.get("reader_source_sha256") != _digest(_json(evidence / "reader-source.json"))
            or value.get("reader_wheels_sha256") != _digest(_json(evidence / "reader-wheels.json"))
            or set(value.get("roles", {})) != set(adapter.ASSETS)):
        raise ValueError("fresh decoder metadata provenance differs")
    for role, row in value["roles"].items():
        raw = (evidence / ("metadata-" + role + ".json")).read_bytes()
        witness = _strict_json(raw)["tokenizer_witness"]
        if (row.get("asset") != adapter._asset(role)
                or row.get("raw_metadata_receipt_sha256") != hashlib.sha256(raw).hexdigest()
                or row.get("tokenizer_sha256") != witness["tokenizer_sha256"]
                or witness["tokenizer_sha256"] != _digest(witness["fields"])
                or type(row.get("vocabulary_count")) is not int or row["vocabulary_count"] <= 0):
            raise ValueError("fresh decoder field/asset binding differs")
        if role == "target":
            if row.get("mask_token_id") is not None:
                raise ValueError("target unexpectedly declares a mask token")
        else:
            mask_field = next((item for item in witness["fields"] if item["key"] == "tokenizer.ggml.mask_token_id"), None)
            if (type(row.get("mask_token_id")) is not int or not 0 <= row["mask_token_id"] < row["vocabulary_count"]
                    or mask_field is None or row.get("mask_field") != {"bytes": mask_field["size_bytes"], "sha256": mask_field["sha256"]}
                    or type(row.get("expected_runtime_block_size")) is not int or row["expected_runtime_block_size"] <= 0):
                raise ValueError("fresh drafter mask/block witness unavailable")
    rows = value["roles"]
    if (rows["dflash2"]["mask_token_id"] != rows["dspark"]["mask_token_id"]
            or len({row["vocabulary_count"] for row in rows.values()}) != 1):
        raise ValueError("fresh decoder vocabulary relationship differs")
    return rows


def decoder_startup(log: Path, mode: str, decoded: dict | None = None) -> dict:
    """Validate the pinned implementation/size messages before any completion."""
    if log.stat().st_size > 4 * MAX_JSON_BYTES:
        raise ValueError("native server diagnostic bound exceeded")
    text = log.read_text(encoding="utf-8", errors="replace")
    implementations = re.findall(r"adding speculative implementation '([^']+)'", text)
    sizes = re.findall(r"- n_max=(\d+), n_min=(\d+), p_min=([0-9.]+)", text)
    clamps = [line for line in text.splitlines() if "-- clamping to" in line]
    masks = re.findall(r"- block_size=(\d+), mask_token_id=(-?\d+), n_extract=(\d+)", text)
    expected = "none" if mode == "none" else mode.removeprefix("draft-")
    if mode == "none":
        if implementations or sizes or clamps or masks:
            raise ValueError("baseline startup reports a speculative implementation")
    elif (implementations != [mode] or len(sizes) != 1
          or sizes[0] != (("15" if expected == "dflash2" else "9"), "0", "0.00") or clamps):
        raise ValueError("native draft implementation, size or clamp differs from condition")
    if mode != "none":
        if (not isinstance(decoded, dict) or len(masks) != 1
                or type(decoded.get("mask_token_id")) is not int
                or type(decoded.get("vocabulary_count")) is not int
                or not 0 <= decoded["mask_token_id"] < decoded["vocabulary_count"]
                or int(masks[0][0]) != decoded.get("expected_runtime_block_size")
                or int(masks[0][1]) != decoded["mask_token_id"] or int(masks[0][2]) <= 0):
            raise ValueError("native block or mask identity differs from freshly decoded metadata")
    return {"configured_mode": mode, "reported_implementations": implementations,
            "reported_draft_sizes": [list(row) for row in sizes], "clamp_lines": clamps,
            "reported_block_mask_extract": [[int(value) for value in row] for row in masks],
            "observed_source_lines": [line for line in text.splitlines()
                                      if "adding speculative implementation" in line or "- n_max=" in line
                                      or "- block_size=" in line or "-- clamping to" in line],
            "source_revision": adapter.RUNTIME_REVISION,
            "source_path": "common/speculative.cpp",
            "source_blob": "6c3536279086c754786af717a98d83a2ce1ca1ff",
            "draft_activity_verified": False}


def _stop_server(child: subprocess.Popen | None, seconds: float) -> bool:
    if child is None:
        return True
    end = time.monotonic() + seconds
    try:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=max(0, (end - time.monotonic()) / 2))
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=max(0, end - time.monotonic()))
        return child.poll() is not None
    except (OSError, subprocess.SubprocessError):
        return False


def worker_core(inputs: dict, index: int, metadata: dict, launch: dict, directory: Path, *,
                budget_end: float, prior_prompt: dict | None, limits=supervisor.Limits(),
                port: int = NATIVE_PORT, decoded: dict | None = None,
                arm_plan=None, collect_transaction=None, journal_factory=None,
                observation_kind: str = "native_greedy_arm_observation") -> dict:
    """One trusted worker in a fresh owned group; callable with inert test assets."""
    if os.getpgrp() != os.getpid() or os.getsid(0) != os.getpid():
        raise ValueError("native worker requires its own fresh process group")
    adapter.template_projection(metadata, required=True)
    arm = (adapter.arm_plan if arm_plan is None else arm_plan)(inputs, index)
    collect = session.collect_transaction if collect_transaction is None else collect_transaction
    start = time.monotonic()
    cutoff = budget_end - limits.cleanup_seconds - limits.rest_seconds
    child = None
    journal = (DurableJournal if journal_factory is None else journal_factory)(
        directory, metadata, launch, owner_check=lambda: child is not None and _owned_listener(child, port))
    record = ledger._empty(arm, True)
    observation = {"evidence_kind": observation_kind, "admission": "none",
                   "native_qualification": False, "ordinal": index, "launch_sha256": _digest(launch),
                   "worker_pid": os.getpid(), "server_pid": None, "server_cleanup_confirmed": False,
                   "startup_seconds": None, "mapped_libraries": [], "process_affinity": None,
                   "mapped_libraries_sha256": None,
                   "properties": None, "decoder_startup": None, "telemetry_start": telemetry(),
                   "telemetry_end": None, "completion_attempts": 0,
                   "terminal_resource_acknowledged": False}
    old_handler = signal.getsignal(signal.SIGTERM)

    def interrupted(signum, frame):
        raise KeyboardInterrupt("owned native worker interrupted")

    signal.signal(signal.SIGTERM, interrupted)
    try:
        with (directory / "server.log").open("xb") as stream:
            child = subprocess.Popen(launch["argv"], cwd=launch["environment"]["HOME"],
                                     env=launch["environment"], stdin=subprocess.DEVNULL,
                                     stdout=stream, stderr=subprocess.STDOUT)
        observation["server_pid"] = child.pid
        if not os.path.samefile(Path("/proc") / str(child.pid) / "exe", launch["argv"][0]):
            raise ValueError("native server executable differs from verified launch")
        ready_end = min(start + limits.ready_seconds, cutoff)
        while True:
            session._remaining(ready_end)
            if child.poll() is not None:
                raise ValueError("native server exited before readiness")
            if _owned_listener(child, port):
                try:
                    raw = session._read_local(port, "/health", None, min(ready_end, time.monotonic() + 1))
                except TimeoutError:
                    session._remaining(ready_end)
                except ValueError as error:
                    if str(error) != "local native HTTP response is not successful":
                        raise
                else:
                    ledger._put(directory / "health-response.json", {
                        "path": "/health", "response_sha256": hashlib.sha256(raw).hexdigest(),
                        "raw_response_base64": base64.b64encode(raw).decode("ascii")})
                    health = _strict_json(raw)
                    if not isinstance(health, dict) or health.get("status") != "ok":
                        raise ValueError("native health response differs")
                    break
            time.sleep(limits.poll_seconds)
        ready_at = time.monotonic()
        observation["startup_seconds"] = ready_at - start
        ledger._put(directory / "ready.json", {"ready_at": ready_at, "server_pid": child.pid,
                                               "health_sha256": hashlib.sha256(raw).hexdigest(),
                                               "raw_response_base64": base64.b64encode(raw).decode("ascii")})
        task_end = min(ready_at + limits.task_seconds, cutoff)
        observation["process_affinity"] = sorted(os.sched_getaffinity(child.pid))
        if len(observation["process_affinity"]) != 4:
            raise ValueError("actual native server affinity differs")
        observation["mapped_libraries"] = load.mapped_libraries(child.pid)
        observation["mapped_libraries_sha256"] = _digest(observation["mapped_libraries"])
        observation["decoder_startup"] = decoder_startup(directory / "server.log", arm["decoder_mode"], decoded)
        session._remaining(task_end)
        # Mark the sole completion opportunity durably. The fixed journal
        # distinguishes a successful response from an interrupted attempt.
        ledger._put(directory / "transaction-start.json", {"ordinal": index, "task_end": task_end})
        result = collect(inputs, index, metadata, port=port, deadline=task_end,
                         retained=journal, prior_prompt=prior_prompt)
        journal.after_collection(result)
        record = result["record"]
        observation["properties"] = journal.properties
        ledger._put(directory / "task-finished.json", {"ordinal": index, "finished_at": time.monotonic(),
                                                       "record_sha256": _digest(_encoded_record(record))})
        # The parent observes final tree RSS/headroom while the worker and
        # server still exist, then releases cleanup. No second model request.
        while not (directory / "resource-ack.json").exists():
            session._remaining(task_end)
            if not _owned_listener(child, port):
                raise ValueError("owned server exited before terminal resource observation")
            time.sleep(limits.poll_seconds)
        ack = _json(directory / "resource-ack.json")
        if (ack.get("ordinal") != index or ack.get("resource_limits_passed") is not True
                or ack.get("task_finished_sha256") != _digest(_json(directory / "task-finished.json"))):
            raise ValueError("terminal resource observation unavailable")
        observation["terminal_resource_acknowledged"] = True
    except (Exception, KeyboardInterrupt) as error:
        status = "timed_out" if isinstance(error, TimeoutError) else "cancelled" if isinstance(error, KeyboardInterrupt) else "failed"
        record = journal.partial_record(arm, status, type(error).__name__ + ": " + str(error)[:240])
    finally:
        # A repeat workflow termination signal must not interrupt bounded
        # cleanup before the worker has published its terminal accounting.
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        if record["status"] == "completed" and child is not None and child.poll() is not None:
            record = journal.partial_record(arm, "failed", "native_server_exited_before_owned_shutdown")
        observation["server_cleanup_confirmed"] = _stop_server(child, limits.cleanup_seconds)
        observation["server_exit_code"] = child.poll() if child is not None else None
        observation["telemetry_end"] = telemetry()
        observation["properties"] = journal.properties
        observation["completion_attempts"], observation["completion_attempt_accounting"] = journal.completion_attempts()
        observation["elapsed_seconds"] = time.monotonic() - start
        if not observation["server_cleanup_confirmed"]:
            record = journal.partial_record(arm, "unknown", "native_server_cleanup_unconfirmed")
        elif record["status"] == "completed":
            try:
                journal.after_cleanup(record)
            except (Exception, KeyboardInterrupt) as error:
                record = journal.partial_record(arm, "failed", type(error).__name__ + ": " + str(error)[:240])
        observation.update(_encoded_record(record))
        ledger._put(directory / "worker-result.json", observation)
        signal.signal(signal.SIGTERM, old_handler)
    return observation


def _cleanup_reader_diagnostic(error: Exception, stage: str) -> dict:
    """Project bounded failure categories, never exception text or raw paths."""
    classes = (FileNotFoundError, PermissionError, ProcessLookupError, NotADirectoryError,
               IsADirectoryError, TimeoutError, OSError, ValueError, RuntimeError, ImportError)
    kind = next((item.__name__ for item in classes if isinstance(error, item)), "unknown")
    number = getattr(error, "errno", None)
    filename = getattr(error, "filename", None)
    entry = "unknown"
    if isinstance(filename, str) and len(filename) <= 96:
        patterns = ((r"/proc/[1-9][0-9]{0,9}/status", "process_status"),
                    (r"/proc/[1-9][0-9]{0,9}/task", "task_directory"),
                    (r"/proc/[1-9][0-9]{0,9}/task/[1-9][0-9]{0,9}/children", "task_children"))
        entry = next((name for pattern, name in patterns if re.fullmatch(pattern, filename)), "unknown")
    return {"reader_stage": stage if stage in ("effective_headroom", "process_tree_rss") else "unknown",
            "exception_kind": kind, "errno": number if type(number) is int and 0 <= number <= 4095 else None,
            "proc_entry": entry}


def sample_cleanup_resources(pid: int | None, *, diagnostic: dict | None = None) -> tuple[int | None, int | None]:
    """Keep live RSS/headroom checks while allowing explicitly retired children.

    Used only after a valid terminal task sample and acknowledgement. Liquid's
    existing reader still rejects missing or ambiguous process data; absent
    VmRSS is allowed only for a proved retired descendant, never the worker.
    Optional diagnostics describe a failed read without changing its values.
    The existing RSS reader supplies bounded context from those same reads.
    """
    try:
        _, available = supervisor.sample_resources(None)
    except (OSError, ValueError, RuntimeError, ImportError) as error:
        if diagnostic is not None:
            diagnostic.update(_cleanup_reader_diagnostic(error, "effective_headroom"))
        raise
    if type(available) is not int or available < 2 * supervisor.GIB or pid is None:
        return None, available
    rss_diagnostic = {} if diagnostic is not None else None
    try:
        rss = (isolation._process_tree_rss(pid) if rss_diagnostic is None else
               isolation._process_tree_rss(pid, diagnostic=rss_diagnostic))
    except (OSError, ValueError, RuntimeError, ImportError) as error:
        # Preserve the headroom already observed, including when the worker
        # exits during this read. The controller must prove that exit before
        # accepting unavailable RSS; a live or ambiguous tree still fails.
        rss = None
        if diagnostic is not None:
            diagnostic.update(_cleanup_reader_diagnostic(error, "process_tree_rss"))
            if rss_diagnostic:
                diagnostic["process_tree"] = rss_diagnostic
    return rss, available


def supervise_native_arm(work: Path, inputs: dict, index: int, directory: Path, *, spawn,
                         budget_end: float, sample=supervisor.sample_resources,
                         cleanup_sample=None,
                         limits=supervisor.Limits(), ledger_contract: ledger.LedgerContract | None = None,
                         observation_kind: str = "native_greedy_arm_observation",
                         supervision_kind: str = "native_greedy_process_supervision") -> dict:
    """Native sibling of fixture supervision; only the caller supplies a launcher."""
    plan_value, rows, states = ledger._state(work, inputs, contract=ledger_contract)
    if type(index) is not int or not 0 <= index < len(rows) or states[index] != "unstarted":
        raise ValueError("native arm is not an unstarted frozen slot")
    if any(row["status"] != "completed" for row in rows[:index]):
        raise ValueError("prior native arm is incomplete")
    if index:
        prior = _json(directory.parent / f"{index - 1:03d}" / "supervision.json")
        if prior.get("cleanup_confirmed") is not True or prior.get("rest_completed") is not True:
            raise ValueError("prior native cleanup and rest are unconfirmed")
    start = time.monotonic()
    report = {"evidence_kind": supervision_kind, "admission": "none",
              "ordinal": index, "status": "not_attempted", "reason": None,
              "cleanup_confirmed": False, "rest_completed": False, "child_exit_code": None,
              "observed_peak_rss_bytes": None, "minimum_observed_available_bytes": None,
              "terminal_resource_observation": None, "resource_samples": [],
              "cleanup_exit_observation": None, "resource_observation_error": None,
              "parent_failure": None, "terminal_evidence_error": None,
              "sample_interval_seconds": limits.poll_seconds, "ready_observed": False}
    needed = limits.ready_seconds + limits.task_seconds + limits.cleanup_seconds + limits.rest_seconds
    try:
        _, available = sample(None)
    except (OSError, ValueError, RuntimeError, ImportError):
        available = None
    if (type(budget_end) not in (int, float) or not math.isfinite(budget_end) or budget_end - start < needed
            or type(available) is not int or available < 12 * supervisor.GIB
            or shutil.disk_usage(directory).free < 4 * supervisor.GIB):
        report["reason"] = "native_preflight_capacity_or_remaining_budget_unavailable"
        ledger._put(directory / "supervision.json", report)
        return report
    report["minimum_observed_available_bytes"] = available
    ledger.start_arm(work, inputs, index, contract=ledger_contract)
    child, owned, ready_at, cleanup_at = None, False, None, None
    failure, status = None, "failed"

    def exited_during_sample() -> bool:
        if child.poll() is None:
            return False
        if cleanup_at is not None:
            # The departed worker has no live root RSS. Observe headroom once
            # without its PID; final group/exit/terminal proof remains required.
            # This is not a retry of a missing active-process measurement.
            _, headroom = sample(None)
            report["cleanup_exit_observation"] = {"child_exit_code": child.poll(),
                                                  "available_bytes": headroom if type(headroom) is int and headroom >= 0 else None,
                                                  "observed_at": time.monotonic()}
            if type(headroom) is int and headroom >= 0:
                report["minimum_observed_available_bytes"] = min(report["minimum_observed_available_bytes"], headroom)
            if type(headroom) is not int or headroom < 2 * supervisor.GIB:
                raise ValueError("native cleanup headroom unavailable or below bound")
        return True

    try:
        child = spawn()
        if not isinstance(child, subprocess.Popen) or not supervisor._owned_group(child):
            raise ValueError("native worker ownership unavailable")
        owned = True
        while True:
            now = time.monotonic()
            if child.poll() is not None:
                break
            if now >= budget_end - limits.cleanup_seconds - limits.rest_seconds:
                status, failure = "timed_out", "overall_deadline_exhausted"
                break
            if cleanup_at is not None:
                phase_end, phase = cleanup_at + limits.cleanup_seconds, "cleanup"
            elif ready_at is not None:
                phase_end, phase = ready_at + limits.task_seconds, "task"
            else:
                phase_end, phase = start + limits.ready_seconds, "ready"
            if now >= phase_end:
                status, failure = "timed_out", phase + "_deadline_exhausted"
                break
            reader_diagnostic = {}
            try:
                if cleanup_at is None:
                    rss, available = sample(child.pid)
                elif cleanup_sample is None:
                    rss, available = sample_cleanup_resources(child.pid, diagnostic=reader_diagnostic)
                else:
                    rss, available = cleanup_sample(child.pid)
            except (OSError, ValueError, RuntimeError, ImportError) as error:
                report["resource_observation_error"] = {"phase": phase, "kind": type(error).__name__}
                if reader_diagnostic:
                    report["resource_observation_error"]["reader_diagnostic"] = reader_diagnostic
                # Cleanup's reader returns known headroom alongside unknown
                # RSS. An exception here cannot establish that headroom and
                # must not be retried after a coincident worker exit.
                if cleanup_at is None and exited_during_sample():
                    continue
                raise ValueError("native resource observation unavailable")
            if type(rss) is not int or rss < 0 or type(available) is not int or available < 0:
                report["resource_observation_error"] = {
                    "phase": phase, "kind": "invalid_resource_tuple",
                    "rss_bytes": rss if type(rss) is int and rss >= 0 else None,
                    "available_bytes": available if type(available) is int and available >= 0 else None,
                }
                if reader_diagnostic:
                    report["resource_observation_error"]["reader_diagnostic"] = reader_diagnostic
                if type(rss) is int and rss >= 0:
                    report["observed_peak_rss_bytes"] = max(report["observed_peak_rss_bytes"] or 0, rss)
                if type(available) is int and available >= 0:
                    report["minimum_observed_available_bytes"] = min(report["minimum_observed_available_bytes"], available)
                if ((type(rss) is int and rss > 8 * supervisor.GIB)
                        or (type(available) is int and 0 <= available < 2 * supervisor.GIB)):
                    raise ValueError("native resource bound exceeded")
                if cleanup_at is not None and (type(available) is not int or available < 0):
                    raise ValueError("native cleanup headroom unavailable")
                if cleanup_at is not None and exited_during_sample():
                    continue
                raise ValueError("native resource observation unavailable")
            report["resource_samples"].append([now - start, rss, available])
            report["observed_peak_rss_bytes"] = max(report["observed_peak_rss_bytes"] or 0, rss)
            report["minimum_observed_available_bytes"] = min(report["minimum_observed_available_bytes"], available)
            if rss > 8 * supervisor.GIB or available < 2 * supervisor.GIB:
                raise ValueError("native resource bound exceeded")
            log = directory / "server.log"
            if log.exists() and log.stat().st_size > 4 * MAX_JSON_BYTES:
                raise ValueError("native diagnostic bound exceeded")
            if ready_at is None and (directory / "ready.json").exists():
                readiness = _json(directory / "ready.json")
                observed_time = readiness["ready_at"]
                if type(observed_time) not in (int, float) or not start <= observed_time <= time.monotonic():
                    raise ValueError("worker readiness clock differs")
                ready_at = observed_time
                report["ready_observed"] = True
            finished = directory / "task-finished.json"
            if cleanup_at is None and finished.exists():
                completion = _json(finished)
                if (ready_at is None or completion.get("ordinal") != index
                        or type(completion.get("finished_at")) not in (int, float)
                        or not ready_at <= completion["finished_at"] <= time.monotonic()
                        or completion["finished_at"] > ready_at + limits.task_seconds):
                    raise ValueError("native terminal task clock differs")
                # This sample must occur after the task-finished marker was
                # read, not before a concurrent worker publishes that marker.
                rss, available = sample(child.pid)
                observed_at = time.monotonic()
                if (type(rss) is not int or rss < 0 or rss > 8 * supervisor.GIB
                        or type(available) is not int or available < 2 * supervisor.GIB):
                    raise ValueError("native terminal resource bound unavailable or exceeded")
                report["resource_samples"].append([observed_at - start, rss, available])
                report["observed_peak_rss_bytes"] = max(report["observed_peak_rss_bytes"] or 0, rss)
                report["minimum_observed_available_bytes"] = min(report["minimum_observed_available_bytes"], available)
                report["terminal_resource_observation"] = {"rss_bytes": rss, "available_bytes": available,
                                                            "observed_at": observed_at}
                ledger._put(directory / "resource-ack.json", {"ordinal": index, "resource_limits_passed": True,
                                                               "task_finished_sha256": _digest(completion)})
                cleanup_at = observed_at
            time.sleep(limits.poll_seconds)
    except (Exception, KeyboardInterrupt) as error:
        status = "cancelled" if isinstance(error, KeyboardInterrupt) else "failed"
        failure = type(error).__name__ + ": " + str(error)[:240]
    finally:
        try:
            if isinstance(child, subprocess.Popen):
                report["cleanup_confirmed"] = supervisor._cleanup(child, owned, limits.cleanup_seconds)
                report["child_exit_code"] = child.poll()
            if report["cleanup_confirmed"]:
                rest_start = time.monotonic()
                time.sleep(limits.rest_seconds)
                report["rest_seconds_observed"] = time.monotonic() - rest_start
                report["rest_completed"] = report["rest_seconds_observed"] >= limits.rest_seconds
        except KeyboardInterrupt:
            status, failure = "unknown", "native_cleanup_or_rest_interrupted"
    empty = ledger._empty if ledger_contract is None else ledger_contract.empty
    record = empty(plan_value["arms"][index], True)
    worker_path = directory / "worker-result.json"
    # A measured parent stop is independent of the worker's terminal JSON.
    # Snapshot it before reading that JSON: an invalid worker record cannot
    # supply a substitute failure reason or erase an already observed breach.
    if failure is not None and status in ("failed", "timed_out", "cancelled"):
        report["parent_failure"] = {"status": status, "reason": failure}
    try:
        value = _json(worker_path)
        if (value.get("evidence_kind") != observation_kind or value.get("ordinal") != index
                or value.get("native_qualification") is not False or value.get("admission") != "none"):
            raise ValueError("native worker identity differs")
        record = _decoded_record(value)
        if record["status"] not in ("completed", "failed", "timed_out", "cancelled", "unknown"):
            raise ValueError("started native worker cannot claim an unexecuted status")
        if failure is None:
            status, failure = record["status"], record["reason"]
        if status == "completed" and (report["child_exit_code"] != 0 or not report["ready_observed"]
                or value.get("server_cleanup_confirmed") is not True
                or value.get("terminal_resource_acknowledged") is not True
                or report["terminal_resource_observation"] is None):
            status, failure = "unknown", "native_terminal_resource_or_cleanup_proof_incomplete"
        record.update(status=status, reason=failure)
        recovered = ledger.recover(work, inputs, contract=ledger_contract)
        recovered[index] = record
        (summarize_evidence if ledger_contract is None else ledger_contract.validate)(inputs, recovered)
    except (OSError, ValueError, TypeError, KeyError) as error:
        report["terminal_evidence_error"] = {
            "kind": type(error).__name__, "reason": "native_terminal_evidence_unavailable_or_invalid"}
        if report["parent_failure"] is not None:
            status, failure = report["parent_failure"]["status"], report["parent_failure"]["reason"]
        else:
            status, failure = "unknown", "native_terminal_evidence_unavailable_or_invalid"
        record = empty(plan_value["arms"][index], True)
    if report["cleanup_confirmed"] is not True or report["rest_completed"] is not True:
        status, failure = "unknown", "native_cleanup_or_rest_unconfirmed"
    record.update(status=status, reason=failure)
    report.update(status=status, reason=failure, elapsed_seconds=time.monotonic() - start)
    ledger._put(directory / "supervision.json", report)
    ledger.finish_arm(work, inputs, index, record, contract=ledger_contract)
    return report


def _bound_context(work: Path) -> tuple[dict, dict, str]:
    source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT):
        raise ValueError("received clean native checkout required")
    environment = dict(os.environ)
    event = _json(Path(environment["GITHUB_EVENT_PATH"]))
    context = github_context(event, environment, source)
    if (work.resolve().parent != Path(environment["RUNNER_TEMP"]).resolve()
            or work.name != "paired-greedy-" + context["run_id"]):
        raise ValueError("fresh owned native work path required")
    return context, environment, source


def worker(work: Path, index: int, end: float) -> int:
    if not NATIVE_GREEDY_ENABLED:
        raise ValueError("native greedy execution is held")
    condition = read_condition()
    readiness = load_readiness(condition)
    _bound_context(work)
    if type(end) not in (int, float) or not 0 < end - time.monotonic() <= 3300:
        raise ValueError("native worker overall deadline unavailable")
    inputs = read_inputs()
    decoder_rows = validated_decoder_metadata(work / "evidence")
    _, _, states = ledger._state(work / "evidence/ledger", inputs)
    if type(index) is not int or not 0 <= index < 64 or states[index] != "started":
        raise ValueError("native worker lacks its durable frozen start")
    directory = work / "evidence/arms" / f"{index:03d}"
    home = work / "private" / f"home-{index:03d}"
    launch = session.prepare_launch(inputs, index, work / "private/runtime/llama-b13358",
                                    work / "private/assets", home)
    if _json(directory / "launch.json") != launch:
        raise ValueError("native prepared launch changed")
    metadata = _json(work / "evidence/metadata-target.json")["tokenizer_witness"]
    fixture = adapter.arm_plan(inputs, index)["fixture_id"]
    prior = {key: readiness["prompt_witnesses"][fixture][key]
             for key in ("rendered_prompt_sha256", "prompt_ids_sha256")}
    result = worker_core(inputs, index, metadata, launch, directory, budget_end=end, prior_prompt=prior,
                         decoded=decoder_rows[adapter.arm_plan(inputs, index)["method"]])
    return 0 if result["record"]["status"] == "completed" else 1


def run_arms(work: Path, inputs: dict, runtime: Path, assets: Path, end: float) -> dict | None:
    evidence = work / "evidence"
    arms = evidence / "arms"
    arms.mkdir()
    for index in range(64):
        # Reserve space for terminal summaries before starting another arm.
        used = sum(path.stat().st_size for path in evidence.rglob("*.json") if path.is_file())
        if used > 3 * MAX_JSON_BYTES:
            raise ValueError("native evidence budget reserved for complete denominator and terminal summary")
        directory = arms / f"{index:03d}"
        directory.mkdir()
        home = work / "private" / f"home-{index:03d}"
        home.mkdir()
        launch = session.prepare_launch(inputs, index, runtime, assets, home)
        ledger._put(directory / "launch.json", launch)

        def spawn():
            environment = {"PATH": "/usr/bin:/bin", "HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1",
                           "PYTHONPATH": str(ROOT) + os.pathsep + str(ROOT / "src")}
            allowed = ("GITHUB_ACTIONS", "GITHUB_REPOSITORY", "GITHUB_REPOSITORY_ID", "GITHUB_EVENT_NAME",
                       "GITHUB_REF", "GITHUB_RUN_ATTEMPT", "GITHUB_SHA", "GITHUB_EVENT_PATH", "GITHUB_RUN_ID",
                       "RUNNER_TEMP", "RUNNER_OS", "RUNNER_ARCH", "RUNNER_ENVIRONMENT", "DECISION_RUNNER_LABEL")
            environment.update({key: os.environ[key] for key in allowed if key in os.environ})
            with (directory / "worker.log").open("xb") as stream:
                return subprocess.Popen([sys.executable, "-B", "-m", SOURCE_MODULE, "worker", "--work", str(work),
                                         "--ordinal", str(index), "--budget-end", str(end)],
                                        cwd=ROOT, env=environment, stdin=subprocess.DEVNULL,
                                        stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)

        report = supervise_native_arm(evidence / "ledger", inputs, index, directory,
                                      spawn=spawn, budget_end=end)
        if report["status"] != "completed":
            return report
    return None


def execute(work: Path) -> int:
    if not NATIVE_GREEDY_ENABLED:
        raise ValueError("native greedy execution is held")
    condition = read_condition()
    readiness = load_readiness(condition)
    if tuple(sys.version_info[:2]) != (3, 12):
        raise ValueError("received Python 3.12 preparation environment required")
    context, _, _ = _bound_context(work)
    end = time.monotonic() + 3300
    work.mkdir()
    evidence = work / "evidence"
    evidence.mkdir()
    inputs = read_inputs()
    ledger.initialize(evidence / "ledger", inputs)
    ledger._put(evidence / "plan.json", plan())
    report = {"evidence_kind": "native_greedy_condition_receipt", "condition_sha256": CONDITION_SHA256,
              "context": context, "status": "not_attempted", "preparation_status": "not_attempted",
              "failure": None, "planned_pairs": 32, "planned_arm_slots": 64,
              "load_readiness": readiness["receipt"], "temporary_assets_removed": None,
              "native_qualification": False, "admission": "none"}
    checkpoint(evidence / "receipt.json", report, exclusive=True)
    old_handler = signal.getsignal(signal.SIGTERM)

    def interrupted(signum, frame):
        raise KeyboardInterrupt("native greedy condition interrupted")

    signal.signal(signal.SIGTERM, interrupted)
    try:
        inventory = collect_inventory("github-ubuntu-24-native-greedy")
        ledger._put(evidence / "device-inventory.json", inventory)
        observed = acquisition.capacity(work, inventory)
        ledger._put(evidence / "capacity.json", observed)
        if not observed["passed"]:
            raise ValueError("native fixed runner capacity unavailable")
        report["preparation_status"] = "started"
        checkpoint(evidence / "receipt.json", report)
        runtime, assets, _ = acquisition._prepare(work, acquisition.read_condition(), end)
        prepare_decoder_metadata(work, end)
        validated_decoder_metadata(evidence)
        ledger._put(evidence / "rights-review.json", {
            "scope": condition["purpose"], "intended_use_confirmation": condition["intended_use_confirmation"],
            "licence_sha256": acquisition.read_condition()["licence"]["sha256"],
            "condition_sha256": CONDITION_SHA256, "source_revision": context["checked_out_source_sha"],
            "basis": "received intended-use declaration and exact per-asset licence verification",
            "admission": "none"})
        report["preparation_status"] = "completed"
        checkpoint(evidence / "receipt.json", report)
        terminal = run_arms(work, inputs, runtime, assets, end)
        if terminal is not None:
            report["failure"] = terminal["reason"] or "native_arm_incomplete"
    except (Exception, KeyboardInterrupt) as error:
        report["failure"] = type(error).__name__ + ": " + str(error)[:240]
        if report["preparation_status"] != "completed":
            report["preparation_status"] = "unknown" if isinstance(error, KeyboardInterrupt) else "failed"
    finally:
        shutil.rmtree(work / "private", ignore_errors=True)
        report["temporary_assets_removed"] = not (work / "private").exists()
        checkpoint(evidence / "receipt.json", report)
        signal.signal(signal.SIGTERM, old_handler)
    result = finalize(work)
    return 0 if result is not None and result["status"] == "completed" else 1


def _observed_runtime_identity(evidence: Path, manifest: dict) -> dict:
    """Common retained device, capacity, runtime and manifest identity checks."""
    inventory = validate_inventory(_json(evidence / "device-inventory.json"))
    manifest_path = evidence / "evidence-manifest.json"
    if _json(manifest_path) != manifest:
        raise ValueError("published native manifest differs")
    manifest_sha256 = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    capacity = _json(evidence / "capacity.json")
    runtime = _json(evidence / "runtime.json")
    prior = acquisition.read_condition()
    if (capacity.get("passed") is not True or runtime.get("archive_verified") is not True
            or runtime.get("attestation_command_passed") is not True
            or any(runtime.get(key) != value for key, value in prior["runtime"].items())
            or "1.1.1-dev" not in (evidence / "runtime-version.log").read_text()
            or inventory["os"]["name"] != "linux"
            or inventory["os"]["version"]["value"] != "24.04"
            or inventory["cpu"]["architecture"]["value"] != "x86_64"
            or inventory["cpu"]["affinity_count"]["value"] != 4
            or capacity.get("architecture") != "x86_64" or capacity.get("affinity_count") != 4
            or type(capacity.get("effective_available_memory_bytes")) is not int
            or capacity["effective_available_memory_bytes"] < 12 * supervisor.GIB
            or type(capacity.get("working_disk_free_bytes")) is not int
            or capacity["working_disk_free_bytes"] < 4 * supervisor.GIB):
        raise ValueError("observed native identity prerequisites incomplete")
    return {"inventory": inventory, "prior": prior, "manifest_sha256": manifest_sha256,
            "inventory_sha256": hashlib.sha256((evidence / "device-inventory.json").read_bytes()).hexdigest()}


def _observed_identity(evidence: Path, manifest: dict, *, condition_sha256: str = CONDITION_SHA256,
                       condition: dict | None = None) -> dict:
    """Reuse actual runtime/asset/device/rights checks for a separate condition.

    The caller supplies its received condition identity. This creates no arm
    outcomes or qualification and does not infer a verifier branch execution.
    """
    condition = read_condition() if condition is None else condition
    common = _observed_runtime_identity(evidence, manifest)
    validated_decoder_metadata(evidence)
    prior = common["prior"]
    records = {role: _json(evidence / ("metadata-" + role + ".json")) for role in adapter.ASSETS}
    for role, value in records.items():
        if (value.get("evidence_kind") != "observed_read_only_gguf_metadata"
                or value.get("asset") != adapter._asset(role)
                or value.get("licence_sha256") != prior["licence"]["sha256"]
                or value.get("reader_revision") != adapter.RUNTIME_REVISION):
            raise ValueError("observed native asset identity differs")
        adapter.template_projection(value["tokenizer_witness"], required=True)
    target = records["target"]["tokenizer_witness"]
    rights = _json(evidence / "rights-review.json")
    if (rights.get("condition_sha256") != condition_sha256
            or rights.get("intended_use_confirmation") != condition["intended_use_confirmation"]
            or rights.get("licence_sha256") != prior["licence"]["sha256"]):
        raise ValueError("received rights declaration binding differs")
    return {**common, "records": records, "target": target}


def _observed_headers(evidence: Path, report: dict, manifest: dict) -> list[dict]:
    """Build v1 identity fields only when the corresponding observations exist."""
    identity = _observed_identity(evidence, manifest)
    inventory, records, target, prior = (identity[key] for key in ("inventory", "records", "target", "prior"))
    manifest_sha256 = identity["manifest_sha256"]
    inputs = read_inputs()
    frozen = adapter.build_plan(inputs)
    inventory_hash = identity["inventory_sha256"]
    headers = []
    for condition in frozen["conditions"]:
        method = condition["method"]
        base_ordinal = next(i for i, row in enumerate(adapter.planned_arms(inputs))
                            if row["method"] == method and row["arm"] == "baseline")
        draft_ordinal = next(i for i, row in enumerate(adapter.planned_arms(inputs))
                             if row["method"] == method and row["arm"] == "accelerated")
        config = lambda ordinal: {key: adapter.arm_plan(inputs, ordinal)[key]
                                  for key in ("common_args", "draft_args", "completion_settings")}
        header = {
            "profile": "paired-decoder-qualification", "schema_version": 1,
            "evidence_kind": "observed", "admission": "none", "data_class": "synthetic",
            "task_id": frozen["protocol_id"],
            "target": {"id": frozen["target"]["id"], "revision": frozen["target"]["revision"],
                       "representation": "gguf", "quantisation": frozen["target"]["quantisation"],
                       "asset_manifest_sha256": _digest(records["target"]["asset"]),
                       "licence_sha256": records["target"]["licence_sha256"],
                       "tokenizer_sha256": target["tokenizer_sha256"],
                       "chat_template_sha256": target["chat_template_sha256"]},
            "hardware": {"os": inventory["os"]["name"], "os_version": inventory["os"]["version"]["value"],
                         "architecture": inventory["cpu"]["architecture"]["value"],
                         "device_class": "github_standard_public_cpu", "accelerator": "cpu_only_condition",
                         "driver_version": None, "memory_bytes": inventory["memory"]["os_visible_total_bytes"]["value"],
                         "gpu_memory_bytes": None, "device_observation_sha256": inventory_hash},
            "runtime": {"name": "llama.cpp", "version": prior["runtime"]["observed_version"],
                        "source_revision": adapter.RUNTIME_REVISION, "build_sha256": adapter.BINARY_SHA256,
                        "environment_sha256": _digest({"device": inventory_hash, "native_manifest": manifest_sha256})},
            "conditions": {"mode": "greedy", "context_tokens": 2048, "max_output_tokens": 128, "batch_size": 1,
                           "shared_config_sha256": _digest(list(adapter.COMMON_ARGS)),
                           "sampling_config_sha256": _digest(adapter.COMPLETION),
                           "fidelity_protocol_sha256": frozen["input_sha256"]["protocol"]},
            "baseline": {"decoder": "standard", "config_sha256": _digest(config(base_ordinal))},
            "accelerated": {"decoder": method, "verifier": "single_path",
                            "config_sha256": _digest(config(draft_ordinal)),
                            "drafter": {"id": condition["drafter_id"], "revision": condition["drafter_revision"],
                                        "target_id": frozen["target"]["id"], "target_revision": frozen["target"]["revision"],
                                        "representation": "gguf", "quantisation": condition["drafter_quantisation"],
                                        "asset_manifest_sha256": _digest(records[method]["asset"]),
                                        "licence_sha256": records[method]["licence_sha256"]}},
            "provenance": {"source_revision": report["context"]["checked_out_source_sha"],
                           "protocol_sha256": frozen["input_sha256"]["protocol"],
                           "fixture_manifest_sha256": _digest({key: frozen["input_sha256"][key]
                                                              for key in ("fixtures", "references")}),
                           "evidence_manifest_sha256": manifest_sha256,
                           "rights_review_sha256": hashlib.sha256((evidence / "rights-review.json").read_bytes()).hexdigest(),
                           "collector_version": "paired-decoder-native-greedy/v1", "evaluated_at": report["evaluated_at"]},
            "schedule": condition["schedule"],
        }
        headers.append(header)
    return headers


def bind_observed_receipts(evidence: Path, inputs: dict, report: dict, manifest: dict) -> list[dict]:
    records = ledger.recover(evidence / "ledger", inputs)
    rows = summarize_evidence(inputs, records)["observations"]
    for index, row in enumerate(rows):
        if row["status"] == "not_attempted":
            continue
        directory = evidence / "arms" / f"{index:03d}"
        if row["status"] == "completed":
            observation = _json(directory / "worker-result.json")
            proof = _json(directory / "supervision.json")
            launch = _json(directory / "launch.json")
            transcript = []
            for step_index in range(4):
                step = _json(directory / f"step-{step_index:03d}.json")
                raw = base64.b64decode(step["raw_response_base64"], validate=True)
                if len(raw) != step["response_bytes"] or hashlib.sha256(raw).hexdigest() != step["response_sha256"]:
                    raise ValueError("native transaction bytes differ")
                transcript.append({"path": step["path"], "request": step["request"], "response": raw})
            metadata = _json(evidence / "metadata-target.json")["tokenizer_witness"]
            replay = adapter.replay_fixture_arm(inputs, index, metadata, transcript, records[index]["whole_task_ms"])
            properties = load.load_properties_witness(_strict_json(transcript[0]["response"]), metadata, launch)
            expected = adapter.arm_plan(inputs, index)
            argv = [launch["executable"]["local_path"], *expected["common_args"],
                    "--model", launch["assets"]["target"]["local_path"], *expected["draft_args"]]
            if expected["drafter"] is not None:
                argv += ["--model-draft", launch["assets"]["drafter"]["local_path"]]
            finished = _json(directory / "task-finished.json")
            ack = _json(directory / "resource-ack.json")
            terminal = proof.get("terminal_resource_observation") or {}
            libraries = observation.get("mapped_libraries")
            valid_libraries = (isinstance(libraries, list) and bool(libraries) and all(
                isinstance(row, dict) and isinstance(row.get("path"), str) and bool(row["path"])
                and type(row.get("size_bytes")) is int and row["size_bytes"] > 0
                and isinstance(row.get("sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) is not None
                for row in libraries))
            # The replay's record is the common validation result. Its fixture
            # evidence label is never reused as the native provenance label.
            if (replay["record"] != records[index] or _decoded_record(observation) != records[index]
                    or observation.get("launch_sha256") != _digest(launch)
                    or observation.get("properties") != properties
                    or launch.get("arm_plan_sha256") != _digest(expected) or launch.get("argv") != argv
                    or launch.get("runtime_revision") != adapter.RUNTIME_REVISION
                    or launch["executable"].get("sha256") != adapter.BINARY_SHA256
                    or observation.get("server_cleanup_confirmed") is not True
                    or observation.get("terminal_resource_acknowledged") is not True
                    or len(observation.get("process_affinity") or []) != 4
                    or not valid_libraries or observation.get("mapped_libraries_sha256") != _digest(libraries)
                    or observation.get("decoder_startup") != decoder_startup(
                        directory / "server.log", expected["decoder_mode"],
                        validated_decoder_metadata(evidence)[expected["method"]])
                    or finished.get("record_sha256") != _digest(_encoded_record(records[index]))
                    or ack.get("task_finished_sha256") != _digest(finished)
                    or ack.get("resource_limits_passed") is not True or ack.get("ordinal") != index
                    or type(terminal.get("rss_bytes")) is not int or not 0 <= terminal["rss_bytes"] <= 8 * supervisor.GIB
                    or type(terminal.get("available_bytes")) is not int or terminal["available_bytes"] < 2 * supervisor.GIB
                    or type(terminal.get("observed_at")) not in (int, float)
                    or not terminal["observed_at"] >= finished["finished_at"]
                    or proof.get("evidence_kind") != "native_greedy_process_supervision"
                    or proof.get("ready_observed") is not True or type(proof.get("child_exit_code")) is not int
                    or proof["child_exit_code"] != 0
                    or proof.get("status") != "completed" or proof.get("cleanup_confirmed") is not True
                    or proof.get("rest_completed") is not True or proof.get("terminal_resource_observation") is None):
                raise ValueError("completed native arm lacks matching process/transaction proof")
    receipts = []
    for header in _observed_headers(evidence, report, manifest):
        method = header["accelerated"]["decoder"]
        selected = {(row["pair_id"], row["arm"]): (index, row) for index, row in enumerate(rows)
                    if row["method"] == method}
        observations = []
        for pair in header["schedule"]:
            output = {"pair_id": pair["pair_id"]}
            for arm in ARMS:
                index, row = selected[pair["pair_id"], arm]
                portable = ledger._portable(row)
                path = evidence / "ledger" / f"{index:03d}.result.json"
                portable["receipt_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
                proof_path = evidence / "arms" / f"{index:03d}" / "supervision.json"
                if row["status"] not in ("not_attempted", "unsupported") and proof_path.exists():
                    portable["metrics"]["peak_ram_bytes"] = _json(proof_path)["observed_peak_rss_bytes"]
                output[arm] = portable
            observations.append(output)
        header["observations"] = observations
        validate_and_summarize(header)
        receipts.append(header)
    return receipts


def finalize(work: Path) -> dict | None:
    """Reconstruct every scheduled slot after success, interruption or failure."""
    evidence = work / "evidence"
    path = evidence / "receipt.json"
    if not path.exists():
        return None
    report = _json(path)
    inputs = read_inputs()
    records = ledger.recover(evidence / "ledger", inputs)
    summary = summarize_evidence(inputs, records)
    report["evaluated_at"] = report.get("evaluated_at") or datetime.now(timezone.utc).isoformat()
    report["completed_arm_slots"] = sum(row["status"] == "completed" for row in records)
    report["planned_arm_slots"] = len(records)
    report["conditions"] = summary["conditions"]
    report["native_qualification"] = False
    report["admission"] = "none"
    known_responses, unknown_dispatches = 0, 0
    for index, record in enumerate(records):
        if record["status"] == "not_attempted":
            continue
        worker_result = evidence / "arms" / f"{index:03d}" / "worker-result.json"
        try:
            attempts = _json(worker_result).get("completion_attempts")
        except (OSError, ValueError):
            attempts = None
        known_responses += type(attempts) is int and attempts == 1
        unknown_dispatches += attempts is None
    report["completion_requests_with_received_response"] = known_responses
    report["completion_dispatches_unknown"] = unknown_dispatches
    report["inference_executed"] = (True if report["completed_arm_slots"] else
                                     None if known_responses or unknown_dispatches else False)
    complete = (report["completed_arm_slots"] == 64 and report.get("preparation_status") == "completed"
                and report.get("temporary_assets_removed") is True and report.get("failure") is None)
    report["status"] = ("completed" if complete else "unknown" if
                        any(row["status"] == "unknown" for row in records)
                        or report.get("temporary_assets_removed") is not True else "failed")
    report["canary_fidelity_complete"] = complete and all(
        row["token_fidelity_complete"] and row["matching_stop_type_pairs"] == row["planned_pairs"]
        and row["all_accelerated_completed_with_draft_activity"] for row in summary["conditions"])
    excluded = {"receipt.json", "evidence-manifest.json", "native-summary.json",
                "dflash2-receipt.json", "dspark-receipt.json"}
    files = [_file_identity(item, evidence) for item in sorted(evidence.rglob("*"))
             if item.is_file() and not item.is_symlink() and item.suffix in (".json", ".log")
             and not (item.parent == evidence and item.name in excluded)]
    manifest = {"evidence_kind": "observed_native_greedy_evidence_manifest", "admission": "none",
                "native_qualification": False, "condition_sha256": CONDITION_SHA256,
                "frozen_plan_sha256": _digest(adapter.build_plan(inputs)), "files": files,
                "logs": "full local file digests; only labelled bounded excerpts are exported",
                "transport_retention": "successful HTTP bodies only; transport/non-200 failures retain reasons and bounded diagnostics, not a complete error response body",
                "resources": "sampled worker-and-server process-tree RSS, not a measured true peak",
                "template_identity_semantics": {
                    "v1_target_chat_template_sha256": "raw GGUF tokenizer.chat_template UTF-8 bytes",
                    "runtime_effective_template": "separately bound in raw props and each worker properties.runtime_chat_template",
                    "relationship": "exact pinned lexer projection; neither digest is substituted for the other"},
                "collector_source_sha256": {str(item.relative_to(ROOT)): hashlib.sha256(item.read_bytes()).hexdigest()
                    for item in (Path(__file__), Path(acquisition.__file__), Path(adapter.__file__),
                                 Path(session.__file__), Path(ledger.__file__), Path(supervisor.__file__),
                                 Path(isolation.__file__), Path(isolation.capacity.__file__))}}
    checkpoint(evidence / "evidence-manifest.json", manifest)
    checkpoint(evidence / "native-summary.json", summary)
    report["evidence_manifest_sha256"] = hashlib.sha256((evidence / "evidence-manifest.json").read_bytes()).hexdigest()
    report["native_evidence_files_stable"] = all(item["stable_bytes"] for item in files)
    if not report["native_evidence_files_stable"]:
        report["status"] = "unknown"
        report["canary_fidelity_complete"] = False
    report["portable_receipts"] = []
    report["portable_receipt_failure"] = None
    if report.get("preparation_status") == "completed":
        try:
            receipts = bind_observed_receipts(evidence, inputs, report, manifest)
            for receipt in receipts:
                target = evidence / (receipt["accelerated"]["decoder"] + "-receipt.json")
                checkpoint(target, receipt)
                report["portable_receipts"].append(_file_identity(target, evidence))
        except (OSError, ValueError, TypeError, KeyError) as error:
            report["portable_receipt_failure"] = type(error).__name__ + ": " + str(error)[:240]
            report["status"] = "unknown"
            report["canary_fidelity_complete"] = False
    # A complete local result cannot claim complete retained evidence if the
    # existing logs-only export limit would omit a JSON file.
    json_files = [item for item in evidence.rglob("*.json") if item.is_file()]
    report["json_export_within_bound"] = (all(item.stat().st_size <= MAX_JSON_BYTES for item in json_files)
                                          and sum(item.stat().st_size for item in json_files) < MAX_EVIDENCE_BYTES - 32768)
    if not report["json_export_within_bound"]:
        report["status"] = "unknown"
        report["canary_fidelity_complete"] = False
    checkpoint(path, report)
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("plan")
    metadata_command = commands.add_parser("decoder-metadata")
    for name in ("source", "assets", "evidence", "output"):
        metadata_command.add_argument("--" + name, type=Path, required=True)
    for name in ("run", "worker", "report"):
        command = commands.add_parser(name)
        command.add_argument("--work", type=Path, required=True)
        if name == "worker":
            command.add_argument("--ordinal", type=int, required=True)
            command.add_argument("--budget-end", type=float, required=True)
    args = parser.parse_args(argv)
    if args.command == "plan":
        print(json.dumps(plan(), sort_keys=True, allow_nan=False))
        return 0
    if args.command == "decoder-metadata":
        decoder_metadata(args.source, args.assets, args.evidence, args.output)
        return 0
    if args.command == "run":
        return execute(args.work.resolve())
    if args.command == "worker":
        return worker(args.work.resolve(), args.ordinal, args.budget_end)
    finalize(args.work)
    return 0 if acquisition.emit_evidence(args.work) else 1


if __name__ == "__main__":
    raise SystemExit(main())
