"""Offline, synthetic-only tests for sampled and visual protocol extensions."""
import base64
import copy
import hashlib
import math
import unittest

from training.decision_models.freeze_paired_decoder_extensions import (
    build_plans, read_inputs, confirmatory_design, summarize_sampled,
)
from training.decision_models.freeze_paired_decoder_canary import build_plan, read_inputs as read_greedy


class ExtensionTests(unittest.TestCase):
    def setUp(self):
        self.inputs = read_inputs()

    def test_original_greedy_plan_unchanged_and_extensions_held(self):
        original = build_plan(read_greedy())
        self.assertEqual(original["planned_pairs"], 32)
        plans = build_plans(self.inputs)
        self.assertEqual([p["planned_pairs"] for p in plans], [128, 32, 128])
        self.assertEqual(sum(p["planned_arm_attempts"] for p in plans), 576)
        for plan in plans:
            self.assertFalse(plan["execution_enabled"])
            self.assertEqual(plan["admission"], "none")
            self.assertEqual(plan["observations"], [])
            self.assertEqual(plan["maximum_spend_usd"], 0)
        self.assertEqual(plans, build_plans(self.inputs))

    def test_sampling_seeds_unique_across_pairs_and_shared_within_pair(self):
        plans = build_plans(self.inputs)
        seeds = set()
        for p in (plans[0], plans[2]):
            for condition in p["conditions"]:
                self.assertEqual(len(condition["schedule"]), 64)
                for row in condition["schedule"]:
                    self.assertIsInstance(row["seed"], int)
                    self.assertNotIn(row["seed"], seeds)
                    seeds.add(row["seed"])
                for identity in {r["fixture_id"] for r in condition["schedule"]}:
                    selected = [r for r in condition["schedule"] if r["fixture_id"] == identity]
                    self.assertEqual(sum(r["first_arm"] == "baseline" for r in selected), 4)
                    self.assertEqual({r["repetition"] for r in selected}, set(range(8)))
        self.assertEqual(len(seeds), 256)
        self.assertTrue(all(r["seed"] is None for c in plans[1]["conditions"] for r in c["schedule"]))

    def test_vision_inputs_and_projection_are_exactly_bound(self):
        plans = build_plans(self.inputs)
        self.assertEqual(plans[1]["projection"]["asset_path"], "mmproj-LFM3-VL-2B-F16.gguf")
        fixtures = self.inputs["vision_fixtures"]["cases"]
        references = {r["id"]: r["expected"] for r in self.inputs["vision_references"]["answers"]}
        for a, b in zip(fixtures[::2], fixtures[1::2]):
            self.assertEqual(a["group"], b["group"])
            self.assertEqual(a["prompt"], b["prompt"])
            self.assertNotEqual(references[a["id"]], references[b["id"]])
            self.assertNotEqual(a["image_png_base64"], b["image_png_base64"])
        self.assertEqual(len({x["sha256"] for x in plans[1]["images"]}), 8)
        for row, fixture in zip(plans[1]["images"], fixtures):
            self.assertEqual(row["sha256"], hashlib.sha256(base64.b64decode(fixture["image_png_base64"], validate=True)).hexdigest())
        self.assertEqual(plans[1]["images"], plans[2]["images"])
        self.assertNotIn("reference_answers", plans[1])

    def test_changed_protocol_projection_image_or_reference_is_rejected(self):
        for change in ("execution", "projection", "image", "reference", "seed"):
            with self.subTest(change=change):
                i = copy.deepcopy(self.inputs)
                if change == "execution":
                    i["protocol"]["execution_enabled"] = True
                elif change == "projection":
                    i["protocol"]["vision"]["projection"]["asset_path"] = "mmproj-LFM3-VL-2B-BF16.gguf"
                elif change == "image":
                    i["vision_fixtures"]["cases"][0]["image_png_base64"] = "AA=="
                elif change == "reference":
                    i["vision_references"]["answers"].pop()
                else:
                    i["protocol"]["sampled"]["seed_namespace"] += 1
                with self.assertRaises(ValueError):
                    build_plans(i)

    def test_confirmatory_design_is_not_canary_equivalence(self):
        design = confirmatory_design()
        n = design["pairs_per_condition"]
        self.assertEqual(n % 8, 0)
        self.assertGreater(n, 64)
        self.assertLessEqual(design["simultaneous_halfwidth"], 0.05)
        self.assertFalse(design["scheduled"])
        self.assertEqual(design["family_endpoints"], 16)

    def test_sampled_summary_preserves_failures_and_never_claims_canary_equivalence(self):
        # Fictional outcomes: completed correct, completed incorrect, unavailable.
        plan = build_plans(self.inputs)[0]
        schedule = plan["conditions"][0]["schedule"]
        observations = [{"pair_id": r["pair_id"],
                         "baseline": {"status": "completed", "valid_json": True, "correct": True, "output_tokens": 20},
                         "accelerated": {"status": "completed", "valid_json": True, "correct": True, "output_tokens": 20}}
                        for r in schedule]
        observations[0]["accelerated"] = {"status": "timed_out", "valid_json": None, "correct": None, "output_tokens": None}
        report = summarize_sampled(schedule, observations)
        self.assertEqual(report["planned_pairs"], 64)
        self.assertEqual(report["complete_pairs"], 63)
        self.assertEqual(report["outcome_counts"]["accelerated"]["timed_out"], 1)
        self.assertEqual(report["mean_differences"]["completed"], -1 / 64)
        self.assertEqual(report["mean_differences"]["correct"], -1 / 64)
        self.assertIsNone(report["mean_differences"]["normalised_length"])
        self.assertFalse(report["equivalence_established"])
        self.assertEqual(report["admission"], "none")

    def test_missing_duplicate_and_invalid_scored_outcomes_are_rejected(self):
        schedule = build_plans(self.inputs)[0]["conditions"][0]["schedule"]
        obs = [{"pair_id": r["pair_id"],
                "baseline": {"status": "completed", "valid_json": True, "correct": True, "output_tokens": 20},
                "accelerated": {"status": "completed", "valid_json": True, "correct": True, "output_tokens": 20}}
               for r in schedule]
        for change in ("missing", "duplicate", "boolean_count", "impossible_score"):
            with self.subTest(change=change):
                rows = copy.deepcopy(obs)
                if change == "missing":
                    rows.pop()
                elif change == "duplicate":
                    rows[-1] = copy.deepcopy(rows[0])
                elif change == "boolean_count":
                    rows[0]["baseline"]["output_tokens"] = True
                else:
                    rows[0]["baseline"]["valid_json"] = False
                with self.assertRaises(ValueError):
                    summarize_sampled(schedule, rows)


if __name__ == "__main__":
    unittest.main()
