"""Authored sampled transcripts only: no model, server, timing or native evidence."""
import copy
import hashlib
import json
import unittest
from unittest.mock import patch

from training.decision_models import paired_decoder_sampled_replay as replay
from training.tests import test_paired_decoder_canary as parent_fixtures
from training.tests import test_paired_decoder_sampled_contract as settings_fixtures


class SampledReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = replay.sampled.build_plan()
        cls.settings_fixture = settings_fixtures.SampledContractTests()
        cls.settings_fixture.plan = cls.plan
        cls.metadata_fixture = parent_fixtures.PairedDecoderAdapterTests()
        cls.metadata_fixture.setUp()
        cls.references = {row["id"]: row["expected"] for row in
                          replay.sampled.extension.read_inputs()["greedy"]["references"]["answers"]}

    def metadata(self):
        return self.metadata_fixture.metadata(template="authored sampled template\r\n")

    def transaction(self, ordinal=0):
        """Create explicitly fictional bytes; duration/counters are test constants."""
        slot = self.plan["arm_slots"][ordinal]
        arm = slot["request"]
        prompt = "authored rendered request: " + slot["fixture_id"]
        ids = [1, 2, 3]
        timings = {"cache_n": 0, "prompt_ms": 1.0, "predicted_ms": 2.0}
        if slot["arm"] == "accelerated":
            timings.update(draft_n=4, draft_n_accepted=2)
        completion = {
            "content": json.dumps(self.references[slot["fixture_id"]]),
            "tokens": [10, 20, 30], "tokens_predicted": 3, "tokens_evaluated": len(ids),
            "id_slot": 0, "stop": True, "stop_type": "eos", "stopping_word": "", "truncated": False,
            "timings": timings, "generation_settings": self.settings_fixture.authored_settings(ordinal),
        }
        return [
            {"path": "/props", "request": None, "response": json.dumps({
                "chat_template": "authored sampled template", "total_slots": 1,
                "default_generation_settings": {"n_ctx": 2048, "params": {"speculative.types": "none"}},
            }).encode()},
            {"path": "/apply-template", "request": copy.deepcopy(arm["template_request"]),
             "response": json.dumps({"prompt": prompt}).encode()},
            {"path": "/tokenize", "request": {"content": prompt, "add_special": True,
                                             "parse_special": True, "with_pieces": False},
             "response": json.dumps({"tokens": ids}).encode()},
            {"path": "/completion", "request": {**copy.deepcopy(arm["completion_settings"]), "prompt": ids},
             "response": json.dumps(completion).encode()},
        ]

    def replay(self, transaction=None, ordinal=0, **kwargs):
        return replay.replay_saved_transaction(self.plan, ordinal, self.metadata(),
                                               self.transaction(ordinal) if transaction is None else transaction,
                                               5.0, **kwargs)

    def change_response(self, tx, index, change):
        value = json.loads(tx[index]["response"])
        change(value)
        tx[index]["response"] = json.dumps(value).encode()

    def test_replay_binds_every_step_and_preserves_raw_bytes_without_execution(self):
        for ordinal in (0, 1, 16, 17, 126, 127):
            with self.subTest(ordinal=ordinal):
                tx = self.transaction(ordinal)
                tx[3]["response"] = b" \n" + tx[3]["response"] + b"\n"
                before = copy.deepcopy(tx)
                with patch.object(replay.properties.session, "_read_local", side_effect=AssertionError("no transport")), \
                        patch("subprocess.Popen", side_effect=AssertionError("no process")):
                    result = self.replay(tx, ordinal)
                self.assertEqual(tx, before)
                self.assertEqual(result["record"]["raw_response"], tx[3]["response"])
                self.assertEqual(result["record"]["status"], "completed")
                self.assertEqual(result["evidence_kind"], "synthetic_contract_fixture")
                self.assertEqual(result["admission"], "none")
                self.assertTrue(result["completion_validated"])
                self.assertTrue(result["sampled_outcome"]["correct"])
                for flag in ("execution_enabled", "execution_verified", "native_qualification",
                             "timing_verified", "provenance_verified"):
                    self.assertFalse(result[flag])
                witness = result["witness"]
                slot = self.plan["arm_slots"][ordinal]
                for key in ("ordinal", "pair_id", "fixture_id", "method", "arm", "seed", "input_sha256"):
                    self.assertEqual(witness[key], slot[key])
                self.assertEqual(witness["arm_plan_sha256"], replay._digest(slot["request"]))
                self.assertEqual(witness["reference_sha256"], replay._digest(self.references[slot["fixture_id"]]))
                for step, raw in zip(witness["steps"], tx):
                    self.assertEqual(step["path"], raw["path"])
                    self.assertEqual(step["request_sha256"], replay._digest(raw["request"]))
                    self.assertEqual(step["response_sha256"], hashlib.sha256(raw["response"]).hexdigest())
                    self.assertEqual(step["response_bytes"], len(raw["response"]))
                projected = witness["properties"]["runtime_chat_template"]
                self.assertEqual(projected["raw_sha256"], witness["chat_template_sha256"])
                self.assertNotEqual(projected["raw_sha256"], projected["effective_sha256"])

    def test_positive_zero_and_unknown_draft_activity_do_not_replace_completion(self):
        for counts, status in (({"draft_n": 4, "draft_n_accepted": 0}, "positive"),
                               ({"draft_n": 0, "draft_n_accepted": 0}, "zero"), ({}, "unknown")):
            with self.subTest(status=status):
                tx = self.transaction(1)
                self.change_response(tx, 3, lambda value: value.update(timings={
                    "cache_n": 0, "prompt_ms": 1.0, "predicted_ms": 2.0, **counts}))
                result = self.replay(tx, 1)
                self.assertEqual(result["record"]["status"], "completed")
                self.assertEqual(result["draft_activity"]["status"], status)
                self.assertEqual(result["draft_activity"]["proposed_tokens"], counts.get("draft_n"))
                self.assertEqual(result["draft_activity"]["accepted_tokens"], counts.get("draft_n_accepted"))
                path = result["probabilistic_path"]
                self.assertEqual(path["basis"], "pinned_source_inference")
                self.assertTrue(path["source_supports_candidate"])
                self.assertIs(path["reported_positive_draft_activity"],
                              None if status == "unknown" else status == "positive")
                self.assertFalse(path["runtime_path_verified"] or path["direct_branch_observed"])
                self.assertTrue(path["unverified_prerequisites"])
        baseline = self.replay()
        self.assertEqual(baseline["draft_activity"]["status"], "not_applicable")
        self.assertEqual(baseline["probabilistic_path"]["basis"], "not_applicable")

    def test_malformed_draft_reports_are_rejected_without_rewriting_the_response(self):
        cases = ({"draft_n": True, "draft_n_accepted": 0}, {"draft_n": -1, "draft_n_accepted": 0},
                 {"draft_n": 2, "draft_n_accepted": 3}, {"draft_n": 2}, {"draft_n_accepted": 0})
        for counts in cases:
            with self.subTest(counts=counts):
                tx = self.transaction(1)
                self.change_response(tx, 3, lambda value: value.update(timings={
                    "cache_n": 0, "prompt_ms": 1.0, "predicted_ms": 2.0, **counts}))
                before = copy.deepcopy(tx)
                with self.assertRaises(ValueError):
                    self.replay(tx, 1)
                self.assertEqual(tx, before)
        tx = self.transaction()
        self.change_response(tx, 3, lambda value: value["timings"].update(draft_n=0, draft_n_accepted=0))
        with self.assertRaises(ValueError):
            self.replay(tx)

    def test_different_sampled_token_sequences_use_existing_full_denominator_summary(self):
        plain = self.replay()
        tx = self.transaction(1)
        self.change_response(tx, 3, lambda value: value.update(tokens=[40, 50], tokens_predicted=2))
        accelerated = self.replay(tx, 1)
        self.assertNotEqual(plain["derived"]["output_token_sha256"], accelerated["derived"]["output_token_sha256"])
        schedule = self.plan["frozen_sampled_text_plan"]["conditions"][0]["schedule"]
        missing = {"status": "not_attempted", "valid_json": None, "correct": None, "output_tokens": None}
        rows = [{"pair_id": pair["pair_id"], "baseline": dict(missing), "accelerated": dict(missing)}
                for pair in schedule]
        rows[0].update(baseline=plain["sampled_outcome"], accelerated=accelerated["sampled_outcome"])
        summary = replay.sampled.extension.summarize_sampled(schedule, rows)
        self.assertEqual(summary["planned_pairs"], 64)
        self.assertEqual(summary["complete_pairs"], 1)
        self.assertEqual(summary["outcome_counts"]["accelerated"]["not_attempted"], 63)
        self.assertIsNone(summary["mean_differences"]["normalised_length"])
        self.assertFalse(summary["equivalence_established"])

    def test_prior_prompt_binds_a_pair_without_claiming_tokenizer_execution(self):
        first = self.replay()
        prior = {key: first["witness"][key] for key in ("rendered_prompt_sha256", "prompt_ids_sha256")}
        second = self.replay(ordinal=1, prior_prompt=prior)
        self.assertFalse(second["provenance_verified"])
        for key in prior:
            changed = {**prior, key: "0" * 64}
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "prior arm"):
                self.replay(ordinal=1, prior_prompt=changed)
        with self.assertRaises(ValueError):
            self.replay(prior_prompt={**prior, "unbound": True})

    def test_raw_template_projection_and_props_context_are_required(self):
        for key, value in (("total_slots", 2), ("total_slots", True), ("chat_template", "changed template")):
            tx = self.transaction()
            self.change_response(tx, 0, lambda obj: obj.update({key: value}))
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.replay(tx)
        tx = self.transaction()
        self.change_response(tx, 0, lambda obj: obj["default_generation_settings"].update(n_ctx=True))
        with self.assertRaises(ValueError):
            self.replay(tx)
        for change in ("missing_projection", "wrong_source", "changed_fields"):
            metadata = self.metadata()
            if change == "missing_projection":
                metadata.pop("runtime_chat_template")
            elif change == "wrong_source":
                metadata["runtime_chat_template"]["runtime_revision"] = "0" * 40
            else:
                metadata["fields"].pop()
            with self.subTest(change=change), self.assertRaises(ValueError):
                replay.replay_saved_transaction(self.plan, 0, metadata, self.transaction(), 5.0)

    def test_each_request_and_response_chain_binding_is_checked(self):
        cases = ("order", "missing", "extra", "path", "template_request", "rendered_prompt", "parse_special",
                 "token_boolean", "prompt_ids", "seed_request", "seed_echo", "decimal_echo", "sampler_order")
        for change in cases:
            tx = self.transaction()
            if change == "order":
                tx[1], tx[2] = tx[2], tx[1]
            elif change == "missing":
                tx.pop()
            elif change == "extra":
                tx[0]["unbound"] = True
            elif change == "path":
                tx[3]["path"] = "/v1/chat/completions"
            elif change == "template_request":
                tx[1]["request"]["messages"][0]["content"] += " changed"
            elif change == "rendered_prompt":
                self.change_response(tx, 1, lambda obj: obj.update(prompt="changed rendered text"))
            elif change == "parse_special":
                tx[2]["request"]["parse_special"] = False
            elif change == "token_boolean":
                self.change_response(tx, 2, lambda obj: obj.update(tokens=[True]))
            elif change == "prompt_ids":
                tx[3]["request"]["prompt"] = [9, 9, 9]
            elif change == "seed_request":
                tx[3]["request"]["seed"] += 1
            elif change == "seed_echo":
                self.change_response(tx, 3, lambda obj: obj["generation_settings"].update(seed=123))
            elif change == "decimal_echo":
                self.change_response(tx, 3, lambda obj: obj["generation_settings"].update(temperature=0.7))
            else:
                self.change_response(tx, 3, lambda obj: obj["generation_settings"].update(samplers=["temperature", "top_k", "top_p"]))
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.replay(tx)

    def test_existing_completion_stop_counts_and_correctness_rules_are_reused(self):
        for key, value in (("tokens_predicted", 4), ("tokens_evaluated", 2), ("stop_type", "limit"),
                           ("truncated", True), ("stop", False)):
            tx = self.transaction()
            self.change_response(tx, 3, lambda obj: obj.update({key: value}))
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.replay(tx)
        for content, valid in (("not JSON", False), ('{"wrong":true}', True)):
            tx = self.transaction()
            self.change_response(tx, 3, lambda obj: obj.update(content=content))
            result = self.replay(tx)
            self.assertEqual(result["record"]["status"], "completed")
            self.assertEqual(result["sampled_outcome"]["valid_json"], valid)
            self.assertFalse(result["sampled_outcome"]["correct"])
        for duration in (0, -1, True, float("inf")):
            with self.subTest(duration=duration), self.assertRaises(ValueError):
                replay.replay_saved_transaction(self.plan, 0, self.metadata(), self.transaction(), duration)

    def test_plan_and_ordinal_binding_preserves_dspark_unsupported(self):
        unsupported = next(slot for slot in self.plan["arm_slots"]
                           if slot["method"] == "dspark" and slot["arm"] == "accelerated")
        with self.assertRaisesRegex(ValueError, "unsupported"):
            self.replay(self.transaction(1), unsupported["ordinal"])
        for ordinal in (True, -1, 256):
            with self.subTest(ordinal=ordinal), self.assertRaises(ValueError):
                self.replay(self.transaction(), ordinal)
        with self.assertRaises(ValueError):
            self.replay(self.transaction(), 1)
        changed = copy.deepcopy(self.plan)
        changed["arm_slots"][0]["seed"] += 1
        with self.assertRaises(ValueError):
            replay.replay_saved_transaction(changed, 0, self.metadata(), self.transaction(), 5.0)

    def test_strict_json_and_saved_response_bounds_apply_to_every_step(self):
        for index in range(4):
            for raw in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":1e999}', b'[]', b'\xff',
                        b' ' * (replay.adapter.MAX_RAW_BYTES + 1)):
                tx = self.transaction()
                tx[index]["response"] = raw
                with self.subTest(step=index, raw_bytes=len(raw)), self.assertRaises((ValueError, UnicodeError)):
                    self.replay(tx)


if __name__ == "__main__":
    unittest.main()
