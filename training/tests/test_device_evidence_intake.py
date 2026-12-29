"""Fictional, offline return-bundle tests; no device or model qualification."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from models_lang_decisions.contract import canonical_bytes
from training.decision_models import device_evidence_intake as intake
from training.tests import test_device_inventory as inventory_fixtures
from training.tests import test_paired_decoder_receipt as paired_fixtures


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def write_json(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return raw


def fixture(root):
    inventory = inventory_fixtures.DeviceInventoryTests().receipt()
    original = write_json(root / "inventory.json", inventory)
    (root / "rights.txt").write_bytes(b"Fictional rights record for software tests only.\n")
    (root / "raw.json").write_bytes(b'{"fictional_test_observation":true}\n')
    manifest = {
        "evidence_kind": "observed_external_evidence_manifest",
        "admission": "none", "files": [
            {"path": name, "bytes": len((root / name).read_bytes()),
             "sha256": digest((root / name).read_bytes()), "stable_bytes": True}
            for name in ("inventory.json", "rights.txt", "raw.json")
        ],
    }
    manifest_raw = write_json(root / "evidence-manifest.json", manifest)
    receipt = paired_fixtures.receipt()
    receipt["evidence_kind"] = "observed"  # Deliberately fictional test input.
    receipt["hardware"].update(
        os=inventory["os"]["name"], os_version=inventory["os"]["version"]["value"],
        architecture=inventory["cpu"]["architecture"]["value"],
        memory_bytes=inventory["memory"]["os_visible_total_bytes"]["value"],
        device_observation_sha256=digest(original),
    )
    receipt["provenance"].update(
        evidence_manifest_sha256=digest(manifest_raw),
        rights_review_sha256=digest((root / "rights.txt").read_bytes()),
    )
    for pair in receipt["observations"]:
        for arm in ("baseline", "accelerated"):
            pair[arm]["receipt_sha256"] = digest((root / "raw.json").read_bytes())
    write_json(root / "paired.json", receipt)
    return inventory, manifest, receipt


class DeviceEvidenceIntakeTests(unittest.TestCase):
    def create(self, root, output, *, paired=True):
        return intake.create_bundle(root, "inventory.json", ["paired.json"] if paired else [],
                                    "evidence-manifest.json" if paired else None, output)

    def test_inventory_only_preserves_original_bytes_and_two_distinct_hashes(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            inventory, _, _ = fixture(root)
            result = self.create(root, root / "return", paired=False)
            self.assertEqual(result["status"], "inventory_only")
            self.assertEqual(result["inventory"]["input_sha256"], digest((root / "inventory.json").read_bytes()))
            self.assertEqual(result["inventory"]["canonical_sha256"], digest(canonical_bytes(inventory)))
            self.assertNotEqual(result["inventory"]["input_sha256"], result["inventory"]["canonical_sha256"])
            self.assertEqual((root / "return/inventory.json").read_bytes(), (root / "inventory.json").read_bytes())
            self.assertEqual(set(p.name for p in (root / "return").iterdir()), {"inventory.json", "return-manifest.json"})
            self.assertEqual(intake.validate_bundle(root / "return"), result)

    def test_local_load_return_preserves_original_partial_evidence_without_qualification(self):
        from unittest.mock import patch
        from training.tests.test_paired_decoder_local_load import inventory, source_identity
        from training.decision_models import paired_decoder_local_load as local

        def fictional_checkpoint(path, value, *, exclusive):
            self.assertTrue(exclusive)
            with path.open("xb") as stream:
                stream.write(canonical_bytes(value) + b"\n")

        with TemporaryDirectory() as directory:
            root = Path(directory)
            work = root / "fictional-collection"
            evidence = work / "evidence"
            evidence.mkdir(parents=True)
            condition = deepcopy(local.read_condition())
            condition.update(execution_enabled=True, received_activation={"path": "fictional", "sha256": "0" * 64})
            activation = {"fictional_unit_test_activation": True}
            write_json(evidence / "device-inventory.json", inventory())
            original = write_json(evidence / "receipt.json", {
                "evidence_kind": "local_load_only_condition_receipt", "condition": condition,
                "condition_sha256": local.CONDITION_SHA256, "activation": activation,
                "context": {"execution_scope": local.SCOPE, "device_class": "local_owner_controlled_environment",
                            **source_identity(),
                            "collector_source_sha256": local.source_bindings(), "inference_executed": False},
                "preparation_status": "failed", "failure": "authored preparation failure",
                "temporary_assets_removed": True, "status": "failed", "inference_attempts": 0,
                "native_qualification": False, "admission": "none",
            })
            with patch.object(local, "read_condition", return_value=condition), \
                    patch.object(local, "NATIVE_LOCAL_LOAD_ENABLED", True), \
                    patch.object(local, "load_activation", return_value=activation):
                # Fictional input construction does not test Debian directory fsync.
                # The actual portable intake below retains its real file operations.
                with patch.object(local, "checkpoint", side_effect=fictional_checkpoint) as writer:
                    sealed = local.seal(work)
                    self.assertEqual(writer.call_count, 1)
                with patch.object(local, "checkpoint", side_effect=AssertionError("native writer called")) as writer:
                    result = intake.create_bundle(
                        evidence, "device-inventory.json", [], "evidence-manifest.json", root / "return",
                        local_load_name="local-load-receipt.json")
                    self.assertEqual(result["status"], "review_only")
                    self.assertEqual(result["local_load_receipt"]["summary"], sealed)
                    self.assertEqual(sealed["summary"]["planned_condition_count"], 3)
                    self.assertEqual([r["status"] for r in sealed["summary"]["conditions"]], ["not_attempted"] * 3)
                    self.assertFalse(result["qualification_admitted"])
                    self.assertFalse(result["measurements_authenticated"])
                    self.assertEqual((root / "return/receipt.json").read_bytes(), original)
                    self.assertEqual(intake.validate_bundle(root / "return"), result)
                    with self.assertRaises(ValueError):
                        local.seal(work)
                    receipt = json.loads((root / "return/local-load-receipt.json").read_bytes())
                    receipt["status"] = "completed"
                    write_json(root / "return/local-load-receipt.json", receipt)
                    with self.assertRaises(ValueError):
                        intake.validate_bundle(root / "return")
                    writer.assert_not_called()

    def test_paired_return_binds_all_original_files_without_admission(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            fixture(root)
            (root / "unrelated-private.txt").write_text("not selected")
            result = self.create(root, root / "return")
            self.assertEqual(result["status"], "review_only")
            self.assertEqual(result["admission"], "none")
            for key in ("execution_authorized", "qualification_admitted", "measurements_authenticated", "rights_authenticated"):
                self.assertIs(result[key], False)
            self.assertEqual(result["paired_receipts"][0]["summary"]["scheduled_pairs"], 2)
            for name in ("inventory.json", "paired.json", "evidence-manifest.json", "rights.txt", "raw.json"):
                self.assertEqual((root / "return" / name).read_bytes(), (root / name).read_bytes())
            self.assertFalse((root / "return/unrelated-private.txt").exists())
            self.assertEqual(intake.validate_bundle(root / "return"), result)

    def test_all_missing_failed_unavailable_outcomes_remain_in_denominator(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            _, _, receipt = fixture(root)
            receipt["observations"][0]["accelerated"] = paired_fixtures.outcome("not_attempted")
            receipt["observations"][1]["baseline"] = paired_fixtures.outcome("failed")
            write_json(root / "paired.json", receipt)
            result = self.create(root, root / "return")
            summary = result["paired_receipts"][0]["summary"]
            self.assertEqual(summary["scheduled_pairs"], 2)
            self.assertEqual(summary["complete_pairs"], 0)
            self.assertEqual(summary["arm_status_counts"]["accelerated"]["not_attempted"], 1)
            self.assertEqual(summary["arm_status_counts"]["baseline"]["failed"], 1)

    def test_rejects_unbound_or_inconsistent_paired_receipt(self):
        faults = ("inventory", "canonical_substitution", "manifest", "rights", "raw", "os", "version", "isa", "ram", "synthetic", "denominator")
        for fault in faults:
            with self.subTest(fault=fault), TemporaryDirectory() as directory:
                root = Path(directory)
                inventory, _, receipt = fixture(root)
                if fault == "inventory": receipt["hardware"]["device_observation_sha256"] = "0" * 64
                elif fault == "canonical_substitution": receipt["hardware"]["device_observation_sha256"] = digest(canonical_bytes(inventory))
                elif fault == "manifest": receipt["provenance"]["evidence_manifest_sha256"] = "0" * 64
                elif fault == "rights": receipt["provenance"]["rights_review_sha256"] = "0" * 64
                elif fault == "raw": receipt["observations"][0]["baseline"]["receipt_sha256"] = "0" * 64
                elif fault == "os": receipt["hardware"]["os"] = "macos"
                elif fault == "version": receipt["hardware"]["os_version"] = "different"
                elif fault == "isa": receipt["hardware"]["architecture"] = "arm64"
                elif fault == "ram": receipt["hardware"]["memory_bytes"] += 1
                elif fault == "synthetic": receipt["evidence_kind"] = "synthetic_contract_fixture"
                elif fault == "denominator": receipt["observations"].pop()
                write_json(root / "paired.json", receipt)
                with self.assertRaises(ValueError): self.create(root, root / "return")
                self.assertFalse((root / "return").exists())

    def test_every_manifest_member_is_required_original_and_stable(self):
        for fault in ("missing", "changed", "length", "unstable", "duplicate", "extra_member_fields", "inventory_omitted"):
            with self.subTest(fault=fault), TemporaryDirectory() as directory:
                root = Path(directory)
                _, manifest, receipt = fixture(root)
                if fault == "missing": (root / "raw.json").unlink()
                elif fault == "changed": (root / "raw.json").write_bytes(b"changed")
                elif fault == "length": manifest["files"][-1]["bytes"] += 1
                elif fault == "unstable": manifest["files"][-1]["stable_bytes"] = False
                elif fault == "duplicate": manifest["files"].append(deepcopy(manifest["files"][-1]))
                elif fault == "extra_member_fields": manifest["files"][-1]["url"] = "https://example.invalid"
                elif fault == "inventory_omitted": manifest["files"].pop(0)
                receipt["provenance"]["evidence_manifest_sha256"] = digest(write_json(root / "evidence-manifest.json", manifest))
                write_json(root / "paired.json", receipt)
                with self.assertRaises((ValueError, OSError)): self.create(root, root / "return")
                self.assertFalse((root / "return").exists())

    def test_manifest_paths_cannot_escape_or_alias_portable_output(self):
        for unsafe in ("../outside.json", "/outside.json", "raw\\other.json", "C:/file.json", "./raw.json", "raw/../raw.json", "return-manifest.json", "return-manifest.json/extra", "RAW.json", "CON.txt", "trailing. ", "line\nname"):
            with self.subTest(path=unsafe), TemporaryDirectory() as directory:
                root = Path(directory)
                _, manifest, receipt = fixture(root)
                manifest["files"].append({**manifest["files"][-1], "path": unsafe})
                receipt["provenance"]["evidence_manifest_sha256"] = digest(write_json(root / "evidence-manifest.json", manifest))
                write_json(root / "paired.json", receipt)
                with self.assertRaises((ValueError, OSError)): self.create(root, root / "return")

    def test_symlinks_are_not_followed_even_within_input_root(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            fixture(root)
            (root / "actual.json").write_bytes((root / "raw.json").read_bytes())
            (root / "raw.json").unlink()
            (root / "raw.json").symlink_to(root / "actual.json")
            with self.assertRaises(ValueError): self.create(root, root / "return")

    def test_duplicate_input_or_receipt_identity_is_rejected(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            fixture(root)
            (root / "copy.json").write_bytes((root / "paired.json").read_bytes())
            for names in (["paired.json", "paired.json"], ["paired.json", "copy.json"]):
                with self.subTest(names=names), self.assertRaises(ValueError):
                    intake.create_bundle(root, "inventory.json", names, "evidence-manifest.json", root / "return")

    def test_no_overwrite_and_returned_bundle_tampering_is_rejected(self):
        for change in ("file", "manifest", "boolean_type", "extra"):
            with self.subTest(change=change), TemporaryDirectory() as directory:
                root = Path(directory)
                fixture(root)
                result = self.create(root, root / "return")
                with self.assertRaises(FileExistsError): self.create(root, root / "return")
                if change == "file": (root / "return/raw.json").write_bytes(b"changed")
                elif change in ("manifest", "boolean_type"):
                    result["qualification_admitted"] = True if change == "manifest" else 0
                    write_json(root / "return/return-manifest.json", result)
                else: (root / "return/extra.txt").write_text("unlisted")
                with self.assertRaises(ValueError): intake.validate_bundle(root / "return")

    def test_input_json_rejects_duplicate_keys_and_nonfinite_constants(self):
        for raw in (b'{"profile":1,"profile":2}', b'{"number":NaN}'):
            with self.subTest(raw=raw), TemporaryDirectory() as directory:
                root = Path(directory)
                fixture(root)
                (root / "paired.json").write_bytes(raw)
                with self.assertRaises(ValueError): self.create(root, root / "return")

    def test_multiple_comparisons_keep_separate_summaries_and_original_bytes(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            _, _, receipt = fixture(root)
            receipt["accelerated"]["decoder"] = "dspark"
            write_json(root / "second.json", receipt)
            result = intake.create_bundle(root, "inventory.json", ["paired.json", "second.json"],
                                          "evidence-manifest.json", root / "return")
            self.assertEqual(len(result["paired_receipts"]), 2)
            self.assertEqual(intake.validate_bundle(root / "return"), result)

    def test_manifest_paths_remain_relative_to_original_manifest_parent(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            nested = root / "observation"
            nested.mkdir()
            fixture(nested)
            result = intake.create_bundle(root, "observation/inventory.json", ["observation/paired.json"],
                                          "observation/evidence-manifest.json", root / "return")
            self.assertEqual(intake.validate_bundle(root / "return"), result)
            self.assertEqual((root / "return/observation/raw.json").read_bytes(), (nested / "raw.json").read_bytes())

    def test_directory_aliases_and_half_supplied_receipt_inputs_are_rejected(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            _, manifest, receipt = fixture(root)
            for names, manifest_name in (([], "evidence-manifest.json"), (["paired.json"], None)):
                with self.subTest(names=names), self.assertRaises(ValueError):
                    intake.create_bundle(root, "inventory.json", names, manifest_name, root / "return")
            for directory_name, filename in (("A", "one.txt"), ("a", "two.txt")):
                folder = root / directory_name
                folder.mkdir(exist_ok=True)
                raw = b"fictional evidence\n"
                (folder / filename).write_bytes(raw)
                manifest["files"].append({"path": f"{directory_name}/{filename}", "bytes": len(raw), "sha256": digest(raw)})
            receipt["provenance"]["evidence_manifest_sha256"] = digest(write_json(root / "evidence-manifest.json", manifest))
            write_json(root / "paired.json", receipt)
            with self.assertRaises(ValueError): self.create(root, root / "return")

    def test_limits_are_enforced_without_creating_output(self):
        from unittest.mock import patch
        with TemporaryDirectory() as directory:
            root = Path(directory)
            fixture(root)
            for name, value in (("MAX_FILE_BYTES", 10), ("MAX_TOTAL_BYTES", 10), ("MAX_FILES", 2)):
                with self.subTest(limit=name), patch.object(intake, name, value), self.assertRaises(ValueError):
                    self.create(root, root / "return")
                self.assertFalse((root / "return").exists())

    def test_cli_can_create_validate_and_reject_without_native_execution(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            fixture(root)
            with redirect_stdout(io.StringIO()) as output:
                code = intake.main(["create", "--root", str(root), "--inventory", "inventory.json", "--output", str(root / "return")])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output.getvalue())["status"], "inventory_only")
            with redirect_stdout(io.StringIO()): self.assertEqual(intake.main(["validate", str(root / "return")]), 0)
            with redirect_stderr(io.StringIO()):
                self.assertEqual(intake.main(["create", "--root", str(root), "--inventory", "inventory.json", "--output", str(root / "return")]), 2)


if __name__ == "__main__":
    unittest.main()
