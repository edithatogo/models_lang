"""Offline, fictional examples for the portable paired-decoder profile."""
import copy
import json
import unittest
from pathlib import Path

from training.decision_models.paired_decoder_receipt import validate_and_summarize

ROOT = Path(__file__).resolve().parents[2]
H = "1" * 64
R = "2" * 40


def outcome(status="completed", *, accelerated=False, token_hash=H):
    complete = status == "completed"
    return {
        "status": status,
        "reason": None if complete else "fictional missing observation",
        "receipt_sha256": H if complete else None,
        "output_token_sha256": token_hash if complete else None,
        "output_tokens": 12 if complete else None,
        "correct": True if complete else None,
        "metrics": {
            "load_ms": None, "prefill_ms": 10 if complete else None,
            "decode_ms": 20 if complete else None,
            "whole_task_ms": 40 if complete else None,
            "peak_ram_bytes": None, "peak_vram_bytes": None,
            "energy_joules": None,
            "proposed_draft_tokens": 16 if complete and accelerated else None,
            "accepted_draft_tokens": 10 if complete and accelerated else None,
        },
    }


def receipt():
    return {
        "profile": "paired-decoder-qualification",
        "schema_version": 1,
        "evidence_kind": "synthetic_contract_fixture",
        "admission": "none",
        "data_class": "synthetic",
        "task_id": "fictional-extraction",
        "target": {
            "id": "example/target", "revision": R,
            "representation": "gguf", "quantisation": "Q4",
            "asset_manifest_sha256": H, "licence_sha256": H,
            "tokenizer_sha256": H, "chat_template_sha256": H,
        },
        "hardware": {
            "os": "android", "os_version": "fictional",
            "architecture": "arm64", "device_class": "fictional-device",
            "accelerator": "CPU", "driver_version": None,
            "memory_bytes": 8000000000, "gpu_memory_bytes": None,
            "device_observation_sha256": H,
        },
        "runtime": {
            "name": "fictional-runtime", "version": "0",
            "source_revision": R, "build_sha256": H,
            "environment_sha256": H,
        },
        "conditions": {
            "mode": "greedy", "context_tokens": 2048,
            "max_output_tokens": 128, "batch_size": 1,
            "shared_config_sha256": H, "sampling_config_sha256": H,
            "fidelity_protocol_sha256": H,
        },
        "baseline": {"decoder": "standard", "config_sha256": H},
        "accelerated": {
            "decoder": "dflash2", "verifier": "single_path",
            "config_sha256": H,
            "drafter": {
                "id": "example/drafter", "revision": R,
                "target_id": "example/target", "target_revision": R,
                "representation": "gguf", "quantisation": "Q4",
                "asset_manifest_sha256": H, "licence_sha256": H,
            },
        },
        "provenance": {
            "source_revision": R, "protocol_sha256": H,
            "fixture_manifest_sha256": H, "evidence_manifest_sha256": H,
            "rights_review_sha256": None, "collector_version": "0",
            "evaluated_at": "2026-12-23T00:00:00Z",
        },
        "schedule": [
            {"pair_id": "p1", "fixture_id": "f1", "repetition": 0,
             "seed": None, "input_sha256": H, "first_arm": "baseline"},
            {"pair_id": "p2", "fixture_id": "f1", "repetition": 1,
             "seed": None, "input_sha256": H, "first_arm": "accelerated"},
        ],
        "observations": [
            {"pair_id": pair, "baseline": outcome(),
             "accelerated": outcome(accelerated=True)}
            for pair in ("p1", "p2")
        ],
    }


class PairedDecoderReceiptTests(unittest.TestCase):
    def test_mobile_receipt_and_greedy_agreement(self):
        for os in ("android", "ios", "windows", "linux", "macos"):
            with self.subTest(os=os):
                data = receipt()
                data["hardware"]["os"] = os
                summary = validate_and_summarize(data)
                self.assertEqual(summary["scheduled_pairs"], 2)
                self.assertEqual(summary["complete_pairs"], 2)
                self.assertEqual(summary["greedy_agreement"],
                                 {"compared_pairs": 2, "matching_pairs": 2})
                self.assertEqual(summary["admission"], "none")

    def test_incomplete_pair_and_unknown_are_retained(self):
        data = receipt()
        data["observations"][0]["accelerated"] = outcome("timed_out")
        data["observations"][1]["baseline"] = outcome("unknown")
        result = validate_and_summarize(data)
        self.assertEqual(result["scheduled_pairs"], 2)
        self.assertEqual(result["complete_pairs"], 0)
        self.assertEqual(result["arm_status_counts"]["accelerated"]["timed_out"], 1)
        self.assertEqual(result["arm_status_counts"]["baseline"]["unknown"], 1)
        self.assertEqual(result["greedy_agreement"], {"compared_pairs": 0, "matching_pairs": 0})
        self.assertEqual(result["status"], "incomplete")

    def test_different_greedy_tokens_are_recorded_not_silently_accepted(self):
        data = receipt()
        data["observations"][1]["accelerated"]["output_token_sha256"] = "3" * 64
        result = validate_and_summarize(data)
        self.assertEqual(result["greedy_agreement"], {"compared_pairs": 2, "matching_pairs": 1})
        self.assertEqual(result["admission"], "none")

    def test_sampled_pairs_do_not_claim_seedwise_equivalence(self):
        data = receipt()
        data["conditions"]["mode"] = "sampled"
        for i, row in enumerate(data["schedule"]):
            row["seed"] = i
        result = validate_and_summarize(data)
        self.assertIsNone(result["greedy_agreement"])
        self.assertEqual(result["status"], "complete")

    def test_schedule_cannot_drop_duplicate_or_add_observations(self):
        for change in ("drop", "duplicate", "extra"):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "schedule|pair"):
                data = receipt()
                if change == "drop":
                    data["observations"].pop()
                elif change == "duplicate":
                    data["observations"][1] = copy.deepcopy(data["observations"][0])
                else:
                    data["observations"][1]["pair_id"] = "unplanned"
                validate_and_summarize(data)

    def test_mismatched_drafter_target_is_rejected(self):
        for field, value in (("target_id", "example/other"),
                             ("target_revision", "3" * 40),
                             ("representation", "safetensors")):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "target"):
                data = receipt()
                data["accelerated"]["drafter"][field] = value
                validate_and_summarize(data)

    def test_metrics_do_not_conflate_unknown_zero_and_invalid_measurements(self):
        data = receipt()
        data["observations"][0]["baseline"]["metrics"]["energy_joules"] = 0
        validate_and_summarize(data)
        for bad in (-1, True, float("nan"), float("inf")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                data = receipt()
                data["observations"][0]["baseline"]["metrics"]["energy_joules"] = bad
                validate_and_summarize(data)

    def test_missing_completed_identity_and_inconsistent_draft_count(self):
        for change in ("hash", "time", "counts", "baseline_counts", "unattempted"):
            with self.subTest(change=change), self.assertRaises(ValueError):
                data = receipt()
                obs = data["observations"][0]
                if change == "hash":
                    obs["baseline"]["output_token_sha256"] = None
                elif change == "time":
                    obs["baseline"]["metrics"]["whole_task_ms"] = None
                elif change == "counts":
                    obs["accelerated"]["metrics"]["accepted_draft_tokens"] = 17
                elif change == "baseline_counts":
                    obs["baseline"]["metrics"]["accepted_draft_tokens"] = 1
                else:
                    obs["baseline"]["status"] = "not_attempted"
                    obs["baseline"]["reason"] = "fictional"
                validate_and_summarize(data)

    def test_receipt_cannot_self_authorise_or_substitute_floating_ref(self):
        for change in ("admission", "revision", "rights", "extra"):
            with self.subTest(change=change), self.assertRaises(ValueError):
                data = receipt()
                if change == "admission":
                    data["admission"] = "product_authorised"
                elif change == "revision":
                    data["target"]["revision"] = "main"
                elif change == "rights":
                    data["evidence_kind"] = "observed"
                else:
                    data["baseline"]["target"] = {"id": "other"}
                validate_and_summarize(data)

    def test_validate_does_not_modify_receipt(self):
        data = receipt()
        before = copy.deepcopy(data)
        validate_and_summarize(data)
        self.assertEqual(data, before)

    def test_portable_schema_is_separate_from_historical_contract(self):
        schema = json.loads((ROOT / "contracts/paired-decoder-qualification.schema.json").read_text())
        old = json.loads((ROOT / "contracts/qualification-result.schema.json").read_text())
        self.assertNotEqual(schema["$id"], old["$id"])
        self.assertEqual(schema["properties"]["profile"]["const"], "paired-decoder-qualification")
        self.assertEqual(set(schema["$defs"]["hardware"]["properties"]["os"]["enum"]),
                         {"windows", "linux", "macos", "android", "ios"})
        self.assertEqual(set(schema["required"]), set(receipt()))
        self.assertEqual(old["properties"]["schema_version"]["const"], 1)


if __name__ == "__main__":
    unittest.main()
