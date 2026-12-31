"""Authored multimodal transcripts only; no model or native benchmark execution."""
import copy
import hashlib
import json
import unittest
from unittest.mock import patch

from training.decision_models import score_paired_decoder_native as response
from training.tests import test_paired_decoder_canary as parent_fixtures
from training.decision_models import paired_decoder_vision_greedy as vision


class SharedCompletionTests(unittest.TestCase):
    def raw(self, prompt_tokens=25, arm="baseline"):
        timings = {"cache_n": 0, "prompt_ms": 1.0, "predicted_ms": 2.0}
        if arm == "accelerated":
            timings.update(draft_n=4, draft_n_accepted=0)
        return json.dumps({
            "content": '{"count":7}', "tokens": [10, 20], "tokens_predicted": 2,
            "tokens_evaluated": prompt_tokens, "id_slot": 0, "stop": True,
            "stop_type": "eos", "stopping_word": "", "truncated": False,
            "timings": timings,
        }).encode()

    def test_shared_completion_accepts_explicit_full_multimodal_count(self):
        raw = self.raw()
        result = response.score_completed_response(raw, "baseline", 25, 5.0, {"count": 7})
        self.assertEqual(result, {
            "output_token_sha256": hashlib.sha256(b'[10,20]').hexdigest(),
            "output_tokens": 2, "stop_type": "eos", "valid_json": True, "correct": True,
            "prefill_ms": 1.0, "decode_ms": 2.0,
            "proposed_draft_tokens": None, "accepted_draft_tokens": None,
        })
        self.assertEqual(raw, self.raw())

    def test_full_context_count_must_be_observed_and_bounded(self):
        for count in (True, 0, -1, 1921, 25.0, None, 24):
            with self.subTest(count=count), self.assertRaises(ValueError):
                response.score_completed_response(self.raw(), "baseline", count, 5.0, {"count": 7})

    def test_text_scoring_keeps_existing_raw_completion_and_failure_rules(self):
        for arm in ("baseline", "accelerated"):
            raw = self.raw(3, arm)
            record = {"raw_response": raw, "arm": arm, "prompt_ids": [1, 2, 3], "whole_task_ms": 5.0}
            before = copy.deepcopy(record)
            self.assertEqual(response._completed(record, {"count": 7}),
                             response.score_completed_response(raw, arm, 3, 5.0, {"count": 7}))
            self.assertEqual(record, before)
            changed = json.loads(raw)
            changed["truncated"] = True
            with self.assertRaises(ValueError):
                response.score_completed_response(json.dumps(changed).encode(), arm, 3, 5.0, {"count": 7})


class VisionGreedyTests(unittest.TestCase):
    def setUp(self):
        self.vision = vision
        self.plan = self.vision.build_plan()
        self.fixture = parent_fixtures.PairedDecoderAdapterTests()
        self.fixture.setUp()
        self.metadata = self.fixture.metadata(template="authored vision template\r\n")

    def transaction(self, ordinal=0, marker="A" * 32, count=25, content=None):
        slot = self.plan["arm_slots"][ordinal]
        arm = slot["request"]
        rendered = "<user><__media_" + marker + "__>" + slot["fixture_id"] + "</user><assistant>"
        normalized = "<user>" + self.vision.MEDIA_MARKER + slot["fixture_id"] + "</user><assistant>"
        completion = json.loads(SharedCompletionTests().raw(count, slot["arm"]))
        if content is not None:
            completion["content"] = content
        settings = {key: arm["completion_settings"][key] for key in self.vision.adapter.ECHO_KEYS}
        settings.update({"speculative.types": "none," + arm["decoder_mode"], "backend_sampling": False})
        completion["generation_settings"] = settings
        return [
            {"path": "/props", "request": None, "response": json.dumps({
                "chat_template": "authored vision template", "total_slots": 1,
                "default_generation_settings": {"n_ctx": 2048, "params": {"speculative.types": "none"}},
                "modalities": {"vision": True, "video": False, "audio": False},
                "media_marker": self.vision.MEDIA_MARKER,
            }).encode()},
            {"path": "/apply-template", "request": copy.deepcopy(arm["template_request"]),
             "response": json.dumps({"prompt": rendered}).encode()},
            {"path": "/tokenize", "request": {"content": normalized, "add_special": True,
                                                "parse_special": True, "with_pieces": False},
             "response": b'{"tokens":[1,2,3]}'},
            {"path": "/chat/completions/input_tokens", "request": copy.deepcopy(arm["template_request"]),
             "response": json.dumps({"input_tokens": count, "object": "response.input_tokens"}).encode()},
            {"path": "/completion", "request": {**copy.deepcopy(arm["completion_settings"]),
                "prompt": {"prompt_string": normalized,
                           "multimodal_data": [slot["image_png_base64"]]}},
             "response": json.dumps(completion).encode()},
        ]

    def replay(self, transaction=None, ordinal=0, **kwargs):
        return self.vision.replay_saved_transaction(self.plan, ordinal, self.metadata,
            self.transaction(ordinal) if transaction is None else transaction, 5.0, **kwargs)

    def test_plan_keeps_all_images_pairs_order_and_held_flags(self):
        p = self.plan
        self.assertEqual((p["planned_pairs"], p["planned_arm_slots"]), (32, 64))
        self.assertEqual(len(p["frozen_vision_plan"]["images"]), 8)
        self.assertEqual(len(p["contrast_groups"]), 4)
        self.assertEqual(p["arm_slots"][0]["pair_id"], "greedy-vision:dflash2:table_a:0")
        self.assertEqual(p["arm_slots"][32]["pair_id"], "greedy-vision:dspark:table_a:0")
        self.assertEqual(p["arm_slots"][-1]["pair_id"], "greedy-vision:dspark:table_a:1")
        self.assertEqual(p["observations"], [])
        self.assertFalse(p["execution_enabled"])
        self.assertIsNone(p["received_activation"])
        self.assertEqual(p["admission"], "none")
        self.assertEqual(p["bounds"]["maximum_observed_rss_bytes"], 8589934592)
        self.assertEqual(p["bounds"]["minimum_observed_available_bytes"], 2147483648)
        for slot in p["arm_slots"]:
            text = json.dumps(slot["request"]["template_request"])
            self.assertNotIn('"expected"', text)
            self.assertIn("data:image/png;base64,", text)
            self.assertEqual(slot["request"]["completion_settings"]["temperature"], 0)
            self.assertIn("--no-mmproj-offload", slot["request"]["projector_args"])

    def test_source_bound_plan_rejects_changed_pixels_rights_and_settings(self):
        changes = (
            lambda p: p["arm_slots"][0].update(image_png_base64="changed"),
            lambda p: p["arm_slots"][0]["request"]["target"]["licence"].update(sha256="0" * 64),
            lambda p: p["arm_slots"][0]["request"]["completion_settings"].update(temperature=0.7),
            lambda p: p.update(execution_enabled=True),
            lambda p: p["arm_slots"].pop(),
        )
        for change in changes:
            p = copy.deepcopy(self.plan)
            change(p)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.vision.validate_plan(p)

    def test_full_context_and_raw_transcript_survive_marker_normalization(self):
        tx = self.transaction()
        tx[4]["response"] = b' \n' + tx[4]["response"] + b'\n'
        before = copy.deepcopy(tx)
        result = self.replay(tx)
        self.assertEqual(tx, before)
        self.assertEqual(result["record"]["raw_response"], tx[4]["response"])
        self.assertTrue(result["derived"]["correct"])
        self.assertEqual(result["witness"]["full_prompt_tokens"], 25)
        self.assertEqual(result["witness"]["text_only_prompt_tokens"], 3)
        self.assertIsNone(result["witness"]["image_tokens"])
        self.assertFalse(result["image_encoding_verified"])
        self.assertFalse(result["native_qualification"])
        prior = {key: result["witness"][key] for key in self.vision.PROMPT_WITNESS_KEYS}
        again = self.replay(self.transaction(1, "B" * 32), 1, prior_prompt=prior)
        self.assertEqual(again["witness"]["rendered_prompt_sha256"], result["witness"]["rendered_prompt_sha256"])
        self.assertNotEqual(again["witness"]["raw_rendered_prompt_sha256"], result["witness"]["raw_rendered_prompt_sha256"])

    def test_count_or_image_mismatch_rejects_without_rewriting(self):
        for change in (
            lambda t: t[3].update(response=b'{"object":"response.input_tokens","input_tokens":1921}'),
            lambda t: t[3].update(response=b'{"object":"response.input_tokens","input_tokens":true}'),
            lambda t: t[4]["request"]["prompt"].update(multimodal_data=[self.plan["arm_slots"][2]["image_png_base64"]]),
            lambda t: t[4].update(response=self.transaction(count=24)[4]["response"]),
            lambda t: t[1].update(response=b'{"prompt":"text without a media marker"}'),
        ):
            tx = self.transaction()
            change(tx)
            before = copy.deepcopy(tx)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.replay(tx)
            self.assertEqual(tx, before)

    def test_missing_or_reordered_step_cannot_become_completion(self):
        tx = self.transaction()
        for changed in (tx[:3] + tx[4:], tx[:2] + [tx[3], tx[2], tx[4]], tx + [tx[4]]):
            with self.subTest(size=len(changed)), self.assertRaises(ValueError):
                self.replay(changed)

    def test_collector_blocks_completion_when_full_multimodal_context_exceeds_limit(self):
        tx = self.transaction(count=1921)
        responses = iter(tx)
        journal = []
        def read(port, path, request, deadline):
            row = next(responses)
            self.assertEqual((path, request), (row["path"], row["request"]))
            return row["response"]
        import time
        with patch.object(self.vision.session, "_read_local", side_effect=read):
            with self.assertRaises(ValueError):
                self.vision.collect_transaction(self.plan, 0, self.metadata, port=9931,
                    deadline=time.monotonic() + 10, retained=journal)
        self.assertEqual([row["path"] for row in journal],
            ["/props", "/apply-template", "/tokenize", "/chat/completions/input_tokens"])

    def test_collector_keeps_rejected_completion_bytes(self):
        tx = self.transaction()
        tx[4]["response"] = b'{"malformed":true}'
        responses = iter(tx)
        journal = []
        def read(port, path, request, deadline):
            row = next(responses)
            self.assertEqual((path, request), (row["path"], row["request"]))
            return row["response"]
        import time
        with patch.object(self.vision.session, "_read_local", side_effect=read):
            with self.assertRaises(ValueError):
                self.vision.collect_transaction(self.plan, 0, self.metadata, port=9931,
                    deadline=time.monotonic() + 10, retained=journal)
        self.assertEqual(journal[-1]["response"], b'{"malformed":true}')

    def test_completion_boundary_runs_after_count_and_before_sole_request(self):
        import time
        tx = self.transaction()
        journal, boundaries = [], []
        def read(port, path, request, deadline):
            if path == "/completion":
                self.assertEqual(boundaries, [4])
            return tx[len(journal)]["response"]
        with patch.object(self.vision.session, "_read_local", side_effect=read):
            self.vision.collect_transaction(self.plan, 0, self.metadata, port=9931,
                deadline=time.monotonic() + 10, retained=journal,
                before_completion=lambda: boundaries.append(len(journal)))
        self.assertEqual(boundaries, [4])

    def test_summary_requires_full_denominator_and_both_images_correct_for_contrast(self):
        rows = [{"ordinal": n, "status": "not_attempted", "reason": "held",
                 "transaction": None, "whole_task_ms": None} for n in range(64)]
        for ordinal in range(4):
            rows[ordinal].update(status="completed", reason=None,
                                 transaction=self.transaction(ordinal), whole_task_ms=5.0)
        summary = self.vision.summarize_outcomes(self.plan, self.metadata, rows)
        self.assertEqual(summary["planned_pairs"], 32)
        self.assertEqual(summary["complete_pairs"], 2)
        self.assertEqual(summary["status_counts"]["not_attempted"], 60)
        self.assertEqual(summary["correct_arms"], 2)
        self.assertEqual(summary["contrast_groups_correct"], 0)
        self.assertEqual(summary["greedy_token_agreement_pairs"], 2)
        self.assertFalse(summary["native_qualification"])
        unknown = next(row for row in summary["contrast_groups"] if row["method"] == "dspark")
        self.assertIsNone(unknown["both_images_correct"])
        with self.assertRaises(ValueError):
            self.vision.summarize_outcomes(self.plan, self.metadata, rows[:-1])

    def test_missing_tokenizer_metadata_is_rejected_before_any_transport(self):
        import time
        with patch.object(self.vision.session, "_read_local", side_effect=AssertionError("no transport")):
            with self.assertRaises(ValueError):
                self.vision.collect_transaction(self.plan, 0, None, port=9931,
                    deadline=time.monotonic() + 10, retained=[])

    def test_real_owned_loopback_transaction_preserves_wire_bodies(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        import threading
        import time
        expected = self.transaction()
        requests = []
        class Handler(BaseHTTPRequestHandler):
            def handle_request(self):
                raw = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                requests.append((self.path, json.loads(raw) if raw else None))
                body = expected[len(requests) - 1]["response"]
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            do_GET = handle_request
            do_POST = handle_request
            def log_message(self, format, *args):
                pass
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            retained = []
            result = self.vision.collect_transaction(self.plan, 0, self.metadata,
                port=server.server_address[1], deadline=time.monotonic() + 10, retained=retained)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)
        self.assertEqual(requests, [(row["path"], row["request"]) for row in expected])
        self.assertEqual([row["response"] for row in retained], [row["response"] for row in expected])
        self.assertTrue(result["derived"]["correct"])
        self.assertFalse(result["execution_verified"])


if __name__ == "__main__":
    unittest.main()
