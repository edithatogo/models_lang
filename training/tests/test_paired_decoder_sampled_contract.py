"""Held sampled request contracts; authored settings only, no model execution."""
import contextlib
import copy
import hashlib
import io
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from training.decision_models import paired_decoder_sampled_contract as sampled


# Exact full task_params::to_json field inventory at the pinned source revision.
SOURCE_ECHO_KEYS = """seed temperature dynatemp_range dynatemp_exponent top_k top_p
min_p top_n_sigma xtc_probability xtc_threshold typical_p repeat_last_n repeat_penalty
presence_penalty frequency_penalty dry_multiplier dry_base dry_allowed_length
dry_penalty_last_n dry_sequence_breakers mirostat mirostat_tau mirostat_eta
adaptive_target adaptive_decay stop max_tokens n_predict n_keep n_discard ignore_eos
stream logit_bias n_probs min_keep grammar grammar_lazy grammar_triggers preserved_tokens
chat_format reasoning_format reasoning_in_content generation_prompt samplers speculative.types
timings_per_token post_sampling_probs backend_sampling lora""".split()


class SampledContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = sampled.build_plan()

    def authored_settings(self, ordinal=0):
        """An authored settings object, without output, timings or an execution claim."""
        request = self.plan["arm_slots"][ordinal]["request"]
        result = {key: copy.deepcopy(value) for key, value in request["completion_settings"].items()
                  if key in SOURCE_ECHO_KEYS}
        result.update({"temperature": 0.699999988079071, "top_p": 0.949999988079071,
                       "xtc_threshold": 0.10000000149011612, "mirostat_eta": 0.10000000149011612,
                       "adaptive_decay": 0.8999999761581421,
                       "max_tokens": 128, "chat_format": "Content-only",
                       "generation_prompt": "", "reasoning_in_content": False,
                       "speculative.types": "none," + request["decoder_mode"]})
        self.assertEqual(set(result), set(SOURCE_ECHO_KEYS))
        return result

    def check_settings(self, settings, ordinal=0):
        raw = json.dumps({"generation_settings": settings}, allow_nan=False).encode()
        return sampled.validate_saved_completion_settings(raw, self.plan, ordinal)

    def test_all_frozen_denominators_and_held_authority_are_preserved(self):
        plan = self.plan
        self.assertEqual((plan["all_extensions"]["planned_pairs"],
                          plan["all_extensions"]["planned_arm_slots"]), (288, 576))
        self.assertEqual((plan["planned_pairs"], plan["planned_arm_slots"]), (128, 256))
        self.assertEqual([(r["method"], r["planned_pairs"], r["planned_arm_slots"])
                          for r in plan["method_counts"]], [("dflash2", 64, 128), ("dspark", 64, 128)])
        self.assertFalse(plan["execution_enabled"] or plan["native_qualification"]
                         or plan["sampling_distribution_verified"])
        self.assertEqual(plan["observations"], [])
        self.assertEqual(plan["admission"], "none")
        self.assertEqual(plan["maximum_spend_usd"], 0)
        self.assertEqual(plan["frozen_sampled_text_plan"], sampled.extension.build_plans(sampled.extension.read_inputs())[0])
        self.assertEqual(sampled.validate_plan(plan)["planned_arm_slots"], 256)

    def test_order_seeds_and_parent_requests_are_bound_for_every_slot(self):
        before = sampled._digest(sampled.parent.build_plan(sampled.extension.read_inputs()["greedy"]))
        slots = self.plan["arm_slots"]
        self.assertEqual([row["ordinal"] for row in slots], list(range(256)))
        for condition in self.plan["frozen_sampled_text_plan"]["conditions"]:
            selected = [row for row in slots if row["method"] == condition["method"]]
            self.assertEqual(len({row["seed"] for row in selected}), 64)
            for index, pair in enumerate(condition["schedule"]):
                first, second = selected[2 * index:2 * index + 2]
                self.assertEqual([first["arm"], second["arm"]],
                                 [pair["first_arm"], "accelerated" if pair["first_arm"] == "baseline" else "baseline"])
                for row in (first, second):
                    self.assertTrue(all(row[key] == value for key, value in pair.items()))
                    if row["request"] is not None:
                        request = row["request"]
                        self.assertEqual(request["completion_settings"]["seed"], pair["seed"])
                        self.assertEqual(request["common_args"], list(sampled.parent.COMMON_ARGS))
                        self.assertFalse(request["execution_enabled"])
                        self.assertEqual(request["completion_settings"]["samplers"], ["top_k", "top_p", "temperature"])
                        self.assertEqual(request["completion_settings"]["n_predict"], 128)
        self.assertEqual(slots[0]["seed"], 1789583978)
        self.assertEqual(slots[127]["seed"], 999238817)
        after = sampled._digest(sampled.parent.build_plan(sampled.extension.read_inputs()["greedy"]))
        self.assertEqual(before, after)
        self.assertEqual(sampled.parent.COMPLETION["temperature"], 0)
        self.assertEqual(sampled.parent.COMPLETION["samplers"], ["temperature"])

    def test_dflash2_is_probabilistic_only_in_held_process_arguments(self):
        slots = [row for row in self.plan["arm_slots"] if row["method"] == "dflash2"]
        self.assertEqual(len(slots), 128)
        for row in slots:
            request = row["request"]
            if row["arm"] == "accelerated":
                args = request["draft_args"]
                self.assertEqual(args[args.index("--spec-draft-sampling") + 1], "probabilistic")
                self.assertEqual(args[args.index("--spec-draft-n-max") + 1], "15")
                self.assertEqual(request["decoder_mode"], "draft-dflash2")
            else:
                self.assertEqual(request["draft_args"], ["--spec-type", "none"])
                self.assertIsNone(request["drafter"])
            self.assertNotIn("speculative.draft_sampling", request["completion_settings"])
            self.assertEqual(row["request_status"], "held")

    def test_exact_dspark_review_preserves_unsupported_and_unexecuted_slots(self):
        slots = [row for row in self.plan["arm_slots"] if row["method"] == "dspark"]
        self.assertEqual(len(slots), 128)
        self.assertEqual(hashlib.sha256((sampled.ROOT / sampled.DSPARK_REVIEW).read_bytes()).hexdigest(),
                         sampled.DSPARK_REVIEW_SHA256)
        for row in slots:
            if row["arm"] == "accelerated":
                self.assertEqual(row["request_status"], "unsupported")
                self.assertIsNone(row["request"])
            else:
                self.assertEqual(row["request_status"], "held")
                self.assertIsNotNone(row["request"])
        unsupported = next(row for row in slots if row["arm"] == "accelerated")
        with self.assertRaisesRegex(ValueError, "unsupported"):
            sampled.validate_saved_completion_settings(b"{}", self.plan, unsupported["ordinal"])

    def test_exact_float32_and_mode_echo_check_does_not_claim_a_completion(self):
        for ordinal in (0, 1):
            with self.subTest(ordinal=ordinal):
                settings = self.authored_settings(ordinal)
                raw = json.dumps({"generation_settings": settings}).encode()
                witness = sampled.validate_saved_completion_settings(raw, self.plan, ordinal)
                self.assertEqual(witness["response_sha256"], hashlib.sha256(raw).hexdigest())
                self.assertEqual(witness["response_bytes"], len(raw))
                for field in ("execution_verified", "completion_validated", "probabilistic_rejection_verified",
                              "native_qualification"):
                    self.assertFalse(witness[field])
                self.assertEqual(witness["admission"], "none")

    def test_float32_echo_requires_exact_parsed_value_without_tolerance(self):
        cases = (("temperature", 0.7), ("top_p", 0.95), ("xtc_threshold", 0.1),
                 ("adaptive_decay", 0.9), ("mirostat_eta", 0.1),
                 ("temperature", math.nextafter(0.699999988079071, math.inf)),
                 ("temperature", "0.699999988079071"), ("temperature", True))
        for key, value in cases:
            with self.subTest(key=key, value=value):
                settings = self.authored_settings()
                settings[key] = value
                with self.assertRaises(ValueError):
                    self.check_settings(settings)

    def test_pinned_serializer_fields_and_integer_boolean_types_are_exact(self):
        for key in SOURCE_ECHO_KEYS:
            with self.subTest(missing=key):
                settings = self.authored_settings()
                del settings[key]
                with self.assertRaises(ValueError):
                    self.check_settings(settings)
        cases = (("seed", float(self.plan["arm_slots"][0]["seed"])), ("top_k", 50.0),
                 ("min_keep", False), ("backend_sampling", 0), ("max_tokens", 127),
                 ("samplers", ["temperature", "top_k", "top_p"]),
                 ("speculative.types", "none"), ("speculative.types", "none,none,none"),
                 ("reasoning_format", "none"), ("chat_format", "other"), ("unknown_field", 1))
        for key, value in cases:
            with self.subTest(key=key, value=value):
                settings = self.authored_settings()
                settings[key] = value
                with self.assertRaises(ValueError):
                    self.check_settings(settings)
        for value in ("draft-dflash2", "draft-dflash2,none", "none,draft-dflash2,none", "none,none"):
            with self.subTest(accelerated_mode=value):
                settings = self.authored_settings(1)
                settings["speculative.types"] = value
                with self.assertRaises(ValueError):
                    self.check_settings(settings, 1)

    def test_plan_validation_rejects_authority_source_schedule_and_request_changes(self):
        changes = {
            "authority": lambda p: p.update(execution_enabled=True),
            "native_claim": lambda p: p.update(native_qualification=True),
            "observed": lambda p: p["observations"].append({"status": "completed"}),
            "source": lambda p: p["source_contract"].update(runtime_revision="0" * 40),
            "seed": lambda p: p["arm_slots"][0].update(seed=123),
            "order": lambda p: p["arm_slots"].reverse(),
            "denominator": lambda p: p["arm_slots"].pop(),
            "mode": lambda p: p["arm_slots"][1]["request"]["draft_args"].append("--other-mode"),
            "bool_count": lambda p: p.update(planned_pairs=True),
            "extra": lambda p: p.update(unreviewed=True),
        }
        for name, change in changes.items():
            with self.subTest(change=name):
                changed = copy.deepcopy(self.plan)
                change(changed)
                with self.assertRaises(ValueError):
                    sampled.validate_plan(changed)

    def test_changed_frozen_inputs_or_parent_settings_cannot_rebuild_a_valid_plan(self):
        inputs = sampled.extension.read_inputs()
        inputs["greedy"]["fixtures"]["cases"][0]["request"]["messages"][0]["content"] += " changed"
        with self.assertRaises(ValueError):
            sampled.build_plan(inputs)
        with patch.dict(sampled.parent.COMPLETION, {"temperature": 0.7}):
            with self.assertRaisesRegex(ValueError, "parent request contract"):
                sampled.build_plan()

    def test_existing_summarizer_keeps_incomplete_denominators_without_equivalence(self):
        # An explicit authored all-unexecuted ledger, not model observations.
        for condition in self.plan["frozen_sampled_text_plan"]["conditions"]:
            rows = [{"pair_id": pair["pair_id"],
                     **{arm: {"status": "unsupported" if condition["method"] == "dspark" and arm == "accelerated"
                              else "not_attempted", "valid_json": None, "correct": None, "output_tokens": None}
                        for arm in ("baseline", "accelerated")}}
                    for pair in condition["schedule"]]
            result = sampled.extension.summarize_sampled(condition["schedule"], rows)
            self.assertEqual(result["planned_pairs"], 64)
            self.assertEqual(result["complete_pairs"], 0)
            self.assertIsNone(result["mean_differences"]["normalised_length"])
            self.assertFalse(result["equivalence_established"])
            self.assertEqual(sum(result["outcome_counts"]["accelerated"].values()), 64)
            with self.assertRaises(ValueError):
                sampled.extension.summarize_sampled(condition["schedule"], rows[:-1])

    def test_cli_writes_exclusively_validates_strict_json_and_has_no_run_command(self):
        with TemporaryDirectory() as name, contextlib.redirect_stdout(io.StringIO()):
            path = Path(name) / "held-plan.json"
            self.assertEqual(sampled.main(["plan", "--output", str(path)]), 0)
            self.assertLess(path.stat().st_size, sampled.MAX_PLAN_BYTES)
            self.assertEqual(sampled.main(["validate", str(path)]), 0)
            with self.assertRaises(FileExistsError):
                sampled.main(["plan", "--output", str(path)])
            for raw in (b'{"schema_version":1,"schema_version":1}', b'{"x":NaN}', b'{"x":1e999}'):
                path.write_bytes(raw)
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    sampled.main(["validate", str(path)])
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stopped:
                sampled.main(["run"])
            self.assertEqual(stopped.exception.code, 2)

    def test_saved_settings_reject_non_json_unknown_ordinals_and_oversized_bytes(self):
        for raw in (b'{"generation_settings":{},"generation_settings":{}}', b'{"x":NaN}', b'{"x":1e999}', b'[]'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                sampled.validate_saved_completion_settings(raw, self.plan, 0)
        for ordinal in (True, -1, 256):
            with self.subTest(ordinal=ordinal), self.assertRaises(ValueError):
                sampled.validate_saved_completion_settings(b"{}", self.plan, ordinal)
        with self.assertRaisesRegex(ValueError, "byte bound"):
            sampled.validate_saved_completion_settings(b" " * (sampled.parent.MAX_RAW_BYTES + 1), self.plan, 0)


if __name__ == "__main__":
    unittest.main()
