"""Authored inert fixtures only; no preserved historical cohort is scored here."""
from copy import deepcopy
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import Mock, patch

from models_lang_decisions.contract import digest_request
from training import historical_ranking_fulltext as diagnostic


def fixture():
    families, targets = [], {}
    for name, positive in (("positive", True), ("control", False)):
        family = {"family_id": name, "query": {"title": "Common title", "body": "alpha beta"},
                  "candidates": [{"candidate_id": name + key, "title": "Common title", "body": body}
                                 for key, body in (("a", "gamma"), ("b", "alpha beta"),
                                                   ("c", "delta"), ("d", "epsilon"))]}
        families.append(family)
        targets.update({row["candidate_id"]: int(positive and i == 1)
                        for i, row in enumerate(family["candidates"])})
    rows = [{"id": candidate["candidate_id"], "panel": panel, "body": "Authored fixture",
             "pair_sha256": digest_request({"query": family["query"],
                 "document": {key: candidate[key] for key in ("title", "body")}}),
             "status": "validated", "elapsed_seconds": 0.01, "no_logit": "0.0",
             "yes_logit": "2.0" if candidate["candidate_id"].endswith("b") else "1.0",
             "score": "2.0" if candidate["candidate_id"].endswith("b") else "1.0"}
            for family in families for candidate in family["candidates"] for panel in diagnostic.PANELS]
    return families, targets, rows


def terms(text):
    return set(re.findall(r"[a-z0-9]{2,}", text))


def paired_fixture(old, new, groups):
    assert set(old) == set(new) == set(groups)
    values = [new[key] - old[key] for key in groups if old[key] is not None and new[key] is not None]
    return {"planned": len(groups), "complete_pairs": len(values), "missing_pairs": len(groups) - len(values),
            "difference": math.fsum(values) / len(values) if values else None, "confidence_interval": None,
            "protocol_timing": "development_analysis_specified_after_collection"}


class HistoricalFulltextTests(unittest.TestCase):
    def test_context_allows_public_pr_analysis_and_refuses_other_routes(self):
        event = {"repository": {"id": 1255096671, "full_name": "edithatogo/models_lang",
                                 "visibility": "public", "private": False, "fork": False}}
        environment = {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": "edithatogo/models_lang",
                       "GITHUB_REPOSITORY_ID": "1255096671", "GITHUB_EVENT_NAME": "pull_request",
                       "GITHUB_REF": "refs/pull/999/merge", "GITHUB_SHA": "a" * 40,
                       "GITHUB_RUN_ID": "51", "GITHUB_RUN_ATTEMPT": "2", "RUNNER_ENVIRONMENT": "github-hosted",
                       "RUNNER_OS": "Linux", "GITHUB_WORKFLOW": "Offline validation",
                       "GITHUB_WORKFLOW_REF": "edithatogo/models_lang/.github/workflows/offline-tests.yml@refs/pull/999/merge"}
        self.assertEqual(diagnostic.context(event, environment, "a" * 40)["run_attempt"], 2)
        for change in ({"GITHUB_ACTIONS": "false"}, {"GITHUB_REPOSITORY_ID": "1"},
                       {"GITHUB_SHA": "b" * 40}, {"GITHUB_EVENT_NAME": "schedule"},
                       {"RUNNER_ENVIRONMENT": "self-hosted"}, {"GITHUB_WORKFLOW": "Other workflow"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                diagnostic.context(event, {**environment, **change}, "a" * 40)
        with self.assertRaises(ValueError):
            diagnostic.context({"repository": {**event["repository"], "private": True}}, environment, "a" * 40)

    def test_local_execution_refuses_before_historical_inputs_are_read(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(diagnostic, "load_inputs") as load:
            with self.assertRaisesRegex(ValueError, "actions_only"):
                diagnostic.run(Path("unused"), Path("unused-output"))
        load.assert_not_called()

    def test_every_native_slot_pair_and_canonical_margin_is_required(self):
        families, _, rows = fixture()
        original = deepcopy(rows)
        scores = diagnostic.native_scores(families, rows)
        self.assertEqual(scores["R00"]["positiveb"], Decimal("2.0"))
        self.assertEqual(rows, original)
        invalid = [rows[:-1], rows[::-1], [rows[1], *rows[1:]]]
        invalid.extend([{**rows[0], **change}, *rows[1:]] for change in (
            {"pair_sha256": "0" * 64}, {"status": "failed"}, {"panel": "R04"},
            {"score": "1.00000000000000000001"}, {"yes_logit": "2.0", "score": "1.0"},
            {"elapsed_seconds": True}, {"elapsed_seconds": 61}))
        for index, changed in enumerate(invalid):
            with self.subTest(index=index), self.assertRaises(ValueError):
                diagnostic.native_scores(families, changed)

    def test_fulltext_changes_comparator_and_retains_ties_and_no_match_denominator(self):
        families, targets, rows = fixture()
        scores = diagnostic.native_scores(families, rows)
        paired = Mock(side_effect=paired_fixture)
        result = diagnostic.analyse(families, targets, scores, terms, paired)
        title = result["systems"]["title_lexical"]
        full = result["systems"]["fulltext_lexical"]
        self.assertTrue(title["families"]["positive"]["top_tied"])
        self.assertIsNone(title["families"]["positive"]["unique_winner"])
        self.assertEqual(title["families"]["positive"]["ranking"], ["positive" + key for key in "abcd"])
        self.assertEqual(title["families"]["positive"]["mrr"], 0.5)
        self.assertEqual(full["families"]["positive"]["mrr"], 1)
        self.assertEqual(result["comparisons"]["R00_vs_title_lexical"]["mrr"]["difference"], 0.5)
        self.assertEqual(result["comparisons"]["R00_vs_fulltext_lexical"]["mrr"]["difference"], 0)
        self.assertEqual(title["no_match"]["planned"], 1)
        self.assertIsNone(title["families"]["control"]["mrr"])
        for call in paired.call_args_list:
            self.assertEqual(call.args[2], {"positive": "positive"})
        self.assertEqual(result, diagnostic.analyse(families, targets, scores, terms, paired_fixture))
        self.assertIsInstance(diagnostic.title_scores(families, terms)["positivea"], Fraction)

    def test_multiple_positives_keep_rank_one_distinct_from_recall(self):
        families, targets, _ = fixture()
        targets["positivec"] = 1
        scores = {panel: {row["candidate_id"]: Decimal(3 if row["candidate_id"].endswith("b")
                                                  else 2 if row["candidate_id"].endswith("c") else 1)
                          for family in families for row in family["candidates"]} for panel in diagnostic.PANELS}
        result = diagnostic.analyse(families, targets, scores, terms, paired_fixture)
        family = result["systems"]["R00"]["families"]["positive"]
        self.assertEqual(family["rank_one"], 1)
        self.assertEqual(family["recall_at_1"], 0.5)
        self.assertEqual(family["recall_at_2"], 1)
        self.assertEqual(family["ndcg_at_4"], 1)
        self.assertEqual(result["systems"]["R00"]["metrics"]["mrr"]["planned"], 1)

    def test_partial_toy_scores_retain_missing_family_and_paired_denominators(self):
        families, targets, rows = fixture()
        scores = diagnostic.native_scores(families, rows)
        del scores["R00"]["positivea"]
        result = diagnostic.analyse(families, targets, scores, terms, paired_fixture)
        metric = result["systems"]["R00"]["metrics"]["mrr"]
        self.assertEqual((metric["planned"], metric["observed"], metric["missing"]), (1, 0, 1))
        self.assertEqual(metric["frozen_mean_bounds"], [0, 1])
        paired = result["comparisons"]["R00_vs_fulltext_lexical"]["mrr"]
        self.assertEqual((paired["planned"], paired["complete_pairs"], paired["missing_pairs"]), (1, 0, 1))
        self.assertIsNone(paired["family_differences"]["positive"]["difference"])

    def test_historical_parity_checks_per_family_values_and_denominators(self):
        families, targets, rows = fixture()
        systems = diagnostic.analyse(families, targets, diagnostic.native_scores(families, rows), terms, paired_fixture)["systems"]
        old = {}
        fields = ("complete", "planned_candidates", "observed_candidates", "has_reference_match", "ranking",
                  "tie_groups", "top_tied", "unique_winner", "rank_one", "mrr")
        for name in ("title_lexical", *diagnostic.PANELS):
            row = systems[name]
            old["lexical" if name == "title_lexical" else name] = {
                "families": {key: {**{field: value[field] for field in fields}, "ndcg": value["ndcg_at_4"]}
                             for key, value in row["families"].items()},
                "metrics": {old_name: {key: value for key, value in row["metrics"][new_name].items()
                                      if key != "all_planned_failure_zero_mean"}
                            for old_name, new_name in (("rank_one", "rank_one"), ("mrr", "mrr"), ("ndcg", "ndcg_at_4"))},
                "no_match": {key: row["no_match"][key] for key in ("planned", "complete", "ranking_quality_applicable")}}
        diagnostic.verify_historical_parity(systems, old)
        for kind in ("family", "null", "denominator", "tie"):
            changed = deepcopy(old)
            if kind == "family":
                changed["R00"]["families"]["positive"]["mrr"] = 0.5
            elif kind == "null":
                changed["R00"]["families"]["control"]["mrr"] = 1
            elif kind == "denominator":
                changed["R00"]["metrics"]["mrr"]["planned"] = 2
            else:
                changed["lexical"]["families"]["positive"]["unique_winner"] = "positivea"
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                diagnostic.verify_historical_parity(systems, changed)

    def test_exact_input_bytes_are_bounded_and_never_rewritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.json"
            raw = b'{"authored_fixture":true}\n'
            path.write_bytes(raw)
            binding = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
            self.assertEqual(diagnostic.read_bound(path, binding), raw)
            self.assertEqual(path.read_bytes(), raw)
            for invalid in ({**binding, "bytes": len(raw) - 1}, {**binding, "sha256": "0" * 64}):
                with self.assertRaises(ValueError):
                    diagnostic.read_bound(path, invalid)

    def test_proposed_reference_identity_and_complete_candidate_inventory_are_required(self):
        families, targets, _ = fixture()
        reference = {"label_origin": "author_proposed_not_independently_adjudicated",
                     "independently_adjudicated": False, "held_out": False,
                     "families": {family["family_id"]: {
                         "review_status": "pending_independent_adjudication", "relations": {
                             row["candidate_id"]: "same_outcome_same_scope" if targets[row["candidate_id"]] else "related_distinct"
                             for row in family["candidates"]}} for family in families}}
        self.assertEqual(diagnostic.reference_targets(families, reference), targets)
        for field, value in (("held_out", True), ("independently_adjudicated", True), ("label_origin", "independent")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                diagnostic.reference_targets(families, {**reference, field: value})
        changed = deepcopy(reference)
        changed["families"]["positive"]["relations"].pop("positivea")
        with self.assertRaises(ValueError):
            diagnostic.reference_targets(families, changed)

    def test_failed_binding_preserves_full_planned_denominators_without_metrics_or_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            event = base / "event.json"
            event.write_text("{}")
            output = base / "result"
            environment = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_PATH": str(event), "RUNNER_TEMP": str(base)}
            with patch.dict(os.environ, environment, clear=True), \
                    patch.object(diagnostic.subprocess, "check_output", return_value=b""), \
                    patch.object(diagnostic.replay.wave, "checkout", return_value="a" * 40), \
                    patch.object(diagnostic, "context", return_value={"run_id": "inert-fixture"}), \
                    patch.object(diagnostic, "load_inputs", side_effect=ValueError("historical_input_identity")):
                result = diagnostic.run(base / "unused-consumer", output)
                self.assertEqual(result["status"], "held")
                self.assertEqual(result["denominators"], diagnostic.DENOMINATORS)
                self.assertEqual(result["usable_native_scores"], 0)
                self.assertIsNone(result["analysis"])
                self.assertFalse(result["historical_parity_verified"])
                self.assertEqual(result["new_model_calls"], 0)
                self.assertEqual(set(result["expected_input_bindings"]), set(diagnostic.BINDINGS) | {"original_archive"})
                resources = result["analysis_resources"]
                self.assertGreaterEqual(resources["wall_seconds"], 0)
                self.assertGreaterEqual(resources["process_cpu_seconds"], 0)
                self.assertEqual(resources["timing_scope"], "input_verification_and_comparison")
                self.assertIsNone(resources["model_token_usage"])
                self.assertIsNone(resources["monetary_cost_usd"])
                original = (output / "report.json").read_bytes()
                manifest = json.loads((output / "manifest.json").read_bytes())
                self.assertEqual(manifest["files"]["report.json"]["sha256"], hashlib.sha256(original).hexdigest())
                with self.assertRaises(FileExistsError):
                    diagnostic.run(base / "unused-consumer", output)
                self.assertEqual((output / "report.json").read_bytes(), original)

    def test_input_binding_failure_identifies_the_source_before_later_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            (base / "fixture.json").write_bytes(b"{}")
            with patch.object(diagnostic, "ROOT", base), \
                    patch.object(diagnostic, "consumer_helpers", return_value={"evaluation": Mock()}), \
                    patch.object(diagnostic, "BINDINGS", {"inputs": ("fixture.json", 2, "0" * 64)}):
                with self.assertRaisesRegex(ValueError, "historical_input_identity_inputs"):
                    diagnostic.load_inputs(base / "unused-consumer")

    @unittest.skipUnless(os.environ.get("HISTORICAL_RANKING_CONSUMER"), "exact protected source checkout required")
    def test_pinned_helper_import_and_authored_pair_fixture_only(self):
        consumer = Path(os.environ["HISTORICAL_RANKING_CONSUMER"])
        helper = diagnostic.consumer_helpers(consumer)["evaluation"]
        self.assertEqual(Path(helper.__file__).resolve().parent, (consumer / "scripts").resolve())
        result = helper.paired_difference({"a": 0.0, "b": 1.0}, {"a": 1.0, "b": 1.0}, {"a": "a", "b": "b"})
        self.assertEqual(result["difference"], 0.5)
        self.assertEqual(result["planned_families"], 2)
        self.assertEqual(result["protocol_timing"], "development_analysis_specified_after_collection")


if __name__ == "__main__":
    unittest.main()
