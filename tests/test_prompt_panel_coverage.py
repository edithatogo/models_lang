"""Inventory reconciliation for the offline cross-model prompt-panel programme."""
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def test_catalogue_and_trial_queue_are_covered_without_admission():
    panel = load("catalog/prompt-panel-coverage.json")
    catalogue = load("catalog/candidates.json")
    queue = load("catalog/decision-trials.json")
    rows = panel["entries"]
    assert not panel["execution_enabled"]
    assert not panel["policy_changes_authorized"]
    assert not panel["promotion_authorized"]
    models = {row["model_id"]: row for row in rows if row["source"] == "producer_catalogue"}
    assert set(models) == {row["hf_model_id"] for row in catalogue["models"]}
    for item in catalogue["models"]:
        row = models[item["hf_model_id"]]
        assert row["revision"] == item.get("revision")
        assert row["catalogue_role"] == item["candidate_role"]
        assert row["comparison_roles"]
    drafters = {row["model_id"]: row for row in rows if row["source"] == "producer_drafters"}
    assert set(drafters) == {row["hf_model_id"] for row in catalogue["speculative_drafters"]}
    for item in catalogue["speculative_drafters"]:
        row = drafters[item["hf_model_id"]]
        assert row["revision"] == item.get("revision")
        assert row["target_id"] == item["target_id"]
        assert row["comparison_roles"] == ["speculative_drafter"]
        assert row["target_id"] in models
    ids = queue["candidate_ids"] + queue["baseline_candidate_ids"]
    assert ids == panel["producer_decision_trial_ids"]
    assert all("decision" in models[model_id]["comparison_roles"] for model_id in ids)


def test_source_scoped_inventory_and_comparison_semantics():
    panel = load("catalog/prompt-panel-coverage.json")
    rows = panel["entries"]
    contracts = panel["role_contracts"]
    assert len({(r["source"], r["entry"]) for r in rows}) == len(rows)
    for name, count in panel["source_entry_counts"].items():
        assert len([row for row in rows if row["source"] == name]) == count
    assert len({r["model_id"] for r in rows}) == panel["distinct_model_id_count"]
    assert set(panel["consumer_registry_roles"]) <= set(contracts)
    for row in rows:
        assert row["source"] in panel["sources"]
        assert set(row["comparison_roles"]) <= set(contracts)
        assert row["comparison_roles"]
        assert row["execution_enabled"] is False
        assert row["panel_result_status"] == "not_evaluated"
        assert row["revision"] is None or re.fullmatch("[0-9a-f]{40}", row["revision"])
    for source in panel["sources"].values():
        assert re.fullmatch("[0-9a-f]{40}", source["revision"])
        assert re.fullmatch("[0-9a-f]{40}", source["blob"])
    assert contracts["generative_decision"]["state"] == "prepared_logical"
    assert "no native-probability claim" in contracts["generative_decision"]["output"]
    assert contracts["reranking"]["state"] == "prepared_single_pair_only"
    assert contracts["clinical"]["state"] == "deferred_separate_scope"
    assert contracts["audio"]["state"] == "deferred_separate_scope"
