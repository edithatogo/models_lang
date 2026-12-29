"""Portable, mocked inventory tests; no hardware or runtime qualification."""
from contextlib import ExitStack, nullcontext, redirect_stderr, redirect_stdout
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from models_lang_decisions.contract import ContractError
from training.decision_models import device_inventory as inventory

GIB = 1024 ** 3
CPU_TEXT = "processor : 0\nmodel name : Intel Synthetic CPU\nflags : sse2 avx avx2\nSerial : private-serial\n\nprocessor : 1\nmodel name : Intel Synthetic CPU\nflags : sse2 avx\n"


def memory_fixture(os_name="linux"):
    result = inventory._empty_memory(os_name)
    result["os_visible_total_bytes"] = inventory.observation(16 * GIB, "authored_os_total")
    if os_name in ("linux", "windows"):
        result["host_available_bytes"] = inventory.observation(12 * GIB, "authored_host_available")
    if os_name == "linux":
        result["cgroup"].update(status="observed", version=2, accounting_complete=True, observed_levels=2,
                                tightest_limit_bytes=12 * GIB, minimum_headroom_bytes=10 * GIB,
                                all_limits_unbounded=False, reason=None)
        result["effective_available_bytes"] = inventory.observation(10 * GIB, "authored_effective")
    return result


class DeviceInventoryTests(unittest.TestCase):
    def receipt(self, os_name="linux", machine="x86_64"):
        with ExitStack() as stack:
            for name, value in (("_os_name", os_name), ("_linux_memory", memory_fixture()),
                                ("_windows_memory", memory_fixture("windows")),
                                ("_macos_memory", memory_fixture("macos"))):
                stack.enter_context(patch.object(inventory, name, return_value=value))
            for name, value in (("machine", machine), ("release", "6.8.0"), ("version", "10.0.26100"),
                                ("mac_ver", ("15.0", ("", "", ""), "arm64")),
                                ("freedesktop_os_release", {"ID": "ubuntu", "VERSION_ID": "24.04"})):
                stack.enter_context(patch.object(inventory.platform, name, return_value=value))
            stack.enter_context(patch.object(inventory.capacity, "read_text", return_value=CPU_TEXT))
            stack.enter_context(patch.object(inventory.os, "sched_getaffinity", return_value={0, 1}, create=True))
            stack.enter_context(patch.object(inventory.os, "cpu_count", return_value=2))
            stack.enter_context(patch.object(inventory, "_command", return_value=("unavailable", "executable_not_found", None, None)))
            stack.enter_context(patch.object(inventory, "_windows_cpu_model", return_value=inventory._model("Intel Synthetic CPU", "authored_model")))
            stack.enter_context(patch.object(inventory.metadata, "version", side_effect=inventory.metadata.PackageNotFoundError))
            stack.enter_context(patch.object(inventory.shutil, "disk_usage", return_value=SimpleNamespace(total=64 * GIB, free=48 * GIB)))
            return inventory.collect_inventory("fixture-device")

    def test_os_architecture_and_process_data_do_not_come_from_runner_label(self):
        for system, machine, expected in (("linux", "x86_64", "x86_64"), ("linux", "aarch64", "arm64"),
                                          ("windows", "AMD64", "x86_64"), ("windows", "ARM64", "arm64"),
                                          ("macos", "arm64", "arm64"), ("macos", "x86_64", "x86_64")):
            with self.subTest(system=system, machine=machine):
                result = self.receipt(system, machine)
                self.assertEqual(result["os"]["name"], system)
                self.assertEqual(result["cpu"]["architecture"]["value"], expected)
                self.assertEqual(result["cpu"]["architecture_scope"], "platform_reported_translation_not_verified")
                self.assertIn(result["interpreter"]["pointer_bits"], (32, 64))
                self.assertFalse(result["runtime_capability_verified"])
                self.assertFalse(result["model_fit_verified"])
                self.assertEqual(result["admission"], "none")

    def test_source_receipt_binds_collector_reused_probe_and_json_contract(self):
        result = self.receipt()
        for name, path in inventory.SOURCE_FILES.items():
            self.assertEqual(result["collector_source_sha256"][name], hashlib.sha256(path.read_bytes()).hexdigest())

    def test_cpu_features_are_intersection_of_allowed_processors(self):
        result = self.receipt()
        self.assertEqual(result["cpu"]["isa_features"]["value"], ["avx", "sse2"])
        self.assertNotIn("private-serial", json.dumps(result))
        with patch.object(inventory.capacity, "read_text", return_value=CPU_TEXT), \
                patch.object(inventory.os, "sched_getaffinity", return_value={0, 2}, create=True):
            self.assertEqual(inventory._cpu("linux")["isa_features"]["status"], "unknown")

    def test_linux_distribution_is_separate_from_kernel_and_absence_stays_unknown(self):
        result = self.receipt()
        self.assertEqual(result["os"]["version"]["value"], "24.04")
        self.assertEqual(result["os"]["distribution_id"]["value"], "ubuntu")
        self.assertEqual(result["os"]["kernel_release"]["value"], "6.8.0")
        with patch.object(inventory.platform, "freedesktop_os_release", side_effect=OSError), \
                patch.object(inventory.platform, "release", return_value="6.8.0"):
            unknown = inventory._os_info("linux")
        self.assertIsNone(unknown["version"]["value"])
        self.assertIsNone(unknown["distribution_id"]["value"])

    def linux_memory(self, group):
        text = "MemTotal: 16384 kB\nMemAvailable: 8192 kB\nSwapFree: 999999 kB\n"
        with patch.object(inventory.capacity, "read_memory_file", return_value=(text, "present")), \
                patch.object(inventory.capacity, "read_text", return_value="private-raw-content"), \
                patch.object(inventory.capacity, "read_namespace", return_value="private-namespace"), \
                patch.object(inventory.capacity, "cgroup_memory", return_value=group):
            return inventory._linux_memory()

    def test_hidden_cgroup_does_not_substitute_host_memory_or_export_private_paths(self):
        group = {"version": 2, "accounting_complete": False,
                 "hierarchy_root": {"namespace": "private-namespace"},
                 "observations": [{"path": "/home/private-person/group", "limit_bytes": 4096, "current_bytes": 1024}]}
        memory = self.linux_memory(group)
        self.assertEqual(memory["host_available_bytes"]["value"], 8192 * 1024)
        self.assertEqual(memory["cgroup"]["minimum_headroom_bytes"], 3072)
        self.assertEqual(memory["effective_available_bytes"]["status"], "unknown")
        self.assertIsNone(memory["effective_available_bytes"]["value"])
        self.assertNotIn("private", json.dumps(memory))
        receipt = self.receipt()
        receipt["memory"] = memory
        self.assertEqual(inventory.compare_capacity(receipt, 1)["status"], "unknown")

    def test_complete_ancestor_budget_and_measured_zero_are_preserved(self):
        group = {"version": 2, "accounting_complete": True,
                 "observations": [{"limit_bytes": 6000, "current_bytes": 5500},
                                  {"limit_bytes": 4000, "current_bytes": 1000},
                                  {"limit_bytes": None, "current_bytes": None}]}
        self.assertEqual(self.linux_memory(group)["effective_available_bytes"]["value"], 500)
        group["observations"][0]["current_bytes"] = 7000
        memory = self.linux_memory(group)
        self.assertEqual(memory["effective_available_bytes"]["status"], "observed")
        self.assertEqual(memory["effective_available_bytes"]["value"], 0)
        self.assertFalse(memory["swap_counted_as_ram"])

    def test_complete_unbounded_ancestry_is_distinct_from_unknown(self):
        group = {"version": 2, "accounting_complete": True,
                 "observations": [{"limit_bytes": None, "current_bytes": None}]}
        memory = self.linux_memory(group)
        self.assertTrue(memory["cgroup"]["all_limits_unbounded"])
        self.assertEqual(memory["effective_available_bytes"]["value"], 8192 * 1024)

    def test_missing_meminfo_is_unavailable_not_zero(self):
        group = {"version": None, "accounting_complete": False, "observations": []}
        with patch.object(inventory.capacity, "read_memory_file", return_value=(None, "absent")), \
                patch.object(inventory.capacity, "read_text", return_value=None), \
                patch.object(inventory.capacity, "read_namespace", return_value=None), \
                patch.object(inventory.capacity, "cgroup_memory", return_value=group):
            memory = inventory._linux_memory()
        self.assertEqual(memory["os_visible_total_bytes"]["status"], "unavailable")
        self.assertIsNone(memory["os_visible_total_bytes"]["value"])

    def test_nvidia_memory_is_separate_and_unreported_values_stay_unknown(self):
        text = "NVIDIA GeForce RTX 4060, 570.1, 8192, 4096\nNVIDIA GB10, 570.1, N/A, N/A\n"
        with patch.object(inventory, "_command", return_value=("observed", None, text, "private-path")):
            devices = inventory._nvidia_inventory("linux")
        self.assertEqual(devices["devices"][0]["total_memory_bytes"]["value"], 8 * GIB)
        self.assertIsNone(devices["devices"][1]["total_memory_bytes"]["value"])
        self.assertFalse(devices["all_accelerators_enumerated"])
        self.assertEqual(devices["devices"][1]["sharing_with_system_ram"], "unknown")
        receipt = self.receipt()
        receipt["accelerators"] = devices
        result = inventory.compare_capacity(receipt, 12 * GIB)
        self.assertEqual(result["status"], "insufficient")
        self.assertEqual(result["available_memory_bytes"], 10 * GIB)
        self.assertFalse(result["model_fit_verified"])

    def test_unavailable_nvidia_query_does_not_establish_absent_accelerators(self):
        for status, reason in (("unavailable", "executable_not_found"), ("unknown", "probe_failed")):
            with patch.object(inventory, "_command", return_value=(status, reason, None, None)):
                result = inventory._nvidia_inventory("linux")
            self.assertEqual(result["status"], status)
            self.assertEqual(result["devices"], [])
            self.assertFalse(result["all_accelerators_enumerated"])

    def test_fixed_query_uses_no_shell_or_interactive_input(self):
        completed = subprocess.CompletedProcess([], 0, stdout=b"", stderr=b"private-stderr")
        with patch.object(inventory.shutil, "which", return_value="nvidia-smi") as which, \
                patch.object(inventory.subprocess, "run", return_value=completed) as run:
            status, reason, text, _ = inventory._command("nvidia-inventory")
        self.assertEqual((status, reason, text), ("observed", None, ""))
        which.assert_called_once_with("nvidia-smi")
        self.assertEqual(run.call_args.args[0], ["nvidia-smi", "--query-gpu=name,driver_version,memory.total,memory.free",
                                               "--format=csv,noheader,nounits"])
        self.assertIs(run.call_args.kwargs["shell"], False)
        self.assertEqual(run.call_args.kwargs["stdin"], subprocess.DEVNULL)
        self.assertEqual(run.call_args.kwargs["timeout"], 3)

    def test_probe_failure_timeout_and_output_limit_do_not_export_output(self):
        cases = [subprocess.CompletedProcess([], 1, b"private-output", b"private-error"),
                 subprocess.CompletedProcess([], 0, b"x" * (inventory.MAX_PROBE_BYTES + 1), b"")]
        with patch.object(inventory.shutil, "which", return_value="llama-cli"):
            for completed in cases:
                with patch.object(inventory.subprocess, "run", return_value=completed):
                    result = inventory._command("llama-cli-version")
                self.assertEqual(result[0], "unknown")
                self.assertIsNone(result[2])
            with patch.object(inventory.subprocess, "run", side_effect=subprocess.TimeoutExpired("private-command", 3)):
                self.assertEqual(inventory._command("llama-cli-version")[:3], ("unknown", "probe_timeout", None))

    def test_runtime_versions_do_not_import_packages_or_certify_capability(self):
        def version(name):
            if name == "torch":
                return "2.7.0+cpu"
            raise inventory.metadata.PackageNotFoundError(name)
        with TemporaryDirectory() as directory:
            binary = Path(directory) / "fake-binary"
            binary.write_bytes(b"authored file; never executed")
            before = set(sys.modules)
            text = "version: 11960 (abcdef1)\nprivate-host /home/private-person private-token\n"
            with patch.object(inventory.metadata, "version", side_effect=version), \
                    patch.object(inventory, "_command", return_value=("observed", None, text, str(binary))):
                result = inventory._runtimes(True)
        loaded = set(sys.modules) - before
        self.assertFalse({"torch", "mlx", "transformers", "openvino", "vllm"} & loaded)
        rows = {row["name"]: row for row in result}
        self.assertEqual(rows["torch"]["version"]["value"], "2.7.0+cpu")
        self.assertEqual(rows["mlx"]["version"]["status"], "unavailable")
        self.assertEqual(rows["llama-cli"]["version"]["value"], "11960")
        self.assertEqual(rows["llama-cli"]["reported_revision"], "abcdef1")
        self.assertEqual(rows["llama-cli"]["binary_sha256"]["status"], "observed")
        self.assertTrue(all(row["capability"] == "untested" for row in result))
        self.assertNotIn("private", json.dumps(result))

    def test_numeric_disk_projection_omits_workspace_path(self):
        with patch.object(inventory.shutil, "disk_usage", return_value=SimpleNamespace(total=100, free=40)):
            result = inventory._disk()
        self.assertEqual(set(result), {"total_bytes", "free_bytes"})
        self.assertEqual(result["free_bytes"]["value"], 40)
        with patch.object(inventory.shutil, "disk_usage", side_effect=OSError("private-path")):
            failed = inventory._disk()
        self.assertEqual(failed["free_bytes"]["status"], "unavailable")
        self.assertNotIn("private", json.dumps(failed))

    def test_windows_physical_memory_excludes_commit_and_unknown_job_budget(self):
        def query(pointer):
            memory = pointer._obj
            self.assertEqual(memory.length, inventory.ctypes.sizeof(inventory._MemoryStatusEx))
            memory.total_phys, memory.available_phys = 16 * GIB, 12 * GIB
            memory.total_page, memory.available_page = 100 * GIB, 90 * GIB
            return 1
        kernel = SimpleNamespace(GlobalMemoryStatusEx=query)
        with patch.object(inventory.ctypes, "WinDLL", return_value=kernel, create=True):
            memory = inventory._windows_memory()
        self.assertEqual(memory["os_visible_total_bytes"]["value"], 16 * GIB)
        self.assertEqual(memory["host_available_bytes"]["value"], 12 * GIB)
        self.assertIsNone(memory["effective_available_bytes"]["value"])
        self.assertEqual(memory["cgroup"]["status"], "not_applicable")

    def test_windows_registry_reads_only_public_processor_name(self):
        fake = SimpleNamespace(HKEY_LOCAL_MACHINE=object(),
                               OpenKey=Mock(return_value=nullcontext(object())),
                               QueryValueEx=Mock(return_value=("Intel Synthetic CPU", 1)))
        with patch.dict(sys.modules, {"winreg": fake}):
            model = inventory._windows_cpu_model()
        self.assertEqual(model["value"], "Intel Synthetic CPU")
        self.assertEqual(fake.QueryValueEx.call_args.args[1], "ProcessorNameString")
        self.assertEqual(fake.OpenKey.call_args.args[1], r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")

    def test_macos_total_does_not_invent_available_or_double_shared_memory(self):
        with patch.object(inventory, "_command", return_value=("observed", None, str(16 * GIB) + "\n", "private-path")) as query:
            memory = inventory._macos_memory()
        query.assert_called_once_with("macos-memory")
        self.assertEqual(memory["os_visible_total_bytes"]["value"], 16 * GIB)
        self.assertIsNone(memory["host_available_bytes"]["value"])
        self.assertIsNone(memory["effective_available_bytes"]["value"])
        self.assertFalse(memory["accelerator_memory_added_to_ram"])

    def test_android_is_explicitly_unsupported_not_linux(self):
        with patch.object(inventory.sys, "getandroidapilevel", return_value=35, create=True), \
                patch.object(inventory.platform, "system", return_value="Linux"):
            self.assertEqual(inventory._os_name(), "android")
        result = self.receipt("android", "aarch64")
        self.assertEqual(result["os"]["name"], "android")
        self.assertEqual(result["collection_status"], "unsupported")
        with patch.object(inventory.metadata, "version") as packages, patch.object(inventory, "_command") as commands:
            inventory._runtimes(False)
        packages.assert_not_called()
        commands.assert_not_called()

    def test_capacity_bounds_never_certify_model_or_runtime_fit(self):
        receipt = self.receipt()
        for required, expected in ((10 * GIB, "meets_declared_bound"), (10 * GIB + 1, "insufficient")):
            result = inventory.compare_capacity(receipt, required)
            self.assertEqual(result["status"], expected)
            self.assertFalse(result["model_fit_verified"])
            self.assertFalse(result["runtime_capability_verified"])
        self.assertEqual(inventory.compare_capacity(self.receipt("windows"), 1)["status"], "unknown")
        with self.assertRaises(ContractError):
            inventory.compare_capacity(receipt, True)

    def test_receipt_rejects_missingness_pool_or_authority_overstatement(self):
        changes = [
            (("model_fit_verified",), True), (("runtime_capability_verified",), True),
            (("admission",), "approved"), (("schema_version",), True),
            (("memory", "accelerator_memory_added_to_ram"), True),
            (("memory", "effective_available_bytes", "value"), 16 * GIB),
            (("memory", "os_visible_total_bytes", "value"), True),
            (("memory", "cgroup", "accounting_complete"), False),
            (("disk", "free_bytes", "value"), 65 * GIB),
            (("cpu", "model", "status"), "unknown"),
            (("collector_source_sha256", "training/decision_models/probe_public_cpu.py"), "short"),
            (("hostname",), "private-host"),
        ]
        original = self.receipt()
        for keys, value in changes:
            with self.subTest(keys=keys):
                receipt = deepcopy(original)
                target = receipt
                for key in keys[:-1]:
                    target = target[key]
                target[keys[-1]] = value
                with self.assertRaises(ContractError):
                    inventory.validate_inventory(receipt)
        receipt = deepcopy(original)
        receipt["runtimes"][0]["capability"] = "verified"
        with self.assertRaises(ContractError):
            inventory.validate_inventory(receipt)

    def test_private_environment_and_non_alias_device_names_are_not_exported(self):
        with patch.dict(inventory.os.environ, {"HOSTNAME": "private-host", "USER": "private-person", "PRIVATE_TOKEN": "private-secret"}):
            receipt = self.receipt()
        self.assertNotIn("private-", json.dumps(receipt))
        for alias in ("host.example", "192.0.2.1", "person@example", "../device", ""):
            with self.subTest(alias=alias), self.assertRaises(ContractError):
                inventory.collect_inventory(alias)

    def test_cli_exclusive_creation_and_exact_receipt_digest_binding(self):
        receipt = self.receipt()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "inventory.json"
            output = io.StringIO()
            with patch.object(inventory, "collect_inventory", return_value=receipt), redirect_stdout(output):
                self.assertEqual(inventory.main(["collect", "--device-id", "fixture-device", "--output", str(path)]), 0)
            raw = path.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            self.assertEqual(json.loads(output.getvalue())["receipt_sha256"], digest)
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(inventory.main(["validate", str(path)]), 0)
            self.assertEqual(json.loads(output.getvalue())["receipt_sha256"], digest)
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(inventory.main(["capacity", str(path), "--required-memory-bytes", "1"]), 0)
            self.assertEqual(json.loads(output.getvalue())["status"], "meets_declared_bound")
            error = io.StringIO()
            with patch.object(inventory, "collect_inventory", return_value=receipt), redirect_stderr(error):
                self.assertEqual(inventory.main(["collect", "--device-id", "fixture-device", "--output", str(path)]), 2)
            self.assertEqual(json.loads(error.getvalue())["reason"], "inventory_output_exists")
            self.assertEqual(path.read_bytes(), raw)
            self.assertNotIn(directory, error.getvalue())

    def test_validator_uses_strict_json_and_keeps_input_unchanged(self):
        receipt = self.receipt()
        before = deepcopy(receipt)
        self.assertEqual(inventory.validate_inventory(receipt), before)
        self.assertEqual(receipt, before)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "receipt.json"
            for raw in (b'{"schema_version":1,"schema_version":1}', b'{"value":NaN}', b'{"value":Infinity}', b'[]'):
                path.write_bytes(raw)
                error = io.StringIO()
                with redirect_stderr(error):
                    self.assertEqual(inventory.main(["validate", str(path)]), 2)
                self.assertEqual(json.loads(error.getvalue())["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
