"""The queue cannot silently substitute unresolved or generative candidates."""
import copy
import json
import unittest

from training.decision_models.plan_trials import ROOT, build_plan


class DecisionTrialPlanTests(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads((ROOT / "catalog/candidates.json").read_text())
        self.queue = json.loads((ROOT / "catalog/decision-trials.json").read_text())
        self.identity = "baselabs/elephant-1"

    def test_all_requested_models_join_without_promoting_or_mutating_catalogue(self):
        before = copy.deepcopy(self.catalog)
        result = build_plan(self.catalog, self.queue)
        self.assertEqual({row["candidate_id"] for row in result["rows"]}, {
            "baselabs/mammoth-1", "baselabs/elephant-1",
            "nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16",
        })
        self.assertFalse(result["execution_enabled"])
        self.assertTrue(all(row["status"] == "queued_for_qualification" for row in result["rows"]))
        self.assertEqual(self.catalog, before)

    def test_selects_exact_id(self):
        result = build_plan(self.catalog, self.queue, self.identity)
        self.assertEqual([row["candidate_id"] for row in result["rows"]], [self.identity])

    def test_rejects_hosted_alias_substitution(self):
        with self.assertRaisesRegex(ValueError, "not enrolled"):
            build_plan(self.catalog, self.queue, "decision-models/baseten-elephant-9b-latest")

    def test_rejects_missing_or_floating_revision_in_candidate_or_baseline(self):
        for identity in (self.identity, self.queue["baseline_candidate_ids"][0]):
            for revision in (None, "main", "latest"):
                with self.subTest(identity=identity, revision=revision):
                    catalog = copy.deepcopy(self.catalog)
                    next(row for row in catalog["models"] if row["hf_model_id"] == identity)["revision"] = revision
                    with self.assertRaisesRegex(ValueError, "immutable"):
                        build_plan(catalog, self.queue)

    def test_rejects_duplicate_identity(self):
        self.catalog["models"].append(copy.deepcopy(self.catalog["models"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            build_plan(self.catalog, self.queue)

    def test_rejects_chat_contract(self):
        next(row for row in self.catalog["models"] if row["hf_model_id"] == self.identity)["output_contract"] = "chat-completions"
        with self.assertRaisesRegex(ValueError, "native decision"):
            build_plan(self.catalog, self.queue)

    def test_rejects_execution_and_context_limit_changes(self):
        self.queue["execution_enabled"] = True
        with self.assertRaisesRegex(ValueError, "cannot authorize"):
            build_plan(self.catalog, self.queue)
        self.queue["execution_enabled"] = False
        self.queue["comparison_conditions"]["common_input_limit_tokens"] = 131072
        with self.assertRaisesRegex(ValueError, "exceeds input"):
            build_plan(self.catalog, self.queue)


if __name__ == "__main__":
    unittest.main()
