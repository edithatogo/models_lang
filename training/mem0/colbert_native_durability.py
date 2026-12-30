"""Held, fixed ColBERT persistence experiment; no task-quality admission."""
from __future__ import annotations

import argparse
import base64
from dataclasses import asdict
import hashlib
import importlib
import importlib.metadata
import io
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import selectors
import signal
import shutil
import stat
import subprocess
import sys
import time
from urllib.parse import unquote, urlparse
from urllib.request import urlopen
import zipfile


ROOT = Path(__file__).resolve().parents[2]
PHASES = ("seed", "reopen", "replace", "delete_one", "interrupt_update", "recover", "delete_all")
CONDITION_PATH = "training/mem0/colbert_native_condition.json"
SOURCES_PATH = "training/mem0/colbert_native_sources.json"
MODEL_ID = "LiquidAI/LFM2-ColBERT-350M"
MODEL_REVISION = "9d727d7964d3e4fd093a0f01c7287ae814264e31"
LICENCE_SHA256 = "4d28ca14dedc0b3d0fcc2b3339f0e79931faa33874f3d24f522183a8fc70068c"
OBSERVED_TORCH_CPU = {
    "package": "torch", "version": "2.11.0+cpu",
    "filename": "torch-2.11.0+cpu-cp312-cp312-manylinux_2_28_x86_64.whl", "bytes": 190312281,
    "sha256": "f82e2ae20c1545bb03997d1cc3143d94e14b800038669ee1aca45808a9acc338",
    "url": "https://download-r2.pytorch.org/whl/cpu/torch-2.11.0%2Bcpu-cp312-cp312-manylinux_2_28_x86_64.whl",
}
FIXTURES = {
    "training/mem0/datasets/bootstrap/sidecar_documents.jsonl": {
        "bytes": 881, "sha256": "4e0d5ba74269b15ef63bfb987a10ec372d995de5070e800e5579e3d6feda10b6"},
    "training/mem0/datasets/bootstrap/retrieval_triplets.jsonl": {
        "bytes": 3425, "sha256": "b14cbee9cdc43da0a7ea243846b31d0ffde43705c58346fa0fefa0ce59aac4bf"},
}
SOURCE_PATHS = (
    "training/mem0/colbert_native_durability.py", CONDITION_PATH, SOURCES_PATH,
    "training/mem0/lfm2_colbert_sidecar.py", "training/mem0/lfm2_colbert_config.py",
    "training/decision_models/probe_public_cpu.py", "training/decision_models/runner_policy.py",
    ".github/workflows/colbert-native-durability.yml", *FIXTURES,
)
LIMITS = {
    "memory_max_bytes": 6 * 1024 ** 3, "min_available_bytes": 8 * 1024 ** 3,
    "min_disk_free_bytes": 6 * 1024 ** 3, "cpu_threads": 3, "tasks_max": 128,
    "preparation_seconds": 600, "native_seconds": 600, "phase_seconds": 90,
    "cleanup_seconds": 20, "max_evidence_bytes": 32 * 1024 ** 2,
    "max_process_log_bytes": 8 * 1024 ** 2, "max_model_bytes": 2 * 1024 ** 3,
    "max_wheel_bytes": 1024 ** 3,
}
EXPORT_RESERVE_BYTES = 1024 ** 2
MAX_EXPORT_MANIFEST_BYTES = 768 * 1024
MAX_EXPORT_FILES = 512
MAX_INVENTORY_ENTRIES = 2048
MAX_EXPORT_FILE_BYTES = 2 * 1024 ** 2


def need(ok, message):
    if not ok:
        raise ValueError(message)


def decode(raw):
    def pairs(items):
        value = {}
        for key, item in items:
            need(key not in value, "duplicate JSON key")
            value[key] = item
        return value

    def invalid(value):
        raise ValueError("nonfinite JSON value: " + value)

    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_condition(path=None):
    value = decode((path or ROOT / CONDITION_PATH).read_bytes())
    need(set(value) == {"schema_version", "condition_id", "execution_enabled", "activation", "scope",
                        "model_id", "model_revision", "phases", "fixtures", "limits", "rights",
                        "maximum_spend_usd", "task_qualified", "deployment_authorized"}, "condition fields differ")
    need(type(value["schema_version"]) is int and value["schema_version"] == 1
         and value["condition_id"] == "colbert-native-durability-v1"
         and value["scope"] == "existing_bootstrap_five_document_functional_durability_only"
         and value["model_id"] == MODEL_ID and value["model_revision"] == MODEL_REVISION
         and type(value["execution_enabled"]) is bool
         and (value["activation"] is None or type(value["activation"]) is dict), "condition scope differs")
    need(value["phases"] == list(PHASES) and value["fixtures"] == FIXTURES
         and value["limits"] == LIMITS and all(type(x) is int for x in value["limits"].values())
         and type(value["maximum_spend_usd"]) is int and value["maximum_spend_usd"] == 0
         and value["task_qualified"] is False and value["deployment_authorized"] is False,
         "condition denominator, budget or authority differs")
    rights = value["rights"]
    need(rights["licence"] == "LicenseRef-LFM-Open-1.0" and rights["licence_sha256"] == LICENCE_SHA256
         and isinstance(rights["use_basis"], str) and rights["use_basis"].strip(), "rights binding missing")
    return value


def fixtures(root=ROOT):
    values = []
    for name, expected in FIXTURES.items():
        path = root / name
        need(not path.is_symlink() and path.stat().st_size == expected["bytes"]
             and sha256(path) == expected["sha256"], "original fixture bytes differ")
        values.append([decode(line) for line in path.read_bytes().splitlines()])
    documents, queries = values
    need(len(documents) == 5 and len(queries) == 10, "fixture denominator differs")
    by_id = {row["id"]: row for row in documents}
    need(len(by_id) == 5 and len({row["id"] for row in queries}) == 10
         and all(row["positive_id"] in by_id and row["positive"] == by_id[row["positive_id"]]["text"]
                 for row in queries), "fixture relationship differs")
    return documents, queries


def source_blockers(value):
    model, runtime = value["model"], value["runtime"]
    need(value["schema_version"] == 1 and model["repository"] == MODEL_ID
         and model["revision"] == MODEL_REVISION, "model identity differs")
    expected = {"1_Dense/config.json", "1_Dense/model.safetensors", "LICENSE", "chat_template.jinja",
                "config.json", "config_sentence_transformers.json", "model.safetensors", "modules.json",
                "sentence_bert_config.json", "special_tokens_map.json", "tokenizer.json", "tokenizer_config.json"}
    assets = model["assets"]
    need(len(assets) == len(expected) and {row["path"] for row in assets} == expected,
         "model asset inventory differs")
    for row in assets:
        need(type(row["bytes"]) is int and 0 < row["bytes"] <= LIMITS["max_model_bytes"]
             and re.fullmatch(r"[0-9a-f]{40}", row["git_blob_sha1"])
             and row["url"] == f"https://huggingface.co/{MODEL_ID}/resolve/{MODEL_REVISION}/{row['path']}",
             "model asset metadata differs")
    need(sum(row["bytes"] for row in assets) <= LIMITS["max_model_bytes"], "model byte budget exceeded")
    blockers = []
    if any(not isinstance(row["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) for row in assets):
        blockers.append("model_asset_sha256_unresolved")
    need(runtime["python"] == "3.12" and runtime["platform"] == "linux_x86_64"
         and runtime["device"] == "cpu", "runtime platform differs")
    if runtime["wheels"]:
        validate_wheels(runtime)
    if runtime["status"] != "frozen" or not runtime["wheels"] or runtime["missing"]:
        blockers.append("cpu_runtime_lock_unresolved")
    return blockers


def supported_wheel_tag(python_tag, abi, platform):
    """Declared CPython 3.12 / x86_64 glibc <= 2.39 target, not a host observation."""
    aliases = {"manylinux1_x86_64", "manylinux2010_x86_64", "manylinux2014_x86_64", "linux_x86_64"}
    match = re.fullmatch(r"manylinux_2_([0-9]+)_x86_64", platform)
    native = platform in aliases or match is not None and 5 <= int(match[1]) <= 39
    if not native and platform != "any":
        return False
    if abi == "none":
        generic = python_tag == "py3" or re.fullmatch(r"py3(?:[0-9]|1[0-2])", python_tag) is not None
        return generic or python_tag == "cp312"
    if platform == "any":
        return False
    if abi == "cp312":
        return python_tag == "cp312"
    return abi == "abi3" and re.fullmatch(r"cp3(?:[2-9]|1[0-2])", python_tag) is not None


def validate_wheels(runtime):
    wheels = runtime["wheels"]
    need(isinstance(wheels, list) and 7 <= len(wheels) <= 128,
         "CPU wheel closure is missing")
    names = set()
    total = 0
    for row in wheels:
        need(set(row) == {"package", "version", "filename", "bytes", "sha256", "url"}, "wheel pin fields differ")
        name = row["package"]
        need(isinstance(name, str) and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name)
             and name not in names, "wheel package name is invalid or duplicated")
        names.add(name)
        url = urlparse(row["url"])
        official = url.hostname in {"files.pythonhosted.org", "download.pytorch.org"}
        # This exception binds one exact publisher-advertised CPU wheel. It
        # does not admit other download-r2 paths or substitute hostnames.
        official = official or row == OBSERVED_TORCH_CPU
        need(url.scheme == "https" and official
             and url.username is None and url.password is None and url.port is None
             and not url.query and not url.fragment and unquote(Path(url.path).name) == row["filename"],
             "wheel URL is not an exact official immutable asset")
        need(type(row["bytes"]) is int and 0 < row["bytes"] <= LIMITS["max_wheel_bytes"]
             and isinstance(row["sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", row["sha256"]),
             "wheel byte identity missing")
        need(isinstance(row["version"], str) and re.fullmatch(r"[0-9][a-zA-Z0-9.+]*", row["version"]),
             "wheel version not pinned")
        filename = row["filename"]
        need(filename.startswith(name.replace("-", "_") + "-" + row["version"] + "-")
             and filename.endswith(".whl") and "/" not in filename, "wheel filename differs from its identity")
        parts = filename[:-4].split("-")
        need(len(parts) in (5, 6) and any(supported_wheel_tag(py, abi, platform)
             for py in parts[-3].split(".") for abi in parts[-2].split(".") for platform in parts[-1].split(".")),
             "wheel is not compatible with the fixed CPU platform")
        need(not name.startswith("nvidia-") and not any(tag in row["version"] for tag in ("+cu", "+rocm")),
             "GPU runtime wheel is outside this condition")
        if name == "torch":
            need(row["version"].endswith("+cpu"), "torch must be an explicitly pinned CPU build")
        total += row["bytes"]
    need({"pip", "pylate", "fast-plaid", "torch", "sentence-transformers", "transformers", "numpy"} <= names
         and total <= LIMITS["max_wheel_bytes"], "CPU runtime package set or total byte bound differs")


def require_sources(value):
    blockers = source_blockers(value)
    need(not blockers, "native sources unresolved: " + ", ".join(blockers))
    return value


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.PIPE, timeout=10)


def verify_activation(condition, root=ROOT):
    need(condition["execution_enabled"] is True and type(condition["activation"]) is dict,
         "ColBERT execution is held pending source receiving and activation")
    binding = condition["activation"]
    need(set(binding) == {"received_source_revision", "received_source_tree", "files"}
         and set(binding["files"]) == set(SOURCE_PATHS), "source activation fields differ")
    source, tree = binding["received_source_revision"], binding["received_source_tree"]
    need(isinstance(source, str) and re.fullmatch(r"[0-9a-f]{40}", source)
         and isinstance(tree, str) and re.fullmatch(r"[0-9a-f]{40}", tree), "source identity invalid")
    head = git(root, "rev-parse", "HEAD").decode().strip()
    need(head != source, "source receiving and activation must be separate commits")
    git(root, "merge-base", "--is-ancestor", source, head)
    need(set(git(root, "diff", "--name-only", source, head).decode().splitlines()) == {CONDITION_PATH}
         and not git(root, "ls-files", "--others").strip(),
         "source activation checkout has additional changes or untracked inputs")
    need(git(root, "rev-parse", source + "^{tree}").decode().strip() == tree, "source tree differs")
    held = decode(git(root, "show", source + ":" + CONDITION_PATH))
    need(held["execution_enabled"] is False and held["activation"] is None, "received source was not held")
    activated = {**held, "execution_enabled": True, "activation": binding}
    need(condition == activated, "source activation changes more than its two permitted fields")
    for name in SOURCE_PATHS:
        path = root / name
        need(not path.is_symlink() and path.is_file(), "source file missing or linked")
        original = git(root, "show", source + ":" + name)
        current = git(root, "show", head + ":" + name)
        need(hashlib.sha256(original).hexdigest() == binding["files"][name], "received source bytes differ")
        need(path.read_bytes() == current, "source working tree differs from the checked-out commit")
        if name == CONDITION_PATH:
            need(decode(current) == activated, "source condition activation differs")
        else:
            need(current == original, "source executable, inputs or policy changed after receiving")
    return binding


def github_context(event, env, source):
    from training.decision_models.runner_policy import FREE_PUBLIC_POLICY, validate_policy, verify_github_context
    route = verify_github_context(event, {**env, "DECISION_RUNNER_LABEL": env.get("COLBERT_RUNNER_LABEL", "")})
    repo = event.get("repository", {})
    expected = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch",
                "GITHUB_REPOSITORY": "edithatogo/models_lang", "GITHUB_REPOSITORY_ID": "1255096671",
                "GITHUB_REF": "refs/heads/main", "GITHUB_RUN_ATTEMPT": "1",
                "RUNNER_ENVIRONMENT": "github-hosted", "COLBERT_RUNNER_LABEL": "ubuntu-24.04",
                "GITHUB_WORKFLOW_REF": "edithatogo/models_lang/.github/workflows/colbert-native-durability.yml@refs/heads/main"}
    need(all(env.get(key) == value for key, value in expected.items())
         and repo.get("full_name") == expected["GITHUB_REPOSITORY"]
         and type(repo.get("id")) is int and repo["id"] == 1255096671
         and repo.get("private") is False and repo.get("visibility") == "public"
         and event.get("inputs", {}).get("execute_native") == "true"
         and re.fullmatch(r"[1-9][0-9]*", env.get("GITHUB_RUN_ID", ""))
         and re.fullmatch(r"[0-9a-f]{40}", source) and env.get("GITHUB_SHA") == source,
         "native admission requires exact public main manual first-attempt hosted Actions context")
    # GitHub's event payload has string inputs; the workflow additionally uses
    # the typed inputs.execute_native Boolean expression to select this job.
    return {"repository": repo["full_name"], "repository_id": repo["id"],
            "run_id": int(env["GITHUB_RUN_ID"]), "attempt": 1, "source_revision": source,
            "runner_label": "ubuntu-24.04", "maximum_spend_usd": 0,
            "platform_preflight": route, "runner_policy": validate_policy(FREE_PUBLIC_POLICY)}


def copy_verified(stream, target, expected, end):
    if time.monotonic() >= end:
        raise TimeoutError("acquisition deadline expired")
    need(not target.exists() and not target.is_symlink(), "acquisition destination already exists")
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".partial")
    digest, total = hashlib.sha256(), 0
    with partial.open("xb") as output:
        while True:
            if time.monotonic() >= end:
                raise TimeoutError("acquisition deadline expired")
            chunk = stream.read(min(1024 * 1024, expected["bytes"] - total + 1))
            if not chunk:
                break
            total += len(chunk)
            need(total <= expected["bytes"], "acquisition exceeded its exact byte bound")
            output.write(chunk)
            digest.update(chunk)
        output.flush()
        os.fsync(output.fileno())
    need(total == expected["bytes"] and digest.hexdigest() == expected["sha256"],
         "acquired byte count or SHA256 differs")
    # Hard-link creation refuses an existing destination, including a race.
    os.link(partial, target)
    partial.unlink()


def service_command(unit, work, repo, python, uid, stage="worker"):
    need(stage in {"prepare", "worker"}
         and re.fullmatch(r"colbert-[1-9][0-9]*-1(?:-prepare)?\.service", unit) and type(uid) is int and uid > 0,
         "service identity invalid")
    need(all(path.is_absolute() and not any(c in str(path) for c in "\n\r\x00 ")
             for path in (work, repo, python)), "service paths must be absolute and unambiguous")
    properties = {
        "User": str(uid), "WorkingDirectory": str(repo), "PrivateNetwork": "yes" if stage == "worker" else "no", "PrivateDevices": "yes",
        "NoNewPrivileges": "yes", "ProtectSystem": "strict", "ProtectHome": "read-only",
        "ReadWritePaths": str(work), "MemoryAccounting": "yes", "MemoryMax": str(LIMITS["memory_max_bytes"]),
        "MemorySwapMax": "0", "CPUQuota": "300%", "TasksMax": str(LIMITS["tasks_max"]),
        "RuntimeMaxSec": str(LIMITS["native_seconds"]), "TimeoutStopSec": str(LIMITS["cleanup_seconds"]),
        "KillMode": "control-group", "Restart": "no", "RemainAfterExit": "yes", "OOMPolicy": "kill",
        "CPUQuotaPeriodSec": "100ms", "LimitFSIZE": str(LIMITS["max_model_bytes"] if stage == "prepare" else LIMITS["max_process_log_bytes"]),
        "Description": "colbert-native-durability:" + str(work),
        "StandardOutput": "append:" + str(work / ("evidence/" + stage + ".stdout.log")),
        "StandardError": "append:" + str(work / ("evidence/" + stage + ".stderr.log")),
    }
    if stage == "worker":
        properties["ReadOnlyPaths"] = " ".join(str(work / name) for name in ("assets", "venv", "wheels"))
    env = {"PATH": "/usr/bin:/bin", "HOME": str(work / "home"), "TMPDIR": str(work / "tmp"),
           "PYTHONPATH": str(repo) + ":" + str(repo / "src") + ":" + str(repo / "training/mem0"),
           "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1", "HF_HUB_OFFLINE": "1",
           "TRANSFORMERS_OFFLINE": "1", "HF_HOME": str(work / "home/hf"), "CUDA_VISIBLE_DEVICES": "",
           "OMP_NUM_THREADS": "3", "MKL_NUM_THREADS": "3", "OPENBLAS_NUM_THREADS": "3",
           "TOKENIZERS_PARALLELISM": "false"}
    return ["sudo", "-n", "systemd-run", "--unit=" + unit, "--service-type=exec", "--quiet",
            *["--property=" + key + "=" + value for key, value in properties.items()],
            "/usr/bin/env", "-i", *[key + "=" + value for key, value in env.items()],
            str(python), "-B", "-m", "training.mem0.colbert_native_durability",
            stage, "--work", str(work), "--native"]


def process_group_members(pgid):
    found = []
    for path in Path("/proc").iterdir():
        if not path.name.isdigit():
            continue
        try:
            fields = (path / "stat").read_text().rsplit(") ", 1)[1].split()
            if int(fields[2]) == pgid:
                found.append(int(path.name))
        except (FileNotFoundError, ProcessLookupError):
            continue
    return sorted(found)


def supervise_phase(command, evidence, phase, end):
    """Own one fresh process group and preserve bounded original byte streams."""
    preparation = phase in {"prepare-venv", "prepare-install", "prepare-check"}
    need(phase in PHASES or preparation, "unknown phase")
    process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, start_new_session=True)
    write_original(evidence / (phase + ".process-start.json"), {"pid": process.pid, "phase": phase,
                   "command": command, "started_monotonic": time.monotonic()})
    marker = evidence / phase / "native-add-returned.json"
    selector = selectors.DefaultSelector()
    logs = []
    for name, stream in (("stdout", process.stdout), ("stderr", process.stderr)):
        output = (evidence / (phase + "." + name + ".log")).open("xb")
        logs.append(output)
        selector.register(stream, selectors.EVENT_READ, output)
    reason, intentional, total = None, False, 0
    try:
        while process.poll() is None or selector.get_map():
            if time.monotonic() >= end:
                reason = reason or "phase_deadline"
            if phase == "interrupt_update" and marker.exists() and reason is None:
                try:
                    receipt = decode(marker.read_bytes())
                    intentional = receipt.get("pid") == process.pid and receipt.get("phase") == phase \
                        and receipt.get("native_index_add_returned") is True \
                        and receipt.get("metadata_commit_started") is False \
                        and receipt.get("committed_document_count") == 4 \
                        and receipt.get("uncommitted_document_id") == "timezone-fact-1" \
                        and bool(re.fullmatch(r"[0-9a-f]{64}", receipt.get("metadata_sha256", "")))
                except (ValueError, OSError):
                    intentional = False
                reason = "controlled_interruption" if intentional else "invalid_interruption_witness"
            if reason is not None and process.poll() is None:
                # The still-owned, unreaped leader reserves this group identity.
                os.killpg(process.pid, signal.SIGKILL)
            for key, _ in selector.select(0.02):
                raw = os.read(key.fileobj.fileno(), 65536)
                if not raw:
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                    continue
                remaining = max(0, LIMITS["max_process_log_bytes"] - total)
                key.data.write(raw[:remaining])
                total += len(raw)
                if len(raw) > remaining:
                    reason = "process_log_bound"
            if reason is not None and process.poll() is not None and time.monotonic() >= end:
                break  # A surviving descendant is rejected and left to the owned unit cleanup.
        exit_code = process.wait(timeout=LIMITS["cleanup_seconds"])
    finally:
        selector.close()
        for stream in (process.stdout, process.stderr):
            if not stream.closed:
                stream.close()
        for output in logs:
            output.flush()
            os.fsync(output.fileno())
            output.close()
    empty = not process_group_members(process.pid)
    result = {"phase": phase, "pid": process.pid, "exit_code": exit_code,
              "process_group_empty": empty, "reason": reason,
              "log_bytes_observed": total, "logs_complete": total <= LIMITS["max_process_log_bytes"]}
    finish = evidence / phase / "finished.json"
    if phase == "interrupt_update":
        result["accepted"] = intentional and reason == "controlled_interruption" and exit_code == -signal.SIGKILL and empty
    else:
        result["accepted"] = reason is None and exit_code == 0 and empty and (preparation or finish.exists()
            and decode(finish.read_bytes()).get("status") == "completed")
    if not finish.exists():
        status = ("completed" if preparation else "interrupted_as_planned") if result["accepted"] else "failed"
        write_original(finish, {"phase": phase, "status": status,
                                "reason": reason, "exit_code": exit_code})
    write_original(evidence / (phase + ".process-finish.json"), result)
    return result


def validate_terminal(terminal, cleanup):
    need(terminal.get("alive_worker_observed") is True and terminal.get("hierarchy_accounting_complete") is True
         and cleanup.get("confirmed") is True, "terminal observation or cleanup is unconfirmed")
    for key in ("memory_peak_bytes", "memory_current_bytes", "memory_max_bytes", "swap_current_bytes",
                "swap_max_bytes", "pids_max", "pids_current"):
        need(type(terminal.get(key)) is int and terminal[key] >= 0, "terminal kernel observation missing")
    need(0 < terminal["memory_peak_bytes"] <= terminal["memory_max_bytes"] == LIMITS["memory_max_bytes"]
         and terminal["memory_current_bytes"] <= terminal["memory_peak_bytes"]
         and terminal["swap_current_bytes"] == terminal["swap_max_bytes"] == 0
         and terminal["cpu_max"] == "300000 100000" and terminal["pids_max"] == LIMITS["tasks_max"]
         and terminal["pids_current"] > 0, "terminal resource bound differs")
    events = terminal.get("memory_events", {})
    need(type(events.get("oom")) is int and events["oom"] == 0
         and type(events.get("oom_kill")) is int and events["oom_kill"] == 0,
         "memory exhaustion or unreadable memory events")


def verify_assets(directory, assets):
    actual = []
    expected = {row["path"]: row for row in assets}
    paths = sorted(directory.rglob("*"))
    need(all(not path.is_symlink() for path in paths), "asset links are not accepted")
    files = [path for path in paths if path.is_file()]
    need({path.relative_to(directory).as_posix() for path in files} == set(expected), "asset inventory differs")
    for path in files:
        name = path.relative_to(directory).as_posix()
        observed = {"path": name, "bytes": path.stat().st_size, "sha256": sha256(path)}
        need(observed["bytes"] == expected[name]["bytes"] and observed["sha256"] == expected[name]["sha256"],
             "acquired asset byte identity differs")
        actual.append(observed)
    return actual


def runtime_observation():
    import platform
    packages = {}
    for distribution in importlib.metadata.distributions():
        name = re.sub(r"[-_.]+", "-", distribution.metadata["Name"]).lower()
        need(name not in packages, "duplicate installed runtime package")
        packages[name] = distribution.version
    return {"python": platform.python_version(), "machine": platform.machine(), "system": platform.system(),
            "packages": packages, "executable": sys.executable, "prefix": sys.prefix}


def validate_runtime(runtime, actual):
    need(actual["python"] == "3.12.16" and actual["machine"] == "x86_64" and actual["system"] == "Linux"
         and actual["packages"] == {row["package"]: row["version"] for row in runtime["wheels"]},
         "installed CPU runtime differs from its exact wheel closure or Python platform")


def encoded_record(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def file_identity(name, raw):
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def original_snapshot(evidence, byte_budget, *, file_limit=MAX_EXPORT_FILES):
    """Capture stable complete files; omitted files are never silently truncated.

    This reads only. It cannot stop a service, infer cleanup, or repair an
    original receipt. Inventory, file bodies, names and metadata are bounded.
    """
    paths, omitted, stack, entries, complete = [], [], [(evidence, 0)], 0, True

    def omission(name, reason, observed=None):
        safe = name if re.fullmatch(r"[A-Za-z0-9_./+-]{1,240}", name) else None
        omitted.append({"source_path": safe, "source_path_sha256": hashlib.sha256(name.encode()).hexdigest(),
                        "reason": reason, "observed_bytes": observed, "captured_bytes": 0})

    while stack and complete:
        directory, depth = stack.pop()
        try:
            with os.scandir(directory) as children:
                for entry in children:
                    entries += 1
                    if entries > MAX_INVENTORY_ENTRIES or len(paths) + len(omitted) >= file_limit:
                        complete = False
                        break
                    path = Path(entry.path)
                    name = path.relative_to(evidence).as_posix()
                    if not re.fullmatch(r"[A-Za-z0-9_./+-]{1,240}", name):
                        omission(name, "unsupported_or_overlong_path")
                        if entry.is_dir(follow_symlinks=False):
                            complete = False
                            break
                    elif entry.is_symlink():
                        omission(name, "symbolic_link_not_followed")
                    elif entry.is_dir(follow_symlinks=False):
                        if depth >= 32:
                            omission(name, "directory_depth_limit")
                            complete = False
                            break
                        else:
                            stack.append((path, depth + 1))
                    elif entry.is_file(follow_symlinks=False):
                        paths.append((name, path))
                    else:
                        omission(name, "non_regular_file")
        except OSError:
            complete = False
    captured, total, read_bytes = {}, 0, 0
    # Small receipts precede process logs so a large log cannot displace all
    # available failure records. Ordering never turns an omitted file into zero.
    for name, path in sorted(paths, key=lambda item: (item[0].endswith(".log"), item[0])):
        limit = LIMITS["max_process_log_bytes"] if name.endswith(".log") else MAX_EXPORT_FILE_BYTES
        if path.suffix in {".safetensors", ".whl", ".gguf", ".pkl"}:
            omission(name, "excluded_model_runtime_or_index_payload")
            continue
        observed = None
        try:
            descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(descriptor, "rb") as stream:
                before = os.fstat(stream.fileno())
                observed = before.st_size
                if not stat.S_ISREG(before.st_mode):
                    omission(name, "non_regular_file", observed)
                    continue
                if observed > limit:
                    omission(name, "per_file_limit", observed)
                    continue
                if total + observed > byte_budget:
                    omission(name, "total_limit_with_manifest_reserve", observed)
                    continue
                if read_bytes + observed > byte_budget:
                    omission(name, "capture_read_budget", observed)
                    continue
                raw = stream.read(observed + 1)
                read_bytes += len(raw)
                after = os.fstat(stream.fileno())
                current = path.stat(follow_symlinks=False)
                identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns)
                if len(raw) != observed or identity(before) != identity(after) or identity(before) != identity(current):
                    omission(name, "changed_during_capture", observed)
                    continue
                captured[name] = raw
                total += len(raw)
        except (OSError, ValueError):
            omission(name, "unreadable_or_changed", observed)
    return captured, omitted, complete


def seal_evidence(evidence):
    if (evidence / "manifest.json").exists():
        raise FileExistsError("evidence was already sealed")
    captured, omitted, complete = original_snapshot(evidence, LIMITS["max_evidence_bytes"] - EXPORT_RESERVE_BYTES)
    need(complete and not omitted, "evidence bounds or complete inventory failed; manifest reserve must remain available")
    originals, derived = [], []
    for name, raw in sorted(captured.items()):
        target = derived if Path(name).name in {"summary.json", "worker-summary.json"} else originals
        target.append(file_identity(name, raw))
    manifest = {"schema_version": 1, "retention_status": "complete", "original_files": originals,
                "derived_files": derived, "contains_model_weights": False, "contains_native_index_bytes": False,
                "total_file_bytes": sum(len(raw) for raw in captured.values()),
                "manifest_self_hash": "Compute SHA256 externally; no self-reference."}
    need(len(encoded_record(manifest)) <= MAX_EXPORT_MANIFEST_BYTES, "manifest exceeds its reserved bound")
    write_original(evidence / "manifest.json", manifest)


def verified_evidence(evidence):
    captured, omitted, complete = original_snapshot(evidence, LIMITS["max_evidence_bytes"], file_limit=MAX_EXPORT_FILES + 2)
    need(complete and not omitted and "manifest.json" in captured, "sealed evidence is missing or outside bounds")
    manifest = decode(captured["manifest.json"])
    listed = manifest["original_files"] + manifest["derived_files"]
    need(len(listed) <= MAX_EXPORT_FILES + 1 and len({row["path"] for row in listed}) == len(listed), "evidence inventory duplicates")
    need(set(captured) == {row["path"] for row in listed} | {"manifest.json"}, "sealed evidence inventory changed")
    for row in listed:
        raw = captured[row["path"]]
        need(len(raw) == row["bytes"] and hashlib.sha256(raw).hexdigest() == row["sha256"], "sealed original evidence changed")
    return captured


def partial_evidence(evidence, reason):
    available, omitted, inventory_complete = original_snapshot(evidence, LIMITS["max_evidence_bytes"] - EXPORT_RESERVE_BYTES)
    files, originals, derived = {}, [], []
    for name, raw in sorted(available.items()):
        target = "originals/" + name
        files[target] = raw
        row = {**file_identity(target, raw), "source_path": name, "capture": "complete_stable_file_bytes"}
        (derived if Path(name).name in {"summary.json", "worker-summary.json", "manifest.json"} else originals).append(row)
    phases = []
    for phase in PHASES:
        slots = 0 if phase == "interrupt_update" else 10
        phases.append({"phase": phase, "status": "unconfirmed", "planned_searches": slots,
                       "finished_receipt_captured": phase + "/finished.json" in available,
                       "request_files_captured": sum(f"{phase}/query-{index:02d}.request.json" in available for index in range(slots)),
                       "response_files_captured": sum(f"{phase}/query-{index:02d}.response.json" in available for index in range(slots))})
    summary = {"schema_version": 1, "status": "failed", "retention_status": "incomplete",
               "reason": "complete_original_evidence_not_established", "seal_failure_type": reason,
               "producer_execution_status": "unconfirmed", "cleanup_confirmed": None,
               "native_result_inferred": False, "planned_searches": 60, "phases": phases,
               "task_qualified": False, "deployment_authorized": False}
    files["summary.json"] = encoded_record(summary)
    derived.append(file_identity("summary.json", files["summary.json"]))
    manifest = {"schema_version": 2, "retention_status": "incomplete", "original_files": originals,
                "derived_files": derived, "omissions": omitted, "inventory_complete": inventory_complete,
                "unlisted_entry_count": 0 if inventory_complete else None,
                "inventory_limit": MAX_INVENTORY_ENTRIES, "file_inventory_limit": MAX_EXPORT_FILES,
                "producer_execution_status": "unconfirmed", "cleanup_confirmed": None,
                "contains_model_weights": False, "contains_native_index_bytes": False,
                "source_evidence_modified": False, "manifest_self_hash": "Compute SHA256 externally; no self-reference."}
    files["manifest.json"] = encoded_record(manifest)
    need(len(files["manifest.json"]) <= MAX_EXPORT_MANIFEST_BYTES
         and len(files["manifest.json"]) + len(files["summary.json"]) <= EXPORT_RESERVE_BYTES
         and sum(map(len, files.values())) <= LIMITS["max_evidence_bytes"], "bounded partial-export metadata overflow")
    return files


def report_evidence(work):
    """Export exact bytes in bounded log lines; no artifact storage or cache."""
    evidence = work / "evidence"
    if not evidence.is_dir():
        print("ColBERT evidence directory is absent; no native receipt is inferred.")
        return 1
    try:
        files = verified_evidence(evidence)
    except (OSError, ValueError, KeyError, TypeError):
        files = partial_evidence(evidence, "original_seal_missing_invalid_or_outside_bounds")
    status = decode(files["manifest.json"]).get("retention_status", "complete")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    raw = buffer.getvalue()
    need(len(raw) <= LIMITS["max_evidence_bytes"] + 1024 ** 2, "evidence archive exceeded bound")
    digest = hashlib.sha256(raw).hexdigest()
    chunks = [raw[offset:offset + 24576] for offset in range(0, len(raw), 24576)]
    print("COLBERT_DURABILITY_ARCHIVE " + json.dumps({"bytes": len(raw), "sha256": digest, "chunks": len(chunks),
          "manifest_sha256": hashlib.sha256(files["manifest.json"]).hexdigest(), "retention_status": status,
          "archive_is_derived_from_original_file_bytes": True}))
    for index, chunk in enumerate(chunks):
        print("COLBERT_DURABILITY_CHUNK " + json.dumps({"index": index, "data": base64.b64encode(chunk).decode("ascii")}))
    print("COLBERT_DURABILITY_END " + json.dumps({"sha256": digest}))
    return 0 if status == "complete" else 1


def restore_report(logs, output):
    need(logs.stat().st_size <= 2 * LIMITS["max_evidence_bytes"], "retrieved log exceeds bounded export allowance")
    header, end, chunks = None, None, []
    for line in logs.read_text().splitlines():
        for prefix in ("COLBERT_DURABILITY_ARCHIVE ", "COLBERT_DURABILITY_CHUNK ", "COLBERT_DURABILITY_END "):
            if prefix not in line:
                continue
            value = decode(line.split(prefix, 1)[1])
            if prefix.endswith("ARCHIVE "):
                need(header is None and end is None and not chunks, "duplicate or reordered archive header")
                header = value
                need(type(header["bytes"]) is int and 0 < header["bytes"] <= LIMITS["max_evidence_bytes"] + 1024 ** 2
                     and type(header["chunks"]) is int and 0 < header["chunks"] <= 1500, "archive bounds differ")
            elif prefix.endswith("CHUNK "):
                need(header is not None and end is None and type(value["index"]) is int
                     and value["index"] == len(chunks) and len(value["data"]) <= 32768, "missing or duplicate archive chunk")
                chunks.append(base64.b64decode(value["data"], validate=True))
            else:
                need(header is not None and end is None, "duplicate or reordered archive end")
                end = value
    need(header is not None and end is not None and len(chunks) == header["chunks"], "incomplete original log export")
    raw = b"".join(chunks)
    need(len(raw) == header["bytes"] and hashlib.sha256(raw).hexdigest() == header["sha256"] == end["sha256"],
         "original archive bytes differ")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        rows, total = {}, 0
        for member in archive.infolist():
            name = PurePosixPath(member.filename)
            need(not name.is_absolute() and ".." not in name.parts and name.as_posix() == member.filename
                 and "\\" not in member.filename and member.filename not in rows and not member.is_dir(),
                 "archive contains a duplicate or unsafe member path")
            total += member.file_size
            need(total <= LIMITS["max_evidence_bytes"] and len(rows) < MAX_EXPORT_FILES + 3, "archive expansion exceeds bound")
            rows[member.filename] = archive.read(member)
    need("manifest.json" in rows and hashlib.sha256(rows["manifest.json"]).hexdigest() == header["manifest_sha256"],
         "original manifest bytes differ")
    manifest = decode(rows["manifest.json"])
    listed = manifest["original_files"] + manifest["derived_files"]
    need(len(listed) == len(rows) - 1 and {row["path"] for row in listed} == set(rows) - {"manifest.json"},
         "archive member inventory differs from original manifest")
    for row in listed:
        need(len(rows[row["path"]]) == row["bytes"] and hashlib.sha256(rows[row["path"]]).hexdigest() == row["sha256"],
             "restored original file bytes differ")
    retention = manifest.get("retention_status", "complete")
    need(retention in {"complete", "incomplete"} and header.get("retention_status", "complete") == retention,
         "archive retention classification differs")
    output.mkdir(parents=True, exist_ok=False)
    for name, data in rows.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(data)
    return {"files": len(rows), "bytes": total, "archive_sha256": header["sha256"], "native_execution": False,
            "retention_status": retention, "producer_execution_status": manifest.get("producer_execution_status", "not_inferred")}


def internal_admission(work, stage):
    condition = read_condition()
    verify_activation(condition)
    sources = require_sources(decode((ROOT / SOURCES_PATH).read_bytes()))
    need(work is not None and work.is_absolute() and work.resolve() == work and not work.is_symlink()
         and os.getuid() > 0 and sys.version_info[:3] == (3, 12, 16), "internal worker location or identity differs")
    admission = decode((work / "evidence/admission.json").read_bytes())
    need(admission["source_revision"] == git(ROOT, "rev-parse", "HEAD").decode().strip()
         and admission["condition_sha256"] == sha256(ROOT / CONDITION_PATH)
         and admission["sources_sha256"] == sha256(ROOT / SOURCES_PATH)
         and admission["uid"] == os.getuid() and admission["work"] == str(work), "internal source receipt differs")
    unit = "colbert-" + str(admission["run_id"]) + "-1" + ("-prepare" if stage == "prepare" else "") + ".service"
    membership = Path("/proc/self/cgroup").read_text().strip()
    need(membership == "0::/system.slice/" + unit, "worker is outside its exact owned resource unit")
    verify_kernel_caps(Path("/sys/fs/cgroup/system.slice") / unit)
    if stage == "worker":
        need(os.readlink("/proc/self/ns/net") != admission["supervisor_network_namespace"]
             and os.environ.get("HF_HUB_OFFLINE") == "1" and os.environ.get("TRANSFORMERS_OFFLINE") == "1",
             "native worker network isolation differs")
    return sources, admission


def verify_kernel_caps(path):
    required = {"memory.max": str(LIMITS["memory_max_bytes"]), "memory.swap.max": "0",
                "cpu.max": "300000 100000", "pids.max": str(LIMITS["tasks_max"])}
    need(all((path / name).read_text().strip() == expected for name, expected in required.items()),
         "kernel-enforced CPU, memory, swap or task caps differ")


def terminal_handshake(work, stage, result):
    write_original(work / "evidence" / (stage + ".terminal-ready.json"), {
        "stage": stage, "pid": os.getpid(), "result": result, "monotonic": time.monotonic()})
    end = time.monotonic() + LIMITS["cleanup_seconds"]
    ack = work / (stage + ".terminal-observed.json")
    while time.monotonic() < end:
        if ack.exists():
            need(decode(ack.read_bytes()).get("pid") == os.getpid(), "terminal acknowledgment identity differs")
            return
        time.sleep(0.1)
    raise TimeoutError("terminal observation was not acknowledged while worker was alive")


def prepare(work):
    sources, _ = internal_admission(work, "prepare")
    evidence, end = work / "evidence", time.monotonic() + LIMITS["preparation_seconds"] - 30
    inventory = [(work / "assets" / row["path"], row) for row in sources["model"]["assets"]]
    inventory += [(work / "wheels" / row["filename"], row) for row in sources["runtime"]["wheels"]]
    for index, (path, row) in enumerate(inventory):
        write_original(evidence / f"acquisition-{index:03d}.started.json", {
            "relative_path": path.relative_to(work).as_posix(), "expected_bytes": row["bytes"],
            "expected_sha256": row["sha256"], "pinned_url": row["url"]})
        try:
            need(time.monotonic() < end, "preparation deadline expired")
            with urlopen(row["url"], timeout=min(30, max(1, end - time.monotonic()))) as response:
                need(urlparse(response.geturl()).scheme == "https", "asset transfer left HTTPS")
                copy_verified(response, path, row, end)
        except Exception as error:
            partial = path.with_name(path.name + ".partial")
            write_original(evidence / f"acquisition-{index:03d}.failed.json", {
                "error_type": type(error).__name__, "partial_bytes": partial.stat().st_size if partial.exists() else 0,
                "partial_sha256": sha256(partial) if partial.exists() else None,
                "signed_redirects_and_model_bytes_archived": False})
            raise
        write_original(evidence / f"acquisition-{index:03d}.completed.json", {
            "bytes": path.stat().st_size, "sha256": sha256(path), "digest_verified": True})
    assets = verify_assets(work / "assets", sources["model"]["assets"])
    need(sha256(work / "assets/LICENSE") == LICENCE_SHA256, "acquired license differs")
    commands = [
        ("prepare-venv", [sys.executable, "-m", "venv", "--without-pip", str(work / "venv")]),
        ("prepare-install", [sys.executable, "-m", "pip", "--python", str(work / "venv/bin/python"),
         "install", "--no-index", "--no-deps", "--no-compile", "--disable-pip-version-check",
         *[str(work / "wheels" / row["filename"]) for row in sources["runtime"]["wheels"]]]),
        ("prepare-check", [str(work / "venv/bin/python"), "-m", "pip", "check"]),
    ]
    for phase, command in commands:
        need(supervise_phase(command, evidence, phase, end)["accepted"], "bounded offline runtime preparation failed")
    write_original(evidence / "acquired-assets.json", {"assets": assets})
    terminal_handshake(work, "prepare", {"status": "completed", "assets": len(assets)})
    return 0


def phase_entry(work, phase):
    sources, _ = internal_admission(work, "worker")
    actual = runtime_observation()
    validate_runtime(sources["runtime"], actual)
    need(Path(sys.prefix).resolve() == (work / "venv").resolve(), "phase is not using the acquired runtime")
    import torch
    from pylate import indexes, models

    need(torch.version.cuda is None and not torch.cuda.is_available(), "runtime is not CPU-only")
    torch.set_num_threads(LIMITS["cpu_threads"])
    torch.set_num_interop_threads(1)
    torch.manual_seed(42)
    model = models.ColBERT(model_name_or_path=str(work / "assets"), device="cpu", local_files_only=True,
                          trust_remote_code=False, model_kwargs={"torch_dtype": torch.float32})
    devices = sorted({str(parameter.device) for parameter in model.parameters()})
    dtypes = sorted({str(parameter.dtype) for parameter in model.parameters() if parameter.is_floating_point()})
    need(devices == ["cpu"] and dtypes == ["torch.float32"], "model device or precision differs")
    if getattr(model.tokenizer, "pad_token", None) is None:
        model.tokenizer.pad_token = model.tokenizer.eos_token
    original_index = indexes.PLAID

    def cpu_index(**kwargs):
        need(set(kwargs) == {"index_folder", "index_name", "override"}, "received sidecar index call changed")
        index = original_index(**kwargs, device="cpu", num_threads=3, use_triton=False)
        need(index.use_fast is True and index._index.device == "cpu", "native index CPU witness differs")
        return index

    indexes.PLAID = cpu_index
    write_original(work / "evidence" / (phase + ".runtime.json"), {
        **actual, "model_devices": devices, "model_float_dtypes": dtypes,
        "parameters": sum(parameter.numel() for parameter in model.parameters()),
        "torch_threads": torch.get_num_threads(), "torch_interop_threads": torch.get_num_interop_threads(),
        "index_settings": {"device": "cpu", "num_threads": 3, "use_triton": False,
                           "other_settings": "received PyLate defaults; exact installed wheel closure recorded"},
        "model_id": MODEL_ID, "model_revision": MODEL_REVISION})
    module = sidecar_module()
    adapter = module.PylateColbertAdapter(module.SidecarConfig(
        model_id=str(work / "assets"), model_revision=MODEL_REVISION,
        index_folder=work / "state/index", index_name="fixed-five-documents",
        metadata_path=work / "state/metadata.jsonl", batch_size=1))
    adapter.model = model
    try:
        documents, queries = fixtures()
        exercise_phase(phase, adapter, documents, queries, work / "evidence" / phase)
    finally:
        adapter.close()
        indexes.PLAID = original_index
    return 0


def worker(work):
    sources, _ = internal_admission(work, "worker")
    verify_assets(work / "assets", sources["model"]["assets"])
    end = time.monotonic() + LIMITS["native_seconds"] - 30
    results = []
    for phase in PHASES:
        command = [str(work / "venv/bin/python"), "-B", "-m", "training.mem0.colbert_native_durability",
                   "phase", "--work", str(work), "--phase", phase, "--native"]
        row = supervise_phase(command, work / "evidence", phase,
                              min(end, time.monotonic() + LIMITS["phase_seconds"]))
        results.append(row)
        if not row["accepted"]:
            break
    result = summarize(work / "evidence")
    result["processes"] = results
    if len(results) != len(PHASES) or not all(row["accepted"] for row in results):
        result["status"] = "failed"
    write_original(work / "evidence/worker-summary.json", result)
    terminal_handshake(work, "worker", {"status": result["status"]})
    return 0 if result["status"] == "passed" else 1


def validate_results(rows, documents):
    expected = {row["id"]: row for row in documents}
    need(isinstance(rows, list) and len(rows) == len(expected), "native result count differs")
    seen = set()
    for row in rows:
        identity = row["id"]
        need(identity in expected and identity not in seen, "duplicate or orphan native result")
        seen.add(identity)
        need(type(row["score"]) in (float, int) and math.isfinite(row["score"])
             and row["text"] == expected[identity]["text"] and row["metadata"] == expected[identity]["metadata"],
             "nonfinite or stale native result")


def write_original(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    need(len(raw) <= 2 * 1024 ** 2, "individual evidence record exceeded bound")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() or path.is_symlink():
        raise FileExistsError("original receipt already exists")
    partial = path.with_name(path.name + ".partial")
    with partial.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    os.link(partial, path)
    partial.unlink()
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def summarize(evidence):
    rows = []
    counts = {"observed_searches": 0, "interrupted_searches": 0, "unattempted_searches": 0}
    for phase in PHASES:
        directory = evidence / phase
        finish = directory / "finished.json"
        if finish.exists():
            row = decode(finish.read_bytes())
            need(row.get("phase") == phase, "phase identity differs")
        else:
            row = {"phase": phase, "status": "interrupted" if (directory / "started.json").exists() else "not_attempted"}
        rows.append(row)
        if phase != "interrupt_update":
            for index in range(10):
                stem = directory / f"query-{index:02d}"
                if stem.with_suffix(".response.json").exists():
                    counts["observed_searches"] += 1
                elif stem.with_suffix(".request.json").exists():
                    counts["interrupted_searches"] += 1
                else:
                    counts["unattempted_searches"] += 1
    passed = all(row["status"] == ("interrupted_as_planned" if row["phase"] == "interrupt_update" else "completed")
                 for row in rows) and counts["observed_searches"] == 60
    return {"schema_version": 1, "status": "passed" if passed else "failed", "phases": rows,
            "planned_searches": 60, **counts, "task_qualified": False, "deployment_authorized": False,
            "scope": "fixture_functionality_only_no_quality_metric"}


def sidecar_module():
    # The received sidecar is a script with a sibling absolute import.
    path = str(ROOT / "training/mem0")
    if path not in sys.path:
        sys.path.insert(0, path)
    return importlib.import_module("lfm2_colbert_sidecar")


def verify_reopen(before, after):
    need([row["id"] for row in before] == [row["id"] for row in after]
         and all(math.isclose(left["score"], right["score"], rel_tol=1e-6, abs_tol=1e-6)
                 for left, right in zip(before, after, strict=True)), "clean reopen changed native order or scores")


def wait_for_interruption():
    # The owned parent kills this phase after its durable after-add marker.
    # Kernel/service and parent phase deadlines also bound this wait.
    while True:
        time.sleep(0.1)


def snapshot_storage(adapter, evidence):
    config = adapter.config
    for source, name in ((config.metadata_path, "metadata-original.jsonl"),
                         (config.index_folder / ".sidecar-state.json", "state-original.json")):
        if source.exists():
            raw = source.read_bytes()
            need(len(raw) <= 1024 * 1024, "storage metadata exceeded evidence bound")
            with (evidence / name).open("xb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
    files, total = [], 0
    for path in sorted(config.index_folder.rglob("*")):
        need(not path.is_symlink(), "native storage contains an unsupported symlink")
        if path.is_file():
            total += path.stat().st_size
            need(total <= LIMITS["max_evidence_bytes"], "tiny native index exceeded its frozen size bound")
            files.append({"path": path.relative_to(config.index_folder).as_posix(),
                          "bytes": path.stat().st_size, "sha256": sha256(path)})
    write_original(evidence / "index-file-identities.json", {"files": files, "native_index_bytes_archived": False})


def exercise_phase(phase, adapter, documents, queries, evidence):
    """Exercise the received sidecar; its actual engine is supplied by phase_entry.

    No ranking-quality assertion is made. The controlled interruption happens
    after the real engine add returns and before the metadata commit starts.
    """
    need(phase in PHASES, "unknown fixed phase")
    module = sidecar_module()
    evidence.mkdir(parents=True, exist_ok=False)
    write_original(evidence / "started.json", {"phase": phase, "pid": os.getpid(),
                                               "started_monotonic": time.monotonic()})
    expected = [dict(row) for row in documents]
    detail = {}
    if phase == "seed":
        need(adapter.count() == 0, "seed storage must be empty")
        need(adapter.upsert([module.DocumentRecord(**row) for row in documents]) == 5, "seed count differs")
    elif phase in ("reopen", "replace"):
        need(adapter.count() == 5, "reopened document count differs")
        if phase == "replace":
            expected[0] = {**expected[0], "text": documents[-1]["text"]}
            need(adapter.upsert([module.DocumentRecord(**expected[0])]) == 5, "replacement changed the document count")
    elif phase == "delete_one":
        need(adapter.count() == 5 and adapter.delete([documents[0]["id"]]) == 4
             and adapter.delete([documents[0]["id"]]) == 4, "deletion or idempotence failed")
        expected = expected[1:]
    elif phase == "interrupt_update":
        need(adapter.count() == 4 and adapter.get(documents[0]["id"]) is None, "interruption baseline differs")

        def stop_before_metadata_commit(rows):
            need(len(rows) == 1 and rows[0].id == documents[0]["id"]
                 and (adapter.config.index_folder / ".sidecar-dirty").is_file(), "interruption boundary differs")
            write_original(evidence / "native-add-returned.json", {
                "phase": phase, "native_index_add_returned": True, "metadata_commit_started": False,
                "committed_document_count": adapter.count(), "uncommitted_document_id": rows[0].id,
                "metadata_sha256": sha256(adapter.config.metadata_path), "pid": os.getpid(),
            })
            wait_for_interruption()
            raise RuntimeError("controlled interruption must not return")

        adapter.store.upsert = stop_before_metadata_commit
        adapter.upsert([module.DocumentRecord(**documents[0])])
        raise RuntimeError("controlled interruption did not occur")
    elif phase == "recover":
        need(adapter.count() == 4 and adapter.get(documents[0]["id"]) is None
             and (adapter.config.index_folder / ".sidecar-dirty").is_file(), "dirty committed baseline differs")
        try:
            adapter.search(queries[0]["query"], k=5)
        except module.SidecarUnavailable:
            detail["ordinary_search_rejected"] = True
        else:
            raise ValueError("dirty storage served an ordinary request")
        need(adapter.upsert([], rebuild=True) == 4, "explicit recovery did not preserve committed records")
        expected = expected[1:]
    else:
        need(adapter.count() == 4 and adapter.delete([row["id"] for row in expected[1:]]) == 0,
             "delete-all did not produce an empty store")
        expected = []

    for index, query in enumerate(queries):
        stem = evidence / f"query-{index:02d}"
        write_original(stem.with_suffix(".request.json"), {
            "phase": phase, "query_id": query["id"], "query": query["query"], "k": 5,
            "quality_scoring": False,
        })
        started = time.monotonic()
        rows = [asdict(row) for row in adapter.search(query["query"], k=5)]
        # Preserve the original returned rows before validating their acceptance.
        write_original(stem.with_suffix(".response.json"), {
            "phase": phase, "query_id": query["id"], "rows": rows,
            "elapsed_seconds": time.monotonic() - started,
        })
        validate_results(rows, expected)
        if phase == "reopen":
            prior = decode((evidence.parent / "seed" / stem.with_suffix(".response.json").name).read_bytes())
            verify_reopen(prior["rows"], rows)
    snapshot_storage(adapter, evidence)
    write_original(evidence / "finished.json", {"phase": phase, "status": "completed",
                                                "documents": adapter.count(), **detail})


def capacity_observation(path):
    from training.decision_models import probe_public_cpu as capacity
    memory = capacity.memory_info(Path("/proc/meminfo").read_text())
    cgroup = capacity.cgroup_memory(Path("/proc/self/cgroup").read_text(), Path("/sys/fs/cgroup"),
        mountinfo_text=Path("/proc/self/mountinfo").read_text(),
        cgroup_namespace=capacity.read_namespace(Path("/proc/self/ns/cgroup")))
    return {"memory": memory, "cgroup": cgroup, "available_bytes": capacity.effective_available(memory, cgroup),
            "disk": capacity.disk_info(path)}


def systemctl(unit, *args):
    return subprocess.check_output(["sudo", "-n", "systemctl", *args, unit],
                                   stderr=subprocess.PIPE, timeout=2 if args[0] == "show" else LIMITS["cleanup_seconds"]).decode()


def unit_properties(unit):
    fields = ("LoadState", "ActiveState", "SubState", "MainPID", "ExecMainStatus", "InvocationID", "Description",
              "ControlGroup", "User", "MemoryMax", "MemorySwapMax", "TasksMax", "KillMode", "PrivateNetwork",
              "PrivateDevices", "NoNewPrivileges", "ProtectSystem", "ExecStart")
    try:
        raw = systemctl(unit, "show", "--property=" + ",".join(fields))
    except subprocess.CalledProcessError as error:
        raw = error.output.decode()
        values = dict(line.split("=", 1) for line in raw.splitlines() if "=" in line)
        if error.returncode != 1 or values.get("LoadState") != "not-found":
            raise
        return values
    return dict(line.split("=", 1) for line in raw.splitlines() if "=" in line)


def verify_unit_identity(value, unit, work, uid, stage, invocation=None, allow_exited=False):
    exited = allow_exited and value["MainPID"] == "0" and value["ControlGroup"] == ""
    need(value["Description"] == "colbert-native-durability:" + str(work)
         and value["User"] == str(uid) and (value["ControlGroup"] == "/system.slice/" + unit or exited)
         and re.fullmatch(r"[0-9a-f]{32}", value["InvocationID"])
         and (invocation is None or value["InvocationID"] == invocation)
         and value["MemoryMax"] == str(LIMITS["memory_max_bytes"]) and value["MemorySwapMax"] == "0"
         and value["TasksMax"] == str(LIMITS["tasks_max"]) and value["KillMode"] == "control-group"
         and value["PrivateNetwork"] == ("yes" if stage == "worker" else "no")
         and value["PrivateDevices"] == "yes" and value["NoNewPrivileges"] == "yes"
         and value["ProtectSystem"] == "strict"
         and "training.mem0.colbert_native_durability " + stage + " --work " + str(work) + " --native" in value["ExecStart"],
         "owned service identity or kernel enforcement differs")


def unit_observation(value, pid):
    from training.decision_models import probe_public_cpu as capacity
    path = Path("/sys/fs/cgroup") / value["ControlGroup"].lstrip("/")
    need(pid > 0 and value["MainPID"] == str(pid), "terminal worker identity differs")
    membership = Path(f"/proc/{pid}/cgroup").read_text()
    hierarchy = capacity.cgroup_memory(membership, Path("/sys/fs/cgroup"),
        mountinfo_text=Path("/proc/self/mountinfo").read_text(),
        cgroup_namespace=capacity.read_namespace(Path("/proc/self/ns/cgroup")))
    result = {"alive_worker_observed": membership.strip() == "0::" + value["ControlGroup"],
              "hierarchy_accounting_complete": hierarchy["accounting_complete"],
              "cpu_max": (path / "cpu.max").read_text().strip(), "hierarchy": hierarchy,
              "worker_network_namespace": os.readlink(f"/proc/{pid}/ns/net")}
    for field, filename in (("memory_peak_bytes", "memory.peak"), ("memory_current_bytes", "memory.current"),
                            ("memory_max_bytes", "memory.max"), ("swap_current_bytes", "memory.swap.current"),
                            ("swap_max_bytes", "memory.swap.max"), ("pids_max", "pids.max"), ("pids_current", "pids.current")):
        raw = (path / filename).read_text().strip()
        need(raw.isdigit(), "required kernel resource counter is unreadable or unbounded")
        result[field] = int(raw)
    result["memory_events"] = {key: int(number) for key, number in
                               (line.split() for line in (path / "memory.events").read_text().splitlines())}
    return result


def evidence_size(evidence):
    size = 0
    for path in evidence.rglob("*"):
        need(not path.is_symlink(), "evidence contains an unsupported link")
        if path.is_file():
            size += path.stat().st_size
    return size


def stop_owned_unit(unit, work, uid, stage, invocation):
    result = {"confirmed": False, "unit": unit, "stage": stage}
    try:
        value = unit_properties(unit)
        verify_unit_identity(value, unit, work, uid, stage, invocation, allow_exited=True)
        cgroup = Path("/sys/fs/cgroup/system.slice") / unit
        systemctl(unit, "stop")
        stopped = unit_properties(unit)
        members = []
        for source in ([cgroup / "cgroup.procs"] + list(cgroup.rglob("cgroup.procs"))) if cgroup.exists() else []:
            if source.exists():
                members.extend(source.read_text().split())
        result.update(properties=stopped, remaining_pids=sorted(set(members)),
                      cgroup_removed=not cgroup.exists(),
                      confirmed=stopped.get("MainPID") == "0" and stopped.get("ActiveState") in {"inactive", "failed"}
                      and not members and stopped.get("InvocationID") in {"", invocation})
    except Exception as error:
        result["error_type"] = type(error).__name__
    return result


def supervise_unit(work, stage, python, admission):
    unit = "colbert-" + str(admission["run_id"]) + "-1" + ("-prepare" if stage == "prepare" else "") + ".service"
    evidence, uid = work / "evidence", admission["uid"]
    value = unit_properties(unit)
    need(value.get("LoadState") == "not-found", "unique unit already exists")
    command = service_command(unit, work, ROOT, python, uid, stage=stage)
    write_original(evidence / (stage + ".launch.json"), {"command": command, "unit": unit,
                   "uid": uid, "monotonic": time.monotonic()})
    invocation, terminal, failure, completed = None, None, None, False
    end = time.monotonic() + (LIMITS["preparation_seconds"] if stage == "prepare" else LIMITS["native_seconds"])
    try:
        subprocess.run(command, check=True, capture_output=True, timeout=20)
        value = unit_properties(unit)
        verify_unit_identity(value, unit, work, uid, stage)
        invocation = value["InvocationID"]
        write_original(evidence / (stage + ".unit-initial.json"), value)
        with (evidence / (stage + ".samples.jsonl")).open("xb") as samples:
            while time.monotonic() < end:
                value = unit_properties(unit)
                verify_unit_identity(value, unit, work, uid, stage, invocation)
                pid = int(value["MainPID"])
                need(value["ActiveState"] == "active" and pid > 0, "worker exited before live terminal observation")
                observation = unit_observation(value, pid)
                host = capacity_observation(work)
                need(type(host["available_bytes"]) is int and host["available_bytes"] >= 2 * 1024 ** 3,
                     "supervisor available memory fell below the fixed 2 GiB operating reserve")
                need(host["disk"]["known"] and host["disk"]["free_bytes"] >= 1024 ** 3,
                     "remaining scratch disk fell below the fixed 1 GiB operating reserve")
                need(observation["memory_events"].get("oom") == 0 and observation["memory_events"].get("oom_kill") == 0
                     and observation["swap_current_bytes"] == 0, "native unit reported memory exhaustion or swap use")
                if stage == "worker":
                    need(observation["worker_network_namespace"] != os.readlink("/proc/self/ns/net"),
                         "native worker has no separate network namespace")
                samples.write((json.dumps({"monotonic": time.monotonic(), "pid": pid,
                    "memory_current_bytes": observation["memory_current_bytes"], "memory_peak_bytes": observation["memory_peak_bytes"],
                    "swap_current_bytes": observation["swap_current_bytes"], "memory_events": observation["memory_events"],
                    "available_bytes": host["available_bytes"], "free_disk_bytes": host["disk"]["free_bytes"]}) + "\n").encode())
                samples.flush()
                need(evidence_size(evidence) <= LIMITS["max_evidence_bytes"], "evidence byte bound exceeded")
                ready = evidence / (stage + ".terminal-ready.json")
                if ready.exists():
                    receipt = decode(ready.read_bytes())
                    need(receipt["pid"] == pid and receipt["stage"] == stage, "terminal receipt has wrong worker identity")
                    terminal = observation
                    write_original(evidence / (stage + ".terminal-kernel.json"), terminal)
                    write_original(work / (stage + ".terminal-observed.json"), {"pid": pid, "monotonic": time.monotonic()})
                    finish_end = min(end, time.monotonic() + LIMITS["cleanup_seconds"])
                    while time.monotonic() < finish_end:
                        value = unit_properties(unit)
                        if value["MainPID"] == "0":
                            completed = value["ExecMainStatus"] == "0" and receipt["result"]["status"] in {"completed", "passed"}
                            break
                        time.sleep(0.1)
                    need(completed, "worker did not complete successfully after terminal observation")
                    break
                time.sleep(0.2)
            else:
                raise TimeoutError("owned service deadline expired")
            os.fsync(samples.fileno())
    except Exception as error:
        failure = {"error_type": type(error).__name__, "terminal_observation_obtained": terminal is not None}
        write_original(evidence / (stage + ".failed.json"), failure)
    finally:
        cleanup = stop_owned_unit(unit, work, uid, stage, invocation)
        write_original(evidence / (stage + ".cleanup.json"), cleanup)
    accepted = completed and failure is None
    try:
        validate_terminal(terminal or {}, cleanup)
    except ValueError:
        accepted = False
    return {"stage": stage, "accepted": accepted, "terminal_observed": terminal is not None,
            "cleanup_confirmed": cleanup["confirmed"], "failure": failure}


def execute(work):
    condition = read_condition()
    binding = verify_activation(condition)
    require_sources(decode((ROOT / SOURCES_PATH).read_bytes()))
    event_path = Path(os.environ.get("GITHUB_EVENT_PATH", "/nonexistent"))
    context = github_context(decode(event_path.read_bytes()), os.environ, git(ROOT, "rev-parse", "HEAD").decode().strip())
    scratch = Path(os.environ["RUNNER_TEMP"])
    expected = scratch / ("colbert-native-" + str(context["run_id"]) + "-1")
    need(work == expected and work.is_absolute() and not work.exists() and work.resolve() == work
         and os.getuid() > 0 and sys.version_info[:3] == (3, 12, 16), "fixed clean hosted workspace or Python identity differs")
    fixtures()
    host = capacity_observation(scratch)
    need(type(host["available_bytes"]) is int and host["available_bytes"] >= LIMITS["min_available_bytes"]
         and host["disk"]["known"] and host["disk"]["free_bytes"] >= LIMITS["min_disk_free_bytes"],
         "complete preflight memory or disk capacity is insufficient")
    work.mkdir(mode=0o700)
    for name in ("evidence", "home", "tmp", "assets", "wheels", "state"):
        (work / name).mkdir()
    admission = {**context, "work": str(work), "uid": os.getuid(), "activation": binding,
                 "supervisor_network_namespace": os.readlink("/proc/self/ns/net"),
                 "condition_sha256": sha256(ROOT / CONDITION_PATH), "sources_sha256": sha256(ROOT / SOURCES_PATH)}
    write_original(work / "evidence/admission.json", admission)
    write_original(work / "evidence/preflight.json", host)
    for path in SOURCE_PATHS:
        destination = work / "evidence/source-originals" / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("xb") as stream:
            stream.write((ROOT / path).read_bytes())
    results = []
    try:
        for stage in ("prepare", "worker"):
            result = supervise_unit(work, stage, Path(sys.executable), admission)
            results.append(result)
            if not result["accepted"]:
                break
    except Exception as error:
        write_original(work / "evidence/controller.failed.json", {"error_type": type(error).__name__})
    summary = summarize(work / "evidence")
    summary["stages"] = results
    if len(results) != 2 or not all(row["accepted"] for row in results):
        summary["status"] = "failed"
    removed = []
    if results and all(row["cleanup_confirmed"] for row in results):
        for name in ("assets", "wheels", "venv", "state", "home", "tmp"):
            path = work / name
            need(not path.is_symlink(), "owned temporary asset directory became a link")
            if path.exists():
                shutil.rmtree(path)
            removed.append(name)
    write_original(work / "evidence/temporary-assets.json", {"removed_directories": removed,
                   "removal_confirmed": len(removed) == 6,
                   "retained_when_cleanup_unconfirmed": len(removed) != 6})
    if len(removed) != 6:
        summary["status"] = "failed"
    write_original(work / "evidence/summary.json", summary)
    seal_evidence(work / "evidence")
    return 0 if summary["status"] == "passed" else 1


def plan():
    condition = read_condition()
    documents, queries = fixtures()
    blockers = source_blockers(decode((ROOT / SOURCES_PATH).read_bytes()))
    if condition["activation"] is None or not condition["execution_enabled"]:
        blockers.insert(0, "source_not_activated")
    else:
        try:
            verify_activation(condition)
        except (ValueError, OSError, subprocess.SubprocessError):
            blockers.insert(0, "source_activation_not_verified")
    return {"execution_enabled": not blockers, "native_execution": False, "documents": 5,
            "queries": 10, "phases": list(PHASES), "planned_searches": 60,
            "task_qualified": False, "blockers": blockers, "limits": condition["limits"],
            "fixture_sha256": FIXTURES, "source_condition_enabled": condition["execution_enabled"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "execute", "prepare", "worker", "phase", "report", "restore-report"))
    parser.add_argument("--work", type=Path)
    parser.add_argument("--phase", choices=PHASES)
    parser.add_argument("--native", action="store_true")
    parser.add_argument("--log", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    if args.command == "plan":
        print(json.dumps(plan(), sort_keys=True))
        return 0
    if args.command == "report":
        need(args.work is not None, "report requires an existing work path")
        return report_evidence(args.work)
    if args.command == "restore-report":
        need(args.log is not None and args.output is not None, "restore-report requires local log and output paths")
        print(json.dumps(restore_report(args.log, args.output), sort_keys=True))
        return 0
    try:
        condition = read_condition()
        verify_activation(condition)
        require_sources(decode((ROOT / SOURCES_PATH).read_bytes()))
        need(args.work is not None, "native work path is required")
        if args.command == "execute":
            return execute(args.work)
        need(args.native, "internal native entry requires its explicit source-bound flag")
        if args.command == "phase":
            need(args.phase is not None, "fixed native phase is required")
            return phase_entry(args.work, args.phase)
        return prepare(args.work) if args.command == "prepare" else worker(args.work)
    except Exception as error:
        # Network errors can carry temporary signed redirects. Preserve their
        # class and the already-written original receipts without exposing URLs.
        print(str(error) if isinstance(error, ValueError) else type(error).__name__, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
