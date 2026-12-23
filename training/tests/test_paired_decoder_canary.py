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


class PairedDecoderNativeEvidenceTests(unittest.TestCase):
    """Fictional saved responses only; no runtime, transport or weights."""
    def setUp(self):
        from training.decision_models import score_paired_decoder_native as native
        self.native = native
        self.inputs = read_inputs()

    def records(self):
        refs = {a["id"]: a["expected"] for a in self.inputs["references"]["answers"]}
        result = []
        for row in self.native.planned_arms(self.inputs):
            raw = {
                "content": json.dumps(refs[row["fixture_id"]]),
                "tokens": [10, 20, 30], "tokens_predicted": 3,
                "tokens_evaluated": 2, "id_slot": 0, "stop": True,
                "stop_type": "eos", "stopping_word": "", "truncated": False,
                "timings": {"cache_n": 0, "prompt_ms": 1.0, "predicted_ms": 2.0},
            }
            if row["arm"] == "accelerated":
                raw["timings"].update(draft_n=4, draft_n_accepted=2)
            result.append({"pair_id": row["pair_id"], "arm": row["arm"],
                           "status": "completed", "reason": None,
                           "rendered_prompt": row["fixture_id"], "prompt_ids": [1, 2],
                           "raw_response": json.dumps(raw).encode("utf-8"),
                           "whole_task_ms": 5.0})
        return result

    def change_response(self, record, **changes):
        raw = json.loads(record["raw_response"])
        raw.update(changes)
        record["raw_response"] = json.dumps(raw).encode("utf-8")

    def test_full_schedule_and_separate_correctness_fidelity_and_draft_counts(self):
        records = self.records()
        self.assertEqual(len(records), 64)
        r = self.native.summarize_evidence(self.inputs, records)
        self.assertEqual(r["planned_arm_slots"], 64)
        self.assertEqual(r["admission"], "none")
        self.assertFalse(r["native_qualification"])
        for row in r["conditions"]:
            self.assertEqual(row["planned_pairs"], 16)
            self.assertEqual(row["complete_pairs"], 16)
            self.assertEqual(row["matching_token_pairs"], 16)
            self.assertTrue(row["token_fidelity_complete"])
            self.assertTrue(row["all_accelerated_completed_with_draft_activity"])
            self.assertEqual(row["arms"]["baseline"]["correct"], 16)
            self.assertEqual(row["arms"]["accelerated"]["valid_json"], 16)

    def test_wrong_identical_tokens_do_not_create_correctness(self):
        records = self.records()
        self.change_response(records[0], content='{"project": "wrong", "due_date": "2027-02-03"}')
        r = self.native.summarize_evidence(self.inputs, records)["conditions"][0]
        self.assertEqual(r["matching_token_pairs"], 16)
        self.assertEqual(r["arms"]["baseline"]["correct"], 15)
        self.assertEqual(r["arms"]["baseline"]["valid_json"], 16)

    def test_strict_output_json_and_types(self):
        score = self.native.score_output
        self.assertEqual(score('{"count":true}', {"count": 1}), (True, False))
        self.assertEqual(score('{"count":1.0}', {"count": 1}), (True, False))
        self.assertEqual(score('{"count":1,"extra":0}', {"count": 1}), (True, False))
        for output in ('{"count":1,"count":1}', '{"count":NaN}',
                       '{"count":1e999}', 'prefix {"count":1}', '[]'):
            self.assertEqual(score(output, {"count": 1}), (False, False))

    def test_absent_draft_counters_are_unknown_not_zero(self):
        records = self.records()
        row = next(x for x in records if x["arm"] == "accelerated")
        self.change_response(row, timings={"cache_n": 0, "prompt_ms": 1, "predicted_ms": 2})
        r = self.native.summarize_evidence(self.inputs, records)["conditions"][0]
        self.assertTrue(r["token_fidelity_complete"])
        self.assertFalse(r["all_accelerated_completed_with_draft_activity"])
        self.assertEqual(r["arms"]["accelerated"]["draft_activity_unknown"], 1)

    def test_observed_zero_draft_counts_preserve_completed_outcome(self):
        records = self.records()
        row = next(x for x in records if x["arm"] == "accelerated")
        self.change_response(row, timings={"cache_n": 0, "prompt_ms": 1, "predicted_ms": 2,
                                          "draft_n": 0, "draft_n_accepted": 0})
        summary = self.native.summarize_evidence(self.inputs, records)
        r = summary["conditions"][0]
        self.assertEqual(r["complete_pairs"], 16)
        self.assertTrue(r["token_fidelity_complete"])
        self.assertFalse(r["all_accelerated_completed_with_draft_activity"])
        self.assertEqual(r["arms"]["accelerated"]["correct"], 16)
        self.assertEqual(r["arms"]["accelerated"]["draft_activity_observed"], 15)
        self.assertEqual(r["arms"]["accelerated"]["draft_activity_zero"], 1)
        self.assertEqual(r["arms"]["accelerated"]["draft_activity_unknown"], 0)
        observed = next(x for x in summary["observations"]
                        if x["pair_id"] == row["pair_id"] and x["arm"] == "accelerated")
        self.assertEqual(observed["proposed_draft_tokens"], 0)
        self.assertEqual(observed["accepted_draft_tokens"], 0)

    def test_invalid_draft_counter_pairs_are_rejected(self):
        for extra in ({"draft_n": 0, "draft_n_accepted": 1}, {"draft_n": 3},
                      {"draft_n_accepted": 0}, {"draft_n": -1, "draft_n_accepted": 0}):
            records = self.records()
            row = next(x for x in records if x["arm"] == "accelerated")
            self.change_response(row, timings={"cache_n": 0, "prompt_ms": 1,
                                              "predicted_ms": 2, **extra})
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                self.native.summarize_evidence(self.inputs, records)

    def test_incomplete_outcome_preserves_denominator(self):
        records = self.records()
        records[0].update(status="timed_out", reason="fictional timeout",
                          raw_response=None, rendered_prompt=None, prompt_ids=None,
                          whole_task_ms=None)
        r = self.native.summarize_evidence(self.inputs, records)["conditions"][0]
        self.assertEqual(r["planned_pairs"], 16)
        self.assertEqual(r["complete_pairs"], 15)
        self.assertFalse(r["token_fidelity_complete"])
        self.assertEqual(r["arms"]["baseline"]["status_counts"]["timed_out"], 1)
        self.assertEqual(r["arms"]["baseline"]["correct"], 15)
        self.assertEqual(r["arms"]["baseline"]["scheduled"], 16)

    def test_missing_duplicate_reordered_or_changed_prompt_evidence_rejected(self):
        for change in ("missing", "duplicate", "reordered", "prompt"):
            records = self.records()
            if change == "missing":
                records.pop()
            elif change == "duplicate":
                records[-1] = copy.deepcopy(records[0])
            elif change == "reordered":
                records[:2] = reversed(records[:2])
            else:
                records[1]["prompt_ids"] = [2, 1]
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.native.summarize_evidence(self.inputs, records)

    def test_reject_completed_invalid_runtime_observations(self):
        for changes in ({"truncated": True}, {"stop_type": "none"},
                        {"tokens": [True, 20, 30]},
                        {"tokens": list(range(129)), "tokens_predicted": 129},
                        {"tokens_evaluated": 3}, {"tokens_predicted": 4},
                        {"timings": {"cache_n": 1, "prompt_ms": 1, "predicted_ms": 2}},
                        {"timings": {"cache_n": 0, "prompt_ms": 1, "predicted_ms": 2,
                                     "draft_n": 4, "draft_n_accepted": 1}}):
            records = self.records()
            self.change_response(records[0], **changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.native.summarize_evidence(self.inputs, records)

    def test_token_mismatch_remains_completed_but_fidelity_fails(self):
        records = self.records()
        self.change_response(records[1], tokens=[10, 21, 30])
        r = self.native.summarize_evidence(self.inputs, records)["conditions"][0]
        self.assertEqual(r["complete_pairs"], 16)
        self.assertEqual(r["matching_token_pairs"], 15)
        self.assertFalse(r["token_fidelity_complete"])


if __name__ == "__main__":
    unittest.main()
