"""Bounded supervision of one caller-owned Liquid CPU systemd service.

No launch occurs in this module. The caller attempts creation of the unique
service returned by ``service_command`` and then calls ``monitor_service``.
Kernel limits complement sampled observations; an incomplete observation fails
closed. Model loading, requests and decision qualification belong to the worker.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import time

from . import probe_public_cpu as capacity

GIB = 1024 ** 3
MEMORY_MAX = 6 * GIB
WORKER_SECONDS = 660
LOAD_SECONDS = 120
REQUEST_SECONDS = 60
INFERENCE_SECONDS = 480
CLEANUP_SECONDS = 20
ACTIVE_SECONDS = WORKER_SECONDS - CLEANUP_SECONDS
POLL_SECONDS = 0.25
TERMINAL_TRANSITION_SECONDS = 2
TERMINAL_TRANSITION_OBSERVATIONS = 9
MAX_RECEIPT_BYTES = 28 * 1024 ** 2
D03_MAX_RECEIPT_BYTES = 34 * 1024 ** 2
PROCESS_STATUS_DIAGNOSTIC_BYTES = 4096
PROCESS_TASK_DIAGNOSTIC_LIMIT = 128
PROCESS_STATES = frozenset((
    "R (running)", "S (sleeping)", "D (disk sleep)", "T (stopped)",
    "t (tracing stop)", "X (dead)", "Z (zombie)", "P (parked)", "I (idle)",
))
PROPERTIES = (
    "Id", "Description", "Transient", "LoadState", "ActiveState", "SubState",
    "MainPID", "ControlPID", "ExecMainPID", "ExecMainCode", "ExecMainStatus",
    "ExecMainStartTimestampMonotonic", "ExecMainExitTimestampMonotonic", "Result",
    "ControlGroup", "User", "Type", "MemoryAccounting", "MemoryMax", "MemorySwapMax",
    "RuntimeMaxUSec", "TimeoutStopUSec", "KillMode", "SendSIGKILL", "Restart", "OOMPolicy",
    "RemainAfterExit", "PrivateNetwork", "PrivateDevices", "NoNewPrivileges",
    "ReadOnlyPaths", "CPUQuotaPerSecUSec", "TasksMax",
    "ProtectSystem", "ReadWritePaths", "WorkingDirectory", "ExecStart", "InvocationID",
)


def _unit(unit: str) -> str:
    if not isinstance(unit, str) or not re.fullmatch(r"liquid-[A-Za-z0-9][A-Za-z0-9_-]{0,120}\.service", unit):
        raise ValueError("expected a unique liquid-*.service name without patterns")
    return unit


def _path(value: Path | str) -> Path:
    path = Path(value)
    # These are internal runner paths, never shell input or systemd specifiers.
    if (not path.is_absolute() or ".." in path.parts
            or not re.fullmatch(r"/[A-Za-z0-9_./-]+", str(path))):
        raise ValueError("expected a plain absolute runner path")
    return path


def _description(work: Path) -> str:
    return "models_lang Liquid CPU canary " + str(work)


def _worker_module(work: Path) -> str:
    if work.name.startswith("ranking-stage-"):
        if not re.fullmatch(r"ranking-stage-(r00|r02)-[1-9][0-9]*", work.name):
            raise ValueError("invalid ranking-stage worker reservation")
        return "training.prompt_ranking_stage"
    if work.name.startswith("prompt-stage-"):
        if not re.fullmatch(r"prompt-stage-(p00|instructions|definitions|combined)-[1-9][0-9]*", work.name):
            raise ValueError("invalid prompt-stage worker reservation")
        return "training.prompt_qualification_stage"
    if re.fullmatch(r"d03-wave-(base|rubric|pairs|rank)-[1-9][0-9]*", work.name):
        return "training.decision_models.d03_wave"
    return "training.decision_models.liquid_cpu_canary"


def service_command(unit: str, work: Path, repo: Path, python: Path, uid: int) -> list[str]:
    """Return the fixed transient-service command; do not run or download it."""
    unit, work, repo, python = _unit(unit), _path(work), _path(repo), _path(python)
    if type(uid) is not int or uid <= 0:
        raise ValueError("the worker must use the non-root runner uid")
    environment = {
        "PATH": "/usr/bin:/bin", "PYTHONPATH": str(repo / "src") + ":" + str(repo),
        "PYTHONDONTWRITEBYTECODE": "1", "HF_HUB_OFFLINE": "1",
        "HF_HUB_DISABLE_IMPLICIT_TOKEN": "1", "TRANSFORMERS_OFFLINE": "1",
        "TOKENIZERS_PARALLELISM": "false", "OMP_NUM_THREADS": "3", "MKL_NUM_THREADS": "3",
    }
    wave = _worker_module(work) in ("training.decision_models.d03_wave", "training.prompt_qualification_stage",
                                  "training.prompt_ranking_stage")
    if wave:
        environment.update(HOME=str(work), TMPDIR=str(work), LANG="C.UTF-8",
                           HF_HUB_DISABLE_TELEMETRY="1", CUDA_VISIBLE_DEVICES="")
    properties = {
        "Type": "exec", "User": str(uid), "WorkingDirectory": str(repo),
        "Environment": "PYTHONPATH=" + environment["PYTHONPATH"],
        "Slice": "system.slice", "MemoryAccounting": "yes",
        "MemoryMax": str(MEMORY_MAX), "MemorySwapMax": "0",
        "RuntimeMaxSec": str(ACTIVE_SECONDS), "TimeoutStopSec": str(CLEANUP_SECONDS),
        "KillMode": "control-group", "SendSIGKILL": "yes", "Restart": "no",
        "OOMPolicy": "kill",
        "RemainAfterExit": "yes", "PrivateNetwork": "yes", "PrivateDevices": "yes",
        "NoNewPrivileges": "yes", "ProtectSystem": "strict", "ReadWritePaths": str(work),
        "StandardOutput": "append:" + str(work / "worker.log"),
        "StandardError": "append:" + str(work / "worker.log"),
    }
    if wave:
        properties.update(ReadOnlyPaths=str(work / "assets"), CPUQuota="300%", TasksMax="128")
    return [
        "sudo", "-n", "/usr/bin/systemd-run", "--system", "--no-ask-password",
        "--unit=" + unit, "--description=" + _description(work), "--expand-environment=no",
        *("--property=" + key + "=" + value for key, value in properties.items()),
        "/usr/bin/env", "-i", *(key + "=" + value for key, value in environment.items()),
        str(python), "-B", "-m", _worker_module(work), "worker",
        "--work", str(work),
    ]


def hardware_preflight(work: Path) -> dict:
    """Read the outer runner's complete memory hierarchy before service launch."""
    work = _path(work)
    memory = capacity.memory_info(capacity.read_text(Path("/proc/meminfo")) or "")
    cgroup = capacity.cgroup_memory(
        capacity.read_text(Path("/proc/self/cgroup")), Path("/sys/fs/cgroup"),
        mountinfo_text=capacity.read_text(Path("/proc/self/mountinfo")),
        cgroup_namespace=capacity.read_namespace(Path("/proc/self/ns/cgroup")),
    )
    available = capacity.effective_available(memory, cgroup)
    disk = capacity.disk_info(work)
    parent_netns = capacity.read_namespace(Path("/proc/self/ns/net"))
    architecture = platform.machine()
    passed = (type(available) is int and available >= 8 * GIB
              and type(disk.get("free_bytes")) is int and disk["free_bytes"] >= 4 * GIB
              and architecture == "x86_64"
              and isinstance(parent_netns, str) and re.fullmatch(r"net:\[\d+\]", parent_netns) is not None)
    return {
        "passed": passed, "architecture": architecture,
        "effective_available_memory_bytes": available, "disk_free_bytes": disk.get("free_bytes"),
        "required_available_memory_bytes": 8 * GIB, "required_disk_free_bytes": 4 * GIB,
        "parent_netns": parent_netns, "memory": memory, "cgroup": cgroup, "disk": disk,
    }


def _run(argv: list[str], timeout: float = 2) -> subprocess.CompletedProcess:
    return subprocess.run(argv, capture_output=True, text=True, check=False,
                          timeout=timeout, env={"PATH": "/usr/bin:/bin", "LANG": "C"})


def _show(unit: str, timeout: float = 2) -> dict[str, str]:
    result = _run(["/usr/bin/systemctl", "show", _unit(unit), "--no-pager", "--all",
                   *("--property=" + key for key in PROPERTIES)], timeout)
    values = {}
    for line in result.stdout.splitlines():
        key, separator, value = line.partition("=")
        if not separator or key in values:
            raise ValueError("invalid systemd property response")
        values[key] = value
    if result.returncode != 0 and not (result.returncode == 1 and values.get("LoadState") == "not-found"):
        raise RuntimeError("systemd property observation failed")
    if values.get("Id") != unit or not values.get("ActiveState"):
        raise ValueError("systemd unit identity or state unavailable")
    return values


def _integer(value: object) -> int:
    if not isinstance(value, str) or not value.strip().isdigit():
        raise ValueError("integer observation unavailable")
    return int(value.strip())


def _seconds(value: str) -> float:
    """systemctl renders USec properties as e.g. '11min' and '20s'."""
    if value.isdigit():
        return int(value) / 1_000_000
    factors = {"us": 1e-6, "ms": 1e-3, "s": 1, "min": 60, "h": 3600, "d": 86400}
    matches = list(re.finditer(r"(\d+(?:\.\d+)?)(us|ms|min|s|h|d)", value))
    if not matches or "".join(match.group(0) for match in matches) != value.replace(" ", ""):
        raise ValueError("systemd time observation unavailable")
    return sum(float(match.group(1)) * factors[match.group(2)] for match in matches)


def _counters(path: Path) -> dict[str, int]:
    result = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) != 2 or parts[0] in result:
            raise ValueError("invalid cgroup counter observation")
        result[parts[0]] = _integer(parts[1])
    return result


def _owned(values: dict, unit: str, work: Path) -> bool:
    command = values.get("ExecStart", "")
    return (values.get("Id") == unit and values.get("Transient") == "yes"
            and values.get("Description") == _description(work)
            and values.get("ReadWritePaths") == str(work)
            and values.get("User") == str(os.getuid()) and os.getuid() > 0
            and values.get("Type") == "exec"
            and values.get("WorkingDirectory") == str(Path(__file__).resolve().parents[2])
            and values.get("ControlGroup") in ("", "/system.slice/" + unit)
            and "path=/usr/bin/env ;" in command
            and " -B -m " + _worker_module(work) + " worker --work " + str(work) + " ;" in command
            and re.fullmatch(r"[0-9a-f]{32}", values.get("InvocationID", "")) is not None)


def _contained_processes(pid: int, group: str) -> dict:
    """Observe current descendants, including threads that spawn children."""
    seen, pending = set(), [pid]
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        if len(seen) >= 512:
            raise ValueError("process containment observation exceeded its bound")
        seen.add(current)
        proc = Path("/proc") / str(current)
        membership = (proc / "cgroup").read_text(encoding="utf-8").strip()
        if membership != "0::" + group and not membership.startswith("0::" + group + "/"):
            return {"verified": False, "observed_pids": sorted(seen)}
        tasks = list((proc / "task").iterdir())
        if len(tasks) > 512:
            raise ValueError("thread containment observation exceeded its bound")
        for task in tasks:
            pending.extend(_integer(value) for value in (task / "children").read_text().split())
    return {"verified": True, "observed_pids": sorted(seen)}


def _service_memory_observation(unit: str, *, expected_parent_netns: str | None = None,
                                work: Path | None = None, properties: dict | None = None) -> dict:
    """Read manager settings, actual child membership and kernel ancestor caps."""
    unit = _unit(unit)
    values = _show(unit) if properties is None else properties
    pid = _integer(values.get("MainPID"))
    if pid == 0:
        raise ValueError("running worker pid unavailable")
    proc = Path("/proc") / str(pid)
    expected_group = "/system.slice/" + unit
    membership = capacity.read_text(proc / "cgroup")
    cgroup = capacity.cgroup_memory(
        membership, Path("/sys/fs/cgroup"),
        mountinfo_text=capacity.read_text(proc / "mountinfo"),
        cgroup_namespace=capacity.read_namespace(proc / "ns/cgroup"),
    )
    if values.get("ControlGroup") != expected_group or membership != "0::" + expected_group + "\n":
        raise ValueError("worker service cgroup membership mismatch")
    leaf = Path("/sys/fs/cgroup") / expected_group.lstrip("/")
    maximum = _integer((leaf / "memory.max").read_text())
    swap_maximum = _integer((leaf / "memory.swap.max").read_text())
    current = _integer((leaf / "memory.current").read_text())
    peak = _integer((leaf / "memory.peak").read_text())
    oom_group = _integer((leaf / "memory.oom.group").read_text())
    events, cgroup_events = _counters(leaf / "memory.events"), _counters(leaf / "cgroup.events")
    namespace = capacity.read_namespace(proc / "ns/net")
    network_ok = (isinstance(expected_parent_netns, str)
                  and re.fullmatch(r"net:\[\d+\]", expected_parent_netns) is not None
                  and isinstance(namespace, str) and re.fullmatch(r"net:\[\d+\]", namespace) is not None
                  and namespace != expected_parent_netns)
    expected = {
        "Id": unit, "Transient": "yes", "Type": "exec", "User": str(os.getuid()),
        "ActiveState": "active", "SubState": "running",
        "MemoryAccounting": "yes", "MemoryMax": str(MEMORY_MAX), "MemorySwapMax": "0",
        "KillMode": "control-group", "SendSIGKILL": "yes", "Restart": "no",
        "OOMPolicy": "kill",
        "RemainAfterExit": "yes", "PrivateNetwork": "yes", "PrivateDevices": "yes",
        "NoNewPrivileges": "yes", "ProtectSystem": "strict",
    }
    if work is not None:
        expected.update(Description=_description(_path(work)), ReadWritePaths=str(_path(work)))
    declared_work = _path(values.get("ReadWritePaths", "")) if work is None else _path(work)
    if _worker_module(declared_work) in ("training.decision_models.d03_wave", "training.prompt_qualification_stage",
                                        "training.prompt_ranking_stage"):
        expected.update(ReadOnlyPaths=str(declared_work / "assets"), TasksMax="128")
        if _seconds(values.get("CPUQuotaPerSecUSec", "")) != 3:
            raise ValueError("wave CPU quota mismatch")
    manager_ok = (os.getuid() > 0 and all(values.get(key) == value for key, value in expected.items())
                  and _owned(values, unit, declared_work)
                  and _seconds(values.get("RuntimeMaxUSec", "")) == ACTIVE_SECONDS
                  and _seconds(values.get("TimeoutStopUSec", "")) == CLEANUP_SECONDS)
    memory = capacity.memory_info(capacity.read_text(Path("/proc/meminfo")) or "")
    available = capacity.effective_available(memory, cgroup)
    containment = _contained_processes(pid, expected_group)
    verified = (manager_ok and network_ok and maximum == MEMORY_MAX and swap_maximum == 0
                and cgroup.get("accounting_complete") is True
                and type(available) is int and containment["verified"]
                and cgroup_events.get("populated") == 1
                and oom_group == 1
                and all(key in events for key in ("oom", "oom_kill", "max"))
                and events.get("oom") == events.get("oom_kill") == 0
                and current <= maximum and peak <= maximum)
    return {
        "verified": verified, "controller": "cgroup_v2",
        "accounting": "cgroup_v2_memory_current_including_cache",
        "active": verified, "limits_read_back_verified": verified,
        "all_processes_contained": verified, "process_containment": containment,
        "main_pid": pid, "control_group": expected_group, "properties": values,
        "manager_limits_verified": manager_ok, "private_network_verified": network_ok,
        "parent_netns": expected_parent_netns, "network_namespace": namespace,
        "memory_max_bytes": maximum, "memory_swap_max_bytes": swap_maximum,
        "memory_current_bytes": current, "memory_peak_bytes": peak,
        "memory_oom_group": oom_group, "observed_monotonic": time.monotonic(),
        "memory_events": events, "cgroup_events": cgroup_events,
        "effective_available_memory_bytes": available, "memory": memory, "cgroup": cgroup,
    }


def service_memory(unit: str, *, expected_parent_netns: str | None = None,
                   work: Path | None = None, properties: dict | None = None) -> dict:
    """Return explicit false admission fields when any required proof is absent."""
    try:
        return _service_memory_observation(unit, expected_parent_netns=expected_parent_netns,
                                           work=work, properties=properties)
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, subprocess.SubprocessError) as error:
        return {
            "verified": False, "controller": "cgroup_v2",
            "accounting": "cgroup_v2_memory_current_including_cache", "active": False,
            "limits_read_back_verified": False, "all_processes_contained": False,
            "memory_max_bytes": None, "memory_swap_max_bytes": None,
            "error_type": type(error).__name__, "properties": properties,
        }


def _read_receipt(work: Path) -> dict:
    limit = (D03_MAX_RECEIPT_BYTES if re.fullmatch(r'liquid-d03-cpu-[1-9][0-9]*', work.name)
             else MAX_RECEIPT_BYTES)
    with (work / "receipt.json").open("rb") as handle:
        raw = handle.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("worker receipt exceeds the observation bound")
    value = json.loads(raw)
    if not isinstance(value, dict) or not isinstance(value.get("runtime"), dict):
        raise ValueError("worker receipt or runtime observation unavailable")
    return value


def _clock(value: object, now: float) -> float:
    if type(value) not in (int, float) or not math.isfinite(value) or not 0 < value <= now:
        raise ValueError("invalid worker monotonic timestamp")
    return float(value)


def _deadline_reason(receipt: dict, now: float, started: float, anchors: dict) -> str | None:
    if now - started >= ACTIVE_SECONDS:
        return "worker_cleanup_reserve_exhausted"
    runtime = receipt["runtime"]
    worker = runtime.get("worker_started_monotonic")
    if worker is None:
        return None if receipt.get("phase") in ("reserved", "preparing") and now - started < 10 else "worker_start_receipt_unavailable"
    worker = _clock(worker, now)
    if worker < started - 0.1:
        raise ValueError("worker timestamp precedes the owned service")
    for field, limit, reason in (
        ("worker_started_monotonic", WORKER_SECONDS, "worker_deadline_exhausted"),
        ("load_started_monotonic", LOAD_SECONDS, "load_deadline_exhausted"),
    ):
        value = runtime.get(field)
        if value is None:
            continue
        value = _clock(value, now)
        if value < worker or (field in anchors and anchors[field] != value):
            raise ValueError("worker phase clock changed or predates the worker")
        anchors[field] = value
        if now - value >= limit:
            return reason
    first, completed = runtime.get("inference_started_monotonic"), runtime.get("inference_completed_monotonic")
    if first is None:
        if "inference_started_monotonic" in anchors or completed is not None:
            raise ValueError("aggregate inference clock was cleared or never started")
    else:
        first = _clock(first, now)
        if first < worker or anchors.get("inference_started_monotonic", first) != first:
            raise ValueError("aggregate inference start changed or predates the worker")
        anchors["inference_started_monotonic"] = first
        if completed is None:
            if "inference_completed_monotonic" in anchors:
                raise ValueError("aggregate inference completion was cleared")
            if now - first >= INFERENCE_SECONDS:
                return "aggregate_request_deadline_exhausted"
        else:
            completed = _clock(completed, now)
            if (completed < first or anchors.get("inference_completed_monotonic", completed) != completed
                    or runtime.get("active_request_started_monotonic") is not None):
                raise ValueError("invalid or changed aggregate inference completion")
            anchors["inference_completed_monotonic"] = completed
            if completed - first > INFERENCE_SECONDS:
                return "aggregate_request_deadline_exhausted"
    active = runtime.get("active_request_started_monotonic")
    if active is not None:
        active = _clock(active, now)
        if active < worker or active < anchors.get("inference_started_monotonic", float("inf")):
            raise ValueError("active request has no valid aggregate inference clock")
        if now - active >= REQUEST_SECONDS:
            return "request_deadline_exhausted"
    return None


def _terminal(values: dict) -> bool:
    return (values.get("MainPID") == "0" and
            (values.get("ActiveState") in ("failed", "inactive")
             or values.get("SubState") == "exited"))


def _empty_group(path: Path) -> bool:
    try:
        return _counters(path / "cgroup.events").get("populated") == 0
    except FileNotFoundError:
        # An inaccessible mount or manager is not evidence that a group is gone.
        return path.parent.is_dir() and not path.exists()


def _terminal_memory(unit: str, work: Path, receipt: dict, initial: dict, values: dict) -> dict:
    """Bind the worker's final sample before systemd prunes its exited cgroup.

    systemd 255 service_set_state(SERVICE_EXITED) calls unit_prune_cgroup even with
    RemainAfterExit=yes. Missing final kernel files therefore must not become zero
    counters or an assumed peak. Keep the worker's explicit pre-exit measurement.
    """
    sample = receipt.get("worker_terminal_memory")
    if not isinstance(sample, dict) or sample.get("verified") is not True:
        raise ValueError("terminal worker memory proof unavailable")
    properties = sample.get("properties")
    if (not isinstance(properties, dict) or not _owned(properties, unit, work)
            or properties.get("InvocationID") != initial.get("InvocationID")
            or str(sample.get("main_pid")) != values.get("ExecMainPID")
            or sample.get("control_group") != "/system.slice/" + unit
            or sample.get("parent_netns") != receipt.get("parent_netns")):
        raise ValueError("terminal memory snapshot belongs to another service")
    exited = _integer(values.get("ExecMainExitTimestampMonotonic")) / 1_000_000
    observed = _clock(sample.get("observed_monotonic"), exited)
    if observed < _clock(receipt["runtime"].get("worker_started_monotonic"), exited):
        raise ValueError("terminal memory snapshot predates the worker")
    completed = receipt["runtime"].get("inference_completed_monotonic")
    if completed is not None and observed < _clock(completed, exited):
        raise ValueError("terminal memory snapshot predates inference completion")
    leaf = Path("/sys/fs/cgroup") / ("system.slice/" + unit)
    result = {"source": "worker_pre_exit_snapshot", "worker_snapshot": sample, "kernel_cgroup_pruned": False}
    try:
        events = _counters(leaf / "memory.events")
        peak = _integer((leaf / "memory.peak").read_text())
        result.update(source="live_terminal_cgroup", memory_events=events, memory_peak_bytes=peak)
    except FileNotFoundError:
        if not _empty_group(leaf):
            raise ValueError("terminal cgroup accounting is incomplete") from None
        result.update(kernel_cgroup_pruned=True, memory_events=sample.get("memory_events"),
                      memory_peak_bytes=sample.get("memory_peak_bytes"))
    events, peak = result["memory_events"], result["memory_peak_bytes"]
    result["verified"] = (isinstance(events, dict)
                          and all(type(events.get(key)) is int and events[key] == 0 for key in ("oom", "oom_kill"))
                          and type(peak) is int and 0 <= peak <= MEMORY_MAX)
    return result


def _memory_within_limits(sample: dict) -> bool:
    fields = ("memory_max_bytes", "memory_swap_max_bytes", "memory_current_bytes", "memory_peak_bytes")
    events = sample.get("memory_events")
    return (all(type(sample.get(key)) is int for key in fields)
            and sample["memory_max_bytes"] == MEMORY_MAX and sample["memory_swap_max_bytes"] == 0
            and 0 <= sample["memory_current_bytes"] <= sample["memory_peak_bytes"] <= MEMORY_MAX
            and sample["memory_peak_bytes"] > 0 and isinstance(events, dict)
            and all(type(events.get(key)) is int and events[key] == 0 for key in ("oom", "oom_kill")))


def _diagnostic_pid(pid: object) -> int | None:
    return pid if type(pid) is int and 0 < pid <= 2 ** 31 - 1 else None


def _status_diagnostic(state: list[str], rss: list[list[str]]) -> dict:
    """Project only fixed states and capped shape counts; never raw status text."""
    return {
        "state": state[0].split(" ", 1)[0] if len(state) == 1 and state[0] in PROCESS_STATES else None,
        "state_fields": min(len(state), 2), "rss_fields": min(len(rss), 2),
        "rss_columns": min(len(rss[0]), 4) if len(rss) == 1 else None,
        "rss_kib": rss[0][2] == "kB" if len(rss) == 1 and len(rss[0]) == 3 else None,
    }


def _diagnostic_error_type(error: BaseException) -> str:
    return next((name for kind, name in (
        (FileNotFoundError, "FileNotFoundError"), (PermissionError, "PermissionError"),
        (UnicodeError, "UnicodeError"), (OSError, "OSError"), (KeyboardInterrupt, "KeyboardInterrupt"),
    ) if isinstance(error, kind)), "unclassified")


def _present_worker_diagnostic(pid: int) -> dict:
    """Observe a PID already known present, solely before its unchanged rejection."""
    result = {
        "diagnostic_only": True, "pid": _diagnostic_pid(pid), "pid_role": "worker",
        "reader_stage": "status_read", "reason": "status_unavailable", "status_bytes": None,
        "state": None, "state_fields": None, "rss_fields": None, "rss_columns": None,
        "rss_kib": None, "error_type": None,
    }
    try:
        with (Path("/proc") / str(pid) / "status").open("rb") as source:
            raw = source.read(PROCESS_STATUS_DIAGNOSTIC_BYTES + 1)
        result["status_bytes"] = len(raw)
        if len(raw) > PROCESS_STATUS_DIAGNOSTIC_BYTES:
            result["reason"] = "status_too_large"
            return result
        lines = raw.decode("utf-8").splitlines()
        state = [line.partition(":")[2].strip() for line in lines if line.startswith("State:")]
        rss = [line.split() for line in lines if line.startswith("VmRSS:")]
        result.update(_status_diagnostic(state, rss), reader_stage="status_fields")
        result["reason"] = "present_process_observed" if result["state"] is not None else "state_unavailable"
    except (Exception, KeyboardInterrupt) as error:
        # This optional read must never replace the known present-PID failure or
        # interrupt its cleanup. Persist a fixed class, without exception text.
        result["error_type"] = _diagnostic_error_type(error)
    return result


def _diagnostic_pid_text(value: str) -> int | None:
    return _diagnostic_pid(int(value)) if re.fullmatch(r"[1-9][0-9]{0,9}", value) else None


def _retired_tasks_diagnostic(tasks: list[Path]) -> dict:
    """Bounded sequential task witnesses before an unchanged rejection, never an RSS proof."""
    limit = PROCESS_TASK_DIAGNOSTIC_LIMIT
    result = {"diagnostic_only": True, "task_limit": limit, "child_limit": limit,
              "task_limit_exceeded": len(tasks) > limit, "tasks": []}
    for task in tasks[:limit]:
        row = {"tid": _diagnostic_pid_text(task.name), "state": None, "state_fields": None,
               "rss_fields": None, "rss_columns": None, "rss_kib": None,
               "status_bytes": None, "status_error": None, "children_bytes": None, "children_error": None,
               "child_count": None, "child_pids": None, "child_limit_exceeded": None}
        result["tasks"].append(row)
        if row["tid"] is None:
            row.update(status_error="task_id_unavailable", children_error="task_id_unavailable")
            continue
        for entry in ("status", "children"):
            try:
                with (task / entry).open("rb") as source:
                    raw = source.read(PROCESS_STATUS_DIAGNOSTIC_BYTES + 1)
                row[entry + "_bytes"] = len(raw)
                if len(raw) > PROCESS_STATUS_DIAGNOSTIC_BYTES:
                    row[entry + "_error"] = "byte_limit_exceeded"
                    continue
                text = raw.decode("utf-8")
                if entry == "status":
                    lines = text.splitlines()
                    state = [line.partition(":")[2].strip() for line in lines if line.startswith("State:")]
                    rss = [line.split() for line in lines if line.startswith("VmRSS:")]
                    row.update(_status_diagnostic(state, rss))
                else:
                    children = text.split()
                    row.update(child_count=min(len(children), limit + 1), child_limit_exceeded=len(children) > limit,
                               child_pids=[_diagnostic_pid_text(value) for value in children[:limit]])
            except (Exception, KeyboardInterrupt) as error:
                row[entry + "_error"] = _diagnostic_error_type(error)
    return result


def _require_vanished_pid(pid: int, *, diagnostics: dict | None = None) -> None:
    try:
        (Path("/proc") / str(pid)).stat()
    except FileNotFoundError:
        return
    if diagnostics is not None:
        diagnostics["present_worker"] = _present_worker_diagnostic(pid)
    raise ValueError("terminal_transition_worker_still_present")


def _disappearance_readback(failed: dict, prior: dict) -> bool:
    """Distinguish unavailable process metadata from observed isolation faults."""
    if failed.get("error_type") == "FileNotFoundError":
        return (set(failed) == {"verified", "controller", "accounting", "active", "limits_read_back_verified",
                               "all_processes_contained", "memory_max_bytes", "memory_swap_max_bytes",
                               "error_type", "properties"}
                and failed.get("memory_max_bytes") is None and failed.get("memory_swap_max_bytes") is None)
    if failed.get("error_type") is not None:
        return False
    containment = failed.get("process_containment", {})
    namespace = failed.get("network_namespace")
    network_ok = ((namespace is None and failed.get("private_network_verified") is False)
                  or (namespace == prior.get("network_namespace")
                      and failed.get("private_network_verified") is True))
    cgroup = failed.get("cgroup", {})
    hierarchy = cgroup.get("hierarchy_root", {})
    missing = {"namespace": None, "mountinfo_readable": False, "matching_mount_count": 0,
               "filesystem": None, "mount_root": None, "nested_mounts": []}
    absent_proc_metadata = (cgroup.get("accounting_complete") is False and cgroup.get("observations") == []
                            and all(key in hierarchy and hierarchy[key] == value for key, value in missing.items())
                            and all(hierarchy.get(key, True) is True
                                    for key in ("controllers_readable", "memory_controller_available"))
                            and failed.get("effective_available_memory_bytes") is None)
    accounting_complete = (cgroup.get("accounting_complete") is True
                           and type(failed.get("effective_available_memory_bytes")) is int)
    events = failed.get("cgroup_events", {})
    max_events = failed.get("memory_events", {}).get("max")
    return (failed.get("verified") is False and failed.get("manager_limits_verified") is True
            and containment.get("verified") is True
            and prior.get("main_pid") in containment.get("observed_pids", [])
            and failed.get("main_pid") == prior.get("main_pid")
            and failed.get("control_group") == prior.get("control_group")
            and failed.get("parent_netns") == prior.get("parent_netns")
            and type(failed.get("memory_oom_group")) is int and failed["memory_oom_group"] == 1
            and type(events.get("populated")) is int and events["populated"] in (0, 1)
            and type(max_events) is int and max_events >= 0
            and network_ok and (accounting_complete or absent_proc_metadata)
            and _memory_within_limits(failed))


def _terminal_transition(unit: str, work: Path, receipt: dict, initial: dict, started: float,
                         anchors: dict, prior: dict | None, report: dict) -> tuple[dict, dict]:
    """Observe a vanished completed worker; never retry a failed live check."""
    transition = {"status": "failed", "eligible": False, "stop_reason": None,
                  "limit_seconds": TERMINAL_TRANSITION_SECONDS,
                  "maximum_observations": TERMINAL_TRANSITION_OBSERVATIONS, "observations": []}
    report["terminal_transition"] = transition

    def need(value: bool, reason: str) -> None:
        if not value:
            raise ValueError(reason)

    def fingerprint(value: dict) -> str:
        return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                         allow_nan=False).encode()).hexdigest()

    try:
        failure = report["resource_observation_failure"]
        began = _clock(failure["failed_monotonic"], time.monotonic())
        deadline = min(began + TERMINAL_TRANSITION_SECONDS, started + ACTIVE_SECONDS)
        transition.update(started_monotonic=began, deadline_monotonic=deadline)
        need(isinstance(prior, dict) and prior.get("verified") is True, "terminal_transition_requires_running")
        sample = receipt.get("worker_terminal_memory")
        need(isinstance(sample, dict) and sample.get("verified") is True, "terminal_memory_missing")
        need(receipt.get("phase") == "worker_complete" and receipt.get("status") == "completed"
             and receipt["runtime"].get("load_started_monotonic") is None
             and receipt["runtime"].get("active_request_started_monotonic") is None
             and receipt["runtime"].get("inference_completed_monotonic") is not None,
             "terminal_transition_worker_incomplete")
        if failure["stage"] == "resource_readback":
            failed = failure["observation"]
            need(_disappearance_readback(failed, prior), "terminal_transition_resource_fault")
        else:
            need(failure["stage"] == "rss" and failure.get("error_type") == "FileNotFoundError",
                 "terminal_transition_rss_error")
        pid = sample.get("main_pid")
        need(type(pid) is int and pid > 0 and pid == prior.get("main_pid"), "terminal_memory_pid")
        fixed = ("InvocationID", "ExecMainPID", "ExecMainStartTimestampMonotonic", "MemoryAccounting",
                 "MemoryMax", "MemorySwapMax", "RuntimeMaxUSec", "TimeoutStopUSec", "KillMode",
                 "SendSIGKILL", "Restart", "OOMPolicy", "RemainAfterExit", "PrivateNetwork",
                 "PrivateDevices", "NoNewPrivileges", "ProtectSystem", "ReadOnlyPaths",
                 "CPUQuotaPerSecUSec", "TasksMax")
        if failure["stage"] == "resource_readback":
            values = failure["observation"].get("properties")
            need(isinstance(values, dict) and _owned(values, unit, work)
                 and values.get("MainPID") == str(pid)
                 and all(values.get(key) == initial.get(key) for key in fixed), "failed_readback_identity")
        for row in (prior, sample):
            values = row.get("properties")
            need(isinstance(values, dict) and _owned(values, unit, work)
                 and values.get("MainPID") == values.get("ExecMainPID") == str(pid)
                 and all(values.get(key) == initial.get(key) for key in fixed)
                 and row.get("control_group") == "/system.slice/" + unit
                 and row.get("parent_netns") == receipt.get("parent_netns")
                 and row.get("manager_limits_verified") is True and _memory_within_limits(row),
                 "terminal_memory_identity_or_limits")
        namespace = sample.get("network_namespace")
        need(isinstance(namespace, str) and re.fullmatch(r"net:\[\d+\]", namespace) is not None
             and namespace == prior.get("network_namespace") and namespace != receipt.get("parent_netns"),
             "terminal_memory_namespace")
        now = time.monotonic()
        need(_clock(sample.get("observed_monotonic"), now)
             >= _clock(receipt["runtime"]["inference_completed_monotonic"], now)
             and _clock(prior.get("observed_monotonic"), now)
             >= _clock(receipt["runtime"]["worker_started_monotonic"], now), "terminal_memory_order")
        digest = fingerprint(receipt)
        transition.update(worker_receipt_object_sha256=digest, prior_live_observation=prior)
        _require_vanished_pid(pid, diagnostics=transition)
        need(_empty_group(Path("/sys/fs/cgroup/system.slice") / unit), "terminal_transition_group_not_empty")
        transition["eligible"] = True
        for _ in range(TERMINAL_TRANSITION_OBSERVATIONS):
            now = time.monotonic()
            reason = _deadline_reason(receipt, now, started, anchors)
            need(reason is None, reason or "worker_deadline")
            need(now < deadline, "terminal_transition_deadline")
            observation = {"observed_monotonic": now}
            transition["observations"].append(observation)
            values = _show(unit, min(1, deadline - now))
            observation.update(manager_properties=values, observed_monotonic=time.monotonic())
            report["before_stop_properties"] = values
            same = (_owned(values, unit, work) and values.get("MainPID") in ("0", str(pid))
                    and all(values.get(key) == initial.get(key) for key in fixed))
            if not same:
                transition["identity_changed"] = True
            need(same, "owned_service_identity_changed")
            refreshed = _read_receipt(work)
            need(fingerprint(refreshed) == digest, "terminal_worker_receipt_changed")
            _require_vanished_pid(pid, diagnostics=transition)
            need(_empty_group(Path("/sys/fs/cgroup/system.slice") / unit), "terminal_transition_group_not_empty")
            now = time.monotonic()
            reason = _deadline_reason(refreshed, now, started, anchors)
            need(reason is None, reason or "worker_deadline")
            need(now < deadline, "terminal_transition_deadline")
            if _terminal(values):
                _clock(_integer(values.get("ExecMainExitTimestampMonotonic")) / 1_000_000, now)
                need(values.get("ControlPID") == "0" and values.get("Result") == "success"
                     and values.get("ExecMainCode") == "1" and values.get("ExecMainStatus") == "0",
                     "worker_exit_or_evidence_failed")
                transition["status"] = "terminal_observed"
                return values, refreshed
            time.sleep(min(POLL_SECONDS, deadline - now))
        raise ValueError("terminal_transition_observation_limit")
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, subprocess.SubprocessError, KeyboardInterrupt) as error:
        transition["stop_reason"] = str(error) or type(error).__name__
        raise


def _cleanup(unit: str, group: str | None, *, owned: bool, initial: dict | None,
             worker_deadline: float | None = None) -> dict:
    """Stop the owned unit even after its main process exits; bound all waits."""
    start = time.monotonic()
    deadline = min(start + CLEANUP_SECONDS, worker_deadline) if worker_deadline is not None else start + CLEANUP_SECONDS
    evidence = {"confirmed": False, "forced_kill": False, "errors": []}
    expected_group = "/system.slice/" + unit
    path = Path("/sys/fs/cgroup") / expected_group.lstrip("/")
    if not owned:
        try:
            absent = (initial is not None and initial.get("LoadState") == "not-found"
                      and initial.get("ActiveState") == "inactive" and _empty_group(path))
        except (OSError, ValueError):
            absent = False
        evidence.update(confirmed=absent, unit_absent=absent, elapsed_seconds=time.monotonic() - start)
        if not absent:
            evidence["errors"].append("unit_ownership_not_confirmed")
        return evidence
    if group not in ("", expected_group):
        evidence.update(elapsed_seconds=time.monotonic() - start)
        evidence["errors"].append("owned_cgroup_path_changed")
        return evidence
    try:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            evidence["errors"].append("cleanup_budget_already_exhausted")
            return evidence
        result = _run(["sudo", "-n", "/usr/bin/systemctl", "stop", "--no-block", unit], min(2, remaining))
        if result.returncode != 0:
            evidence["errors"].append("stop_request_nonzero")
    except (OSError, subprocess.SubprocessError, KeyboardInterrupt) as error:
        evidence["errors"].append("stop_request_" + type(error).__name__)
    reset = False
    while time.monotonic() < deadline:
        if time.monotonic() >= deadline - 5 and not evidence["forced_kill"]:
            try:
                _run(["sudo", "-n", "/usr/bin/systemctl", "kill", "--kill-whom=all", "--signal=SIGKILL", unit],
                     min(1, max(0.001, deadline - time.monotonic())))
                evidence["forced_kill"] = True
            except (OSError, subprocess.SubprocessError, KeyboardInterrupt) as error:
                evidence["errors"].append("forced_kill_" + type(error).__name__)
                evidence["forced_kill"] = True
        try:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            values = _show(unit, min(1, remaining))
            evidence["after_stop"] = values
            empty = _empty_group(path)
            evidence["cgroup_empty"] = empty
            inactive = values.get("ActiveState") == "inactive" and values.get("SubState") == "dead"
            no_pids = all(values.get(key, "0") == "0" for key in ("MainPID", "ControlPID"))
            if inactive and no_pids and empty:
                evidence["confirmed"] = True
                break
            if values.get("ActiveState") == "failed" and no_pids and empty and not reset:
                _run(["sudo", "-n", "/usr/bin/systemctl", "reset-failed", unit], min(1, max(0.01, deadline - time.monotonic())))
                reset = True
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt) as error:
            if len(evidence["errors"]) < 8:
                evidence["errors"].append(type(error).__name__)
        remaining = deadline - time.monotonic()
        if remaining > 0:
            time.sleep(min(POLL_SECONDS, remaining))
    evidence["elapsed_seconds"] = time.monotonic() - start
    return evidence


def _process_tree_rss(pid: int, *, diagnostic: dict | None = None) -> int:
    """Sum live RSS, allowing only explicit retired descendants without an mm.

    Linux retains a zombie/dead child's status after releasing its address
    space, so that status has no VmRSS. Retirement also requires a singleton
    task with no children. The worker itself must remain live; missing,
    unreadable or ambiguous observations still fail closed. Optional diagnostics
    project observed fields and read bounded task witnesses only before an
    already determined task-list rejection; they add no acceptance conditions.
    """
    detail = diagnostic if diagnostic is not None else {}
    detail.clear()
    detail.update(diagnostic_only=True, pid=_diagnostic_pid(pid), pid_role="worker",
                  reader_stage="worker_pid_validation", reason="worker_pid_unavailable")
    if type(pid) is not int or pid <= 0:
        raise ValueError("worker PID observation is unavailable")
    seen, pending, total = set(), [pid], 0
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        seen.add(current)
        proc = Path("/proc") / str(current)
        detail.clear()
        detail.update(diagnostic_only=True, pid=_diagnostic_pid(current),
                      pid_role="worker" if current == pid else "descendant",
                      reader_stage="status_read", reason="read_failed", state=None,
                      state_fields=None, rss_fields=None, rss_columns=None, rss_kib=None,
                      task_count=None, child_count=None)
        lines = (proc / "status").read_text().splitlines()
        state = [line.partition(":")[2].strip() for line in lines if line.startswith("State:")]
        rss = [line.split() for line in lines if line.startswith("VmRSS:")]
        detail.update(_status_diagnostic(state, rss), reader_stage="state_validation", reason="state_unavailable")
        if len(state) != 1 or state[0] not in PROCESS_STATES:
            raise ValueError("process state observation is unavailable")
        if state[0] in ("Z (zombie)", "X (dead)"):
            detail.update(reader_stage="retired_rss_validation", reason="retired_process_rss_ambiguous")
            if current == pid or rss:
                raise ValueError("retired process RSS observation is ambiguous")
            detail.update(reader_stage="task_list", reason="read_failed")
            tasks = list((proc / "task").iterdir())
            detail.update(task_count=min(len(tasks), 129), reader_stage="retired_tasks_validation",
                          reason="retired_tasks_ambiguous")
            if tasks != [proc / "task" / str(current)]:
                if diagnostic is not None:
                    try:
                        detail["retired_tasks"] = _retired_tasks_diagnostic(tasks)
                    except (Exception, KeyboardInterrupt) as error:
                        detail["retired_tasks"] = {"diagnostic_only": True, "error_type": _diagnostic_error_type(error)}
                raise ValueError("retired descendant task or child observation is ambiguous")
            detail.update(reader_stage="children_read", reason="read_failed")
            children = (tasks[0] / "children").read_text().split()
            detail.update(child_count=min(len(children), 129), reader_stage="retired_children_validation",
                          reason="retired_children_ambiguous")
            if children:
                raise ValueError("retired descendant task or child observation is ambiguous")
            continue
        detail.update(reader_stage="rss_validation", reason="rss_unavailable")
        if len(rss) != 1 or len(rss[0]) != 3 or rss[0][2] != "kB":
            raise ValueError("process RSS observation is unavailable")
        detail.update(reader_stage="rss_integer_validation", reason="integer_unavailable")
        total += _integer(rss[0][1]) * 1024
        detail.update(reader_stage="task_list", reason="read_failed")
        for task in (proc / "task").iterdir():
            detail.update(reader_stage="children_read", reason="read_failed")
            children = (task / "children").read_text().split()
            detail.update(child_count=min(len(children), 129), reader_stage="child_pid_validation",
                          reason="integer_unavailable")
            pending.extend(_integer(child) for child in children)
            detail.update(reader_stage="task_list", reason="read_failed")
    return total


def monitor_service(unit: str, work: Path) -> dict:
    """Observe attempted service creation; only stop a positively owned unit."""
    unit, work = _unit(unit), _path(work)
    report = {
        "schema_version": 1, "evidence_kind": "liquid_cpu_systemd_supervision",
        "unit": unit, "status": "failed", "stop_reason": None,
        "cleanup_confirmed": False, "observed_peak_rss_bytes": None,
        "observed_cgroup_peak_bytes": None, "sampling_interval_seconds": POLL_SECONDS,
        "observation_stage": "initial_properties",
        "rss_semantics": "Sampled process-tree RSS; shared pages may be counted twice and between-sample peaks may be missed.",
    }
    group, initial, started = None, None, None
    owned = False
    anchors = {}
    observation_start = time.monotonic()
    verified = False
    last_verified = None
    try:
        initial = _show(unit)
        report["initial_properties"] = initial
        group = initial.get("ControlGroup")
        owned = _owned(initial, unit, work)
        if not owned:
            raise ValueError("unit was absent or ownership was not established")
        started = _integer(initial.get("ExecMainStartTimestampMonotonic")) / 1_000_000
        _clock(started, time.monotonic())
        while True:
            report["observation_stage"] = "service_properties"
            values = _show(unit)
            report["before_stop_properties"] = values
            if (not _owned(values, unit, work)
                    or values.get("InvocationID") != initial.get("InvocationID")):
                owned = False
                raise ValueError("owned service identity changed")
            report["observation_stage"] = "receipt"
            receipt = _read_receipt(work)
            report["last_phase"] = receipt.get("phase")
            now = time.monotonic()
            report["observation_stage"] = "deadlines"
            reason = _deadline_reason(receipt, now, started, anchors)
            if reason is not None:
                report["stop_reason"] = reason
                break
            if not _terminal(values):
                report["observation_stage"] = "resource_readback"
                observation = service_memory(unit, expected_parent_netns=receipt.get("parent_netns"),
                                             work=work, properties=values)
                report["last_resource_observation"] = observation
                if not observation["verified"]:
                    report["resource_observation_failure"] = {
                        "stage": "resource_readback", "failed_monotonic": time.monotonic(),
                        "observation": observation,
                    }
                    values, receipt = _terminal_transition(unit, work, receipt, initial, started,
                                                           anchors, last_verified, report)
                else:
                    verified = True
                    last_verified = observation
                    report["observed_cgroup_peak_bytes"] = max(report["observed_cgroup_peak_bytes"] or 0, observation["memory_peak_bytes"])
                    report["observation_stage"] = "rss"
                    rss_diagnostic = {}
                    try:
                        rss = _process_tree_rss(observation["main_pid"], diagnostic=rss_diagnostic)
                    except (OSError, ValueError) as error:
                        report["resource_observation_failure"] = {
                            "stage": "rss", "failed_monotonic": time.monotonic(),
                            "error_type": type(error).__name__,
                            "diagnostic": dict(rss_diagnostic),
                        }
                        values, receipt = _terminal_transition(unit, work, receipt, initial, started,
                                                               anchors, last_verified, report)
                    else:
                        if type(rss) is not int or rss <= 0:
                            raise ValueError("process-tree RSS observation unavailable")
                        report["observed_peak_rss_bytes"] = max(report["observed_peak_rss_bytes"] or 0, rss)
                        report["observation_stage"] = "resource_limits"
                        if rss > MEMORY_MAX or observation["memory_current_bytes"] > MEMORY_MAX:
                            report["stop_reason"] = "observed_memory_limit_exceeded"
                            break
                        if any(observation["memory_events"][key] > 0 for key in ("oom", "oom_kill")):
                            report["stop_reason"] = "kernel_oom_observed"
                            break
                        report["observation_stage"] = "sampling_wait"
                        time.sleep(POLL_SECONDS)
                        continue
            report["observation_stage"] = "terminal_memory"
            terminal_memory = _terminal_memory(unit, work, receipt, initial, values)
            report["terminal_memory"] = terminal_memory
            terminal_peak = terminal_memory["memory_peak_bytes"]
            report["observed_cgroup_peak_bytes"] = max(report["observed_cgroup_peak_bytes"] or 0, terminal_peak)
            reason = _deadline_reason(receipt, time.monotonic(), started, anchors)
            if reason is not None:
                report["stop_reason"] = reason
                break
            succeeded = (verified and values.get("Result") == "success"
                         and values.get("ExecMainCode") == "1" and values.get("ExecMainStatus") == "0"
                         and _integer(values.get("ExecMainExitTimestampMonotonic")) > 0
                         and terminal_memory["verified"] and receipt.get("phase") == "worker_complete")
            report["status"] = "passed" if succeeded else "failed"
            report["stop_reason"] = None if succeeded else "worker_exit_or_evidence_failed"
            break
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, ImportError, subprocess.SubprocessError, KeyboardInterrupt) as error:
        if report.get("terminal_transition", {}).get("identity_changed"):
            owned = False
        report["stop_reason"] = "supervision_observation_failed:" + type(error).__name__
    finally:
        report["cleanup"] = _cleanup(unit, group, owned=owned, initial=initial,
                                     worker_deadline=started + WORKER_SECONDS if started else None)
        report["cleanup_confirmed"] = report["cleanup"]["confirmed"]
        if not report["cleanup_confirmed"]:
            report["status"] = "failed"
            report["stop_reason"] = "cleanup_not_confirmed"
        report["elapsed_seconds"] = time.monotonic() - observation_start
        staging = work / "supervision.json.tmp"
        staging.write_text(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        staging.replace(work / "supervision.json")
    return report
