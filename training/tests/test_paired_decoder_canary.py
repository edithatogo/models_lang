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



class PairedDecoderLedgerTests(unittest.TestCase):
    """Fictional supervision and recovery; never start a model or a runtime."""
    def setUp(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from training.decision_models import paired_decoder_ledger as ledger
        self.ledger = ledger
        self.inputs = read_inputs()
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name) / "ledger"
        self.ledger.initialize(self.work, self.inputs)

    def completed(self):
        row = self.ledger.planned_arms(self.inputs)[0]
        return {"pair_id": row["pair_id"], "arm": row["arm"],
                "status": "completed", "reason": None,
                "rendered_prompt": "fictional prompt", "prompt_ids": [1, 2],
                "raw_response": json.dumps({
                    "content": '{"project":"Willow","due_date":"2027-02-03"}',
                    "tokens": [10, 20], "tokens_predicted": 2,
                    "tokens_evaluated": 2, "id_slot": 0, "stop": True,
                    "stop_type": "eos", "stopping_word": "", "truncated": False,
                    "timings": {"cache_n": 0, "prompt_ms": 1, "predicted_ms": 2},
                }).encode("utf-8"), "whole_task_ms": 5.0}

    def headers(self):
        from training.tests.test_paired_decoder_receipt import receipt
        plan = build_plan(self.inputs)
        headers = []
        for condition in plan["conditions"]:
            value = receipt()
            value.pop("schedule")
            value.pop("observations")
            value["task_id"] = plan["protocol_id"]
            value["target"].update(id=plan["target"]["id"],
                                   revision=plan["target"]["revision"],
                                   quantisation=plan["target"]["quantisation"])
            value["accelerated"].update(decoder=condition["method"],
                                         verifier=condition["verifier"])
            value["accelerated"]["drafter"].update(
                id=condition["drafter_id"], revision=condition["drafter_revision"],
                quantisation=condition["drafter_quantisation"],
                target_id=plan["target"]["id"], target_revision=plan["target"]["revision"])
            for key in ("protocol_sha256", "fixture_manifest_sha256", "evidence_manifest_sha256"):
                value["provenance"].pop(key)
            headers.append(value)
        return headers

    def test_initialized_ledger_contains_no_observed_arms(self):
        rows = self.ledger.recover(self.work, self.inputs)
        self.assertEqual(len(rows), 64)
        self.assertTrue(all(x["status"] == "not_attempted" for x in rows))
        with self.assertRaises(FileExistsError):
            self.ledger.initialize(self.work, self.inputs)

    def test_initialization_fsyncs_parent_directory_before_acknowledgement(self):
        import os
        from unittest.mock import patch
        parent = self.work.parent
        expected = parent.stat()
        real_fsync = os.fsync
        synced = []

        def observe(fd):
            actual = os.fstat(fd)
            real_fsync(fd)
            synced.append((actual.st_dev, actual.st_ino))

        with patch.object(self.ledger.os, "fsync", side_effect=observe):
            self.ledger.initialize(parent / "fresh-ledger", self.inputs)
        self.assertIn((expected.st_dev, expected.st_ino), synced)

    def test_interruption_preserves_completed_active_and_unstarted_slots(self):
        self.ledger.start_arm(self.work, self.inputs, 0)
        record = self.completed()
        self.ledger.finish_arm(self.work, self.inputs, 0, record)
        self.ledger.start_arm(self.work, self.inputs, 1)
        rows = self.ledger.recover(self.work, self.inputs)
        self.assertEqual(rows[0], record)
        self.assertEqual(rows[1]["status"], "unknown")
        self.assertTrue(all(x["status"] == "not_attempted" for x in rows[2:]))
        self.assertIsNone(rows[1]["raw_response"])
        with self.assertRaises(ValueError):
            self.ledger.start_arm(self.work, self.inputs, 2)

    def test_no_replay_overwrite_or_out_of_order_receipt(self):
        with self.assertRaises(ValueError):
            self.ledger.start_arm(self.work, self.inputs, 1)
        with self.assertRaises(ValueError):
            self.ledger.finish_arm(self.work, self.inputs, 0, self.completed())
        self.ledger.start_arm(self.work, self.inputs, 0)
        with self.assertRaises(ValueError):
            self.ledger.start_arm(self.work, self.inputs, 0)
        record = self.completed()
        wrong = {**record, "pair_id": "wrong"}
        with self.assertRaises(ValueError):
            self.ledger.finish_arm(self.work, self.inputs, 0, wrong)
        self.ledger.finish_arm(self.work, self.inputs, 0, record)
        with self.assertRaises(ValueError):
            self.ledger.finish_arm(self.work, self.inputs, 0, record)

    def test_fixture_binding_preserves_existing_receipt_and_raw_byte_identity(self):
        self.ledger.start_arm(self.work, self.inputs, 0)
        record = self.completed()
        self.ledger.finish_arm(self.work, self.inputs, 0, record)
        self.ledger.start_arm(self.work, self.inputs, 1)
        headers = self.headers()
        before = copy.deepcopy(headers)
        result = self.ledger.bind_fixture_receipts(self.work, self.inputs, headers)
        self.assertEqual(headers, before)
        self.assertEqual(len(result["receipts"]), 2)
        self.assertEqual(result["admission"], "none")
        from training.decision_models.paired_decoder_receipt import validate_and_summarize
        for receipt in result["receipts"]:
            checked = validate_and_summarize(receipt)
            self.assertEqual(checked["scheduled_pairs"], 16)
            self.assertEqual(receipt["evidence_kind"], "synthetic_contract_fixture")
            self.assertEqual(receipt["provenance"]["evidence_manifest_sha256"],
                             hashlib.sha256(canonical_input(result["evidence_manifest"])).hexdigest())
        first = result["receipts"][0]["observations"][0]
        self.assertEqual(first["baseline"]["status"], "completed")
        self.assertEqual(first["accelerated"]["status"], "unknown")
        witness = result["evidence_manifest"]["arms"][0]
        self.assertEqual(witness["raw_response_sha256"],
                         hashlib.sha256(record["raw_response"]).hexdigest())
        self.assertEqual(first["baseline"]["receipt_sha256"],
                         hashlib.sha256(canonical_input(witness)).hexdigest())

    def test_fixture_binding_rejects_observed_or_unmatched_identity(self):
        for change in ("observed", "target", "decoder", "runtime", "injected_outcomes"):
            headers = self.headers()
            if change == "observed":
                headers[0]["evidence_kind"] = "observed"
            elif change == "target":
                headers[0]["target"]["revision"] = "f" * 40
            elif change == "decoder":
                headers[1]["accelerated"]["decoder"] = "dflash2"
            elif change == "runtime":
                headers[1]["runtime"]["build_sha256"] = "f" * 64
            else:
                headers[0]["observations"] = []
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.ledger.bind_fixture_receipts(self.work, self.inputs, headers)

    def test_saved_response_corruption_is_not_silently_reclassified(self):
        self.ledger.start_arm(self.work, self.inputs, 0)
        self.ledger.finish_arm(self.work, self.inputs, 0, self.completed())
        result = self.work / "000.result.json"
        value = json.loads(result.read_bytes())
        value["raw_response_base64"] = "not base64!"
        result.write_text(json.dumps(value), encoding="utf-8")
        with self.assertRaises(ValueError):
            self.ledger.recover(self.work, self.inputs)



class PairedDecoderProcessSupervisorTests(unittest.TestCase):
    """Real inert Python children, fictional responses, no model or endpoint."""
    def setUp(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from training.decision_models import paired_decoder_ledger as ledger
        from training.decision_models import paired_decoder_supervisor as supervisor
        self.ledger = ledger
        self.supervisor = supervisor
        self.inputs = read_inputs()
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.work = self.root / "ledger"
        self.ledger.initialize(self.work, self.inputs)
        self.children = []

    def spawn(self, ready_delay=0, task_delay=0.15, exit_code=0):
        import subprocess
        import sys
        program = (
            "import pathlib,sys,time; "
            "time.sleep(float(sys.argv[2])); "
            "pathlib.Path(sys.argv[1]).write_text('ready'); "
            "time.sleep(float(sys.argv[3])); sys.exit(int(sys.argv[4]))"
        )
        child = subprocess.Popen(
            [sys.executable, "-I", "-c", program, str(self.root / "ready"),
             str(ready_delay), str(task_delay), str(exit_code)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, start_new_session=True,
        )
        self.children.append(child)
        def cleanup():
            if child.poll() is None:
                child.kill()
            child.wait(timeout=2)
        self.addCleanup(cleanup)
        return child

    def record(self):
        row = self.ledger.planned_arms(self.inputs)[0]
        return {"pair_id": row["pair_id"], "arm": row["arm"],
                "status": "completed", "reason": None,
                "rendered_prompt": "inert fixture", "prompt_ids": [1, 2],
                "raw_response": json.dumps({
                    "content": '{"project":"Willow","due_date":"2027-02-03"}',
                    "tokens": [10, 20], "tokens_predicted": 2,
                    "tokens_evaluated": 2, "id_slot": 0, "stop": True,
                    "stop_type": "eos", "stopping_word": "", "truncated": False,
                    "timings": {"cache_n": 0, "prompt_ms": 1, "predicted_ms": 2},
                }).encode("utf-8"), "whole_task_ms": 5.0}

    def run_fixture(self, *, spawn=None, ready_seconds=1.5, task_seconds=1.5,
                    sample=None, budget=8, read_record=None):
        import time
        gib = 1024 ** 3
        return self.supervisor.supervise_fixture_arm(
            self.work, self.inputs, 0,
            spawn=spawn or self.spawn,
            ready=lambda: (self.root / "ready").exists(),
            read_record=read_record or self.record,
            sample=sample or (lambda pid: (None if pid is None else 1024, 16 * gib)),
            budget_end=time.monotonic() + budget,
            limits=self.supervisor.Limits(ready_seconds, task_seconds, 1, 0.01, 0.02),
        )

    def test_real_child_completion_is_bound_to_ledger_only_after_cleanup(self):
        result = self.run_fixture()
        self.assertEqual(result["status"], "completed")
        self.assertTrue(result["cleanup_confirmed"])
        self.assertEqual(result["child_exit_code"], 0)
        self.assertEqual(self.children[0].poll(), 0)
        rows = self.ledger.recover(self.work, self.inputs)
        self.assertEqual(rows[0], self.record())
        self.assertTrue(all(row["status"] == "not_attempted" for row in rows[1:]))
        saved = json.loads((self.root / "ledger-000.supervision.json").read_bytes())
        self.assertEqual(saved, result)
        self.assertEqual(saved["admission"], "none")

    def test_readiness_and_task_deadlines_stop_owned_children(self):
        # Each case has its own ledger and owned child.
        for phase in ("ready", "task"):
            with self.subTest(phase=phase):
                if phase == "task":
                    self.work = self.root / "second-ledger"
                    self.ledger.initialize(self.work, self.inputs)
                    (self.root / "ready").unlink(missing_ok=True)
                result = self.run_fixture(
                    spawn=(lambda: self.spawn(5, 0.1)) if phase == "ready"
                          else (lambda: self.spawn(0, 5)),
                    ready_seconds=0.15 if phase == "ready" else 1.5,
                    task_seconds=0.15 if phase == "task" else 1.5)
                self.assertEqual(result["status"], "timed_out")
                self.assertEqual(result["reason"], phase + "_deadline_exhausted")
                self.assertTrue(result["cleanup_confirmed"])
                self.assertIsNotNone(self.children[-1].poll())
                rows = self.ledger.recover(self.work, self.inputs)
                self.assertEqual(rows[0]["status"], "timed_out")
                self.assertTrue(all(row["status"] == "not_attempted" for row in rows[1:]))

    def test_sampled_memory_stop_is_not_completion(self):
        gib = 1024 ** 3
        result = self.run_fixture(
            spawn=lambda: self.spawn(0, 5),
            sample=lambda pid: (None if pid is None else 9 * gib, 16 * gib))
        self.assertEqual(result["reason"], "observed_rss_limit_exceeded")
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["observed_peak_rss_bytes"], 9 * gib)
        self.assertTrue(result["cleanup_confirmed"])
        self.assertEqual(self.ledger.recover(self.work, self.inputs)[0]["status"], "failed")

    def test_preflight_refusal_never_starts_an_arm(self):
        for budget, sample in ((0.01, None), (8, lambda pid: (None, None))):
            with self.subTest(budget=budget):
                result = self.run_fixture(budget=budget, sample=sample)
                self.assertEqual(result["status"], "not_attempted")
                self.assertEqual(self.children, [])
                self.assertTrue(all(row["status"] == "not_attempted"
                                    for row in self.ledger.recover(self.work, self.inputs)))

    def test_oversized_terminal_response_cannot_publish_completion(self):
        record = self.record()
        raw = record["raw_response"]
        record["raw_response"] = raw + b" " * (self.ledger.MAX_RAW_BYTES + 1 - len(raw))
        result = self.run_fixture(read_record=lambda: record)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "terminal_fixture_evidence_invalid")
        self.assertEqual(result["omitted_raw_response_bytes"], len(record["raw_response"]))
        self.assertEqual(result["omitted_raw_response_sha256"],
                         hashlib.sha256(record["raw_response"]).hexdigest())
        rows = self.ledger.recover(self.work, self.inputs)
        self.assertEqual(rows[0]["status"], "failed")
        self.assertIsNone(rows[0]["raw_response"])
        saved = json.loads((self.root / "ledger-000.supervision.json").read_bytes())
        self.assertEqual(saved, result)
        self.assertTrue(all(x["status"] == "not_attempted" for x in rows[1:]))

    def test_nonzero_exit_retains_failure_and_halts_schedule(self):
        result = self.run_fixture(spawn=lambda: self.spawn(0, 0.15, 3))
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "worker_nonzero_exit")
        self.assertEqual(result["child_exit_code"], 3)
        self.assertTrue(result["cleanup_confirmed"])
        self.assertEqual(self.ledger.recover(self.work, self.inputs)[0]["status"], "failed")
        with self.assertRaises(ValueError):
            self.ledger.start_arm(self.work, self.inputs, 1)



class PairedDecoderAdapterTests(unittest.TestCase):
    """Pinned settings and saved/inert responses; no network or model execution."""
    def setUp(self):
        from training.decision_models import paired_decoder_llama_adapter as adapter
        self.adapter = adapter
        self.inputs = read_inputs()

    def metadata(self, changed=False, template="fictional chat template"):
        from types import SimpleNamespace
        fields = {
            "tokenizer.ggml.tokens": SimpleNamespace(
                parts=[memoryview(b"raw-key-type"), memoryview(b"changed" if changed else b"token-values")]),
            "tokenizer.chat_template": SimpleNamespace(
                parts=[memoryview(b"template-key-type"), memoryview(template.encode("utf-8"))],
                contents=lambda: template),
        }
        return self.adapter.tokenizer_witness(fields)

    def transaction(self, ordinal=0):
        import json
        plan = self.adapter.arm_plan(self.inputs, ordinal)
        prompt = "fictional rendered user message"
        tokens = [1, 2, 3]
        settings = {k: plan["completion_settings"][k] for k in
                    ("seed", "temperature", "dynatemp_range", "samplers", "n_probs",
                     "mirostat", "repeat_penalty", "presence_penalty", "frequency_penalty",
                     "dry_multiplier", "n_predict", "ignore_eos", "stop", "stream",
                     "logit_bias", "grammar", "lora")}
        settings["backend_sampling"] = False
        settings["speculative.types"] = "none," + plan["decoder_mode"]
        timings = {"cache_n": 0, "prompt_ms": 1, "predicted_ms": 2}
        if plan["arm"] == "accelerated":
            timings.update(draft_n=4, draft_n_accepted=2)
        response = {
            "content": '{"project":"Willow","due_date":"2027-02-03"}',
            "tokens": [10, 20, 30], "tokens_predicted": 3,
            "tokens_evaluated": 3, "id_slot": 0, "stop": True, "stop_type": "eos",
            "stopping_word": "", "truncated": False, "timings": timings,
            "generation_settings": settings,
        }
        return [
            {"path": "/props", "request": None, "response": json.dumps({
                "chat_template": "fictional chat template",
                "default_generation_settings": {"n_ctx": 2048},
            }).encode()},
            {"path": "/apply-template", "request": plan["template_request"],
             "response": json.dumps({"prompt": prompt}).encode()},
            {"path": "/tokenize", "request": {"content": prompt, "add_special": True,
                                             "parse_special": True, "with_pieces": False},
             "response": json.dumps({"tokens": tokens}).encode()},
            {"path": "/completion", "request": {**plan["completion_settings"], "prompt": tokens},
             "response": json.dumps(response).encode()},
        ]

    def test_frozen_baseline_and_drafter_arguments_and_asset_identities(self):
        arms = [self.adapter.arm_plan(self.inputs, i) for i in range(64)]
        for arm in arms:
            self.assertFalse(arm["execution_enabled"])
            self.assertEqual(arm["admission"], "none")
            self.assertEqual(arm["runtime_revision"], "08c00f2becc85024ef5cb4d705e402bf9a65b0a0")
            self.assertIn("--offline", arm["common_args"])
            self.assertIn("--no-warmup", arm["common_args"])
            self.assertEqual(arm["completion_settings"]["n_predict"], 128)
            self.assertEqual(arm["completion_settings"]["temperature"], 0)
            self.assertNotIn("expected", arm["template_request"])
            self.assertEqual(arm["target"]["path"], "LFM3-1.7B-QAD-Q4_0.gguf")
            if arm["arm"] == "baseline":
                self.assertIsNone(arm["drafter"])
                self.assertEqual(arm["decoder_mode"], "none")
            else:
                self.assertEqual(arm["decoder_mode"], "draft-" + arm["method"])
                self.assertEqual(arm["draft_args"][arm["draft_args"].index("--spec-draft-n-max") + 1],
                                 "15" if arm["method"] == "dflash2" else "9")
        self.assertEqual(sum(x["arm"] == "accelerated" for x in arms), 32)

    def test_streamed_file_hash_witness_rejects_wrong_bytes(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture"
            path.write_bytes(b"fictional")
            expected = hashlib.sha256(b"fictional").hexdigest()
            row = self.adapter.verify_file(path, 9, expected)
            self.assertEqual(row["sha256"], expected)
            self.assertEqual(row["size_bytes"], 9)
            with self.assertRaises(ValueError):
                self.adapter.verify_file(path, 10, expected)
            with self.assertRaises(ValueError):
                self.adapter.verify_file(path, 9, "0" * 64)

    def test_tokenizer_raw_metadata_witness_and_template_identity(self):
        a, b = self.metadata(), self.metadata(True)
        self.assertNotEqual(a["tokenizer_sha256"], b["tokenizer_sha256"])
        self.assertEqual(a["chat_template_sha256"], b["chat_template_sha256"])
        self.assertEqual(a["chat_template_sha256"],
                         hashlib.sha256(b"fictional chat template").hexdigest())
        self.assertEqual([x["key"] for x in a["fields"]],
                         ["tokenizer.chat_template", "tokenizer.ggml.tokens"])
        self.assertEqual(self.adapter.tokenizer_witness({}), None)

    def test_saved_transaction_reuses_raw_tokens_and_binds_existing_record(self):
        dspark = next(i for i in range(64) if self.adapter.arm_plan(self.inputs, i)["decoder_mode"] == "draft-dspark")
        for i in (0, 1, dspark):
            tx = self.transaction(i)
            result = self.adapter.replay_fixture_arm(
                self.inputs, i, self.metadata(), tx, 5.0)
            self.assertEqual(result["admission"], "none")
            self.assertFalse(result["native_qualification"])
            self.assertEqual(result["record"]["raw_response"], tx[-1]["response"])
            self.assertEqual(result["record"]["prompt_ids"], [1, 2, 3])
            self.assertEqual(result["witness"]["steps"][-1]["response_sha256"],
                             hashlib.sha256(tx[-1]["response"]).hexdigest())
            self.assertEqual(result["witness"]["tokenizer_sha256"],
                             self.metadata()["tokenizer_sha256"])

    def test_saved_native_baseline_settings_match_without_admitting_an_outcome(self):
        import base64
        from pathlib import Path
        root = Path(__file__).resolve().parents[2]
        path = root / ("conductor/tracks/qualification-system_20261229/evidence/"
                       "native-greedy-20261229/run-52481704035/arms/000/step-003.json")
        step_raw = path.read_bytes()
        self.assertEqual(hashlib.sha256(step_raw).hexdigest(),
                         "9bff691508dc48420980e7213938d32c201acd9b5df81aadb5c831ef6cca12ba")
        step = json.loads(step_raw)
        raw = base64.b64decode(step["raw_response_base64"], validate=True)
        digest = "9723fed3b6a577bff0647b7e2bde2e2ce5b0fa77e7218e718f353bba1ddb528e"
        self.assertEqual(step["path"], "/completion")
        self.assertEqual(step["response_sha256"], digest)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
        self.assertEqual(len(raw), step["response_bytes"])
        response = json.loads(raw)
        settings = response["generation_settings"]
        before = copy.deepcopy(settings)
        self.assertEqual(settings["speculative.types"], "none,none")
        self.assertEqual(response["tokens_predicted"], 24)
        # Check only the saved settings: no invented timing or completed-arm receipt.
        self.assertIsNone(self.adapter.validate_generation_settings(
            settings, self.adapter.arm_plan(self.inputs, 0)))
        self.assertEqual(settings, before)

    def test_exact_source_settings_echo_for_each_configured_mode(self):
        expected = {"none": "none,none", "draft-dflash2": "none,draft-dflash2",
                    "draft-dspark": "none,draft-dspark"}
        for mode, echo in expected.items():
            ordinal = next(i for i in range(64)
                           if self.adapter.arm_plan(self.inputs, i)["decoder_mode"] == mode)
            plan = self.adapter.arm_plan(self.inputs, ordinal)
            settings = json.loads(self.transaction(ordinal)[-1]["response"])["generation_settings"]
            with self.subTest(mode=mode):
                self.assertEqual(settings["speculative.types"], echo)
                self.assertIsNone(self.adapter.validate_generation_settings(settings, plan))
                self.assertFalse(plan["execution_enabled"])
                self.assertEqual(plan["admission"], "none")

    def test_settings_echo_rejects_missing_wrong_reordered_or_extra_modes(self):
        for mode in ("none", "draft-dflash2", "draft-dspark"):
            ordinal = next(i for i in range(64)
                           if self.adapter.arm_plan(self.inputs, i)["decoder_mode"] == mode)
            plan = self.adapter.arm_plan(self.inputs, ordinal)
            settings = json.loads(self.transaction(ordinal)[-1]["response"])["generation_settings"]
            wrong_mode = "draft-dspark" if mode == "draft-dflash2" else "draft-dflash2"
            invalid = [None, mode, "none," + wrong_mode, "none," + mode + ",none",
                       "none, " + mode, ["none", mode]]
            if mode != "none":
                invalid.append(mode + ",none")
            for echo in invalid:
                changed = copy.deepcopy(settings)
                if echo is None:
                    changed.pop("speculative.types")
                else:
                    changed["speculative.types"] = echo
                with self.subTest(mode=mode, echo=echo), self.assertRaisesRegex(ValueError, "echoed generation settings"):
                    self.adapter.validate_generation_settings(changed, plan)

    def test_replay_rejects_changed_settings_requests_template_or_tokens(self):
        for changed in ("context", "template", "mode", "temperature", "samplers",
                        "request", "ids", "path", "missing_settings", "extra_step"):
            tx = self.transaction(1)
            if changed in ("context", "template"):
                response = json.loads(tx[0]["response"])
                if changed == "context":
                    response["default_generation_settings"]["n_ctx"] = 4096
                else:
                    response["chat_template"] = "changed"
                tx[0]["response"] = json.dumps(response).encode()
            elif changed in ("mode", "temperature", "samplers", "missing_settings"):
                response = json.loads(tx[3]["response"])
                settings = response["generation_settings"]
                if changed == "mode":
                    settings["speculative.types"] = "none"
                elif changed == "temperature":
                    settings["temperature"] = 0.7
                elif changed == "samplers":
                    settings["samplers"] = ["top_k", "temperature"]
                else:
                    settings.pop("seed")
                tx[3]["response"] = json.dumps(response).encode()
            elif changed == "request":
                tx[3]["request"]["cache_prompt"] = True
            elif changed == "ids":
                tx[3]["request"]["prompt"] = [9]
            elif changed == "path":
                tx[1]["path"] = "/completion"
            else:
                tx.append(tx[-1])
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                self.adapter.replay_fixture_arm(self.inputs, 1, self.metadata(), tx, 5.0)



class PairedDecoderIntegratedFixtureTests(unittest.TestCase):
    """Run the composed held adapter/supervisor/receipt path on inert children."""
    def setUp(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from training.decision_models import paired_decoder_ledger as ledger
        from training.decision_models import paired_decoder_fixture_integration as integration
        self.ledger, self.integration = ledger, integration
        self.inputs = read_inputs()
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.work = self.root / "ledger"
        ledger.initialize(self.work, self.inputs)
        self.fixture = PairedDecoderAdapterTests()
        self.fixture.setUp()
        self.children = []

    def run_arm(self, ordinal, sample=None):
        import base64
        import subprocess
        import sys
        import time
        from training.decision_models import paired_decoder_supervisor as supervisor
        tx = self.fixture.transaction(ordinal)
        encoded = [{**x, "response": base64.b64encode(x["response"]).decode("ascii")}
                   for x in tx]
        source = self.root / f"{ordinal}.input.json"
        target = self.root / f"{ordinal}.output.json"
        ready = self.root / f"{ordinal}.ready"
        source.write_bytes(canonical_input(encoded))
        def spawn():
            # This child only copies a fictional transcript, never opens a
            # server or calls a model. Keep it alive long enough to sample RSS.
            program = ("import pathlib,sys,time; "
                       "pathlib.Path(sys.argv[1]).write_text('ready'); "
                       "time.sleep(0.40); "
                       "pathlib.Path(sys.argv[3]).write_bytes(pathlib.Path(sys.argv[2]).read_bytes())")
            p = subprocess.Popen(
                [sys.executable, "-I", "-c", program, str(ready), str(source), str(target)],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, start_new_session=True)
            self.children.append(p)
            def cleanup():
                if p.poll() is None:
                    p.kill()
                p.wait(timeout=2)
            self.addCleanup(cleanup)
            return p
        def read_transaction():
            saved = json.loads(target.read_bytes())
            return [{**x, "response": base64.b64decode(x["response"], validate=True)}
                    for x in saved], 5.0  # explicitly fictional task duration
        kw = {} if sample is None else {"sample": sample}
        return self.integration.supervise_transaction_fixture(
            self.work, self.inputs, ordinal, self.fixture.metadata(),
            spawn=spawn, ready=ready.exists, read_transaction=read_transaction,
            budget_end=time.monotonic() + 10,
            limits=supervisor.Limits(2, 3, 1, 0.01, 0.05), **kw)

    def test_integrated_pair_real_linux_resource_observation(self):
        import sys
        from pathlib import Path
        from unittest.mock import patch
        from training.decision_models import paired_decoder_supervisor as supervisor
        from training.decision_models.paired_decoder_receipt import validate_and_summarize
        # Reuse the existing measured Linux sampler, not injected memory.
        # The existing offline step does not install the local typed package.
        src = str(Path(__file__).resolve().parents[2] / "src")
        with patch.object(sys, "path", [src, *sys.path]):
            _, available = supervisor.sample_resources(None)
            first = self.run_arm(0)
            if first["status"] == "not_attempted":
                self.assertEqual(first["reason"], "preflight_memory_unavailable_or_insufficient")
                self.assertEqual(self.children, [])
                print(json.dumps({"evidence_kind": "integrated_fixture_resource_preflight",
                                  "available_bytes": available, "status": "deferred",
                                  "native_qualification": False}), flush=True)
                return
            self.assertEqual(first["status"], "completed")
            self.assertGreater(first["observed_peak_rss_bytes"], 0)
            self.assertTrue(first["cleanup_confirmed"])
            second = self.run_arm(1)
        self.assertEqual(second["status"], "completed")
        self.assertGreater(second["observed_peak_rss_bytes"], 0)
        self.assertTrue(second["cleanup_confirmed"])
        bundle = self.integration.bind_integrated_fixture_receipts(
            self.work, self.inputs, PairedDecoderLedgerTests.headers(self))
        self.assertEqual(bundle["admission"], "none")
        manifest = bundle["evidence_manifest"]
        self.assertEqual(len(manifest["integrated_fixture_evidence"]), 2)
        self.assertEqual(len(manifest["arms"]), 64)
        receipt = bundle["receipts"][0]
        checked = validate_and_summarize(receipt)
        self.assertEqual(checked["scheduled_pairs"], 16)
        self.assertEqual(checked["complete_pairs"], 1)
        self.assertEqual(checked["greedy_agreement"]["matching_pairs"], 1)
        self.assertEqual(receipt["evidence_kind"], "synthetic_contract_fixture")
        self.assertEqual(receipt["provenance"]["evidence_manifest_sha256"],
                         hashlib.sha256(canonical_input(manifest)).hexdigest())
        print(json.dumps({"evidence_kind": "integrated_inert_fixture_resource_observation",
                          "planned_arms": 64, "completed_fixture_arms": 2,
                          "observed_rss_bytes": [first["observed_peak_rss_bytes"],
                                                 second["observed_peak_rss_bytes"]],
                          "minimum_available_bytes": [first["minimum_observed_available_bytes"],
                                                      second["minimum_observed_available_bytes"]],
                          "cleanup_confirmed": True, "native_qualification": False,
                          "evidence_manifest_sha256": receipt["provenance"]["evidence_manifest_sha256"]}),
              flush=True)

    def test_integrated_binding_requires_saved_transaction_and_cleanup(self):
        gib = 1024 ** 3
        result = self.run_arm(0, sample=lambda pid: (None if pid is None else 1024, 16 * gib))
        self.assertEqual(result["status"], "completed")
        headers = PairedDecoderLedgerTests.headers(self)
        result = self.integration.bind_integrated_fixture_receipts(self.work, self.inputs, headers)
        self.assertEqual(len(result["evidence_manifest"]["integrated_fixture_evidence"]), 1)
        path = self.root / "ledger-000.transaction.json"
        saved = json.loads(path.read_bytes())
        saved["witness"]["prompt_ids_sha256"] = "0" * 64
        path.write_bytes(canonical_input(saved))
        with self.assertRaises(ValueError):
            self.integration.bind_integrated_fixture_receipts(self.work, self.inputs, headers)



class PairedDecoderLocalSessionTests(unittest.TestCase):
    """Ordinary loopback transport against our own inert HTTP fixture."""
    def setUp(self):
        from training.decision_models import paired_decoder_llama_session as session
        self.session = session
        self.fixture = PairedDecoderAdapterTests()
        self.fixture.setUp()
        self.inputs = self.fixture.inputs

    def test_prepare_launch_rechecks_local_paths_and_remains_held(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        adapter = self.fixture.adapter
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            runtime = root / "runtime"
            assets = root / "assets"
            home = root / "home"
            for directory in (runtime, assets, home):
                directory.mkdir()
            binary = runtime / "llama-server"
            binary.write_bytes(b"fictional executable")
            binary.chmod(0o700)
            expected_assets = {}
            for key, value in adapter.ASSETS.items():
                payload = ("fixture-" + key).encode()
                (assets / value[2]).write_bytes(payload)
                expected_assets[key] = (*value[:3], len(payload), hashlib.sha256(payload).hexdigest())
            with patch.object(adapter, "ASSETS", expected_assets), patch.object(
                    adapter, "BINARY_SHA256", hashlib.sha256(binary.read_bytes()).hexdigest()):
                baseline = self.session.prepare_launch(self.inputs, 0, runtime, assets, home)
                draft = self.session.prepare_launch(self.inputs, 1, runtime, assets, home)
                self.assertFalse(baseline["execution_enabled"])
                self.assertEqual(baseline["admission"], "none")
                self.assertEqual(baseline["argv"][0], str(binary))
                self.assertNotIn("--model-draft", baseline["argv"])
                self.assertIn("--model-draft", draft["argv"])
                self.assertEqual(draft["argv"][draft["argv"].index("--model-draft") + 1],
                                 str(assets / expected_assets["dflash2"][2]))
                self.assertEqual(draft["environment"]["LD_LIBRARY_PATH"], str(runtime))
                self.assertEqual(set(draft["environment"]), {"PATH", "HOME", "LD_LIBRARY_PATH"})
                (assets / expected_assets["dflash2"][2]).write_bytes(b"changed bytes")
                with self.assertRaises(ValueError):
                    self.session.prepare_launch(self.inputs, 1, runtime, assets, home)

    def serve(self, tx, *, redirect=False, oversize=False):
        from http.server import BaseHTTPRequestHandler, HTTPServer
        import threading
        calls = []
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass
            def handle_step(self):
                length = int(self.headers.get("Content-Length", "0"))
                request = json.loads(self.rfile.read(length)) if length else None
                index = len(calls)
                calls.append((self.path, request))
                if index >= len(tx):
                    self.send_error(400)
                    return
                if redirect and index == 0:
                    self.send_response(302)
                    self.send_header("Location", "/unexpected")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                raw = tx[index]["response"]
                if oversize and index == 0:
                    raw += b" " * (1024 * 1024 + 1)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                try:
                    self.wfile.write(raw)
                except (BrokenPipeError, ConnectionResetError):
                    pass
            do_GET = handle_step
            do_POST = handle_step
        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01},
                                  daemon=True)
        thread.start()
        def cleanup():
            server.shutdown()
            thread.join(timeout=2)
            server.server_close()
        self.addCleanup(cleanup)
        return server.server_port, calls

    def test_real_loopback_sequence_replays_exact_saved_transaction(self):
        import time
        tx = self.fixture.transaction(1)
        port, calls = self.serve(tx)
        retained = []
        result = self.session.collect_transaction(
            self.inputs, 1, self.fixture.metadata(), port=port,
            deadline=time.monotonic() + 5, retained=retained)
        self.assertEqual(calls, [(x["path"], x["request"]) for x in tx])
        self.assertEqual(retained, tx)
        self.assertEqual(result["record"]["raw_response"], tx[-1]["response"])
        self.assertGreater(result["record"]["whole_task_ms"], 0)
        self.assertEqual(result["admission"], "none")
        self.assertFalse(result["native_qualification"])
        self.assertEqual(result["evidence_kind"], "synthetic_contract_fixture")

    def test_projected_template_identity_survives_transport_and_offline_replay(self):
        import time
        tx = self.fixture.transaction(0)
        metadata = self.fixture.metadata(template="fictional chat template\n")
        port, calls = self.serve(tx)
        retained = []
        result = self.session.collect_transaction(
            self.inputs, 0, metadata, port=port,
            deadline=time.monotonic() + 5, retained=retained)
        self.assertEqual(calls, [(x["path"], x["request"]) for x in tx])
        self.assertEqual(retained, tx)
        self.assertEqual(result["witness"]["chat_template_sha256"],
                         hashlib.sha256(b"fictional chat template\n").hexdigest())
        self.assertEqual(result["witness"]["runtime_chat_template"], metadata["runtime_chat_template"])
        self.assertEqual(result["witness"]["runtime_chat_template"]["effective_sha256"],
                         hashlib.sha256(b"fictional chat template").hexdigest())
        self.assertFalse(result["native_qualification"])
        self.assertEqual(result["evidence_kind"], "synthetic_contract_fixture")

    def test_bad_props_or_prompt_witness_stops_before_completion(self):
        import time
        for reason in ("props", "prompt"):
            with self.subTest(reason=reason):
                tx = self.fixture.transaction(1)
                prior = None
                if reason == "props":
                    props = json.loads(tx[0]["response"])
                    props["chat_template"] = "changed"
                    tx[0]["response"] = json.dumps(props).encode()
                else:
                    prior = {"rendered_prompt_sha256": "0" * 64, "prompt_ids_sha256": "1" * 64}
                port, calls = self.serve(tx)
                retained = []
                with self.assertRaises(ValueError):
                    self.session.collect_transaction(
                        self.inputs, 1, self.fixture.metadata(), port=port,
                        deadline=time.monotonic() + 5, retained=retained,
                        prior_prompt=prior)
                self.assertEqual(len(calls), 1 if reason == "props" else 3)
                self.assertEqual(len(retained), len(calls))
                self.assertNotIn("/completion", [path for path, _ in calls])

    def test_received_body_is_retained_when_deadline_expires_after_read(self):
        from unittest.mock import patch
        import time
        tx = self.fixture.transaction(0)
        port, calls = self.serve(tx)
        retained = []
        # Actual HTTP response arrives before the test advances the clock.
        # Force the expiration at the first post-read check deterministically.
        real_read = self.session.http.client.HTTPResponse.read
        clock = [time.monotonic()]
        deadline = clock[0] + 5

        def read_then_expire(response, *args, **kwargs):
            raw = real_read(response, *args, **kwargs)
            clock[0] = deadline + 0.01
            return raw

        with patch.object(self.session.time, "monotonic", side_effect=lambda: clock[0]), patch.object(
                self.session.http.client.HTTPResponse, "read", read_then_expire):
            with self.assertRaises(TimeoutError):
                self.session.collect_transaction(self.inputs, 0, self.fixture.metadata(),
                                                 port=port, deadline=deadline, retained=retained)
        self.assertEqual(calls, [("/props", None)])
        self.assertEqual(retained, tx[:1])

    def test_no_redirect_oversize_or_expired_budget_dispatch(self):
        import time
        tx = self.fixture.transaction(0)
        for mode in ("redirect", "oversize", "expired"):
            with self.subTest(mode=mode):
                port, calls = self.serve(tx, redirect=mode == "redirect", oversize=mode == "oversize")
                with self.assertRaises((ValueError, TimeoutError)):
                    self.session.collect_transaction(
                        self.inputs, 0, self.fixture.metadata(), port=port,
                        deadline=time.monotonic() + (0 if mode == "expired" else 5),
                        retained=[])
                self.assertEqual(len(calls), 0 if mode == "expired" else 1)



class PairedDecoderLoadOnlyTests(unittest.TestCase):
    """An owned inert server; never a native model or completion request."""
    def setUp(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from training.decision_models import paired_decoder_load_only as load
        self.load = load
        self.fixture = PairedDecoderAdapterTests()
        self.fixture.setUp()
        self.inputs = self.fixture.inputs
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.children = []

    def spawn_server(self, *, bad_template=False, start_delay=0):
        import socket
        import subprocess
        import sys
        # Reserve an ephemeral fixture port, then release it for the owned
        # child. The controller checks the actual listening socket owner.
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        calls = self.root / "calls.jsonl"
        program = r'''
import json, sys, time
from http.server import BaseHTTPRequestHandler, HTTPServer
port, log, template, delay = sys.argv[1:]
time.sleep(float(delay))
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def step(self):
        n = int(self.headers.get("Content-Length", "0"))
        req = json.loads(self.rfile.read(n)) if n else None
        with open(log, "a") as f:
            f.write(json.dumps([self.path, req]) + "\n")
        if self.path == "/health":
            value = {"status":"ok"}
        elif self.path == "/props":
            value = {"chat_template":template,"total_slots":1,
                     "default_generation_settings":{"n_ctx":2048}}
        elif self.path == "/apply-template":
            value = {"prompt":req["messages"][0]["content"]}
        elif self.path == "/tokenize":
            value = {"tokens":[1,2,3]}
        else:
            self.send_error(400)
            return
        body=json.dumps(value).encode()
        self.send_response(200)
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    do_GET=step
    do_POST=step
HTTPServer(("127.0.0.1",int(port)),Handler).serve_forever()
'''
        def spawn():
            child = subprocess.Popen(
                [sys.executable, "-I", "-c", program, str(port), str(calls),
                 "changed" if bad_template else "fictional chat template",
                 str(start_delay)],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, start_new_session=True)
            self.children.append(child)
            def cleanup():
                if child.poll() is None:
                    child.kill()
                child.wait(timeout=2)
            self.addCleanup(cleanup)
            return child
        return port, calls, spawn

    def observe(self, **options):
        import time
        from training.decision_models.paired_decoder_supervisor import Limits
        gib = 1024 ** 3
        port, calls, spawn = self.spawn_server(
            bad_template=options.pop("bad_template", False),
            start_delay=options.pop("start_delay", 0))
        result = self.load.observe_load_fixture(
            self.inputs, self.fixture.metadata(), self.root / "observation",
            spawn=spawn, port=port, budget_end=time.monotonic() + 12,
            sample=options.pop("sample", lambda pid: (None if pid is None else 4096, 16*gib)),
            limits=Limits(options.pop("ready_seconds", 3), 4, 1, 0.01, 0.05),
            **options)
        return result, calls

    def test_load_conditions_are_exact_and_native_entrypoint_is_held(self):
        from unittest.mock import patch
        ordinals = self.load.load_ordinals(self.inputs)
        self.assertEqual(list(ordinals), ["standard", "dflash2", "dspark"])
        for method, ordinal in ordinals.items():
            plan = self.fixture.adapter.arm_plan(self.inputs, ordinal)
            self.assertEqual(plan["decoder_mode"], "none" if method == "standard" else "draft-" + method)
        with patch.object(self.load, "NATIVE_LOAD_ONLY_ENABLED", False), \
                self.assertRaisesRegex(ValueError, "held"):
            self.load.run_native_load_only(self.inputs, "standard", self.root, self.root,
                                           self.root, self.root / "native", self.fixture.metadata(),
                                           event={}, environment={}, budget_end=0)
        self.assertFalse((self.root / "native").exists())

    def test_owned_load_only_collects_eight_prompt_witnesses_without_completion(self):
        report, calls = self.observe()
        self.assertEqual(report["status"], "completed")
        self.assertTrue(report["cleanup_confirmed"])
        self.assertTrue(report["ready_observed"])
        self.assertEqual(report["inference_attempts"], 0)
        self.assertFalse(report["native_qualification"])
        self.assertEqual(len(report["prompt_witnesses"]), 8)
        self.assertTrue(report["mapped_libraries"])
        self.assertGreater(report["observed_peak_rss_bytes"], 0)
        self.assertEqual(self.children[0].poll() is not None, True)
        paths = [json.loads(x)[0] for x in calls.read_text().splitlines()]
        self.assertEqual(paths.count("/apply-template"), 8)
        self.assertEqual(paths.count("/tokenize"), 8)
        self.assertEqual(paths.count("/props"), 1)
        self.assertNotIn("/completion", paths)
        saved = json.loads((self.root / "observation" / "result.json").read_bytes())
        self.assertEqual(saved, report)

    def test_transient_health_timeout_retries_within_readiness_budget(self):
        from unittest.mock import patch
        real_read = self.load.session._read_local
        health_attempts = []

        def read(port, path, request, deadline):
            if path == "/health":
                health_attempts.append(deadline)
                if len(health_attempts) == 1:
                    raise TimeoutError("inert fixture request timed out")
            return real_read(port, path, request, deadline)

        with patch.object(self.load.session, "_read_local", side_effect=read):
            report, calls = self.observe()
        self.assertEqual(len(health_attempts), 2)
        self.assertEqual(report["status"], "completed")
        self.assertTrue(report["cleanup_confirmed"])
        self.assertEqual(len(report["prompt_witnesses"]), 8)
        self.assertEqual(report["inference_attempts"], 0)
        self.assertNotIn("/completion", [json.loads(x)[0] for x in calls.read_text().splitlines()])

    def test_repeated_health_timeouts_preserve_original_readiness_deadline(self):
        from unittest.mock import patch
        health_deadlines = []

        def timeout(port, path, request, deadline):
            self.assertEqual(path, "/health")
            health_deadlines.append(deadline)
            raise TimeoutError("inert fixture request timed out")

        with patch.object(self.load.session, "_read_local", side_effect=timeout):
            report, _ = self.observe(ready_seconds=0.5)
        self.assertGreater(len(health_deadlines), 1)
        self.assertEqual(len(set(health_deadlines)), 1)
        self.assertEqual(report["status"], "timed_out")
        self.assertEqual(report["reason"], "ready_deadline_exhausted")
        self.assertFalse(report["ready_observed"])
        self.assertTrue(report["cleanup_confirmed"])
        saved = json.loads((self.root / "observation" / "result.json").read_bytes())
        self.assertEqual(saved, report)

    def test_http_protocol_failure_publishes_terminal_cleanup_receipt(self):
        from http.client import IncompleteRead
        from unittest.mock import patch
        real_read = self.load.session._read_local

        def read(port, path, request, deadline):
            if path == "/props":
                raise IncompleteRead(b"inert partial response", 30)
            return real_read(port, path, request, deadline)

        with patch.object(self.load.session, "_read_local", side_effect=read):
            report, calls = self.observe()
        self.assertEqual(report["status"], "failed")
        self.assertTrue(report["reason"].startswith("IncompleteRead:"))
        self.assertTrue(report["cleanup_confirmed"])
        self.assertTrue(report["ready_observed"])
        self.assertEqual(report["inference_attempts"], 0)
        self.assertEqual(report["prompt_witnesses"], {})
        self.assertNotIn("/completion", [json.loads(x)[0] for x in calls.read_text().splitlines()])
        saved = json.loads((self.root / "observation" / "result.json").read_bytes())
        self.assertEqual(saved, report)

    def test_deleted_shared_library_mapping_is_not_omitted(self):
        import os
        from unittest.mock import patch
        retained = self.root / "retained.so"
        retained.write_bytes(b"inert library inventory fixture")
        stat = retained.stat()
        device = f"{os.major(stat.st_dev):x}:{os.minor(stat.st_dev):x}"
        for name in ("removed.so", "removed.so.1"):
            with self.subTest(name=name):
                maps = (
                    f"1000-2000 r--p 0000 {device} {stat.st_ino} {retained}\n"
                    f"3000-4000 r--p 0000 {device} 1 {self.root / name} (deleted)\n"
                )
                with patch.object(self.load.Path, "read_text", return_value=maps):
                    with self.assertRaisesRegex(ValueError, "mapped library has been deleted"):
                        self.load.mapped_libraries(12345)

    def test_template_difference_stops_before_render_or_inference(self):
        report, calls = self.observe(bad_template=True)
        self.assertEqual(report["status"], "failed")
        self.assertTrue(report["cleanup_confirmed"])
        self.assertEqual(report["inference_attempts"], 0)
        paths = [json.loads(x)[0] for x in calls.read_text().splitlines()]
        self.assertNotIn("/apply-template", paths)
        self.assertNotIn("/completion", paths)
        self.assertEqual(len(report["prompt_witnesses"]), 0)

    def test_deadline_and_memory_refusal_retain_actual_disposition(self):
        report, calls = self.observe(start_delay=5, ready_seconds=0.2)
        self.assertEqual(report["status"], "timed_out")
        self.assertTrue(report["cleanup_confirmed"])
        self.assertFalse(calls.exists())
        self.assertEqual(report["inference_attempts"], 0)

    def test_preflight_refusal_does_not_start_a_child(self):
        report, calls = self.observe(sample=lambda pid: (None, None))
        self.assertEqual(report["status"], "not_attempted")
        self.assertEqual(self.children, [])
        self.assertFalse(calls.exists())
        self.assertEqual(report["inference_attempts"], 0)


if __name__ == "__main__":
    unittest.main()
