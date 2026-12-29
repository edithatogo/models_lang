"""Collect a small local device inventory without model loading or admission.

Only fixed OS/version queries are run. Package metadata is read without
importing inference packages. Raw command output, paths and host identifiers
are never included in the portable receipt.
"""
from __future__ import annotations

import argparse
import csv
import ctypes
from datetime import datetime, timezone
import hashlib
from importlib import metadata
import io
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import struct
import subprocess
import sys

from models_lang_decisions import contract
from models_lang_decisions.contract import ContractError, as_object, decode_object, require
from . import probe_public_cpu as capacity

PROFILE = "device-inventory-v1"
MAX_RECEIPT_BYTES = 1024 * 1024
MAX_PROBE_BYTES = 16384
PROBE_TIMEOUT = 3
PACKAGES = ("llama-cpp-python", "mlx", "mlx-lm", "torch", "transformers", "vllm", "openvino", "nncf")
COMMANDS = {
    "llama-server-version": ("llama-server", "--version"),
    "llama-cli-version": ("llama-cli", "--version"),
    "nvidia-inventory": ("nvidia-smi", "--query-gpu=name,driver_version,memory.total,memory.free",
                         "--format=csv,noheader,nounits"),
    "macos-memory": ("/usr/sbin/sysctl", "-n", "hw.memsize"),
    "macos-cpu": ("/usr/sbin/sysctl", "-n", "machdep.cpu.brand_string"),
}
STATUSES = ("observed", "unknown", "unavailable", "not_applicable")
VERSION = re.compile(r"[0-9][A-Za-z0-9.+_-]{0,95}\Z")
SOURCE_FILES = {
    "training/decision_models/device_inventory.py": Path(__file__),
    "training/decision_models/probe_public_cpu.py": Path(capacity.__file__),
    "src/models_lang_decisions/contract.py": Path(contract.__file__),
}
LIMITATIONS = [
    "OS-visible resources are a snapshot, not an authenticated physical-device identity.",
    "Installed versions and GPU management queries do not establish backend or model support.",
    "Effective memory stays unknown when process or ancestor limits are not completely observed.",
    "Accelerator memory is never added to system RAM; sharing and non-NVIDIA devices are unmeasured.",
    "No model assets, inference, throughput, bandwidth, energy or task quality are measured.",
]


def observation(value, method, *, status=None, reason=None):
    status = status or ("observed" if value is not None else "unknown")
    return {"status": status, "value": value, "method": method, "reason": reason}


def _unknown(method, reason, status="unknown"):
    return observation(None, method, status=status, reason=reason)


def _version(value, method):
    if isinstance(value, str) and VERSION.fullmatch(value):
        return observation(value, method)
    return _unknown(method, "version_unavailable_or_unrecognized")


def _model(value, method):
    if (isinstance(value, str) and 0 < len(value) <= 160
            and re.fullmatch(r"[A-Za-z0-9 ()._+@-]+", value)
            and any(vendor in value.lower() for vendor in ("intel", "amd", "apple", "arm", "qualcomm", "nvidia"))):
        return observation(value, method)
    return _unknown(method, "model_unavailable_or_unrecognized")


def _file_digest(path):
    """Hash a bounded regular file without returning its filesystem path."""
    try:
        with path.open("rb") as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= 256 * 1024 * 1024:
                return _unknown("sha256_regular_file", "file_size_or_type")
            digest = hashlib.sha256()
            count = 0
            while block := stream.read(1024 * 1024):
                count += len(block)
                if count > before.st_size:
                    return _unknown("sha256_regular_file", "file_changed")
                digest.update(block)
            after = os.fstat(stream.fileno())
        if count != before.st_size or (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                after.st_size, after.st_mtime_ns, after.st_ctime_ns):
            return _unknown("sha256_regular_file", "file_changed")
        return observation(digest.hexdigest(), "sha256_regular_file")
    except OSError:
        return _unknown("sha256_regular_file", "file_unreadable")


def _command(name):
    """No caller-supplied command, arguments, environment or shell program."""
    argv = COMMANDS[name]
    executable = shutil.which(argv[0])
    if executable is None:
        return "unavailable", "executable_not_found", None, None
    try:
        result = subprocess.run(
            [executable, *argv[1:]], stdin=subprocess.DEVNULL, capture_output=True,
            timeout=PROBE_TIMEOUT, check=False, shell=False,
        )
    except FileNotFoundError:
        return "unavailable", "executable_not_found", None, executable
    except subprocess.TimeoutExpired:
        return "unknown", "probe_timeout", None, executable
    except OSError:
        return "unknown", "probe_unavailable", None, executable
    if result.returncode != 0:
        return "unknown", "probe_failed", None, executable
    raw = result.stdout + result.stderr if name.endswith("-version") else result.stdout
    if len(raw) > MAX_PROBE_BYTES:
        return "unknown", "probe_output_limit", None, executable
    try:
        return "observed", None, raw.decode("utf-8"), executable
    except UnicodeError:
        return "unknown", "probe_encoding", None, executable


def _runtimes(supported):
    result = []
    for name in PACKAGES:
        method = "importlib.metadata.version"
        if not supported:
            version = _unknown(method, "platform_collection_unsupported", "not_applicable")
        else:
            try:
                version = _version(metadata.version(name), method)
            except metadata.PackageNotFoundError:
                version = _unknown(method, "distribution_not_installed", "unavailable")
            except (OSError, ValueError, UnicodeError):
                version = _unknown(method, "metadata_unreadable")
        result.append({"name": name, "kind": "python_distribution", "version": version,
                       "binary_sha256": None, "reported_revision": None, "capability": "untested"})
    for name in ("llama-server", "llama-cli"):
        method = name + "_version_query"
        status, reason, text, executable = (_command(name + "-version") if supported else
                                          ("not_applicable", "platform_collection_unsupported", None, None))
        version = _unknown(method, reason or "version_unrecognized", status if text is None else "unknown")
        revision = None
        if text is not None:
            match = re.search(r"(?m)^(?:version:\s*|(?:llama-server|llama-cli)(?: version)?\s+v?)"
                              r"([0-9][A-Za-z0-9.+_-]{0,63})(?:\s+\(([0-9a-f]{7,40})\))?(?:\s|$)", text)
            if match:
                version = _version(match.group(1), method)
                revision = match.group(2)
        binary = _file_digest(Path(executable)) if executable else None
        result.append({"name": name, "kind": "executable", "version": version,
                       "binary_sha256": binary, "reported_revision": revision, "capability": "untested"})
    return result


def _measured_integer(value, method, *, reason="measurement_unavailable", status="unknown", minimum=0):
    if type(value) is int and value >= minimum:
        return observation(value, method)
    return _unknown(method, reason, status)


def _empty_memory(os_name):
    return {
        "os_visible_total_bytes": _unknown("os_physical_memory", "measurement_unavailable"),
        "host_available_bytes": _unknown("os_available_memory", "measurement_unavailable"),
        "effective_available_bytes": _unknown("process_memory_budget", "process_limits_unmeasured"),
        "cgroup": {"status": "not_applicable", "method": "linux_complete_cgroup_v2_ancestry",
                   "version": None, "accounting_complete": False, "observed_levels": 0,
                   "tightest_limit_bytes": None, "minimum_headroom_bytes": None,
                   "all_limits_unbounded": None, "reason": "not_linux"},
        "system_pool_id": "system_ram", "swap_counted_as_ram": False,
        "accelerator_memory_added_to_ram": False,
    }


def _linux_memory():
    result = _empty_memory("linux")
    raw, status = capacity.read_memory_file(Path("/proc/meminfo"))
    memory = capacity.memory_info(raw or "")
    for output, key in (("os_visible_total_bytes", "MemTotal"), ("host_available_bytes", "MemAvailable")):
        result[output] = _measured_integer(
            memory[key], "linux.proc_meminfo." + key, minimum=1 if key == "MemTotal" else 0,
            status="unavailable" if status == "absent" else "unknown",
            reason="meminfo_field_unavailable",
        )
    group = capacity.cgroup_memory(
        capacity.read_text(Path("/proc/self/cgroup")), Path("/sys/fs/cgroup"),
        mountinfo_text=capacity.read_text(Path("/proc/self/mountinfo")),
        cgroup_namespace=capacity.read_namespace(Path("/proc/self/ns/cgroup")),
    )
    limits = [item["limit_bytes"] for item in group["observations"] if type(item["limit_bytes"]) is int]
    headrooms = [max(0, item["limit_bytes"] - item["current_bytes"])
                 for item in group["observations"]
                 if type(item["limit_bytes"]) is int and type(item["current_bytes"]) is int]
    complete = group["accounting_complete"] is True
    result["cgroup"].update(
        status="observed" if complete else "unknown", version=group["version"],
        accounting_complete=complete, observed_levels=len(group["observations"]),
        tightest_limit_bytes=min(limits) if limits else None,
        minimum_headroom_bytes=min(headrooms) if headrooms else None,
        all_limits_unbounded=(not limits) if complete else None,
        reason=None if complete else "incomplete_cgroup_accounting",
    )
    result["effective_available_bytes"] = _measured_integer(
        capacity.effective_available(memory, group), "linux.host_and_complete_cgroup_headroom",
        reason="host_or_complete_cgroup_budget_unavailable",
    )
    return result


class _MemoryStatusEx(ctypes.Structure):
    _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32),
                *( (name, ctypes.c_uint64) for name in (
                    "total_phys", "available_phys", "total_page", "available_page",
                    "total_virtual", "available_virtual", "available_extended"))]


def _windows_memory():
    # Microsoft MEMORYSTATUSEX: total/available physical bytes are host values,
    # not proof that job or process limits permit allocating that amount.
    # https://learn.microsoft.com/windows/win32/api/sysinfoapi/ns-sysinfoapi-memorystatusex
    result = _empty_memory("windows")
    try:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        query = kernel.GlobalMemoryStatusEx
        query.argtypes = [ctypes.POINTER(_MemoryStatusEx)]
        query.restype = ctypes.c_int
        memory = _MemoryStatusEx()
        memory.length = ctypes.sizeof(memory)
        if not query(ctypes.byref(memory)):
            return result
        result["os_visible_total_bytes"] = _measured_integer(
            memory.total_phys, "windows.GlobalMemoryStatusEx.ullTotalPhys", minimum=1)
        result["host_available_bytes"] = _measured_integer(
            memory.available_phys, "windows.GlobalMemoryStatusEx.ullAvailPhys")
    except (AttributeError, OSError):
        pass
    return result


def _macos_memory():
    result = _empty_memory("macos")
    status, reason, text, _ = _command("macos-memory")
    if text is not None and re.fullmatch(r"[0-9]+\s*", text):
        result["os_visible_total_bytes"] = _measured_integer(int(text), "macos.sysctl.hw.memsize", minimum=1)
    else:
        result["os_visible_total_bytes"] = _unknown(
            "macos.sysctl.hw.memsize", reason or "measurement_unrecognized", status if text is None else "unknown")
    return result


def _os_name():
    if hasattr(sys, "getandroidapilevel") or sys.platform == "android":
        return "android"
    if sys.platform == "ios":
        return "ios"
    return {"Linux": "linux", "Windows": "windows", "Darwin": "macos"}.get(platform.system(), "unknown")


def _os_info(name):
    distribution = _unknown("platform.freedesktop_os_release.ID", "not_linux", "not_applicable")
    version = platform.mac_ver()[0] if name == "macos" else platform.version() if name == "windows" else None
    observed_version = _version(version, "platform.os_version")
    if name == "linux":
        try:
            fields = platform.freedesktop_os_release()
        except (OSError, AttributeError):
            fields = {}
        identity = fields.get("ID")
        distribution = (observation(identity, "platform.freedesktop_os_release.ID")
                        if isinstance(identity, str) and re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", identity) else
                        _unknown("platform.freedesktop_os_release.ID", "distribution_unavailable"))
        observed_version = _version(fields.get("VERSION_ID"), "platform.freedesktop_os_release.VERSION_ID")
    return {"name": name, "distribution_id": distribution, "version": observed_version,
            "kernel_release": _version(platform.release(), "platform.release")}


def _windows_cpu_model():
    method = "windows.registry.ProcessorNameString"
    try:
        import winreg
        key = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as handle:
            name, _ = winreg.QueryValueEx(handle, "ProcessorNameString")
        return _model(name.strip() if isinstance(name, str) else name, method)
    except (ImportError, OSError):
        return _unknown(method, "model_unavailable")


def _disk():
    method = "shutil.disk_usage.current_workspace"
    try:
        usage = shutil.disk_usage(Path.cwd())
        return {"total_bytes": observation(usage.total, method), "free_bytes": observation(usage.free, method)}
    except OSError:
        return {key: _unknown(method, "filesystem_unavailable", "unavailable") for key in ("total_bytes", "free_bytes")}


def _cpu(os_name):
    machine = platform.machine().lower()
    architecture = {"amd64": "x86_64", "x86_64": "x86_64", "arm64": "arm64", "aarch64": "arm64",
                    "i386": "x86", "i686": "x86", "armv7l": "arm"}.get(machine)
    affinity = None
    try:
        affinity = os.sched_getaffinity(0)
    except (AttributeError, OSError):
        pass
    result = {
        "architecture": (observation(architecture, "platform.machine") if architecture else
                         _unknown("platform.machine", "architecture_unrecognized")),
        "architecture_scope": "platform_reported_translation_not_verified",
        "logical_count": _measured_integer(os.cpu_count(), "os.cpu_count", minimum=1),
        "affinity_count": _measured_integer(len(affinity) if affinity is not None else None,
                                            "os.sched_getaffinity", minimum=1),
        "model": _unknown("os_cpu_model", "model_unavailable"),
        "isa_features": _unknown("os_cpu_features", "features_unmeasured"),
    }
    if os_name == "linux":
        text = capacity.read_text(Path("/proc/cpuinfo"))
        rows = []
        for block in (text or "").strip().split("\n\n"):
            row = {}
            for line in block.splitlines():
                key, separator, value = line.partition(":")
                if separator:
                    row[key.strip()] = value.strip()
            if row.get("processor", "").isdigit():
                rows.append(row)
        chosen = [row for row in rows if affinity is None or int(row["processor"]) in affinity]
        if chosen:
            result["model"] = _model(chosen[0].get("model name"), "linux.first_visible_allowed_cpu_model")
        method = "linux.proc_cpuinfo.affinity_intersection" if affinity is not None else "linux.proc_cpuinfo.visible_intersection"
        complete = bool(chosen) and (affinity is None or {int(row["processor"]) for row in chosen} == affinity)
        feature_sets = []
        for row in chosen:
            flags = row.get("flags", row.get("Features"))
            if flags is None or any(re.fullmatch(r"[a-z0-9_]{1,48}", value) is None for value in flags.split()):
                complete = False
                break
            feature_sets.append(set(flags.split()))
        result["isa_features"] = (observation(sorted(set.intersection(*feature_sets)), method)
                                  if complete and feature_sets else
                                  _unknown(method, "cpu_feature_inventory_incomplete"))
    elif os_name == "macos":
        status, reason, text, _ = _command("macos-cpu")
        result["model"] = (_model(text.strip(), "macos.sysctl.cpu_brand") if text is not None else
                           _unknown("macos.sysctl.cpu_brand", reason, status))
    elif os_name == "windows":
        result["model"] = _windows_cpu_model()
    return result


def _nvidia_inventory(os_name):
    result = {"status": "not_applicable", "method": "nvidia_smi_selected_csv_fields",
              "coverage": "nvidia_only", "all_accelerators_enumerated": False,
              "reason": "platform_probe_not_available", "devices": []}
    if os_name not in ("linux", "windows"):
        return result
    status, reason, text, _ = _command("nvidia-inventory")
    result.update(status=status, reason=reason)
    if text is None:
        return result
    try:
        rows = list(csv.reader(io.StringIO(text)))
    except csv.Error:
        rows = [[]]
    if len(rows) > 32 or any(len(row) != 4 for row in rows):
        result.update(status="unknown", reason="gpu_inventory_unrecognized")
        return result
    for index, row in enumerate(rows):
        model, driver, total, free = (item.strip() for item in row)
        # The management tool reports MiB. N/A remains unknown, never zero.
        numbers = [int(value) * 1024 ** 2 if value.isdigit() else None for value in (total, free)]
        if numbers[0] is not None and numbers[1] is not None and numbers[1] > numbers[0]:
            result.update(status="unknown", reason="gpu_memory_inconsistent", devices=[])
            return result
        result["devices"].append({
            "index": index, "name": _model(model, "nvidia_smi.name"),
            "driver_version": _version(driver, "nvidia_smi.driver_version"),
            "total_memory_bytes": _measured_integer(numbers[0], "nvidia_smi.memory_total_mib", minimum=1),
            "free_memory_bytes": _measured_integer(numbers[1], "nvidia_smi.memory_free_mib"),
            "memory_pool_id": "accelerator_reported_" + str(index),
            "sharing_with_system_ram": "unknown", "capability": "untested",
        })
    return result


def collect_inventory(device_id):
    """Observe only this local environment; ``device_id`` is an opaque alias."""
    require(isinstance(device_id, str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", device_id), "inventory_device_id")
    os_name = _os_name()
    supported = os_name in ("linux", "windows", "macos")
    memory = (_linux_memory() if os_name == "linux" else _windows_memory() if os_name == "windows" else
              _macos_memory() if os_name == "macos" else _empty_memory(os_name))
    sources = {}
    for name, path in SOURCE_FILES.items():
        digest = _file_digest(path)
        require(digest["status"] == "observed", "inventory_collector_source_unavailable")
        sources[name] = digest["value"]
    receipt = {
        "schema_version": 1, "profile": PROFILE, "device_id": device_id,
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "collection_status": "collected" if supported else "unsupported",
        "collector_source_sha256": sources,
        "os": _os_info(os_name),
        "interpreter": {"implementation": platform.python_implementation(),
                        "version": platform.python_version(), "pointer_bits": struct.calcsize("P") * 8},
        "cpu": _cpu(os_name), "memory": memory, "disk": _disk(), "accelerators": _nvidia_inventory(os_name),
        "runtimes": _runtimes(supported), "limitations": list(LIMITATIONS),
        "model_execution_attempted": False, "runtime_capability_verified": False,
        "model_fit_verified": False, "admission": "none",
    }
    return validate_inventory(receipt)


def _fields(value, names):
    result = as_object(value, "inventory_object")
    require(set(result) == set(names.split()), "inventory_fields")
    return result


def _integer(value, minimum=0):
    require(type(value) is int and value >= minimum, "inventory_integer")
    return value


def _digest(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value), "inventory_digest")


def _check_observation(value, kind, minimum=0):
    item = _fields(value, "status value method reason")
    require(isinstance(item["status"], str) and item["status"] in STATUSES, "inventory_status")
    require(isinstance(item["method"], str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", item["method"]), "inventory_method")
    if item["status"] != "observed":
        require(item["value"] is None and isinstance(item["reason"], str)
                and re.fullmatch(r"[a-z0-9_]{1,80}", item["reason"]), "inventory_unknown")
        return None
    require(item["reason"] is None, "inventory_observed_reason")
    data = item["value"]
    if kind == "integer":
        _integer(data, minimum)
    elif kind == "version":
        require(isinstance(data, str) and VERSION.fullmatch(data), "inventory_version")
    elif kind == "model":
        require(_model(data, "validation")["status"] == "observed", "inventory_model")
    elif kind == "architecture":
        require(data in ("x86_64", "arm64", "x86", "arm"), "inventory_architecture")
    elif kind == "distribution":
        require(isinstance(data, str) and re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", data), "inventory_distribution")
    elif kind == "features":
        require(isinstance(data, list) and len(data) <= 1024
                and all(isinstance(flag, str) and re.fullmatch(r"[a-z0-9_]{1,48}", flag) for flag in data),
                "inventory_features")
        require(data == sorted(set(data)), "inventory_features")
    elif kind == "digest":
        _digest(data)
    return data


def _validate_memory(value, os_name):
    memory = _fields(value, "os_visible_total_bytes host_available_bytes effective_available_bytes cgroup "
                     "system_pool_id swap_counted_as_ram accelerator_memory_added_to_ram")
    total = _check_observation(memory["os_visible_total_bytes"], "integer", 1)
    available = _check_observation(memory["host_available_bytes"], "integer")
    effective = _check_observation(memory["effective_available_bytes"], "integer")
    if total is not None and available is not None:
        require(available <= total, "inventory_memory_accounting")
    require(memory["system_pool_id"] == "system_ram" and memory["swap_counted_as_ram"] is False
            and memory["accelerator_memory_added_to_ram"] is False, "inventory_memory_pool")
    group = _fields(memory["cgroup"], "status method version accounting_complete observed_levels "
                    "tightest_limit_bytes minimum_headroom_bytes all_limits_unbounded reason")
    require(group["method"] == "linux_complete_cgroup_v2_ancestry", "inventory_method")
    require(group["version"] is None or type(group["version"]) is int and group["version"] == 2, "inventory_cgroup")
    require(type(group["accounting_complete"]) is bool, "inventory_cgroup")
    _integer(group["observed_levels"])
    limit, headroom = group["tightest_limit_bytes"], group["minimum_headroom_bytes"]
    for number in (limit, headroom):
        if number is not None:
            _integer(number)
    if limit is not None and headroom is not None:
        require(headroom <= limit, "inventory_cgroup")
    if group["accounting_complete"]:
        require(os_name == "linux" and group["status"] == "observed" and group["version"] == 2
                and group["observed_levels"] > 0 and group["reason"] is None, "inventory_cgroup")
        require(type(group["all_limits_unbounded"]) is bool, "inventory_cgroup")
        require((limit is None and headroom is None) if group["all_limits_unbounded"] else
                (limit is not None and headroom is not None), "inventory_cgroup")
    else:
        require(group["status"] == ("unknown" if os_name == "linux" else "not_applicable")
                and group["all_limits_unbounded"] is None
                and group["reason"] in ("not_linux", "incomplete_cgroup_accounting"), "inventory_cgroup")
    if effective is not None:
        require(os_name == "linux" and group["accounting_complete"] and available is not None,
                "inventory_unverified_effective_memory")
        require(effective == (min(available, headroom) if headroom is not None else available),
                "inventory_memory_accounting")


def validate_inventory(value):
    """Validate portable accounting only; hashes do not authenticate a device."""
    result = _fields(value, "schema_version profile device_id observed_at_utc collection_status collector_source_sha256 "
                     "os interpreter cpu memory disk accelerators runtimes limitations model_execution_attempted "
                     "runtime_capability_verified model_fit_verified admission")
    require(type(result["schema_version"]) is int and result["schema_version"] == 1
            and result["profile"] == PROFILE, "inventory_profile")
    require(isinstance(result["device_id"], str)
            and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", result["device_id"]), "inventory_device_id")
    stamp = result["observed_at_utc"]
    require(isinstance(stamp, str) and re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|\+00:00)", stamp), "inventory_timestamp")
    try:
        datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        raise ContractError("inventory_timestamp") from None
    sources = as_object(result["collector_source_sha256"])
    require(set(sources) == set(SOURCE_FILES), "inventory_source_inventory")
    for digest in sources.values():
        _digest(digest)
    os_info = _fields(result["os"], "name distribution_id version kernel_release")
    require(os_info["name"] in ("linux", "windows", "macos", "android", "ios", "unknown"), "inventory_os")
    supported = os_info["name"] in ("linux", "windows", "macos")
    require(result["collection_status"] == ("collected" if supported else "unsupported"), "inventory_collection_status")
    for key in ("version", "kernel_release"):
        _check_observation(os_info[key], "version")
    _check_observation(os_info["distribution_id"], "distribution")
    interpreter = _fields(result["interpreter"], "implementation version pointer_bits")
    require(interpreter["implementation"] in ("CPython", "PyPy"), "inventory_interpreter")
    require(isinstance(interpreter["version"], str) and VERSION.fullmatch(interpreter["version"]), "inventory_version")
    require(type(interpreter["pointer_bits"]) is int and interpreter["pointer_bits"] in (32, 64), "inventory_interpreter")
    cpu = _fields(result["cpu"], "architecture architecture_scope logical_count affinity_count model isa_features")
    require(cpu["architecture_scope"] == "platform_reported_translation_not_verified", "inventory_architecture")
    for key, kind, minimum in (("architecture", "architecture", 0), ("logical_count", "integer", 1),
                                ("affinity_count", "integer", 1), ("model", "model", 0), ("isa_features", "features", 0)):
        _check_observation(cpu[key], kind, minimum)
    _validate_memory(result["memory"], os_info["name"])
    disk = _fields(result["disk"], "total_bytes free_bytes")
    total, free = (_check_observation(disk[key], "integer") for key in ("total_bytes", "free_bytes"))
    require(total is None or free is None or free <= total, "inventory_disk_accounting")
    accelerators = _fields(result["accelerators"], "status method coverage all_accelerators_enumerated reason devices")
    require(accelerators["status"] in STATUSES and accelerators["method"] == "nvidia_smi_selected_csv_fields"
            and accelerators["coverage"] == "nvidia_only" and accelerators["all_accelerators_enumerated"] is False,
            "inventory_accelerator_scope")
    require(isinstance(accelerators["devices"], list) and len(accelerators["devices"]) <= 32, "inventory_accelerators")
    if accelerators["status"] != "observed":
        require(not accelerators["devices"] and isinstance(accelerators["reason"], str)
                and re.fullmatch(r"[a-z0-9_]{1,80}", accelerators["reason"]), "inventory_accelerators")
    else:
        require(accelerators["reason"] is None, "inventory_accelerators")
    for index, value in enumerate(accelerators["devices"]):
        device = _fields(value, "index name driver_version total_memory_bytes free_memory_bytes "
                         "memory_pool_id sharing_with_system_ram capability")
        require(type(device["index"]) is int and device["index"] == index, "inventory_accelerator_index")
        require(device["memory_pool_id"] == "accelerator_reported_" + str(index)
                and device["sharing_with_system_ram"] == "unknown" and device["capability"] == "untested",
                "inventory_accelerator_scope")
        _check_observation(device["name"], "model")
        _check_observation(device["driver_version"], "version")
        total = _check_observation(device["total_memory_bytes"], "integer", 1)
        free = _check_observation(device["free_memory_bytes"], "integer")
        require(total is None or free is None or free <= total, "inventory_memory_accounting")
    require(isinstance(result["runtimes"], list) and len(result["runtimes"]) == len(PACKAGES) + 2, "inventory_runtimes")
    for name, value in zip((*PACKAGES, "llama-server", "llama-cli"), result["runtimes"]):
        runtime = _fields(value, "name kind version binary_sha256 reported_revision capability")
        kind = "python_distribution" if name in PACKAGES else "executable"
        require(runtime["name"] == name and runtime["kind"] == kind
                and runtime["capability"] == "untested", "inventory_runtime_scope")
        version = _check_observation(runtime["version"], "version")
        if kind == "python_distribution":
            require(runtime["binary_sha256"] is None and runtime["reported_revision"] is None, "inventory_runtime_scope")
        elif runtime["binary_sha256"] is not None:
            _check_observation(runtime["binary_sha256"], "digest")
        else:
            require(version is None, "inventory_runtime_identity")
        revision = runtime["reported_revision"]
        require(revision is None or version is not None and isinstance(revision, str)
                and re.fullmatch(r"[0-9a-f]{7,40}", revision), "inventory_runtime_revision")
    require(result["limitations"] == LIMITATIONS, "inventory_limitations")
    require(all(result[key] is False for key in ("model_execution_attempted", "runtime_capability_verified", "model_fit_verified"))
            and result["admission"] == "none", "inventory_admission")
    return result


def compare_capacity(receipt, required_memory_bytes):
    """Check one declared RAM bound, never a model's complete runtime fit."""
    receipt = validate_inventory(receipt)
    _integer(required_memory_bytes, 1)
    available = receipt["memory"]["effective_available_bytes"]["value"]
    status = "unknown" if available is None else "meets_declared_bound" if available >= required_memory_bytes else "insufficient"
    return {"status": status, "scope": "system_memory_precondition_only",
            "required_memory_bytes": required_memory_bytes, "available_memory_bytes": available,
            "model_fit_verified": False, "runtime_capability_verified": False, "admission": "none"}


def load_inventory(path):
    with path.open("rb") as stream:
        raw = stream.read(MAX_RECEIPT_BYTES + 1)
    receipt = validate_inventory(decode_object(raw, MAX_RECEIPT_BYTES))
    return receipt, hashlib.sha256(raw).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    collect = commands.add_parser("collect")
    collect.add_argument("--device-id", required=True)
    collect.add_argument("--output", type=Path, required=True)
    commands.add_parser("validate").add_argument("path", type=Path)
    compare = commands.add_parser("capacity")
    compare.add_argument("path", type=Path)
    compare.add_argument("--required-memory-bytes", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "collect":
            receipt = collect_inventory(args.device_id)
            raw = (json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")
            with args.output.open("xb") as stream:
                stream.write(raw)
            digest = hashlib.sha256(raw).hexdigest()
            result = {"status": "collected", "collection_status": receipt["collection_status"],
                      "device_id": receipt["device_id"], "receipt_sha256": digest, "admission": "none"}
        else:
            receipt, digest = load_inventory(args.path)
            result = ({"status": "valid", "device_id": receipt["device_id"], "admission": "none"}
                      if args.command == "validate" else compare_capacity(receipt, args.required_memory_bytes))
            result["receipt_sha256"] = digest
        print(json.dumps(result, sort_keys=True, allow_nan=False))
        return 0
    except (ContractError, OSError) as error:
        reason = (str(error) if isinstance(error, ContractError) else
                  "inventory_output_exists" if isinstance(error, FileExistsError) else "inventory_file_unavailable")
        print(json.dumps({"status": "rejected", "reason": reason, "admission": "none"}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
