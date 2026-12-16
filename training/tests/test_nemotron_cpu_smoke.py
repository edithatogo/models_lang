"""Offline guards: no Torch import, remote metadata or native execution."""
import copy
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from training.decision_models import nemotron_cpu_smoke as smoke


class NemotronCPUSmokeTests(unittest.TestCase):
    def test_metadata_only_condition_binds_frozen_source(self):
        condition = smoke.load_condition()
        self.assertEqual(len(condition["metadata_assets"]), 12)
        self.assertEqual(sum(x["bytes"] for x in condition["metadata_assets"]), 17330986)
        self.assertFalse(any(x["path"].endswith(".safetensors")
                             for x in condition["metadata_assets"]))
        self.assertEqual(condition["source_revision"], smoke.SOURCE_REVISION)

    def test_full_weight_or_config_expansion_is_rejected(self):
        for field, value in [
            ("metadata_assets", smoke.load_condition()["metadata_assets"] + [
                {"path": "model-00001-of-00004.safetensors", "bytes": 1}]),
            ("tiny_config_overrides", {"hidden_size": 4096}),
            ("full_checkpoint_weights_loaded", True),
            ("attention_layout", "state_sees_all_questions"),
        ]:
            condition = copy.deepcopy(smoke.load_condition())
            condition[field] = value
            with TemporaryDirectory() as directory:
                manifest = Path(directory) / "condition.json"
                manifest.write_text(json.dumps(condition))
                with self.assertRaises(ValueError):
                    smoke.load_condition(manifest_path=manifest)

    def test_archived_input_mutation_is_rejected(self):
        condition = smoke.load_condition()
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for key in ("candidate_path", "asset_receipt_path", "fixture_path", "protocol_path"):
                destination = root / condition[key]
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes((smoke.ROOT / condition[key]).read_bytes())
            (root / condition["fixture_path"]).write_bytes(b"{}\n")
            with self.assertRaisesRegex(ValueError, "fixture frozen bytes"):
                smoke.load_condition(root=root)

    def test_asset_bounds_and_both_digest_forms(self):
        raw = b'{"synthetic_metadata":true}\n'
        for form, digest in [("git_blob_sha1", smoke.git_blob(raw)),
                             ("lfs_sha256", smoke.sha256(raw))]:
            asset = {"path": "config.json", "bytes": len(raw), "sha256": smoke.sha256(raw),
                     "verified_as": form, "publisher_content_digest": digest}
            smoke.verify_asset(raw, asset)
            with self.assertRaisesRegex(ValueError, "content mismatch"):
                smoke.verify_asset(raw + b" ", asset)
            asset["publisher_content_digest"] = "0" * len(digest)
            with self.assertRaisesRegex(ValueError, "digest mismatch|blob mismatch"):
                smoke.verify_asset(raw, asset)

    def test_redirect_rejects_other_hosts_and_credentials(self):
        redirect = smoke.PublicMetadataRedirects()
        request = smoke.Request("https://huggingface.co/source")
        for url in ("http://huggingface.co/file", "https://example.org/file",
                    "https://user:password@huggingface.co/file"):
            with self.assertRaises(ValueError):
                redirect.redirect_request(request, None, 302, "redirect", {}, url)
        result = redirect.redirect_request(
            request, None, 302, "redirect", {}, "https://cdn-lfs.hf.co/public-metadata")
        self.assertEqual(result.full_url, "https://cdn-lfs.hf.co/public-metadata")

    def test_toy_identity_preserves_frozen_request_orders(self):
        frozen, rows = smoke.build_toy_requests()
        self.assertEqual(len(rows), 4)
        self.assertEqual(frozen["candidate_id"], smoke.SOURCE_MODEL)
        for row in rows:
            self.assertEqual(row["request"]["model"], smoke.TOY_ID)
            self.assertNotEqual(row["request_sha256"], row["source_request_sha256"])
            self.assertNotIn("expected", row["request"])
        self.assertNotEqual(rows[0]["request_sha256"], rows[1]["request_sha256"])
        choices = [list(row["request"]["questions"]["route"]["criteria"]) for row in rows]
        self.assertEqual(choices[0], list(reversed(choices[1])))

    def raw_response(self):
        return {"answers": {
            "route": {"choice": "billing", "probabilities": {
                "billing": 0.6, "technical": 0.3, "abstain": 0.1}, "confidence": 0.4},
            "urgent": {"noul": 0.7, "confidence": 0.2},
            "impact": {"score": 0.9, "probabilities": {
                "0": 0.2, "1": 0.7, "2": 0.1}, "confidence": 0.3},
        }, "usage": {"input_tokens": 50, "output_tokens": 0}}

    def test_shared_normalization_keeps_raw_and_confidence_distinct(self):
        request = smoke.build_toy_requests()[1][0]["request"]
        raw = self.raw_response()
        before = copy.deepcopy(raw)
        normalized = smoke.normalize_toy_response(request, raw)
        self.assertEqual(raw, before)
        self.assertNotIn("model", raw)
        self.assertEqual(normalized["model"], smoke.TOY_ID)
        self.assertEqual(normalized["answers"]["route"]["provider_confidence"], 0.4)
        self.assertEqual(normalized["answers"]["route"]["probabilities"]["billing"], 0.6)

    def test_invalid_native_outputs_fail_shared_validation(self):
        request = smoke.build_toy_requests()[1][0]["request"]
        for change in [
            lambda r: r["answers"]["route"]["probabilities"].update(billing=float("nan")),
            lambda r: r["answers"]["impact"].update(score=2),
            lambda r: r["answers"]["urgent"].update(noul=float("inf")),
            lambda r: r.update(model=smoke.SOURCE_MODEL),
        ]:
            raw = self.raw_response()
            change(raw)
            with self.assertRaises(ValueError):
                smoke.normalize_toy_response(request, raw)

    def test_parity_requires_finite_matching_outputs(self):
        self.assertAlmostEqual(smoke.parity(
            {"value": 0.5}, {"value": 0.500001}, absolute=1e-5, relative=1e-5), 0.000001)
        for left, right in [(0.5, 0.6), (float("nan"), float("nan")),
                            ("billing", "technical"), (True, 1)]:
            with self.assertRaises(ValueError):
                smoke.parity(left, right, absolute=1e-5, relative=1e-5)

    def installation_reports(self, directory):
        condition = smoke.load_condition()
        rows = []
        for name, source in condition["runtime_package_provenance"].items():
            url = source.get("wheel_url")
            digest = source.get("wheel_sha256")
            if name == "torch":
                url = "https://download-r2.pytorch.org/whl/cpu/" + source["wheel_filename"]
                digest = "a" * 64  # Synthetic pip-report fixture, never actual-wheel evidence.
            rows.append({
                "metadata": {"name": name, "version": source["version"]},
                "download_info": {"url": url, "archive_info": {"hashes": {"sha256": digest}}},
            })
        (directory / "cpu-torch-install.json").write_text(json.dumps({"install": rows[:1]}))
        (directory / "cpu-native-install.json").write_text(json.dumps({"install": rows[1:]}))
        return condition

    def test_installation_provenance_records_official_cpu_wheel(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            condition = self.installation_reports(root)
            with patch.dict(os.environ, {"RUNNER_TEMP": str(root)}):
                result = smoke.installation_provenance(condition)
            self.assertEqual(len(result), 3)
            self.assertEqual(result[0]["version"], "2.13.0+cpu")
            self.assertEqual(result[0]["sha256"], "a" * 64)

    def test_installation_provenance_rejects_other_wheel_or_hash(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            condition = self.installation_reports(root)
            cpu_path = root / "cpu-torch-install.json"
            value = json.loads(cpu_path.read_bytes())
            value["install"][0]["download_info"]["url"] = "https://example.org/torch.whl"
            cpu_path.write_text(json.dumps(value))
            with patch.dict(os.environ, {"RUNNER_TEMP": str(root)}):
                with self.assertRaisesRegex(ValueError, "official CPU Torch"):
                    smoke.installation_provenance(condition)
            self.installation_reports(root)
            native_path = root / "cpu-native-install.json"
            value = json.loads(native_path.read_bytes())
            value["install"][0]["download_info"]["archive_info"]["hashes"]["sha256"] = "0" * 64
            native_path.write_text(json.dumps(value))
            with patch.dict(os.environ, {"RUNNER_TEMP": str(root)}):
                with self.assertRaisesRegex(ValueError, "wheel identity"):
                    smoke.installation_provenance(condition)

    def environment(self, directory):
        path = directory / "event.json"
        path.write_text(json.dumps({"repository": {
            "private": False, "visibility": "public", "full_name": "edithatogo/models_lang"}}))
        return {
            "GITHUB_EVENT_PATH": str(path), "GITHUB_ACTIONS": "true",
            "RUNNER_ENVIRONMENT": "github-hosted", "DECISION_RUNNER_LABEL": "ubuntu-24.04",
            "GITHUB_REPOSITORY": "edithatogo/models_lang", "GITHUB_RUN_ID": "123",
        }

    def test_existing_receipt_prevents_runtime_and_metadata_access(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)
            output = path / "receipt.json"
            output.write_bytes(b"preserve existing receipt\n")
            with patch.dict(os.environ, self.environment(path), clear=True), patch.object(
                smoke.sys, "argv", ["smoke", "--output", str(output),
                                   "--work", str(path / "work")]
            ), patch.object(smoke, "run_smoke") as run:
                with self.assertRaises(FileExistsError):
                    smoke.main()
            run.assert_not_called()
            self.assertEqual(output.read_bytes(), b"preserve existing receipt\n")

    def test_interruption_retains_incomplete_reservation(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)
            output = path / "receipt.json"
            with patch.dict(os.environ, self.environment(path), clear=True), patch.object(
                smoke.sys, "argv", ["smoke", "--output", str(output),
                                   "--work", str(path / "work")]
            ), patch.object(smoke, "run_smoke", side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    smoke.main()
            report = json.loads(output.read_bytes())
            self.assertEqual(report["status"], "incomplete")
            self.assertEqual(report["evidence_kind"], "software_cpu_offload_smoke")
            self.assertFalse(report["full_checkpoint_weights_loaded"])
            self.assertEqual(report["full_checkpoint_inference_attempts"], 0)
            self.assertEqual(report["software_forward_attempts"], 0)
            self.assertEqual(len(report["records"]), 8)

    def test_interrupted_call_retains_unknown_outcome_and_attempt_counts(self):
        def interrupted(report, condition, work, checkpoint):
            report["software_request_attempts"] = 1
            report["software_forward_attempts"] = 1
            report["inference_executed"] = None
            report["runner_context"]["inference_executed"] = None
            report["software_call_state"] = "in_progress_unknown_if_interrupted"
            report["records"][0]["status"] = "in_progress_unknown_if_interrupted"
            checkpoint(report)
            raise KeyboardInterrupt

        with TemporaryDirectory() as directory:
            path = Path(directory)
            output = path / "receipt.json"
            log = io.StringIO()
            with patch.dict(os.environ, self.environment(path), clear=True), patch.object(
                smoke.sys, "argv", ["smoke", "--output", str(output),
                                   "--work", str(path / "work")]
            ), patch.object(smoke, "run_smoke", side_effect=interrupted), patch(
                "sys.stdout", log
            ):
                with self.assertRaises(KeyboardInterrupt):
                    smoke.main()
            report = json.loads(output.read_bytes())
            self.assertEqual(report["software_request_attempts"], 1)
            self.assertEqual(report["software_forward_attempts"], 1)
            self.assertEqual(report["software_forward_successes"], 0)
            self.assertIsNone(report["inference_executed"])
            self.assertEqual(len(report["records"]), 8)
            self.assertEqual(report["records"][0]["status"], "in_progress_unknown_if_interrupted")
            self.assertTrue(all(r["status"] == "not_attempted" for r in report["records"][1:]))
            self.assertTrue(json.loads(log.getvalue().splitlines()[0])[
                "counts_are_checkpoint_lower_bounds"])

    def test_completed_raw_response_survives_later_interruption_and_is_logged_once(self):
        raw = self.raw_response()

        def interrupted(report, condition, work, checkpoint):
            report["software_request_attempts"] = 1
            report["software_forward_attempts"] = 3
            report["software_forward_successes"] = 3
            report["inference_executed"] = True
            report["runner_context"]["inference_executed"] = True
            report["records"][0].update(status="response", raw_response=raw)
            checkpoint(report)
            report["software_request_attempts"] = 2
            report["software_call_state"] = "in_progress_unknown_if_interrupted"
            report["records"][1]["status"] = "in_progress_unknown_if_interrupted"
            checkpoint(report)
            raise KeyboardInterrupt

        with TemporaryDirectory() as directory:
            path = Path(directory)
            output = path / "receipt.json"
            log = io.StringIO()
            with patch.dict(os.environ, self.environment(path), clear=True), patch.object(
                smoke.sys, "argv", ["smoke", "--output", str(output),
                                   "--work", str(path / "work")]
            ), patch.object(smoke, "run_smoke", side_effect=interrupted), patch(
                "sys.stdout", log
            ):
                with self.assertRaises(KeyboardInterrupt):
                    smoke.main()
            report = json.loads(output.read_bytes())
            self.assertEqual(report["records"][0]["raw_response"], raw)
            self.assertTrue(report["inference_executed"])
            self.assertEqual(report["software_forward_successes"], 3)
            self.assertEqual(report["records"][1]["status"], "in_progress_unknown_if_interrupted")
            logged = [json.loads(line) for line in log.getvalue().splitlines()]
            response_rows = [r for r in logged if r["evidence_kind"] ==
                             "software_cpu_offload_raw_response_checkpoint"]
            self.assertEqual(len(response_rows), 1)
            self.assertEqual(response_rows[0]["raw_response"], raw)

    def test_interrupted_atomic_replacement_keeps_previous_complete_receipt(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "receipt.json"
            original = b'{"status":"previous_complete_snapshot"}\n'
            output.write_bytes(original)
            with patch.object(smoke.os, "replace", side_effect=OSError("interrupted")):
                with self.assertRaises(OSError):
                    smoke.checkpoint_receipt(output, {"status": "new_snapshot"}, set())
            self.assertEqual(output.read_bytes(), original)

    def test_self_hosted_context_rejects_before_runtime(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)
            environment = self.environment(path)
            environment["RUNNER_ENVIRONMENT"] = "self-hosted"
            with patch.dict(os.environ, environment, clear=True), patch.object(
                smoke.sys, "argv", ["smoke", "--output", str(path / "receipt.json"),
                                   "--work", str(path / "work")]
            ), patch.object(smoke, "run_smoke") as run:
                with self.assertRaisesRegex(ValueError, "standard GitHub-hosted"):
                    smoke.main()
            run.assert_not_called()
            self.assertFalse((path / "receipt.json").exists())


if __name__ == "__main__":
    unittest.main()
