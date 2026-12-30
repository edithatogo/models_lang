"""Construction checks for an authored pilot; no models or benchmark scoring."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy

import jsonschema
import pytest

from models_lang_decisions.contract import ContractError
from models_lang_decisions.dataset import validate_dataset


ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "catalog/datasets/maintenance-prompt-qualification-20261230"


def read(name):
    return json.loads((HERE / name).read_bytes())


def test_build_is_deterministic_and_uses_existing_dataset_contract():
    builder = runpy.run_path(str(HERE / "build_dataset.py"))
    first = builder["canonical"](builder["build"]())
    assert first == builder["canonical"](builder["build"]())
    assert first == (HERE / "manifest.json").read_bytes()
    schema = json.loads((ROOT / "contracts/qualification-dataset.schema.json").read_bytes())
    jsonschema.Draft202012Validator(schema).validate(json.loads(first))


def test_all_families_variants_and_candidate_sets_are_preserved():
    source = read("source/inputs.json")
    manifest = read("manifest.json")
    assert len(source["families"]) == 36
    assert len(manifest["cases"]) == 88
    assert sum(bool(family["candidates"]) for family in source["families"]) == 16
    assert all(len(family["issues"]) == 2 for family in source["families"])
    assert all(len(family["candidates"]) in (0, 4) for family in source["families"])
    assert sum(len(family["candidates"]) for family in source["families"]) == 64
    assert len({case["groups"]["source"] for case in manifest["cases"]}) == 36
    assert set(manifest["partitions"]) == {"development", "calibration", "holdout"}
    assert all(manifest["partitions"].values())


def test_blind_inputs_contain_no_author_labels_or_model_outputs():
    source = read("source/inputs.json")
    assert source["model_outputs_seen"] is False
    assert source["execution_enabled"] is False
    for family in source["families"]:
        assert set(family) == {"family_id", "partition", "issues", "candidates"}
        for issue in family["issues"]:
            assert set(issue) == {"case_id", "title", "body"}
        for candidate in family["candidates"]:
            assert set(candidate) == {"candidate_id", "title", "body"}
    draft = read("source/draft-reference.json")
    assert draft["independently_adjudicated"] is False
    assert draft["model_outputs_seen"] is False
    categories = {row["category"] for row in draft["issues"].values()}
    assert categories == {"bug", "standard_update", "exemption_request", "feature_request",
                          "documentation", "question", "invalid", "spam", "unknown"}


def test_frozen_blind_bytes_and_draft_labels_are_separately_bound():
    freeze = read("input-freeze.json")
    assert freeze["model_outputs_seen"] is False
    assert freeze["author_labels_in_blind_bundle"] is False
    for filename, expected in freeze["files"].items():
        raw = (HERE / filename).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == expected["sha256"]
        assert len(raw) == expected["size_bytes"]
    assert "source/draft-reference.json" not in freeze["files"]
    assert read("manifest.json")["partitions"] == freeze["case_partitions"]


def test_family_related_content_never_crosses_a_partition():
    manifest = read("manifest.json")
    report = validate_dataset(manifest, ROOT)
    assert report["meaningful_retrieval_cases"] > 0
    assert report["no_relevant_controls"] == 4
    membership = {case_id: partition for partition, cases in manifest["partitions"].items()
                  for case_id in cases}
    family_partitions = {}
    for case in manifest["cases"]:
        partition = membership[case["case_id"]]
        family = case["groups"]["family"]
        assert family_partitions.setdefault(family, partition) == partition
    changed = deepcopy(manifest)
    case = changed["cases"][0]
    old_partition = membership[case["case_id"]]
    new_partition = next(name for name in changed["partitions"] if name != old_partition)
    changed["partitions"][old_partition].remove(case["case_id"])
    changed["partitions"][new_partition].append(case["case_id"])
    with pytest.raises(ContractError, match="dataset_group_leakage"):
        validate_dataset(changed, ROOT)


def test_blind_freeze_has_an_exact_preserved_external_target():
    raw = (HERE / "blind-bundle-freeze.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == read("input-freeze.json")["blind_bundle_freeze_sha256"]


def test_adjudicated_version_preserves_authored_references_and_partitions():
    builder = runpy.run_path(str(HERE / "build_dataset.py"))
    authored = (HERE / "manifest.json").read_bytes()
    value = builder["build_adjudicated"]()
    assert builder["canonical"](value) == (HERE / "adjudicated-manifest-v1.1.0.json").read_bytes()
    assert value["version"] == "1.1.0"
    assert len(value["adjudication"]["records"]) == len(value["cases"]) == 88
    assert value["adjudication"]["origin"] == "independent_declared"
    assert value["partitions"] == json.loads(authored)["partitions"]
    assert (HERE / "manifest.json").read_bytes() == authored
    report = validate_dataset(value, ROOT)
    assert "labels_not_independently_adjudicated" not in report["blockers"]
    assert "adjudication_incomplete" not in report["blockers"]
    assert report["status"] == "blocked"
    assert report["task_qualified"] is False


def test_adjudication_binding_cannot_be_relabelled_without_new_evidence():
    builder = runpy.run_path(str(HERE / "build_dataset.py"))
    value = builder["build_adjudicated"]()
    value["cases"][0]["reference"]["category"] = "question"
    with pytest.raises(ContractError, match="dataset_adjudication_binding"):
        validate_dataset(value, ROOT)


def test_pilot_stays_unqualified_and_does_not_relax_resource_or_policy_gates():
    manifest = read("manifest.json")
    report = validate_dataset(manifest, ROOT)
    assert report["status"] == "blocked"
    assert report["task_qualified"] is False
    assert report["execution_authorized"] is False
    assert report["deployment_authorized"] is False
    assert {"primary_tolerances_incomplete", "resource_budgets_incomplete",
            "independent_sample_size_not_established", "configuration_not_frozen"} <= set(report["blockers"])
    assert manifest["protocol"]["sample_size"]["planned_holdout_groups"] == 385
    assert manifest["protocol"]["resource_budgets"]["max_spend_usd"] == 0
    assert manifest["protocol"]["final_holdout_used"] is False
    assert "holdout" not in manifest["protocol"]["optimisation_partitions"]
