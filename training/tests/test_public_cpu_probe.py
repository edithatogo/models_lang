"""Behavioral checks for a measurement-only public CPU preflight."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from training.decision_models import probe_public_cpu as probe


class PublicCPUProbeTests(unittest.TestCase):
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
            child = mount / "child"
            child.mkdir()
            for node, limit, current in [(mount, "400", "100"), (child, "max", "40")]:
                (node / "memory.max").write_text(limit)
                (node / "memory.current").write_text(current)
            result = probe.cgroup_memory("0::/child\n", mount)
            self.assertEqual(len(result["observations"]), 2)
            self.assertEqual(probe.effective_available({"MemAvailable": 500}, result), 300)
            (mount / "memory.max").write_text("max")
            result = probe.cgroup_memory("0::/child", mount)
            self.assertEqual(probe.effective_available({"MemAvailable": 500}, result), 500)

    def test_missing_or_unsafe_cgroup_is_unknown(self):
        with TemporaryDirectory() as directory:
            for value in (None, "1:memory:/", "0::/missing", "0::/../outside"):
                result = probe.cgroup_memory(value, Path(directory))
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
