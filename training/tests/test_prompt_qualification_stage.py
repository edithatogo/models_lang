"""Inert prompt-stage construction and refusal tests; no model or service starts."""
from copy import deepcopy
from contextlib import nullcontext
import builtins
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
import urllib.error
from unittest.mock import Mock, patch

from models_lang_decisions.contract import digest_request, request_bytes
from training import prompt_qualification_stage as stage


def fixture():
    return {"families": [
        {"family_id": "development", "partition": "development", "candidates": [], "issues": [
            {"case_id": "development-A", "title": "A request", "body": "An authored development case."}]},
        {"family_id": "calibration", "partition": "calibration", "issues": "DO NOT READ"},
        {"family_id": "holdout", "partition": "holdout", "issues": "DO NOT READ"},
    ]}


class StageTests(unittest.TestCase):
    def test_offline_module_import_does_not_require_unix_resource(self):
        original = builtins.__import__

        def without_resource(name, *args, **kwargs):
            if name == "resource":
                raise ModuleNotFoundError("resource unavailable on this platform")
            return original(name, *args, **kwargs)

        with patch.object(builtins, "__import__", side_effect=without_resource):
            self.assertEqual(runpy.run_path(stage.__file__, run_name="inert_prompt_import")["CONDITION"],
                             stage.CONDITION)

    def test_category_metrics_keep_ties_failures_and_absent_categories_explicit(self):
        cases = {"one": {"label": "bug", "family_id": "a"},
                 "two": {"label": "bug", "family_id": "a"},
                 "three": {"label": "question", "family_id": "b"},
                 "four": {"label": "question", "family_id": "b"}}
        observed = {
            "one": {"status": "validated", "probabilities": {"bug": 0.8, "question": 0.2, "unknown": 0}},
            "two": {"status": "validated", "probabilities": {"bug": 0.5, "question": 0.5, "unknown": 0}},
            "three": {"status": "invalid"},
        }
        result = stage.category_metrics(cases, observed, ["bug", "question", "unknown"])
        self.assertEqual(result["planned_cases"], 4)
        self.assertEqual(result["planned_families"], 2)
        self.assertEqual(result["counts"], {"validated": 2, "invalid": 1, "missing": 1})
        self.assertEqual(result["tied_maxima"], 1)
        self.assertEqual(result["correct"], 1)
        self.assertEqual(result["accuracy_all_planned"], 0.25)
        self.assertEqual(result["balanced_accuracy_supported_categories"], 0.25)
        self.assertEqual(result["probability_denominator"], 2)
        self.assertAlmostEqual(result["brier_0_2"], 0.29)
        self.assertEqual(result["per_category"]["unknown"]["support"], 0)
        self.assertIsNone(result["per_category"]["unknown"]["recall"])
        self.assertIsNone(result["rows"]["two"]["prediction"])
        self.assertIsNone(result["rows"]["three"]["brier"])
        self.assertEqual(result["confusion"]["bug"]["tie"], 1)
        self.assertEqual(result["confusion"]["question"]["unavailable"], 2)
        empty = stage.category_metrics(cases, {}, ["bug", "question", "unknown"])
        self.assertIsNone(empty["brier_0_2"])
        self.assertEqual(empty["accuracy_all_planned"], 0)
        invalid = deepcopy(observed)
        invalid["one"]["probabilities"]["bug"] = float("nan")
        with self.assertRaises(ValueError):
            stage.category_metrics(cases, invalid, ["bug", "question", "unknown"])

    def test_paired_metrics_never_impute_missing_probabilities_or_force_ties(self):
        cases = {"one": {"label": "bug", "family_id": "a"},
                 "two": {"label": "question", "family_id": "b"}}
        labels = ["bug", "question"]
        old = stage.category_metrics(cases, {
            "one": {"status": "validated", "probabilities": {"bug": 0.8, "question": 0.2}},
            "two": {"status": "validated", "probabilities": {"bug": 0.8, "question": 0.2}}}, labels)
        new = stage.category_metrics(cases, {
            "two": {"status": "validated", "probabilities": {"bug": 0.2, "question": 0.8}}}, labels)
        helper = Mock(return_value={"protocol_timing": "development_analysis_specified_after_collection"})
        paired = stage.paired_metrics(cases, old, new, helper)
        self.assertEqual(paired["complete_pairs"], 1)
        self.assertEqual(paired["improvements"], 1)
        self.assertEqual(paired["regressions"], 0)
        self.assertEqual(paired["missing_pairs"], 1)
        self.assertIsNone(helper.call_args_list[0].args[1]["one"])
        self.assertEqual(helper.call_args_list[0].kwargs["bound"], 1)
        self.assertEqual(helper.call_args_list[1].kwargs["bound"], 2)
        self.assertEqual(paired["correctness"]["protocol_timing"], "prespecified_before_this_stage_collection")

    def test_native_probability_sum_tolerance_preserves_raw_brier_and_bounds_only_diagnostic(self):
        cases = {"one": {"label": "bug", "family_id": "a"}}
        probabilities = {"bug": 0, "question": 1, "unknown": 0.000005}
        observed = {"one": {"status": "validated", "probabilities": probabilities}}
        result = stage.category_metrics(cases, observed, list(probabilities))
        self.assertGreater(result["rows"]["one"]["raw_brier"], 2)
        self.assertEqual(result["rows"]["one"]["brier"], 2)
        self.assertEqual(result["brier_rounding_clamps"], 1)
        self.assertGreater(result["raw_brier_mean"], 2)
        self.assertEqual(probabilities, {"bug": 0, "question": 1, "unknown": 0.000005})

        def bounded(old, new, groups, *, bound):
            self.assertTrue(all(value is None or 0 <= value <= bound for value in old.values()))
            self.assertTrue(all(value is None or 0 <= value <= bound for value in new.values()))
            return {}

        stage.paired_metrics(cases, result, result, bounded)

    def test_evaluation_reference_selection_rejects_non_development_or_content_drift(self):
        rows = [{"case_id": "development-A", "family_id": "development", "partition": "development",
                 "request": {"state": '{"title":"A","body":"B","candidates":[]}'}}]
        manifest = {"partitions": {"development": ["development-A"], "holdout": ["held"]}, "cases": [
            {"case_id": "held", "reference": "DO NOT READ"},
            {"case_id": "development-A", "input": "A\n\nB", "groups": {"family": "development"},
             "reference": {"category": "bug"}}]}
        self.assertEqual(stage.category_references(manifest, rows),
                         {"development-A": {"label": "bug", "family_id": "development"}})
        invalid = deepcopy(rows)
        invalid[0]["partition"] = "holdout"
        with self.assertRaises(ValueError):
            stage.category_references(manifest, invalid)
        invalid = deepcopy(manifest)
        invalid["cases"][1]["input"] += "changed"
        with self.assertRaises(ValueError):
            stage.category_references(invalid, rows)

    def test_selection_does_not_inspect_calibration_or_holdout_content(self):
        cases = stage.development_cases(fixture())
        self.assertEqual([row["case_id"] for row in cases], ["development-A"])
        self.assertEqual(cases[0]["family_id"], "development")
        invalid = fixture()
        invalid["families"].append(deepcopy(invalid["families"][0]))
        with self.assertRaises(ValueError):
            stage.development_cases(invalid)
        invalid = fixture()
        invalid["families"][0]["issues"][0]["category"] = "bug"
        with self.assertRaises(ValueError):
            stage.development_cases(invalid)

    def test_compilation_preserves_p00_bytes_and_pairing_without_labels(self):
        template = {"model": stage.frozen.ALIAS, "state": "{}", "questions": {
            "category": {"type": "choice", "criteria": {"bug": "Historical wording"}}}}
        calls = []

        def render(registry, panel, raw, *, model_family, condition):
            calls.append((panel, condition, raw))
            request = json.loads(raw)
            if panel == "P01":
                request["questions"]["category"]["instructions"] = condition
            wire = request_bytes(request)
            return {"variant_id": "fixture/" + panel, "variant_version": "2.0.0", "variant_sha256": "a" * 64,
                    "rows": [{"logical_input_utf8": wire.decode(), "logical_input_sha256": hashlib.sha256(wire).hexdigest()}]}

        first = stage.compile_plans(fixture(), template, {}, render)
        self.assertEqual(first, stage.compile_plans(fixture(), template, {}, render))
        self.assertEqual(set(first), set(stage.ARMS))
        p00 = first["p00"][0]
        self.assertEqual(request_bytes(p00["request"]), calls[0][2])
        self.assertEqual(p00["source_request_sha256"], p00["request_sha256"])
        for rows in first.values():
            row = rows[0]
            self.assertEqual(row["source_request_sha256"], p00["source_request_sha256"])
            self.assertEqual(row["request"]["state"], p00["request"]["state"])
            self.assertEqual(json.loads(row["request"]["state"])["candidates"], [])
            self.assertNotIn("development-A", request_bytes(row["request"]).decode())
            self.assertNotIn("DO NOT READ", request_bytes(row["request"]).decode())
        self.assertEqual(template["state"], "{}")

    def test_manual_context_is_exact_and_has_no_operational_authority(self):
        event = {"repository": dict(full_name="edithatogo/models_lang", id=1255096671, private=False,
                                     archived=False, fork=False, default_branch="main", visibility="public"),
                 "inputs": {"execute_development": "true"}}
        env = {**stage.EXPECTED, "GITHUB_RUN_ID": "51", "GITHUB_SHA": "a" * 40}
        context = stage.context(event, env, "a" * 40)
        self.assertEqual(context["maximum_spend_usd"], 0)
        for key in stage.EXPECTED:
            with self.subTest(key=key), self.assertRaises(ValueError):
                stage.context(event, {**env, key: ""}, "a" * 40)
        for invalid in ({**event, "inputs": {}}, {**event, "repository": {**event["repository"], "fork": True}},
                        {**event, "inputs": {"execute_development": True, "other": "true"}}):
            with self.assertRaises(ValueError):
                stage.context(invalid, env, "a" * 40)
        self.assertTrue(all(value is False for value in stage.AUTHORITY.values()))

    def test_execution_hold_precedes_checkout_asset_or_service_work(self):
        with patch.object(stage, "EXECUTION_ENABLED", False), \
                patch.object(stage, "checked_sources") as source, \
                patch.object(stage.cpu, "acquire_verified_assets") as assets, \
                patch.object(stage.subprocess, "run") as launch:
            with self.assertRaisesRegex(ValueError, "prompt_stage_execution_held"):
                stage.run("p00")
        source.assert_not_called()
        assets.assert_not_called()
        launch.assert_not_called()

    def test_failed_headroom_is_preserved_without_asset_acquisition(self):
        ctx = {"run_id": "51", "source": "a" * 40}
        hardware = {"passed": False, "disk_free_bytes": 0, "parent_netns": "net:[1]"}
        with tempfile.TemporaryDirectory() as directory:
            event = Path(directory) / "event.json"
            event.write_text("{}")
            with patch.object(stage, "EXECUTION_ENABLED", True), \
                    patch.object(stage, "checked_sources", return_value="a" * 40), \
                    patch.object(stage, "context", return_value=ctx), \
                    patch.object(stage, "plans", return_value={"p00": [{"case_id": "fixture"}]}), \
                    patch.object(stage, "verify_plan"), \
                    patch.object(stage.isolation, "hardware_preflight", return_value=hardware), \
                    patch.object(stage.cpu, "acquire_verified_assets") as assets, \
                    patch.dict(os.environ, RUNNER_TEMP=directory, GITHUB_EVENT_PATH=str(event)):
                with self.assertRaisesRegex(ValueError, "prompt_stage_headroom"):
                    stage.run("p00")
            assets.assert_not_called()
            work = Path(directory) / "prompt-stage-p00-51"
            report = stage.cpu.read_json(work / "receipt.json")
            self.assertEqual(report["status"], "failed")
            self.assertEqual(report["hardware"], hardware)
            manifest = stage.cpu.read_json(work / "manifest.json")
            self.assertEqual(manifest["files"]["receipt.json"], stage.cpu.sha256(work / "receipt.json"))

    def test_transport_preserves_exact_bytes_before_json_validation(self):
        raw = b'{ "example": 1 }\n'
        opener = Mock()
        opener.open.return_value.__enter__ = Mock(return_value=io.BytesIO(raw))
        opener.open.return_value.__exit__ = Mock(return_value=False)
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(stage.urllib.request, "build_opener", return_value=opener), \
                patch.object(stage.cpu, "absolute_deadline", return_value=nullcontext()):
            work = Path(directory)
            record = {}
            self.assertEqual(stage.native_response(work, record, 0, {"model": "fixture"}, 1), {"example": 1})
            self.assertEqual((work / "response-000.bin").read_bytes(), raw)
            self.assertEqual(record["response_sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(record["response_bytes"], len(raw))
            message = opener.open.call_args.args[0]
            self.assertEqual(message.full_url, stage.cpu.ORIGIN + "/v1/systemone")
            self.assertEqual(message.data, request_bytes({"model": "fixture"}))
            with self.assertRaises(FileExistsError):
                stage.native_response(work, {}, 0, {"model": "fixture"}, 1)
            self.assertEqual(opener.open.call_count, 1)
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(stage.urllib.request, "build_opener", return_value=opener), \
                patch.object(stage.cpu, "absolute_deadline", return_value=nullcontext()):
            opener.open.return_value.__enter__ = Mock(return_value=io.BytesIO(b"invalid-json"))
            record = {}
            with self.assertRaises(ValueError):
                stage.native_response(Path(directory), record, 1, {"model": "fixture"}, 1)
            self.assertEqual((Path(directory) / "response-001.bin").read_bytes(), b"invalid-json")
            self.assertEqual(record["response_bytes"], 12)

    def test_http_error_and_partial_read_bytes_are_preserved_before_rejection(self):
        raw = b'{"error":"authored HTTP 503 fixture"}'
        opener = Mock()
        opener.open.side_effect = urllib.error.HTTPError(stage.cpu.ORIGIN + "/v1/systemone", 503,
                                                       "fixture", {}, io.BytesIO(raw))
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(stage.urllib.request, "build_opener", return_value=opener), \
                patch.object(stage.cpu, "absolute_deadline", return_value=nullcontext()):
            record = {}
            with self.assertRaises(urllib.error.HTTPError):
                stage.native_response(Path(directory), record, 0, {"model": "fixture"}, 1)
            self.assertEqual((Path(directory) / "response-000.bin").read_bytes(), raw)
            self.assertEqual(record["http_status"], 503)
            self.assertTrue(record["response_complete"])

        for error in (http.client.IncompleteRead(b"-tail", 20), TimeoutError("authored timeout"), None):
            response = Mock(status=200, headers={"Content-Length": "100"})
            response.read.side_effect = [b"prefix", error if error is not None else b""]
            opener.open.side_effect = None
            opener.open.return_value.__enter__ = Mock(return_value=response)
            opener.open.return_value.__exit__ = Mock(return_value=False)
            with tempfile.TemporaryDirectory() as directory, \
                    patch.object(stage.urllib.request, "build_opener", return_value=opener), \
                    patch.object(stage.cpu, "absolute_deadline", return_value=nullcontext()):
                record = {}
                with self.assertRaises(type(error) if error is not None else ValueError):
                    stage.native_response(Path(directory), record, 0, {"model": "fixture"}, 1)
                expected = b"prefix-tail" if isinstance(error, http.client.IncompleteRead) else b"prefix"
                self.assertEqual((Path(directory) / "response-000.bin").read_bytes(), expected)
                self.assertFalse(record["response_complete"])
                self.assertEqual(record["response_bytes"], len(expected))

    def test_receiving_rejects_raw_bytes_tokens_context_and_resource_drift(self):
        request = {"model": stage.frozen.ALIAS, "state": "{}",
                   "questions": {f"q{i}": {"type": "noul", "instructions": "Fixture"} for i in range(11)}}
        row = dict(arm="p00", case_id="fixture", family_id="fixture", partition="development",
                   request=request, request_sha256=digest_request(request))
        rows, ctx = [row], {"run_id": "51", "source": "a" * 40}
        token = dict(case_id="0", request_sha256=row["request_sha256"], complete_input_tokens=11,
                     questions=[dict(name=key, prompt_sha256=hashlib.sha256(key.encode()).hexdigest(),
                                     token_vector_sha256=hashlib.sha256(("tokens:" + key).encode()).hexdigest(),
                                     token_count=1) for key in request["questions"]])
        tokenization = dict(evidence_kind="liquid_complete_input_tokens",
                            runtime_source_revision=stage.frozen.RUNTIME_REFERENCE["source_revision"],
                            model_sha256=stage.frozen.RUNTIME_REFERENCE["model_asset"]["sha256"],
                            named_template_sha256=stage.prompts.EXPECTED_TEMPLATE_SHA256,
                            renderer_source_sha256=stage.cpu.sha256(stage.prompts.__file__),
                            add_special=False, parse_special=True, actual_tokenizer_verified=True,
                            actual_template_verified=True, inference_performed=False,
                            label_token_ids={label: index for index, label in enumerate("ABCDEFGHI")},
                            records=[token], tokenization_http_calls=20, tokenization_elapsed_seconds=0.1)
        unit = "liquid-prompt-stage-p00-51.service"
        record = {**stage.wave.pending(rows)[0], "status": "validated", "elapsed_seconds": 0.5,
                  "validated_answers": 11, "response_file": "response-000.bin", "response_complete": True,
                  "response_observed": True, "http_status": 200, "transport_failure": None,
                  "response_sha256": hashlib.sha256(b"{}").hexdigest(), "response_bytes": 2}
        report = dict(context=ctx, arm="p00", condition=stage.CONDITION, plan_sha256=stage.PLAN_HASHES["p00"],
                      input_sha256=stage.INPUT_SHA256, status="completed", limits=stage.LIMITS,
                      source_sha256=stage.cpu.sha256(stage.__file__), native_runtime=stage.frozen.RUNTIME_REFERENCE,
                      service_unit=unit, records=[record], model=stage.wave.IDENTITY,
                      renderer_sha256=stage.cpu.sha256(stage.prompts.__file__),
                      server_arguments=list(stage.cpu.SERVER_ARGUMENTS), server_cleanup={"status": "passed"},
                      runtime={"inference_completed_monotonic": 2, "inference_started_monotonic": 1},
                      **stage.AUTHORITY)
        with tempfile.TemporaryDirectory() as directory, patch.object(stage, "verify_plan"), \
                patch.object(stage.cpu, "normalize_native_response", return_value={}):
            work = Path(directory)
            for name, value in (("plan.json", {"rows": rows}), ("receipt.json", report),
                                ("supervision.json", {"unit": unit, "status": "passed", "cleanup_confirmed": True}),
                                ("tokenization.json", tokenization)):
                stage.cpu.checkpoint(work / name, value)
            (work / "response-000.bin").write_bytes(b"{}")
            self.assertEqual(stage.received(work, "p00", ctx, rows), report)
            for change in ({"source_sha256": "0" * 64}, {"write_authorized": True},
                           {"status": "failed"}, {"limits": {**stage.LIMITS, "cpu_threads": 4}},
                           {"context": {**ctx, "source": "b" * 40}}):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    stage.cpu.checkpoint(work / "receipt.json", {**report, **change})
                    stage.received(work, "p00", ctx, rows)
            stage.cpu.checkpoint(work / "receipt.json", report)
            invalid_proofs = []
            for missing in set(tokenization) - {"records", "tokenization_http_calls", "tokenization_elapsed_seconds"}:
                invalid_proofs.append(("missing:" + missing,
                                       {key: value for key, value in tokenization.items() if key != missing}))
            for key, value in (("runtime_source_revision", "0" * 40), ("model_sha256", "0" * 64),
                               ("named_template_sha256", "0" * 64), ("renderer_source_sha256", "0" * 64),
                               ("add_special", 0), ("parse_special", 1), ("actual_tokenizer_verified", False),
                               ("inference_performed", True), ("label_token_ids", {label: True for label in "ABCDEFGHI"})):
                invalid_proofs.append(("envelope:" + key, {**tokenization, key: value}))
            for missing in ("prompt_sha256", "token_vector_sha256", "token_count"):
                changed = deepcopy(tokenization)
                changed["records"][0]["questions"][0].pop(missing)
                invalid_proofs.append(("question_missing:" + missing, changed))
            for key, value in (("prompt_sha256", "g" * 64), ("token_vector_sha256", "a" * 63),
                               ("token_count", True), ("token_count", 1.0), ("token_count", 0),
                               ("token_count", 8193)):
                changed = deepcopy(tokenization)
                changed["records"][0]["questions"][0][key] = value
                invalid_proofs.append(("question:" + key + ":" + repr(value), changed))
            for key, value in (("case_id", "1"), ("complete_input_tokens", 1),
                               ("complete_input_tokens", True), ("complete_input_tokens", 11.0),
                               ("questions", token["questions"][::-1])):
                invalid_proofs.append(("record:" + key + ":" + repr(value),
                                       {**tokenization, "records": [{**token, key: value}]}))
            for name, invalid in invalid_proofs:
                stage.cpu.checkpoint(work / "tokenization.json", invalid)
                original = (work / "tokenization.json").read_bytes()
                with self.subTest(token_proof=name), self.assertRaises(ValueError):
                    stage.received(work, "p00", ctx, rows)
                self.assertEqual((work / "tokenization.json").read_bytes(), original)
                self.assertEqual((work / "response-000.bin").read_bytes(), b"{}")
            repeated_rows = [row, {**row, "case_id": "fixture-repeat"}]
            repeated_report = {**report, "records": [record, {**record, "case_id": "fixture-repeat",
                                                              "response_file": "response-001.bin"}]}
            repeated_tokens = {**tokenization, "records": [token, {**deepcopy(token), "case_id": "1"}]}
            stage.cpu.checkpoint(work / "plan.json", {"rows": repeated_rows})
            stage.cpu.checkpoint(work / "receipt.json", repeated_report)
            stage.cpu.checkpoint(work / "tokenization.json", repeated_tokens)
            (work / "response-001.bin").write_bytes(b"{}")
            self.assertEqual(stage.received(work, "p00", ctx, repeated_rows), repeated_report)
            repeated_tokens["records"][1]["questions"][0]["prompt_sha256"] = "0" * 64
            stage.cpu.checkpoint(work / "tokenization.json", repeated_tokens)
            original = (work / "tokenization.json").read_bytes()
            with self.assertRaisesRegex(ValueError, "liquid_repeated_tokenization"):
                stage.received(work, "p00", ctx, repeated_rows)
            self.assertEqual((work / "tokenization.json").read_bytes(), original)
            stage.cpu.checkpoint(work / "plan.json", {"rows": rows})
            stage.cpu.checkpoint(work / "receipt.json", report)
            stage.cpu.checkpoint(work / "tokenization.json", tokenization)
            (work / "response-000.bin").write_bytes(b"{ }")
            with self.assertRaises(ValueError):
                stage.received(work, "p00", ctx, rows)

    def test_manifest_schema_errors_fail_closed_before_file_iteration(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work / "fixture.json").write_text("{}")
            base = {"condition": stage.CONDITION, **stage.AUTHORITY}
            for invalid in ([], ["fixture.json"], {}, {"fixture.json": "bad-digest"}, {"../fixture.json": "0" * 64}):
                stage.cpu.checkpoint(work / "manifest.json", {**base, "files": invalid})
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    stage.verify_manifest(work)
            required = ("receipt.json", "plan.json", "supervision.json", "tokenization.json",
                        "assets.json", "metadata.json", "server.log")
            for name in required:
                (work / name).write_bytes(b"inert fixture\n")
            files = {path.name: stage.cpu.sha256(path) for path in work.iterdir() if path.name != "manifest.json"}
            stage.cpu.checkpoint(work / "manifest.json", {**base, "files": files})
            stage.verify_manifest(work)
            before = {path.name: path.read_bytes() for path in work.iterdir()}
            for missing in required:
                original = (work / missing).read_bytes()
                (work / missing).unlink()
                stage.cpu.checkpoint(work / "manifest.json", {
                    **base, "files": {name: digest for name, digest in files.items() if name != missing}})
                with self.subTest(missing=missing), self.assertRaisesRegex(ValueError, "prompt_stage_manifest"):
                    stage.verify_manifest(work)
                (work / missing).write_bytes(original)
            stage.cpu.checkpoint(work / "manifest.json", {**base, "files": files})
            stage.verify_manifest(work)
            self.assertEqual({path.name: path.read_bytes() for path in work.iterdir()}, before)
            (work / "fixture.json").write_text("{ }")
            with self.assertRaises(ValueError):
                stage.verify_manifest(work)

    @unittest.skipUnless(os.environ.get("PROMPT_STAGE_CONSUMER"), "exact consumer checkout required")
    def test_complete_frozen_development_plans_and_single_factor_arms(self):
        plans = stage.plans()
        baseline = plans["p00"]
        self.assertEqual(len(baseline), 36)
        self.assertEqual(len({r["family_id"] for r in baseline}), 18)
        for arm, rows in plans.items():
            stage.verify_plan(arm, rows)
            self.assertEqual([r["case_id"] for r in rows], [r["case_id"] for r in baseline])
            for invalid in (rows[:-1], rows[::-1]):
                with self.assertRaises(ValueError):
                    stage.verify_plan(arm, invalid)
            for row, original in zip(rows, baseline, strict=True):
                self.assertEqual(row["partition"], "development")
                self.assertEqual(row["request"]["state"], original["request"]["state"])
                questions = deepcopy(row["request"]["questions"])
                category = questions.pop("category")
                original_questions = deepcopy(original["request"]["questions"])
                original_category = original_questions.pop("category")
                self.assertEqual(questions, original_questions)
                self.assertEqual(list(category["criteria"]), list(original_category["criteria"]))
                if arm in ("p00", "instructions"):
                    self.assertEqual(category["criteria"], original_category["criteria"])
                if arm in ("p00", "definitions"):
                    self.assertEqual(category.get("instructions"), original_category.get("instructions"))
                self.assertEqual(row["request_sha256"], digest_request(row["request"]))
        mutated = deepcopy(baseline)
        mutated[0]["request"]["state"] += " "
        with self.assertRaises(ValueError):
            stage.verify_plan("p00", mutated)


if __name__ == "__main__":
    unittest.main()
