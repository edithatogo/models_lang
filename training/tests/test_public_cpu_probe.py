"""Behavioral checks for a measurement-only public CPU preflight."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from training.decision_models import probe_public_cpu as probe


class PublicCPUProbeTests(unittest.TestCase):
    @staticmethod
    def mountinfo(mount, root="/", filesystem="cgroup2"):
        point = str(mount).replace("\\", "\\134").replace(" ", "\\040")
        return f"29 23 0:26 {root} {point} rw - {filesystem} cgroup rw\n"

    def hierarchy(self, mount):
        (mount / "cgroup.controllers").write_text("cpu io memory\n")
        return {
            "mountinfo_text": self.mountinfo(mount),
            # Reserved initial identifier, not merely equality with PID 1:
            # https://github.com/torvalds/linux/blob/v6.8/include/linux/proc_ns.h
            "cgroup_namespace": "cgroup:[4026531835]",
        }
    def test_frozen_published_inventory(self):
        result = probe.inventory((probe.ROOT / probe.CANDIDATE_PATH).read_bytes())
        self.assertEqual(result["selected_asset_count"], 17)
        self.assertEqual(result["selected_asset_bytes"], 16996500214)
        self.assertEqual(result["weight_bytes"], 16979143792)
        self.assertFalse(result["checkpoint_bytes_downloaded_or_verified_by_this_probe"])

    def test_inventory_mutation_is_rejected(self):
        raw = (probe.ROOT / probe.CANDIDATE_PATH).read_bytes()
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            probe.inventory(raw + b" ")

    def test_meminfo_bytes_and_unknown(self):
        memory = probe.memory_info("MemTotal: 1000 kB\nMemAvailable: 600 kB\nSwapFree: bad kB")
        self.assertEqual(memory["MemAvailable"], 614400)
        self.assertIsNone(memory["SwapFree"])

    def test_cgroup_ancestor_limit(self):
        with TemporaryDirectory() as directory:
            mount = Path(directory)
            evidence = self.hierarchy(mount)
            parent = mount / "parent"
            child = parent / "child"
            child.mkdir(parents=True)
            for node, limit, current in [(parent, "400", "100"), (child, "max", "40")]:
                (node / "memory.max").write_text(limit)
                (node / "memory.current").write_text(current)
            result = probe.cgroup_memory("0::/parent/child\n", mount, **evidence)
            self.assertEqual(len(result["observations"]), 3)
            self.assertEqual(probe.effective_available({"MemAvailable": 500}, result), 300)
            self.assertFalse((mount / "memory.max").exists())
            self.assertFalse((mount / "memory.current").exists())
            (parent / "memory.max").write_text("max")
            result = probe.cgroup_memory("0::/parent/child", mount, **evidence)
            self.assertEqual(probe.effective_available({"MemAvailable": 500}, result), 500)
            (parent / "memory.max").write_text("50")
            self.assertEqual(probe.effective_available(
                {"MemAvailable": 500},
                probe.cgroup_memory("0::/parent/child", mount, **evidence)), 0)

    def test_true_root_without_memory_interfaces_uses_host_available(self):
        with TemporaryDirectory() as directory:
            mount = Path(directory)
            result = probe.cgroup_memory("0::/\n", mount, **self.hierarchy(mount))
            self.assertTrue(result["hierarchy_root"]["verified"])
            self.assertTrue(result["accounting_complete"])
            self.assertEqual(probe.effective_available({"MemAvailable": 500}, result), 500)
            root = result["observations"][0]
            self.assertTrue(root["hierarchy_root"])
            self.assertTrue(root["unbounded"])
            self.assertEqual(root["limit_status"], "absent")
            self.assertEqual(root["current_status"], "absent")
            self.assertIsNone(root["limit_bytes"])
            self.assertIsNone(root["current_bytes"])
            self.assertIsNone(probe.effective_available({"MemAvailable": None}, result))

    def test_missing_nonroot_memory_interfaces_stays_unknown(self):
        with TemporaryDirectory() as directory:
            mount = Path(directory)
            evidence = self.hierarchy(mount)
            (mount / "child").mkdir()
            result = probe.cgroup_memory("0::/child", mount, **evidence)
            self.assertTrue(result["hierarchy_root"]["verified"])
            self.assertFalse(result["observations"][0]["known"])
            self.assertFalse(result["accounting_complete"])
            self.assertIsNone(probe.effective_available({"MemAvailable": 500}, result))

    def test_namespace_local_root_cannot_establish_full_accounting(self):
        with TemporaryDirectory() as directory:
            mount = Path(directory)
            evidence = self.hierarchy(mount)
            # A container can expose "/" and readable caps while hiding a
            # tighter ancestor. Neither numeric files nor their absence prove
            # that its namespace-local root is the actual hierarchy root.
            for files_present in (False, True):
                if files_present:
                    (mount / "memory.max").write_text("1000")
                    (mount / "memory.current").write_text("0")
                for namespace in (None, "cgroup:[4026532183]", "invalid"):
                    with self.subTest(files_present=files_present, namespace=namespace):
                        evidence["cgroup_namespace"] = namespace
                        result = probe.cgroup_memory("0::/", mount, **evidence)
                        self.assertFalse(result["hierarchy_root"]["verified"])
                        self.assertFalse(result["accounting_complete"])
                        self.assertIsNone(probe.effective_available(
                            {"MemAvailable": 500}, result))

    def test_delegated_missing_or_shadowed_mount_is_unknown(self):
        with TemporaryDirectory() as directory:
            mount = Path(directory)
            evidence = self.hierarchy(mount)
            valid = self.mountinfo(mount)
            cases = (
                None, "", "malformed",
                self.mountinfo(mount, root="/delegated"),
                self.mountinfo(mount, filesystem="tmpfs"),
                valid + valid,
                valid + self.mountinfo(mount / "child", root="/hidden"),
            )
            for mountinfo in cases:
                with self.subTest(mountinfo=mountinfo):
                    evidence["mountinfo_text"] = mountinfo
                    result = probe.cgroup_memory("0::/", mount, **evidence)
                    self.assertFalse(result["accounting_complete"])
                    self.assertIsNone(probe.effective_available({"MemAvailable": 500}, result))

    def test_unavailable_v2_memory_controller_keeps_budget_unknown(self):
        with TemporaryDirectory() as directory:
            mount = Path(directory)
            evidence = self.hierarchy(mount)
            (mount / "cgroup.controllers").write_text("cpu io\n")
            # A hybrid hierarchy may account memory through v1, which this
            # v2-only probe has not measured. Missing v2 files are not a budget.
            for membership in ("0::/", "7:memory:/limited\n0::/"):
                with self.subTest(membership=membership):
                    result = probe.cgroup_memory(membership, mount, **evidence)
                    self.assertTrue(result["hierarchy_root"]["controllers_readable"])
                    self.assertFalse(result["hierarchy_root"]["memory_controller_available"])
                    self.assertFalse(result["accounting_complete"])
                    self.assertIsNone(probe.effective_available({"MemAvailable": 500}, result))

    def test_mountinfo_path_escapes_are_decoded(self):
        with TemporaryDirectory(prefix="cpu probe ") as directory:
            mount = Path(directory)
            result = probe.cgroup_memory("0::/", mount, **self.hierarchy(mount))
            self.assertTrue(result["accounting_complete"])

    def test_inaccessible_root_is_not_treated_as_expected_absence(self):
        with TemporaryDirectory() as directory:
            mount = Path(directory)
            evidence = self.hierarchy(mount)
            original_read = Path.read_text
            for denied in ("memory.max", "memory.current", "cgroup.controllers"):
                def read(path, *args, **kwargs):
                    if path == mount / denied:
                        raise PermissionError("denied")
                    return original_read(path, *args, **kwargs)
                with self.subTest(denied=denied), patch.object(
                    Path, "read_text", autospec=True, side_effect=read
                ):
                    result = probe.cgroup_memory("0::/", mount, **evidence)
                self.assertFalse(result["accounting_complete"])
                self.assertIsNone(probe.effective_available({"MemAvailable": 500}, result))

    def test_unexpected_root_memory_files_remain_unknown(self):
        with TemporaryDirectory() as directory:
            mount = Path(directory)
            evidence = self.hierarchy(mount)
            for filename, value in (("memory.max", "max"), ("memory.current", "0")):
                (mount / filename).write_text(value)
            result = probe.cgroup_memory("0::/", mount, **evidence)
            self.assertTrue(result["hierarchy_root"]["verified"])
            self.assertFalse(result["accounting_complete"])
            self.assertIsNone(probe.effective_available({"MemAvailable": 500}, result))

    def test_namespace_read_failure_is_unknown(self):
        with patch.object(probe.os, "readlink", side_effect=PermissionError("denied")):
            self.assertIsNone(probe.read_namespace(Path("/proc/self/ns/cgroup")))

    def test_missing_or_unsafe_cgroup_is_unknown(self):
        with TemporaryDirectory() as directory:
            mount = Path(directory)
            evidence = self.hierarchy(mount)
            for value in (None, "1:memory:/", "0::/missing", "0::/../outside",
                          "0::/\n0::/duplicate"):
                result = probe.cgroup_memory(value, mount, **evidence)
                self.assertFalse(result["accounting_complete"])
                self.assertIsNone(probe.effective_available({"MemAvailable": 500}, result))

    def test_disk_failure_is_unknown(self):
        with patch.object(probe.shutil, "disk_usage", side_effect=OSError("unavailable")):
            result = probe.disk_info(Path("/missing"))
        self.assertFalse(result["known"])
        self.assertIsNone(result["free_bytes"])
        self.assertIsNone(probe.comparison(result["free_bytes"], 100)["known_bytes_fit"])

    def test_comparisons_are_incomplete_lower_bounds(self):
        self.assertTrue(probe.comparison(100, 100)["known_bytes_fit"])
        self.assertFalse(probe.comparison(99, 100)["known_bytes_fit"])
        self.assertEqual(probe.comparison(99, 100)["remaining_after_known_bytes"], -1)
        self.assertFalse(probe.comparison(10**20, 100)["complete_runtime_requirement"])

    def test_public_context_and_no_capacity_admission(self):
        event = {"repository": {"private": False, "visibility": "public",
                                "full_name": "edithatogo/models_lang"}}
        environment = {"GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "github-hosted",
                       "DECISION_RUNNER_LABEL": "ubuntu-24.04", "GITHUB_RUN_ID": "123",
                       "GITHUB_REPOSITORY": "edithatogo/models_lang", "RUNNER_TEMP": "/tmp"}
        candidate = (probe.ROOT / probe.CANDIDATE_PATH).read_bytes()
        with patch.object(probe, "disk_info", return_value={
            "known": True, "free_bytes": 10**20
        }), patch.object(probe, "effective_available", return_value=10**20):
            result = probe.build_report(event, environment, candidate)
        self.assertFalse(result["native_execution_admitted"])
        for key in ("native_inference_attempts", "model_weight_downloads", "maximum_spend_usd"):
            self.assertEqual(result[key], 0)
        self.assertEqual(result["runner_context"]["scope"], "cpu_resource_inventory_only")
        json.dumps(result)
        event["repository"]["private"] = True
        with self.assertRaisesRegex(ValueError, "public"):
            probe.build_report(event, environment, candidate)


if __name__ == "__main__":
    unittest.main()
