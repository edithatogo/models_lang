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


def liquid_bundle(count=2):
    result = bundle(count)
    result.update(
        schema_version=2,
        candidate_id="LiquidAI/d1-2B-GGUF",
        checkpoint_revision="4a181094d1b6addfaa3a0956f78e7ab2aa406a0c",
        model_alias="liquid-d1-q4-research", score_semantics="liquid_lfm3_median",
    )
    for entry in result["requests"]:
        entry["request"]["model"] = result["model_alias"]
        entry["request_sha256"] = digest_request(entry["request"])
    return result


def liquid_response():
    result = response()
    result["model"] = "liquid-d1-q4-research"
    result["answers"]["impact"].update(score=1, confidence=0.5)
    result["usage"] = {"input_tokens": 9000, "output_tokens": 3}
    return result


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


class LiquidScoreContractTests(unittest.TestCase):
    def test_default_expectation_output_shape_is_unchanged(self):
        original = response()
        result = normalize_response(request(), original)
        self.assertEqual(result, {
            "model": MODEL,
            "answers": {
                "route": {"type": "choice", "provider_confidence": 0.6,
                          "choice": "billing", "probabilities": original["answers"]["route"]["probabilities"]},
                "urgent": {"type": "noul", "provider_confidence": None,
                           "noul": 0.2, "probabilities": {"true": 0.2, "false": 0.8}},
                "impact": {"type": "score", "provider_confidence": None,
                           **original["answers"]["impact"]},
            },
            "usage": original["usage"],
        })
        self.assertEqual(normalize_response(request(), original, score_semantics="expectation"), result)

    def test_liquid_median_is_explicit_and_preserves_provider_observations(self):
        body = liquid_bundle()["requests"][0]["request"]
        raw = liquid_response()
        before = copy.deepcopy((body, raw))
        with self.assertRaisesRegex(ContractError, "score_expectation_mismatch"):
            normalize_response(body, raw)
        result = normalize_response(body, raw, score_semantics="liquid_lfm3_median")
        self.assertEqual(result["answers"]["impact"], {
            "type": "score", "provider_confidence": 0.5, "score": 1,
            "probabilities": raw["answers"]["impact"]["probabilities"],
            "legend": raw["answers"]["impact"]["legend"],
            "score_semantics": "liquid_lfm3_median", "derived_expectation": 1.3,
        })
        self.assertEqual(result["answers"]["route"]["provider_confidence"], 0.6)
        self.assertEqual(result["usage"], raw["usage"])
        self.assertEqual((body, raw), before)
        del raw["usage"]
        self.assertEqual(normalize_response(body, raw, score_semantics="liquid_lfm3_median")["usage"], {})

    def test_median_uses_first_half_mass_in_numeric_rubric_order(self):
        cases = (
            ((0.5, 0.25, 0.25), 0),
            ((0.49999999999999994, 0.25000000000000006, 0.25), 1),
            ((0.5000000000000001, 0.2499999999999999, 0.25), 0),
            ((0.25, 0.25, 0.5), 1),
        )
        for probabilities, median in cases:
            raw = response()
            raw["answers"]["impact"].update(
                score=median, probabilities={str(index): probabilities[index] for index in (2, 1, 0)},
            )
            with self.subTest(probabilities=probabilities):
                result = normalize_response(request(), raw, score_semantics="liquid_lfm3_median")
                self.assertEqual(result["answers"]["impact"]["score"], median)
                raw["answers"]["impact"]["score"] = 1 - median
                with self.assertRaisesRegex(ContractError, "score_median_mismatch"):
                    normalize_response(request(), raw, score_semantics="liquid_lfm3_median")

    def test_median_matches_liquid_sequential_half_mass_rounding(self):
        body = request()
        body["questions"]["impact"]["criteria"] = ["low", "medium", "high", "critical"]
        raw = response()
        # The pinned runtime's sequential additions reach 0.5 at level 2;
        # fsum over that prefix is 0.49999999999999994 and would select 3.
        raw["answers"]["impact"] = {
            "score": 2, "probabilities": {"0": 0.1, "1": 0.2, "2": 0.19999999999999993, "3": 0.5},
        }
        result = normalize_response(body, raw, score_semantics="liquid_lfm3_median")
        self.assertEqual(result["answers"]["impact"]["score"], 2)
        raw["answers"]["impact"]["score"] = 3
        with self.assertRaisesRegex(ContractError, "score_median_mismatch"):
            normalize_response(body, raw, score_semantics="liquid_lfm3_median")

    def test_median_rejects_wrong_fractional_or_nonfinite_scores(self):
        for score in (True, -1, 0, 1.000001, 1.3, 2, 3, float("nan"), float("inf"), "1", None):
            raw = response()
            raw["answers"]["impact"]["score"] = score
            with self.subTest(score=score), self.assertRaises(ContractError):
                normalize_response(request(), raw, score_semantics="liquid_lfm3_median")

    def test_median_keeps_distribution_and_legend_checks(self):
        changes = (
            ("probabilities", {"0": 0.1, "1": 0.5}),
            ("probabilities", {"0": -0.1, "1": 0.7, "2": 0.4}),
            ("probabilities", {"0": 0.5, "1": 0.5, "2": 0.4}),
            ("legend", {"0": "high", "1": "medium", "2": "low"}),
        )
        for field, value in changes:
            raw = response()
            raw["answers"]["impact"].update(score=1)
            raw["answers"]["impact"][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ContractError):
                normalize_response(request(), raw, score_semantics="liquid_lfm3_median")

    def test_unknown_modes_and_provider_fields_cannot_select_median(self):
        for mode in (None, True, "", "median", [], {}):
            with self.subTest(mode=mode), self.assertRaisesRegex(ContractError, "score_semantics"):
                normalize_response(request(), response(), score_semantics=mode)
        raw = response()
        raw["score_semantics"] = "liquid_lfm3_median"
        raw["answers"]["impact"].update(score=1, score_semantics="liquid_lfm3_median")
        with self.assertRaisesRegex(ContractError, "score_expectation_mismatch"):
            normalize_response(request(), raw)

    def test_v1_bundles_reject_optional_profile_fields(self):
        for profile in ({"model_alias": MODEL}, {"score_semantics": "expectation"},
                        {"model_alias": MODEL, "score_semantics": "liquid_lfm3_median"}):
            with self.subTest(profile=profile), self.assertRaisesRegex(ContractError, "bundle_profile_schema"):
                validate_bundle({**bundle(), **profile})

    def test_v2_bundles_require_at_least_one_valid_profile_binding(self):
        for profile in ({"model_alias": MODEL}, {"score_semantics": "liquid_lfm3_median"},
                        {"model_alias": MODEL, "score_semantics": "expectation"}):
            frozen = {**bundle(), "schema_version": 2, **profile}
            with self.subTest(profile=profile):
                self.assertEqual(validate_bundle(frozen), frozen)
        with self.assertRaisesRegex(ContractError, "bundle_profile_schema"):
            validate_bundle({**bundle(), "schema_version": 2})
        for version in (0, 3, True, "2"):
            with self.subTest(version=version), self.assertRaisesRegex(ContractError, "bundle_schema"):
                validate_bundle({**bundle(), "schema_version": version})

    def test_run_schema_must_match_the_validated_bundle(self):
        legacy = run_bundle(bundle())
        self.assertEqual(legacy["schema_version"], 1)
        extended = {**bundle(), "schema_version": 2, "score_semantics": "expectation"}
        extended_run = {**legacy, "schema_version": 2, "score_semantics": "expectation"}
        self.assertEqual(validate_run(extended, extended_run), extended_run)
        for frozen, run in ((bundle(), {**legacy, "schema_version": 2}),
                            (extended, {**extended_run, "schema_version": 1}),
                            (bundle(), {**legacy, "schema_version": True})):
            with self.subTest(version=run["schema_version"]), self.assertRaisesRegex(ContractError, "run_schema"):
                validate_run(frozen, run)

    def test_equal_median_and_expectation_without_normalized_still_requires_v2(self):
        raw = response()
        raw["answers"]["impact"].update(score=1, probabilities={"0": 0.25, "1": 0.5, "2": 0.25})
        run = run_bundle(bundle(1), lambda _: raw, execution_mode="replay")
        del run["records"][0]["normalized"]
        run["score_semantics"] = "liquid_lfm3_median"
        frozen = {**bundle(1), "score_semantics": "liquid_lfm3_median"}
        with self.assertRaisesRegex(ContractError, "bundle_profile_schema"):
            validate_run(frozen, run)
        frozen["schema_version"] = run["schema_version"] = 2
        checked = validate_run(frozen, run)
        answer = checked["records"][0]["normalized"]["answers"]["impact"]
        self.assertEqual(answer["score"], 1)
        self.assertEqual(answer["derived_expectation"], 1)
        self.assertEqual(answer["score_semantics"], "liquid_lfm3_median")

    def test_bundle_binds_explicit_alias_without_replacing_candidate_identity(self):
        frozen = liquid_bundle()
        self.assertEqual(validate_bundle(frozen), frozen)
        self.assertEqual(frozen["candidate_id"], "LiquidAI/d1-2B-GGUF")
        for alias in (None, "other-alias", frozen["candidate_id"]):
            raw = copy.deepcopy(frozen)
            if alias is None:
                del raw["model_alias"]
            else:
                raw["model_alias"] = alias
            with self.subTest(alias=alias), self.assertRaisesRegex(ContractError, "bundle_model_mismatch"):
                validate_bundle(raw)
        for field, value in (("model_alias", ""), ("model_alias", None), ("model_alias", True),
                             ("score_semantics", "median"), ("score_semantics", None),
                             ("score_semantics", [])):
            raw = bundle()
            raw["schema_version"] = 2
            raw[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ContractError):
                validate_bundle(raw)

    def test_run_requires_optional_identity_presence_and_value_match(self):
        legacy = run_bundle(bundle())
        self.assertEqual(legacy["schema_version"], 1)
        self.assertNotIn("model_alias", legacy)
        self.assertNotIn("score_semantics", legacy)
        for field, value, changed in (("model_alias", MODEL, "different"),
                                      ("score_semantics", "expectation", "liquid_lfm3_median")):
            frozen = {**bundle(), "schema_version": 2}
            frozen[field] = value
            matching = {**copy.deepcopy(legacy), "schema_version": 2}
            matching[field] = value
            with self.subTest(field=field):
                self.assertEqual(validate_run(frozen, matching), matching)
                for source, run in ((frozen, {**legacy, "schema_version": 2}),
                                    (bundle(), {**matching, "schema_version": 1}),
                                    (frozen, {**matching, field: changed})):
                    with self.assertRaisesRegex(ContractError, "run_identity_mismatch"):
                        validate_run(source, run)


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

    def test_liquid_replay_preserves_raw_score_and_binds_profile(self):
        frozen = liquid_bundle()
        raw = liquid_response()
        result = run_bundle(frozen, lambda _: copy.deepcopy(raw), execution_mode="replay")
        self.assertEqual(result["schema_version"], 2)
        self.assertEqual(result["model_alias"], frozen["model_alias"])
        self.assertEqual(result["score_semantics"], frozen["score_semantics"])
        self.assertEqual(result["valid_responses"], 2)
        self.assertFalse(result["inference_executed"])
        self.assertEqual(result["qualification_status"], "unqualified")
        for record in result["records"]:
            self.assertEqual(record["raw_response"], raw)
            self.assertEqual(record["response"], raw)
            self.assertEqual(record["normalized"]["answers"]["impact"]["score"], 1)
            self.assertEqual(record["normalized"]["answers"]["impact"]["derived_expectation"], 1.3)
            self.assertEqual(record["normalized"]["usage"], raw["usage"])
        for field, value in (("score", 1.3), ("derived_expectation", 1),
                             ("score_semantics", "expectation")):
            altered = copy.deepcopy(result)
            altered["records"][0]["normalized"]["answers"]["impact"][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ContractError, "normalized_mismatch"):
                validate_run(frozen, altered)

    def test_liquid_preflight_does_not_invoke_or_invent_responses(self):
        invoke = Mock(side_effect=AssertionError("must not execute"))
        result = run_bundle(liquid_bundle(), invoke)
        self.assertEqual(result["schema_version"], 2)
        invoke.assert_not_called()
        self.assertEqual(result["model_alias"], "liquid-d1-q4-research")
        self.assertEqual(result["score_semantics"], "liquid_lfm3_median")
        self.assertEqual(result["attempted_requests"], 0)
        self.assertEqual(len(result["records"]), 2)
        self.assertTrue(all(row["error"] == "preflight_only" for row in result["records"]))

    def test_interrupted_liquid_preflight_reserves_v2_profile_and_cannot_overwrite(self):
        frozen = liquid_bundle()
        with tempfile.TemporaryDirectory() as directory:
            source, output = (Path(directory) / name for name in ("bundle.json", "run.json"))
            body = request_bytes(frozen)
            source.write_bytes(body)
            args = ["--bundle", str(source), "--output", str(output)]
            with patch("models_lang_decisions.runner.run_bundle", side_effect=KeyboardInterrupt) as record:
                with self.assertRaises(KeyboardInterrupt):
                    main(args)
                marker = decode_object(output.read_bytes())
                self.assertEqual(marker["schema_version"], 2)
                self.assertEqual(marker["evidence_kind"], "native_decision_run_reservation")
                self.assertEqual(marker["model_alias"], frozen["model_alias"])
                self.assertEqual(marker["score_semantics"], frozen["score_semantics"])
                self.assertEqual(marker["bundle_sha256"], hashlib.sha256(body).hexdigest())
                before = output.read_bytes()
                with self.assertRaises(SystemExit):
                    main(args)
                self.assertEqual(output.read_bytes(), before)
                self.assertEqual(record.call_count, 1)

    def test_extended_profiles_cannot_reuse_generic_live_admission(self):
        for field, value in (("model_alias", MODEL), ("score_semantics", "expectation")):
            frozen = {**bundle(), "schema_version": 2}
            frozen[field] = value
            for reviewed in (admission(), {"schema_version": 2}):
                invoke = Mock(side_effect=AssertionError("must not execute"))
                with patch("models_lang_decisions.runner.validate_cpu_ready") as cpu_ready:
                    with self.subTest(field=field, schema=reviewed["schema_version"]), self.assertRaisesRegex(
                        ContractError, "response_profile_not_admitted",
                    ):
                        run_bundle(frozen, invoke, execution_mode="live", admission=reviewed)
                    cpu_ready.assert_not_called()
                invoke.assert_not_called()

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
