"""Behavioral checks for the portable native request/response boundary."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from models_lang_decisions.contract import (
    ContractError, decode_object, digest_request, normalize_response,
    request_bytes, validate_bundle, validate_request, validate_run,
)
from models_lang_decisions.runner import (
    _NoRedirect, local_transport, main, run_bundle, validate_admission,
)

MODEL = "baselabs/elephant-1"
REVISION = "2e80345f1e41b2c1eaff8ae2538c0ac657210c44"


def request():
    return {
        "model": MODEL, "state": "Synthetic support ticket: duplicate invoice.",
        "questions": {
            "route": {"type": "choice", "instructions": "Select a queue.", "criteria": {
                "billing": "Payment or invoice", "technical": "Product fault", "abstain": "Insufficient evidence",
            }},
            "urgent": {"type": "noul", "instructions": "Does this require urgent review?"},
            "impact": {"type": "score", "instructions": "Rate impact.", "criteria": ["low", "medium", "high"]},
        },
    }


def response():
    return {"model": MODEL, "answers": {
        "route": {"choice": "billing", "probabilities": {"billing": 0.8, "technical": 0.1, "abstain": 0.1}, "confidence": 0.6},
        "urgent": {"noul": 0.2},
        "impact": {"score": 1.3, "probabilities": {"0": 0.1, "1": 0.5, "2": 0.4}, "legend": {"0": "low", "1": "medium", "2": "high"}},
    }, "usage": {"input_tokens": 80, "output_tokens": 0}}


def bundle(count=2):
    body = request()
    return {
        "schema_version": 1, "evidence_kind": "native_decision_request_bundle",
        "protocol_id": "unit-fixture", "protocol_sha256": "a" * 64,
        "fixture_sha256": "b" * 64, "candidate_id": MODEL,
        "checkpoint_revision": REVISION, "data_class": "synthetic",
        "requests": [{"case_id": f"case-{index}", "request_sha256": digest_request(body), "request": copy.deepcopy(body)} for index in range(count)],
    }


def admission():
    source = bundle()
    return {
        "schema_version": 1, "purpose": "synthetic_native_canary",
        **{key: source[key] for key in ("protocol_id", "protocol_sha256", "fixture_sha256", "candidate_id", "checkpoint_revision", "data_class")},
        "asset_manifest_sha256": "c" * 64, "runtime_review_sha256": "d" * 64,
        "licence_disposition": "synthetic_research_permitted",
        "hardware": {"cuda_available": True, "gpu_memory_bytes": 80000000000},
        "runtime_ready": True,
    }


class NativeContractTests(unittest.TestCase):
    def test_all_three_primitives_preserve_semantics(self):
        result = normalize_response(request(), response())
        self.assertEqual(result["answers"]["route"]["probabilities"]["billing"], 0.8)
        self.assertEqual(result["answers"]["route"]["provider_confidence"], 0.6)
        self.assertIsNone(result["answers"]["urgent"]["provider_confidence"])
        self.assertEqual(result["answers"]["urgent"]["probabilities"], {"true": 0.2, "false": 0.8})
        self.assertEqual(result["answers"]["impact"]["score"], 1.3)

    def test_question_and_option_order_change_wire_hash(self):
        first = request()
        changed = copy.deepcopy(first)
        changed["questions"]["route"]["criteria"] = dict(reversed(list(first["questions"]["route"]["criteria"].items())))
        self.assertNotEqual(digest_request(first), digest_request(changed))
        changed = copy.deepcopy(first)
        changed["questions"] = dict(reversed(list(first["questions"].items())))
        self.assertNotEqual(digest_request(first), digest_request(changed))
        self.assertEqual(decode_object(request_bytes(first)), first)

    def test_decoder_rejects_duplicates_nonfinite_and_oversize(self):
        for value in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":1e999}', b'[]', b'{"x":"\\ud800"}'):
            with self.subTest(value=value), self.assertRaises(ContractError):
                decode_object(value)
        with self.assertRaisesRegex(ContractError, "invalid_size"):
            decode_object(b'{"x":1}', maximum_bytes=3)

    def test_incomplete_extra_or_wrong_model_responses_are_rejected(self):
        variants = []
        missing = response()
        del missing["answers"]["urgent"]
        variants.append(missing)
        extra = response()
        extra["answers"]["unknown"] = {"noul": 0.5}
        variants.append(extra)
        wrong = response()
        wrong["model"] = "floating-hosted-alias"
        variants.append(wrong)
        for raw in variants:
            with self.subTest(raw=raw), self.assertRaises(ContractError):
                normalize_response(request(), raw)

    def test_invalid_distributions_and_argmax_fail(self):
        variants = [
            {"billing": 0.8, "technical": 0.1},
            {"billing": 0.8, "technical": 0.8, "abstain": 0.1},
            {"billing": True, "technical": 0.0, "abstain": 0.0},
            {"billing": -0.1, "technical": 1.0, "abstain": 0.1},
            {"billing": 0.1, "technical": 0.8, "abstain": 0.1},
        ]
        for distribution in variants:
            raw = response()
            raw["answers"]["route"]["probabilities"] = distribution
            with self.subTest(distribution=distribution), self.assertRaises(ContractError):
                normalize_response(request(), raw)

    def test_noul_distribution_must_match_scalar(self):
        raw = response()
        raw["answers"]["urgent"]["probabilities"] = {"true": 0.7, "false": 0.3}
        with self.assertRaisesRegex(ContractError, "noul_distribution_mismatch"):
            normalize_response(request(), raw)

    def test_score_expected_index_and_legend_are_checked(self):
        for key, value in (("score", 0.7), ("legend", {"0": "high", "1": "medium", "2": "low"})):
            raw = response()
            raw["answers"]["impact"][key] = value
            with self.subTest(key=key), self.assertRaises(ContractError):
                normalize_response(request(), raw)

    def test_usage_never_fabricates_missing_counters(self):
        raw = response()
        del raw["usage"]
        self.assertEqual(normalize_response(request(), raw)["usage"], {})
        for value in (True, -1, 2.5):
            raw["usage"] = {"output_tokens": value}
            with self.subTest(value=value), self.assertRaises(ContractError):
                normalize_response(request(), raw)

    def test_native_output_counter_is_preserved_without_generation_claim(self):
        raw = response()
        raw["usage"] = {"input_tokens": 273, "output_tokens": 3}
        self.assertEqual(normalize_response(request(), raw)["usage"], raw["usage"])

    def test_hosted_canary_evidence_integrity_and_unknown_identity(self):
        root = Path(__file__).resolve().parents[1] / "conductor/tracks/local-model-qualification_20261108/evidence/elephant-zerogpu-canary-20261216"
        integrity = json.loads((root / "integrity.json").read_text())
        for item in integrity["file_digests"]:
            raw = (root / item["path"]).read_bytes()
            self.assertEqual(len(raw), item["utf8_bytes"])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), item["sha256"])
        summary = json.loads((root / "summary.json").read_text())
        self.assertEqual(summary["calls_succeeded"], 4)
        self.assertFalse(summary["source"]["model_revision_attested"])
        for call in summary["analyzed_calls"]:
            self.assertEqual(call["native_response"]["usage"]["output_tokens"], 3)
            with self.assertRaisesRegex(ContractError, "model_mismatch"):
                normalize_response(request(), call["native_response"])

    def test_confidence_is_bounded_but_not_selected_probability(self):
        for value in (True, -0.1, 1.1, float("nan")):
            raw = response()
            raw["answers"]["route"]["confidence"] = value
            with self.subTest(value=value), self.assertRaises(ContractError):
                normalize_response(request(), raw)

    def test_request_rejects_chat_fields_and_bad_layout(self):
        for addition in ({"messages": []}, {"read_kwargs": {"decision_attention_layout": "unknown"}}):
            raw = request()
            raw.update(addition)
            with self.subTest(addition=addition), self.assertRaises(ContractError):
                validate_request(raw)

    def test_bundle_binds_model_revision_order_and_denominator(self):
        self.assertEqual(len(validate_bundle(bundle())["requests"]), 2)
        for key, value in (("checkpoint_revision", "main"), ("schema_version", True), ("data_class", "patient")):
            raw = bundle()
            raw[key] = value
            with self.subTest(key=key), self.assertRaises(ContractError):
                validate_bundle(raw)
        raw = bundle()
        raw["requests"][1]["case_id"] = "case-0"
        with self.assertRaisesRegex(ContractError, "duplicate_case_id"):
            validate_bundle(raw)
        raw = bundle()
        raw["requests"][0]["request"]["state"] = "Changed after freeze"
        with self.assertRaisesRegex(ContractError, "request_digest_mismatch"):
            validate_bundle(raw)


class NativeRunnerTests(unittest.TestCase):
    def test_preflight_never_invokes_and_retains_denominator(self):
        invoke = Mock(side_effect=AssertionError("must not execute"))
        result = run_bundle(bundle(), invoke)
        invoke.assert_not_called()
        self.assertFalse(result["inference_executed"])
        self.assertEqual(len(result["records"]), 2)
        self.assertEqual(result["attempted_requests"], 0)

    def test_replay_can_validate_but_never_claim_inference(self):
        result = run_bundle(bundle(), lambda _: response(), execution_mode="replay")
        self.assertEqual(result["valid_responses"], 2)
        self.assertFalse(result["inference_executed"])
        self.assertTrue(all(row["latency_ms"] is None for row in result["records"]))
        result["inference_executed"] = True
        with self.assertRaisesRegex(ContractError, "nonlive_inference_claim"):
            validate_run(bundle(), result)

    def test_live_requires_matching_reviewed_evidence_declarations(self):
        with self.assertRaises(ContractError):
            run_bundle(bundle(), lambda _: response(), execution_mode="live")
        wrong = admission()
        wrong["fixture_sha256"] = "e" * 64
        with self.assertRaisesRegex(ContractError, "admission_identity"):
            validate_admission(bundle(), wrong)

    def test_live_records_success_without_promotion(self):
        result = run_bundle(bundle(), lambda _: response(), execution_mode="live", admission=admission())
        self.assertTrue(result["inference_executed"])
        self.assertEqual(result["qualification_status"], "unqualified")
        self.assertTrue(all(row["latency_ms"] >= 0 for row in result["records"]))
        result["qualification_status"] = "qualified"
        with self.assertRaisesRegex(ContractError, "qualification_claim"):
            validate_run(bundle(), result)

    def test_errors_and_invalid_raw_answers_remain_in_denominator(self):
        calls = iter([OSError("private endpoint details"), response()])
        def invoke(_):
            value = next(calls)
            if isinstance(value, Exception):
                raise value
            value["answers"]["route"]["probabilities"] = {}
            return value
        result = run_bundle(bundle(), invoke, execution_mode="replay")
        self.assertEqual(len(result["records"]), 2)
        self.assertEqual(result["records"][0]["error"], "transport_unavailable")
        self.assertIsNotNone(result["records"][1]["raw_response"])
        self.assertIsNone(result["records"][1]["response"])
        self.assertEqual(result["valid_responses"], 0)

    def test_ledger_rejects_dropped_reordered_or_tampered_results(self):
        original = run_bundle(bundle(), lambda _: response(), execution_mode="replay")
        dropped = copy.deepcopy(original)
        dropped["records"].pop()
        reversed_run = copy.deepcopy(original)
        reversed_run["records"].reverse()
        altered = copy.deepcopy(original)
        altered["records"][0]["normalized"]["answers"]["route"]["choice"] = "technical"
        for raw in (dropped, reversed_run, altered):
            with self.subTest(raw=raw), self.assertRaises(ContractError):
                validate_run(bundle(), raw)

    def test_error_records_cannot_smuggle_a_valid_response(self):
        result = run_bundle(bundle())
        result["records"][0]["response"] = response()
        with self.assertRaisesRegex(ContractError, "error_payload"):
            validate_run(bundle(), result)

    def test_endpoint_rejects_remote_dns_auth_redirect_and_wrong_protocol(self):
        endpoints = [
            "https://127.0.0.1:8080/v1/systemone",
            "http://localhost:8080/v1/systemone",
            "http://192.0.2.1:8080/v1/systemone",
            "http://user:password@127.0.0.1:8080/v1/systemone",
            "http://127.0.0.1:8080/v1/chat/completions",
            "http://127.0.0.1:8080/v1/systemone?token=secret",
        ]
        with patch("urllib.request.build_opener") as opener:
            for endpoint in endpoints:
                with self.subTest(endpoint=endpoint), self.assertRaises(ContractError):
                    local_transport(endpoint)
            opener.assert_not_called()
        with self.assertRaisesRegex(ContractError, "redirect_rejected"):
            _NoRedirect().redirect_request(None, None, 302, "", None, "http://remote.example")

    def test_loopback_transport_sends_exact_native_bytes_and_disables_proxies(self):
        with patch("urllib.request.build_opener") as build:
            build.return_value.open.return_value.__enter__.return_value.read.return_value = json.dumps(response()).encode()
            invoke = local_transport("http://127.0.0.1:8080/v1/systemone")
            self.assertEqual(invoke(request()), response())
            message = build.return_value.open.call_args.args[0]
            self.assertEqual(message.data, request_bytes(request()))
            self.assertEqual(build.call_args.args[0].proxies, {})
            self.assertEqual(build.return_value.open.call_count, 1)

    def test_cli_binds_raw_bundle_file_and_never_overwrites_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            frozen = root / "bundle.json"
            output = root / "run.json"
            frozen.write_text(json.dumps(bundle(), indent=2), encoding="utf-8")
            self.assertEqual(main(["--bundle", str(frozen), "--output", str(output)]), 0)
            saved = decode_object(output.read_bytes())
            self.assertEqual(saved["provenance"]["bundle_sha256"], hashlib.sha256(frozen.read_bytes()).hexdigest())
            before = output.read_bytes()
            with self.assertRaises(SystemExit):
                main(["--bundle", str(frozen), "--output", str(output)])
            self.assertEqual(output.read_bytes(), before)

    def test_cli_missing_replay_response_is_explicit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            frozen, raw, output = (root / name for name in ("bundle.json", "responses.json", "run.json"))
            frozen.write_text(json.dumps(bundle()), encoding="utf-8")
            raw.write_text(json.dumps({"case-0": response()}), encoding="utf-8")
            self.assertEqual(main(["--bundle", str(frozen), "--output", str(output), "--mode", "replay", "--responses", str(raw)]), 1)
            saved = decode_object(output.read_bytes())
            self.assertEqual(saved["records"][1]["error"], "missing_response")
            self.assertFalse(saved["inference_executed"])


class LiveReservationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.frozen = self.root / "bundle.json"
        self.allowed = self.root / "admission.json"
        self.output = self.root / "run.json"
        self.frozen.write_text(json.dumps(bundle()), encoding="utf-8")
        self.allowed.write_text(json.dumps(admission()), encoding="utf-8")
        self.args = ["--bundle", str(self.frozen), "--output", str(self.output), "--mode", "live",
                     "--endpoint", "http://127.0.0.1:8080/v1/systemone", "--admission", str(self.allowed)]

    def test_existing_or_unavailable_output_prevents_live_dispatch(self):
        self.output.write_bytes(b"preserved prior receipt\n")
        for path in (self.output, self.root / "missing-parent" / "run.json"):
            with self.subTest(path=path):
                args = self.args.copy()
                args[3] = str(path)
                invoke = Mock(return_value=response())
                with patch("models_lang_decisions.runner.local_transport", return_value=invoke):
                    with self.assertRaises(SystemExit):
                        main(args)
                invoke.assert_not_called()
        self.assertEqual(self.output.read_bytes(), b"preserved prior receipt\n")

    def test_interruption_preserves_reservation_and_prevents_redispatch(self):
        def interrupt(_):
            self.assertEqual(decode_object(self.output.read_bytes())["status"], "incomplete")
            raise KeyboardInterrupt()
        invoke = Mock(side_effect=interrupt)
        with patch("models_lang_decisions.runner.local_transport", return_value=invoke):
            with self.assertRaises(KeyboardInterrupt):
                main(self.args)
        invoke.assert_called_once()
        reserved = self.output.read_bytes()
        marker = decode_object(reserved)
        self.assertEqual(marker["evidence_kind"], "native_decision_run_reservation")
        self.assertEqual(marker["bundle_sha256"], hashlib.sha256(self.frozen.read_bytes()).hexdigest())
        with self.assertRaises(ContractError):
            validate_run(bundle(), marker)
        next_invoke = Mock(return_value=response())
        with patch("models_lang_decisions.runner.local_transport", return_value=next_invoke):
            with self.assertRaises(SystemExit):
                main(self.args)
        next_invoke.assert_not_called()
        self.assertEqual(self.output.read_bytes(), reserved)

    def test_invalid_admission_creates_no_reservation(self):
        wrong = admission()
        wrong["checkpoint_revision"] = "0" * 40
        self.allowed.write_text(json.dumps(wrong), encoding="utf-8")
        invoke = Mock(return_value=response())
        with patch("models_lang_decisions.runner.local_transport", return_value=invoke):
            with self.assertRaises(SystemExit):
                main(self.args)
        self.assertFalse(self.output.exists())
        invoke.assert_not_called()

    def test_reservation_sync_failure_prevents_live_dispatch(self):
        invoke = Mock(return_value=response())
        with patch("models_lang_decisions.runner.local_transport", return_value=invoke):
            with patch("models_lang_decisions.runner.os.fsync", side_effect=OSError("disk unavailable")):
                with self.assertRaises(SystemExit):
                    main(self.args)
        invoke.assert_not_called()
        self.assertEqual(decode_object(self.output.read_bytes())["status"], "incomplete")

    def test_live_halts_after_failed_or_invalid_call_and_keeps_all_rows(self):
        invalid = response()
        invalid["model"] = "unexpected-model"
        failures = (
            (TimeoutError("unknown server outcome"), "transport_unavailable"),
            (OSError("connection lost"), "transport_unavailable"),
            (ContractError("quota_exhausted"), "quota_exhausted"),
            (RuntimeError("provider failed"), "response_invalid"),
            (invalid, "model_mismatch"),
        )
        for failure, reason in failures:
            with self.subTest(reason=reason, failure=type(failure).__name__):
                invoke = Mock(side_effect=[response(), failure, AssertionError("must halt")])
                result = run_bundle(bundle(4), invoke, execution_mode="live", admission=admission())
                self.assertEqual(invoke.call_count, 2)
                self.assertEqual(result["attempted_requests"], 2)
                self.assertEqual(result["valid_responses"], 1)
                self.assertEqual(len(result["records"]), 4)
                self.assertEqual(result["records"][1]["error"], reason)
                for record in result["records"][2:]:
                    self.assertEqual(record["error"], "not_attempted_after_live_error")
                    self.assertIsNone(record["latency_ms"])
                    self.assertIsNone(record["response"])
                    self.assertIsNone(record["raw_response"])
                if isinstance(failure, dict):
                    self.assertEqual(result["records"][1]["raw_response"], failure)
                validate_run(bundle(4), result)


if __name__ == "__main__":
    unittest.main()
