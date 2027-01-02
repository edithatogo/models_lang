"""Agreement tests use tiny inert fixtures, never the pilot's actual annotations."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

import pytest

from tools import prompt_reference_agreement as agreement


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


@pytest.fixture
def fixture():
    inputs = {
        "dataset_id": "inert-agreement-fixture", "version": "1.0.0",
        "execution_enabled": False, "model_outputs_seen": False,
        "families": [
            {"family_id": f"F{index}", "partition": partition,
             "issues": [{"case_id": f"F{index}-{suffix}", "title": "Fixture",
                         "body": "Inert example."} for suffix in ("A", "B")],
             "candidates": ([{"candidate_id": f"C{number}", "title": "Fixture",
                              "body": "Inert candidate."} for number in (1, 2)]
                            if index != 2 else [])}
            for index, partition in enumerate(("development", "calibration", "holdout"), 1)
        ],
    }
    rubric = {
        "rubric_id": "inert-rubric", "version": "1.0.0",
        "category_definitions": {"bug": "Broken behavior.",
                                 "documentation": "Explanatory text.", "unknown": "Unresolved."},
        "applicability": {"yes": "In scope.", "no": "Out of scope.", "uncertain": "Unclear."},
        "completeness": {"complete": "Criteria present.", "incomplete": "Criteria absent.",
                         "not_applicable": "Not applicable.", "uncertain": "Unclear."},
        "abstention_expected": {"yes": "Needed.", "no": "Not needed.", "uncertain": "Unclear."},
        "duplicate_relation": {"same_outcome_same_scope": "Equivalent.",
                               "related_distinct": "Related.",
                               "broader_or_narrower": "Scope differs.", "unrelated": "Unrelated."},
        "completeness_task_id": "inert-auxiliary-completeness-v1",
        "completeness_compatibility": "Auxiliary only; no historical prompt mapping.",
    }
    categories = ("bug", "bug", "documentation", "documentation", "bug", "documentation")
    a = {
        "rater_id": "agent-a", "input_sha256": digest(encoded(inputs)),
        "rubric_sha256": digest(encoded(rubric)), "blinded_to_outputs": True,
        "independent_of_author": True, "method": "Independent inert fixture annotation.",
        "issues": {
            issue["case_id"]: {"category": category, "applicability": "yes",
                               "completeness": "complete", "abstention_expected": "no",
                               "reason": "Inert fixture reason."}
            for issue, category in zip(
                (i for family in inputs["families"] for i in family["issues"]), categories,
            )
        },
        "ranking": {
            "F1": {"C1": {"relation": "same_outcome_same_scope", "reason": "Inert reason."},
                   "C2": {"relation": "related_distinct", "reason": "Inert reason."}},
            "F3": {"C1": {"relation": "broader_or_narrower", "reason": "Inert reason."},
                   "C2": {"relation": "unrelated", "reason": "Inert reason."}},
        },
    }
    b = deepcopy(a)
    b["rater_id"] = "agent-b"
    b["issues"]["F1-B"]["category"] = "documentation"
    b["issues"]["F2-A"]["category"] = "bug"
    b["ranking"]["F3"]["C1"]["relation"] = "unrelated"
    b["ranking"]["F3"]["C2"]["relation"] = "broader_or_narrower"
    return inputs, rubric, a, b


def report(fixture):
    return agreement.build_report(*(encoded(value) for value in fixture))


def rebind(fixture):
    inputs, rubric, a, b = fixture
    for rater in (a, b):
        rater["input_sha256"] = digest(encoded(inputs))
        rater["rubric_sha256"] = digest(encoded(rubric))


def test_nominal_agreement_and_full_confusion_counts(fixture):
    result = report(fixture)
    category = result["agreement"]["category"]
    assert category["planned_observations"] == category["observed_pairs"] == 6
    assert category["agreed_pairs"] == 4
    assert category["disagreed_pairs"] == 2
    assert category["percent_agreement"] == pytest.approx(100 * 4 / 6)
    assert category["expected_agreement"] == pytest.approx(0.5)
    assert category["nominal_cohen_kappa"] == pytest.approx(1 / 3)
    assert category["disagreement_ids"] == ["F1-B", "F2-A"]
    assert category["confusion_counts"] == {
        "bug": {"bug": 2, "documentation": 1, "unknown": 0},
        "documentation": {"bug": 1, "documentation": 2, "unknown": 0},
        "unknown": {"bug": 0, "documentation": 0, "unknown": 0},
    }
    relation = result["agreement"]["candidate_relation"]
    assert relation["observed_pairs"] == 4
    assert relation["percent_agreement"] == 50
    assert relation["nominal_cohen_kappa"] == pytest.approx(1 / 3)
    assert relation["disagreement_ids"] == [
        {"family_id": "F3", "candidate_id": "C1"},
        {"family_id": "F3", "candidate_id": "C2"},
    ]


def test_population_counts_do_not_promote_presentations_to_independent_families(fixture):
    result = report(fixture)
    assert result["population"] == {
        "declared_families": 3, "issue_presentations": 6,
        "ranking_families": 2, "candidate_pairs": 4,
        "partitions": {
            "development": {"declared_families": 1, "issue_presentations": 2,
                            "ranking_families": 1, "candidate_pairs": 2},
            "calibration": {"declared_families": 1, "issue_presentations": 2,
                            "ranking_families": 0, "candidate_pairs": 0},
            "holdout": {"declared_families": 1, "issue_presentations": 2,
                        "ranking_families": 1, "candidate_pairs": 2},
        },
    }
    assert result["human_validation"] is False
    assert result["task_qualified"] is False
    assert result["native_execution"] is False
    assert result["model_calls"] == 0
    assert result["independent_sampling_established"] is False
    assert result["uncertainty_intervals"] is None
    assert "same AI family" in " ".join(result["limitations"])
    assert "self-reported" in result["independence_evidence"]


def test_auxiliary_annotation_tasks_and_constant_labels_are_explicit(fixture):
    result = report(fixture)
    assert set(result["agreement"]) == {
        "category", "auxiliary_applicability", "auxiliary_completeness",
        "abstention_expected", "candidate_relation",
    }
    for name in ("auxiliary_applicability", "auxiliary_completeness", "abstention_expected"):
        stats = result["agreement"][name]
        assert stats["observed_pairs"] == 6
        assert stats["percent_agreement"] == 100
        assert stats["expected_agreement"] == 1
        assert stats["nominal_cohen_kappa"] is None
        assert stats["kappa_undefined_reason"] == "chance_agreement_is_one"
    auxiliary = result["auxiliary_completeness"]
    assert auxiliary["task_id"] == "inert-auxiliary-completeness-v1"
    assert auxiliary["historical_prompt_mapping_admitted"] is False
    applicability = result["auxiliary_applicability"]
    assert applicability["task_id"] == "inert-rubric/applicability@1.0.0"
    assert applicability["rubric_field"] == "applicability"
    assert applicability["definitions"] == fixture[1]["applicability"]
    assert applicability["p02_primary_purpose_identifiability_mapping_admitted"] is False
    assert "maintenance-scope presence" in applicability["compatibility"]
    assert "primary purpose" in applicability["compatibility"]
    assert "primary maintenance purpose" not in applicability["compatibility"]


def test_reporting_auxiliary_applicability_does_not_rewrite_frozen_rubric(fixture):
    before = encoded(fixture[1])
    result = report(fixture)
    assert encoded(fixture[1]) == before
    assert result["rubric"]["sha256"] == digest(before)
    assert "applicability" not in result["agreement"]


@pytest.mark.parametrize("left,right,expected", [
    (("a", "b"), ("a", "b"), 1),
    (("a", "b"), ("b", "a"), -1),
    (("a", "a"), ("a", "b"), 0),
])
def test_kappa_handles_perfect_negative_and_unequal_marginal_agreement(left, right, expected):
    observations = [(str(index), a, b) for index, (a, b) in enumerate(zip(left, right))]
    stats = agreement.nominal_agreement(["a", "b"], observations)
    assert stats["nominal_cohen_kappa"] == expected


def test_valid_uncertainty_labels_are_observations(fixture):
    _, _, a, b = fixture
    for rater in (a, b):
        rater["issues"]["F1-A"].update({"category": "unknown", "applicability": "uncertain",
                                       "completeness": "uncertain", "abstention_expected": "uncertain"})
    result = report(fixture)
    for key in ("category", "auxiliary_applicability", "auxiliary_completeness", "abstention_expected"):
        assert result["agreement"][key]["observed_pairs"] == 6
    assert result["agreement"]["category"]["confusion_counts"]["unknown"]["unknown"] == 1


def test_no_candidate_pool_has_no_invented_ranking_success(fixture):
    inputs, _, a, b = fixture
    for family in inputs["families"]:
        family["candidates"] = []
    a["ranking"] = b["ranking"] = {}
    rebind(fixture)
    stats = report(fixture)["agreement"]["candidate_relation"]
    assert stats["planned_observations"] == stats["observed_pairs"] == 0
    assert stats["percent_agreement"] is None
    assert stats["nominal_cohen_kappa"] is None
    assert stats["kappa_undefined_reason"] == "no_observations"


@pytest.mark.parametrize("field", ["input_sha256", "rubric_sha256"])
def test_annotation_binding_requires_exact_bytes(fixture, field):
    fixture[3][field] = "0" * 64
    with pytest.raises(agreement.AgreementError, match=field):
        report(fixture)


def test_whitespace_only_source_changes_invalidate_binding(fixture):
    raw = [encoded(value) for value in fixture]
    raw[0] += b"\n"
    with pytest.raises(agreement.AgreementError, match="input_sha256"):
        agreement.build_report(*raw)


@pytest.mark.parametrize("change", ["same_id", "not_blind", "not_independent", "string_true", "empty_method"])
def test_rater_provenance_is_required(fixture, change):
    _, _, a, b = fixture
    if change == "same_id":
        b["rater_id"] = a["rater_id"]
    elif change == "not_blind":
        b["blinded_to_outputs"] = False
    elif change == "not_independent":
        b["independent_of_author"] = False
    elif change == "string_true":
        b["blinded_to_outputs"] = "true"
    else:
        b["method"] = " "
    with pytest.raises(agreement.AgreementError):
        report(fixture)


@pytest.mark.parametrize("change", ["missing_issue", "extra_issue", "missing_field", "extra_field",
                                    "empty_reason", "missing_family", "extra_family",
                                    "missing_candidate", "extra_candidate", "empty_pair_reason"])
def test_incomplete_or_unexpected_coverage_fails_instead_of_changing_denominators(fixture, change):
    b = fixture[3]
    if change == "missing_issue":
        del b["issues"]["F1-A"]
    elif change == "extra_issue":
        b["issues"]["other"] = deepcopy(b["issues"]["F1-A"])
    elif change == "missing_field":
        del b["issues"]["F1-A"]["category"]
    elif change == "extra_field":
        b["issues"]["F1-A"]["model_prediction"] = "bug"
    elif change == "empty_reason":
        b["issues"]["F1-A"]["reason"] = ""
    elif change == "missing_family":
        del b["ranking"]["F1"]
    elif change == "extra_family":
        b["ranking"]["other"] = deepcopy(b["ranking"]["F1"])
    elif change == "missing_candidate":
        del b["ranking"]["F1"]["C1"]
    elif change == "extra_candidate":
        b["ranking"]["F1"]["other"] = deepcopy(b["ranking"]["F1"]["C1"])
    else:
        b["ranking"]["F1"]["C1"]["reason"] = None
    with pytest.raises(agreement.AgreementError):
        report(fixture)


@pytest.mark.parametrize("field", ["category", "applicability", "completeness", "abstention_expected"])
def test_all_issue_label_spaces_come_from_frozen_rubric(fixture, field):
    fixture[3]["issues"]["F1-A"][field] = "not-in-the-rubric"
    with pytest.raises(agreement.AgreementError, match=field):
        report(fixture)


def test_candidate_relation_label_space_is_validated(fixture):
    fixture[3]["ranking"]["F1"]["C1"]["relation"] = "duplicate-ish"
    with pytest.raises(agreement.AgreementError, match="relation"):
        report(fixture)


@pytest.mark.parametrize("change", ["family_id", "case_id", "candidate_id", "partition", "no_issues",
                                    "no_families", "outputs_seen", "execution_enabled", "input_label"])
def test_ambiguous_or_invalid_frozen_populations_fail(fixture, change):
    inputs = fixture[0]
    if change == "family_id":
        inputs["families"][1]["family_id"] = "F1"
    elif change == "case_id":
        inputs["families"][1]["issues"][0]["case_id"] = "F1-A"
    elif change == "candidate_id":
        inputs["families"][0]["candidates"][1]["candidate_id"] = "C1"
    elif change == "partition":
        inputs["families"][0]["partition"] = "floating"
    elif change == "no_issues":
        inputs["families"][0]["issues"] = []
    elif change == "no_families":
        inputs["families"] = []
    elif change == "outputs_seen":
        inputs["model_outputs_seen"] = True
    elif change == "execution_enabled":
        inputs["execution_enabled"] = True
    else:
        inputs["families"][0]["issues"][0]["author_label"] = "bug"
    rebind(fixture)
    with pytest.raises(agreement.AgreementError):
        report(fixture)


@pytest.mark.parametrize("change", ["empty_labels", "empty_definition", "missing_auxiliary_id"])
def test_invalid_rubric_fails(fixture, change):
    rubric = fixture[1]
    if change == "empty_labels":
        rubric["category_definitions"] = {}
    elif change == "empty_definition":
        rubric["category_definitions"]["bug"] = ""
    else:
        del rubric["completeness_task_id"]
    rebind(fixture)
    with pytest.raises(agreement.AgreementError):
        report(fixture)


@pytest.mark.parametrize("raw", [b'{"rater_id":"a","rater_id":"b"}', b'{"value":NaN}', b'[]', b'{'])
def test_json_duplicate_keys_and_malformed_documents_are_rejected(fixture, raw):
    values = [encoded(value) for value in fixture]
    values[2] = raw
    with pytest.raises(agreement.AgreementError):
        agreement.build_report(*values)


def cli_arguments(tmp_path, fixture, output):
    names = ("inputs", "rubric", "rater-a", "rater-b")
    arguments = []
    for name, value in zip(names, fixture):
        path = tmp_path / f"{name}.json"
        path.write_bytes(encoded(value))
        arguments.extend((f"--{name}", str(path)))
    return arguments + ["--output", str(output)]


def test_cli_is_deterministic_and_binds_all_four_source_files(tmp_path, fixture, monkeypatch):
    output = tmp_path / "new" / "report.json"
    args = cli_arguments(tmp_path, fixture, output)
    monkeypatch.setattr(sys, "argv", ["prompt_reference_agreement.py", *args])
    assert agreement.main() == 0
    first = output.read_bytes()
    result = json.loads(first)
    assert result["inputs"]["sha256"] == digest(encoded(fixture[0]))
    assert result["rubric"]["sha256"] == digest(encoded(fixture[1]))
    assert result["raters"][0]["sha256"] == digest(encoded(fixture[2]))
    assert result["raters"][1]["sha256"] == digest(encoded(fixture[3]))
    assert result["reporter"]["sha256"] == digest(Path(agreement.__file__).read_bytes())
    args[-1] = str(tmp_path / "second.json")
    monkeypatch.setattr(sys, "argv", ["prompt_reference_agreement.py", *args])
    assert agreement.main() == 0
    assert (tmp_path / "second.json").read_bytes() == first


def test_cli_missing_or_invalid_rater_fails_without_report(tmp_path, fixture, monkeypatch, capsys):
    output = tmp_path / "report.json"
    args = cli_arguments(tmp_path, fixture, output)
    (tmp_path / "rater-b.json").unlink()
    monkeypatch.setattr(sys, "argv", ["prompt_reference_agreement.py", *args])
    assert agreement.main() != 0
    assert not output.exists()
    assert "agreement error" in capsys.readouterr().err
    fixture[3]["issues"] = {}
    (tmp_path / "rater-b.json").write_bytes(encoded(fixture[3]))
    assert agreement.main() != 0
    assert not output.exists()


@pytest.mark.parametrize("target", ["inputs.json", "rubric.json", "rater-a.json", "prior.json"])
def test_cli_refuses_to_replace_source_or_existing_evidence(tmp_path, fixture, monkeypatch, target):
    output = tmp_path / target
    args = cli_arguments(tmp_path, fixture, output)
    if not output.exists():
        output.write_bytes(b"Existing receipt\n")
    original = output.read_bytes()
    monkeypatch.setattr(sys, "argv", ["prompt_reference_agreement.py", *args])
    assert agreement.main() != 0
    assert output.read_bytes() == original


def test_actions_generates_actual_agreement_after_gate_and_preserves_artifact():
    path = Path(__file__).resolve().parents[1] / ".github/workflows/offline-tests.yml"
    workflow = path.read_text(encoding="utf-8")
    assert workflow.index("tools/check.py") < workflow.index("tools/prompt_reference_agreement.py")
    for text in ("--inputs", "--rubric", "--rater-a", "--rater-b", "--output",
                 "annotations/rater-a.json", "annotations/rater-b.json",
                 "maintenance-prompt-qualification-20261230",
                 "actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9",
                 "if-no-files-found: error"):
        assert text in workflow
