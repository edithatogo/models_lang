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



class SpeculativeDiscoveryCatalogueTests(unittest.TestCase):
    """Discovery metadata must not turn drafters into executable models."""

    def setUp(self):
        self.catalog = json.loads((ROOT / "catalog/candidates.json").read_text())

    def test_lfm3_target_and_drafter_identities_are_distinct_and_pinned(self):
        targets = {
            row["hf_model_id"]: row for row in self.catalog["models"]
            if row["hf_model_id"] in {
                "LiquidAI/LFM3-1.7B", "LiquidAI/LFM3-VL-2B",
                "LiquidAI/LFM3-1.7B-GGUF", "LiquidAI/LFM3-VL-2B-GGUF",
            }
        }
        self.assertEqual(len(targets), 4)
        drafters = self.catalog["speculative_drafters"]
        self.assertEqual(len(drafters), 8)
        self.assertEqual(len({row["hf_model_id"] for row in drafters}), 8)
        self.assertTrue({row["hf_model_id"] for row in drafters}.isdisjoint(
            {row["hf_model_id"] for row in self.catalog["models"]}
        ))
        for row in drafters:
            with self.subTest(drafter=row["hf_model_id"]):
                target = targets[row["target_id"]]
                self.assertEqual(row["target_revision"], target["revision"])
                self.assertEqual(row["representation"], target["representation"])
                self.assertEqual(row["target_family"], target["target_family"])
                self.assertEqual(row["role"], "speculative_drafter")
                self.assertIn(row["method"], {"dflash2", "dspark"})
        self.assertEqual(
            {(row["target_id"], row["method"]) for row in drafters},
            {(target, method) for target in targets for method in ("dflash2", "dspark")},
        )

    def test_discovered_assets_are_not_runtime_or_licence_admission(self):
        rows = [
            row for row in self.catalog["models"] if row.get("target_family")
        ] + self.catalog["speculative_drafters"]
        self.assertEqual(len(rows), 12)
        for row in rows:
            with self.subTest(candidate=row["hf_model_id"]):
                self.assertRegex(row["revision"], r"^[0-9a-f]{40}$")
                self.assertIn(row["revision"], row["model_card"])
                self.assertFalse(row["licence_review_completed"])
                self.assertFalse(row["model_qualified"])
                self.assertFalse(row["execution_enabled"])
                self.assertEqual(row["device_runtime_qualification"], [])
                self.assertEqual(row["asset_verification"], "publisher_metadata_only")
                self.assertEqual(row["licence_expression"], "LicenseRef-LFM-Open-1.0")
                self.assertTrue(row["assets"])
                for asset in row["assets"]:
                    self.assertRegex(asset["hub_oid"], r"^[0-9a-f]{40}$")
                    self.assertGreater(asset["size_bytes"], 0)
                    self.assertNotIn("sha256", asset)

    def test_vision_gguf_requires_a_separately_observed_projector(self):
        row = next(row for row in self.catalog["models"]
                   if row["hf_model_id"] == "LiquidAI/LFM3-VL-2B-GGUF")
        self.assertTrue(row["projection_required_for_vision"])
        self.assertTrue(any(asset["path"].startswith("mmproj-") for asset in row["assets"]))


if __name__ == "__main__":
    unittest.main()
