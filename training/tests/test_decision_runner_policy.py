"""Free public trials must not fall back to paid or private execution."""
import copy
import json
import unittest

from training.decision_models.plan_trials import ROOT, build_plan
from training.decision_models.runner_policy import FREE_PUBLIC_POLICY, validate_policy, verify_github_context


class FreePublicRunnerPolicyTests(unittest.TestCase):
    def setUp(self):
        self.policy = copy.deepcopy(FREE_PUBLIC_POLICY)
        self.event = {"repository": {"private": False, "visibility": "public",
                                     "full_name": "edithatogo/models_lang"}}
        self.environment = {"GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "github-hosted",
                            "DECISION_RUNNER_LABEL": "ubuntu-24.04",
                            "GITHUB_REPOSITORY": "edithatogo/models_lang", "GITHUB_RUN_ID": "12345"}

    def test_all_candidate_plans_preserve_zero_spend_and_no_dispatch(self):
        catalog = json.loads((ROOT / "catalog/candidates.json").read_text())
        queue = json.loads((ROOT / "catalog/decision-trials.json").read_text())
        result = build_plan(catalog, queue)
        self.assertEqual(result["runner_policy"], self.policy)
        self.assertEqual(len(result["rows"]), 3)
        self.assertFalse(result["execution_enabled"])
        self.assertTrue(all(not row["execution_enabled"] for row in result["rows"]))
        result["runner_policy"]["allowed_routes"].append("paid")
        self.assertEqual(queue["runner_policy"], self.policy)

    def test_spend_credit_private_or_identity_fallbacks_are_rejected(self):
        changes = [("maximum_spend_usd", 5), ("maximum_spend_usd", False),
                   ("maximum_spend_usd", "0"), ("paid_fallback", True),
                   ("prepaid_credits", True), ("private_repository_minutes", True),
                   ("public_runners_only", False), ("self_hosted_runners", True),
                   ("quota_identity_rotation", True), ("new_paid_storage", True),
                   ("quota_or_capacity_exhaustion", "retry"), ("unknown_cost_or_quota", "allow")]
        for key, value in changes:
            with self.subTest(key=key, value=value):
                altered = copy.deepcopy(self.policy)
                altered[key] = value
                with self.assertRaises(ValueError):
                    validate_policy(altered)

    def test_missing_or_additional_provider_policy_fails_closed(self):
        for value in [None, {}, {**self.policy, "allow_hf_jobs": True},
                      {**self.policy, "allowed_routes": self.policy["allowed_routes"] + ["hf_jobs"]}]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_policy(value)

    def test_public_standard_ci_receipt_never_claims_inference(self):
        receipt = verify_github_context(self.event, self.environment)
        self.assertEqual(receipt["maximum_spend_usd"], 0)
        self.assertFalse(receipt["inference_executed"])
        self.assertEqual(receipt["run_url"], "https://github.com/edithatogo/models_lang/actions/runs/12345")

    def test_private_missing_or_ambiguous_visibility_is_rejected(self):
        for repository in [{}, {"private": False}, {"private": 0, "visibility": "public"},
                           {"private": True, "visibility": "private"},
                           {"private": False, "visibility": "internal"}]:
            with self.subTest(repository=repository), self.assertRaises(ValueError):
                verify_github_context({"repository": repository}, self.environment)
        with self.assertRaises(ValueError):
            verify_github_context(None, self.environment)

    def test_local_private_larger_or_self_hosted_context_is_rejected(self):
        for key, value in [("RUNNER_ENVIRONMENT", "self-hosted"),
                           ("DECISION_RUNNER_LABEL", "gpu-a100"),
                           ("DECISION_RUNNER_LABEL", "ubuntu-24.04-large"),
                           ("GITHUB_REPOSITORY", "other/private-repo"),
                           ("GITHUB_ACTIONS", "false"), ("GITHUB_RUN_ID", "")]:
            with self.subTest(key=key, value=value):
                with self.assertRaises(ValueError):
                    verify_github_context(self.event, {**self.environment, key: value})

    def test_paid_proposal_is_cancelled_and_original_quota_ledger_preserved(self):
        evidence = ROOT / "conductor/tracks/local-model-qualification_20261108/evidence/pinned-native-canaries-20261216"
        cost = json.loads((evidence / "jobs/cost-control.json").read_text())
        self.assertEqual(cost["authorization_status"], "cancelled_free_public_only")
        self.assertEqual(cost["compute_budget_cap_usd"], 0)
        self.assertEqual(cost["maximum_jobs"], 0)
        self.assertEqual(cost["jobs_launched"], 0)
        ledger = json.loads((evidence / "research/external-attempt-ledger.json").read_text())
        self.assertTrue(ledger["halted"])
        self.assertEqual(len(ledger["attempts"]), 4)
        self.assertEqual(sum(row["outcome"] == "response" for row in ledger["attempts"]), 3)


if __name__ == "__main__":
    unittest.main()
