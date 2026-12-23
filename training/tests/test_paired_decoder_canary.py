"""Deterministic, no-inference preparation of the LFM3 text canary."""
import copy
import hashlib
import json
import unittest

from training.decision_models.freeze_paired_decoder_canary import (
    build_plan, read_inputs, canonical_input,
)


class PairedDecoderCanaryTests(unittest.TestCase):
    def setUp(self):
        self.inputs = read_inputs()

    def test_plan_retains_both_decoders_and_all_planned_slots(self):
        plan = build_plan(self.inputs)
        self.assertFalse(plan["execution_enabled"])
        self.assertEqual(plan["admission"], "none")
        self.assertEqual(plan["observations"], [])
        self.assertEqual(plan["planned_pairs"], 32)
        self.assertEqual(plan["planned_arm_attempts"], 64)
        self.assertEqual({c["method"] for c in plan["conditions"]},
                         {"dflash2", "dspark"})
        for condition in plan["conditions"]:
            schedule = condition["schedule"]
            self.assertEqual(len(schedule), 16)
            self.assertEqual(len({r["pair_id"] for r in schedule}), 16)
            for fixture in self.inputs["fixtures"]["cases"]:
                rows = [r for r in schedule if r["fixture_id"] == fixture["id"]]
                self.assertEqual({r["repetition"] for r in rows}, {0, 1})
                self.assertEqual({r["first_arm"] for r in rows},
                                 {"baseline", "accelerated"})
                self.assertEqual({r["input_sha256"] for r in rows}, {
                    hashlib.sha256(canonical_input(fixture["request"])).hexdigest()
                })
        self.assertEqual(plan, build_plan(self.inputs))

    def test_plan_never_serializes_reference_answers_into_requests(self):
        plan = build_plan(self.inputs)
        self.assertNotIn("reference_answers", plan)
        self.assertNotIn("requests", plan)
        self.assertTrue(all("expected" not in case["request"]
                            for case in self.inputs["fixtures"]["cases"]))
        self.assertEqual(set(plan["input_sha256"]), {
            "protocol", "fixtures", "references", "catalogue", "receipt_schema"
        })

    def test_rejects_changed_target_and_drafter_pins(self):
        for change in ("target", "drafter", "asset"):
            with self.subTest(change=change), self.assertRaises(ValueError):
                inputs = copy.deepcopy(self.inputs)
                if change == "target":
                    inputs["protocol"]["target"]["revision"] = "main"
                elif change == "drafter":
                    inputs["protocol"]["decoders"][0]["revision"] = "0" * 40
                else:
                    inputs["protocol"]["target"]["asset_path"] = "missing.gguf"
                build_plan(inputs)

    def test_rejects_duplicate_missing_or_unpaired_fixture(self):
        for change in ("duplicate", "missing", "reference"):
            with self.subTest(change=change), self.assertRaises(ValueError):
                inputs = copy.deepcopy(self.inputs)
                if change == "duplicate":
                    inputs["fixtures"]["cases"].append(
                        copy.deepcopy(inputs["fixtures"]["cases"][0]))
                elif change == "missing":
                    inputs["fixtures"]["cases"].pop()
                else:
                    inputs["references"]["answers"].pop()
                build_plan(inputs)

    def test_rejects_execution_or_unreviewed_condition_change(self):
        for key, value in (("execution_enabled", True), ("repetitions", 3),
                           ("mode", "sampled"), ("batch_size", 2)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                inputs = copy.deepcopy(self.inputs)
                inputs["protocol"][key] = value
                build_plan(inputs)

    def test_preserves_source_inputs(self):
        before = copy.deepcopy(self.inputs)
        build_plan(self.inputs)
        self.assertEqual(self.inputs, before)


if __name__ == "__main__":
    unittest.main()
