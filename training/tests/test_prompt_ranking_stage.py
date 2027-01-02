"""Authored inert ranking fixtures only; no model loading or real cohort scores."""
from copy import deepcopy
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from training import prompt_ranking_stage as ranking


def family():
    return {"family_id": "fixture", "query": {"title": "Shared words", "body": "unique substance"},
            "candidates": [{"candidate_id": key, "title": "Candidate request", "body": body}
                           for key, body in (("a", "unique substance"), ("b", "other topic"),
                                             ("c", "broader shared words"), ("d", "unrelated"))]}


class RankingStageTests(unittest.TestCase):
    def test_manual_public_main_context_is_exact(self):
        event = {"repository": dict(full_name="edithatogo/models_lang", id=1255096671, private=False,
                                     archived=False, fork=False, default_branch="main", visibility="public"),
                 "inputs": {"execute_development": "true"}}
        environment = {**ranking.EXPECTED, "GITHUB_RUN_ID": "51", "GITHUB_SHA": "a" * 40}
        self.assertEqual(ranking.context(event, environment, "a" * 40)["maximum_spend_usd"], 0)
        for key in ranking.EXPECTED:
            with self.subTest(key=key), self.assertRaises(ValueError):
                ranking.context(event, {**environment, key: ""}, "a" * 40)
        for invalid in ({**event, "inputs": {}},
                        {**event, "repository": {**event["repository"], "private": True}}):
            with self.assertRaises(ValueError):
                ranking.context(invalid, environment, "a" * 40)

    def test_reference_binding_uses_only_frozen_development_pool(self):
        source = family()
        reference = {"case_id": "fixture-R", "groups": {"family": "fixture"},
                     "input": source["query"]["title"] + "\n\n" + source["query"]["body"],
                     "candidates": [{"candidate_id": row["candidate_id"], "text": row["title"] + "\n\n" + row["body"]}
                                    for row in source["candidates"]], "reference": dict(a=1, b=0, c=0, d=0)}
        manifest = {"partitions": {"development": ["fixture-R"]},
                    "cases": [{"case_id": "held-R", "reference": "DO NOT READ"}, reference]}
        self.assertEqual(ranking.references(manifest, [source]), reference["reference"])
        for change in ("text", "partition", "label"):
            modified = deepcopy(manifest)
            if change == "text":
                modified["cases"][1]["candidates"][0]["text"] += "changed"
            elif change == "partition":
                modified["partitions"]["development"] = []
            else:
                modified["cases"][1]["reference"]["a"] = True
            with self.subTest(change=change), self.assertRaises(ValueError):
                ranking.references(modified, [source])

    def test_receiving_checks_exact_runtime_logits_and_token_bindings(self):
        row = dict(arm="r00", family_id="fixture", candidate_id="a", partition="development", body="fixture")
        rows, ctx = [row], {"run_id": "51", "source": "a" * 40}
        runtime = {"packages": {"torch": "fixture"}, "python_version": "fixture", "lock_sha256": "a" * 64}
        condition = {"runtime_condition": runtime}
        manifest = {"model_id": "fixture", "revision": "b" * 40, "prompt": {"prefix": "prefix", "suffix": "suffix"},
                    "assets": {"fixture.bin": {"bytes": 3, "sha256": "f" * 64}}}
        inputs = {"asset_manifest": manifest}
        record = {**ranking.wave.pending(rows)[0], "status": "validated", "elapsed_seconds": 0.5,
                  "yes_logit": "2.0", "no_logit": "1.0", "score": "1.0"}
        runtime_digest = hashlib.sha256(json.dumps(runtime, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
        unit = "liquid-ranking-stage-r00-51.service"
        report = dict(context=ctx, arm="r00", condition=ranking.CONDITION, plan_sha256=ranking.PLAN_HASHES["r00"],
                      input_sha256=ranking.category.INPUT_SHA256, status="completed", limits=ranking.LIMITS,
                      source_sha256=ranking.cpu.sha256(ranking.__file__), service_unit=unit, records=[record],
                      runtime_condition={**runtime, "observed_packages": runtime["packages"],
                                         "condition_digest": runtime_digest, "lock_bytes_verified_here": False},
                      install={"verified": True, "packages": runtime["packages"], "lock_sha256": runtime["lock_sha256"],
                               "python_version": "fixture", "bootstrap_excluded": ["pip"]},
                      model={"model_id": "fixture", "revision": "b" * 40},
                      asset_verification={"model_bytes_verified": True, "metadata_bytes_verified": True,
                                          "manifest_sha256": hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
                                          "verified_assets": manifest["assets"]},
                      runtime={"inference_completed_monotonic": 2, "inference_started_monotonic": 1}, **ranking.AUTHORITY)
        token = {"number": 1, "input_tokens": 3, "prefix_tokens": 1, "body_tokens": 1, "suffix_tokens": 1,
                 "encoding_digest": hashlib.sha256(b'{"ids":[1,2,3]}').hexdigest(),
                 "prompt_digest": hashlib.sha256(b"prefixfixturesuffix").hexdigest()}
        with tempfile.TemporaryDirectory() as directory, patch.object(ranking, "verify_plan"):
            work = Path(directory)
            for name, value in (("receipt.json", report), ("plan.json", {"rows": rows}),
                                ("supervision.json", {"unit": unit, "status": "passed", "cleanup_confirmed": True}),
                                ("tokenization.json", {"records": [token]})):
                ranking.cpu.checkpoint(work / name, value)
            self.assertEqual(ranking.received(work, "r00", ctx, rows, condition, inputs), report)
            for change in ({"source_sha256": "0" * 64}, {"write_authorized": True},
                           {"runtime_condition": {}}, {"status": "failed"},
                           {"asset_verification": {**report["asset_verification"], "manifest_sha256": "0" * 64}},
                           {"records": [{**record, "score": "2.0"}]}):
                ranking.cpu.checkpoint(work / "receipt.json", {**report, **change})
                with self.subTest(change=change), self.assertRaises(ValueError):
                    ranking.received(work, "r00", ctx, rows, condition, inputs)
            for change in ({"score": "1.00000000000000000001"},
                           {"yes_logit": "2.00000000000000000001"},
                           {"no_logit": "1.00000000000000000001"},
                           {"yes_logit": "2.0000000000000004"},
                           {"no_logit": "1.0000000000000002"},
                           {"yes_logit": "1e+100", "no_logit": "1e+100", "score": "0.0"},
                           {"score": "1"}, {"score": "1.00"}):
                noncanonical = {**record, **change}
                ranking.wave.verify_logits(noncanonical)
                ranking.cpu.checkpoint(work / "receipt.json", {**report, "records": [noncanonical]})
                original = (work / "receipt.json").read_bytes()
                with self.subTest(noncanonical=change), self.assertRaisesRegex(ValueError, "ranking_stage_native_float32"):
                    ranking.received(work, "r00", ctx, rows, condition, inputs)
                self.assertEqual((work / "receipt.json").read_bytes(), original)
            ranking.cpu.checkpoint(work / "receipt.json", report)
            invalid_tokens = [{key: value for key, value in token.items() if key != missing} for missing in token]
            invalid_tokens.extend({**token, key: value} for key in
                                  ("number", "input_tokens", "prefix_tokens", "body_tokens", "suffix_tokens")
                                  for value in (True, float(token[key]), 0, -1))
            invalid_tokens.extend(({**token, "number": 2}, {**token, "body_tokens": 2},
                                   {**token, "input_tokens": 4}, {**token, "input_tokens": 2049, "body_tokens": 2047},
                                   {**token, "ids": [1, 2, 3]}))
            invalid_tokens.extend({**token, "encoding_digest": value}
                                  for value in (None, True, 123, "a" * 63, "a" * 65, "A" * 64, "z" * 64))
            for invalid in invalid_tokens:
                ranking.cpu.checkpoint(work / "tokenization.json", {"records": [invalid]})
                original = (work / "tokenization.json").read_bytes()
                with self.subTest(token=invalid), self.assertRaisesRegex(ValueError, "ranking_stage_tokens"):
                    ranking.received(work, "r00", ctx, rows, condition, inputs)
                self.assertEqual((work / "tokenization.json").read_bytes(), original)

    def test_manifest_requires_original_artifacts_and_retains_optional_diagnostics(self):
        required = ("receipt.json", "plan.json", "supervision.json", "tokenization.json",
                    "install-report.json", "assets.json")
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            for name in required:
                ranking.cpu.checkpoint(work / name, {"inert_fixture": name})
            (work / "worker.log").write_bytes(b"inert optional diagnostic\n")
            files = {path.name: ranking.cpu.sha256(path) for path in work.iterdir()}
            manifest = dict(condition=ranking.CONDITION, files=files, **ranking.AUTHORITY)
            ranking.cpu.checkpoint(work / "manifest.json", manifest)
            before = {path.name: path.read_bytes() for path in work.iterdir()}
            ranking.verify_manifest(work)
            self.assertEqual({path.name: path.read_bytes() for path in work.iterdir()}, before)
            for missing in required:
                original = (work / missing).read_bytes()
                (work / missing).unlink()
                ranking.cpu.checkpoint(work / "manifest.json", {
                    **manifest, "files": {name: digest for name, digest in files.items() if name != missing}})
                with self.subTest(missing=missing), self.assertRaisesRegex(ValueError, "ranking_stage_manifest"):
                    ranking.verify_manifest(work)
                (work / missing).write_bytes(original)
            ranking.cpu.checkpoint(work / "manifest.json", manifest)
            ranking.verify_manifest(work)
            self.assertEqual({path.name: path.read_bytes() for path in work.iterdir()}, before)

    def test_canonical_equal_native_scores_preserve_the_frozen_tie(self):
        first = {"yes_logit": "2.0", "no_logit": "1.0", "score": "1.0"}
        second = deepcopy(first)
        ranking.verify_native_logits(first)
        ranking.verify_native_logits(second)
        result = ranking.rank_family(family(),
                                     dict(a=Decimal(first["score"]), b=Decimal(second["score"]),
                                          c=Decimal("0.0"), d=Decimal("-1.0")),
                                     dict(a=1, b=0, c=0, d=0))
        self.assertEqual(result["ranking"], ["a", "b", "c", "d"])
        self.assertEqual(result["tie_groups"], [["a", "b"]])
        self.assertTrue(result["top_tied"])
        self.assertIsNone(result["unique_winner"])
        self.assertEqual(result["mrr"], 1)
        self.assertEqual(first, second)
        for value in ("0.10000000149011612", "1.401298464324817e-45", "3.4028234663852886e+38", "-0.0"):
            native = {"yes_logit": value, "no_logit": "0.0", "score": value}
            original = deepcopy(native)
            with self.subTest(value=value):
                ranking.verify_native_logits(native)
                self.assertEqual(native, original)

    def test_development_selection_skips_other_partitions_before_text(self):
        row = family()
        source = {"families": [{**row, "partition": "development", "issues": [
            {"case_id": "fixture-A", **row["query"]}]},
            {"family_id": "held", "partition": "holdout", "candidates": "DO NOT READ"},
            {"family_id": "cal", "partition": "calibration", "candidates": "DO NOT READ"}]}
        source["families"][0].pop("query")
        self.assertEqual(ranking.development_families(source), [row])
        source["families"].append(deepcopy(source["families"][0]))
        with self.assertRaises(ValueError):
            ranking.development_families(source)

    def test_multi_positive_metrics_and_stable_ties(self):
        row = family()
        relevance = {"a": 0, "b": 1, "c": 1, "d": 0}
        result = ranking.rank_family(row, {key: Fraction(1) for key in relevance}, relevance)
        self.assertEqual(result["ranking"], ["a", "b", "c", "d"])
        self.assertTrue(result["top_tied"])
        self.assertIsNone(result["unique_winner"])
        self.assertEqual(result["mrr"], 0.5)
        self.assertEqual(result["recall_at_1"], 0)
        self.assertEqual(result["recall_at_2"], 0.5)
        self.assertEqual(result["recall_at_4"], 1)
        self.assertLess(result["ndcg_at_4"], 1)
        perfect = ranking.rank_family(row, {"a": 0, "b": 2, "c": 1, "d": -1}, relevance)
        self.assertEqual(perfect["ndcg_at_4"], 1)
        missing = ranking.rank_family(row, {"a": 1}, relevance)
        self.assertFalse(missing["complete"])
        self.assertIsNone(missing["mrr"])
        self.assertEqual(missing["observed_candidates"], 1)
        negative = ranking.rank_family(row, dict.fromkeys(relevance, 1), dict.fromkeys(relevance, 0))
        self.assertIsNone(negative["mrr"])
        self.assertIsNone(negative["ndcg_at_4"])
        self.assertFalse(negative["has_reference_match"])

    def test_full_text_lexical_baseline_uses_body_and_exact_fractions(self):
        scores = ranking.lexical_scores([family()], lambda text: set(text.split()))
        self.assertGreater(scores["a"], scores["b"])
        self.assertIsInstance(scores["a"], Fraction)

    def test_summary_retains_missing_pools_and_no_match_controls(self):
        first, second = family(), family()
        second["family_id"] = "second"
        for candidate in second["candidates"]:
            candidate["candidate_id"] += "2"
        targets = dict(a=1, b=0, c=0, d=0, a2=0, b2=0, c2=0, d2=0)
        result = ranking.rank_summary([first, second], {}, targets)
        self.assertEqual(result["positive_pools"], 1)
        self.assertEqual(result["no_match"]["planned"], 1)
        self.assertEqual(result["metrics"]["mrr"]["observed"], 0)
        self.assertEqual(result["metrics"]["mrr"]["all_planned_failure_zero_mean"], 0)
        self.assertEqual(result["metrics"]["mrr"]["frozen_mean_bounds"], [0, 1])
        self.assertFalse(result["no_match"]["ranking_quality_applicable"])

    def test_default_hold_precedes_source_assets_or_launch(self):
        with patch.object(ranking, "EXECUTION_ENABLED", False), \
                patch.object(ranking, "checked_sources") as source, \
                patch.object(ranking.subprocess, "run") as launch:
            with self.assertRaisesRegex(ValueError, "ranking_stage_execution_held"):
                ranking.run("r00")
        source.assert_not_called()
        launch.assert_not_called()

    @unittest.skipUnless(os.environ.get("RANKING_STAGE_CONSUMER"), "exact consumer checkout required")
    def test_exact_plans_are_paired_and_change_only_instruction(self):
        plans, _, inputs = ranking.plans()
        self.assertEqual({key: len(rows) for key, rows in plans.items()}, {"r00": 32, "r02": 32})
        for arm, rows in plans.items():
            ranking.verify_plan(arm, rows)
            for invalid in (rows[:-1], rows[::-1]):
                with self.assertRaises(ValueError):
                    ranking.verify_plan(arm, invalid)
        for old, new in zip(plans["r00"], plans["r02"], strict=True):
            self.assertEqual(old["pair_sha256"], new["pair_sha256"])
            self.assertEqual(old["candidate_id"], new["candidate_id"])
            self.assertEqual(old["body"].split("\n<Query>:")[1], new["body"].split("\n<Query>:")[1])
        self.assertEqual(inputs["runtime_lock"]["schema_version"], 1)


if __name__ == "__main__":
    unittest.main()
