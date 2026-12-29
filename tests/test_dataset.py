"""Fictional software fixtures test dataset gates, never label independence."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy

import jsonschema
import pytest

from models_lang_decisions.contract import ContractError, canonical_bytes
from models_lang_decisions.dataset import freeze_dataset, main, validate_dataset


ROOT = Path(__file__).resolve().parents[1]


def digest(value):
    return hashlib.sha256(value).hexdigest()


def file_ref(root, name, text):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return {"path": name, "sha256": digest(path.read_bytes()), "size_bytes": path.stat().st_size}


@pytest.fixture
def manifest(tmp_path):
    source = file_ref(tmp_path, "source.txt", "Fictional authored software test material only.\n")
    licence = file_ref(tmp_path, "licence.txt", "Fictional test rights declaration only.\n")
    procedure = file_ref(tmp_path, "procedure.md", "Two independent blinded annotations, resolve disagreements and record evidence.\n")
    case = {"case_id": "case-a", "source_id": "source-a", "input": "Parser empty input exception",
            "input_sha256": digest(b"Parser empty input exception"), "definition_id": "decision-v1",
            "groups": {"source": "source-group-a", "family": "family-a", "related": "related-a"},
            "reference": {"disposition": "review"}, "candidates": [], "metadata": {"fictional": True}}
    metric = {"metric_id": "error_fraction", "version": "1.0.0", "definition": "Incorrect / all planned cases; missing predictions remain in the denominator.",
              "unit": "ratio", "range": [0, 1], "direction": "minimize", "denominator": "all planned cases"}
    return {"schema_version": 1, "dataset_id": "fictional-test", "version": "1.0.0",
            "sources": [{"source_id": "source-a", "uri": "https://example.invalid/source", "revision": "a" * 40,
                         "content": source, "licence_id": "fictional-software-test", "licence": licence,
                         "rights_scope": "software test only"}],
            "label_definitions": {"decision-v1": {"version": "1.0.0", "task_type": "structured_decision",
                                                   "description": "Route a benign maintenance item.",
                                                   "required": ["disposition"], "fields": {"disposition": ["review", "reject"]}}},
            "adjudication": {"origin": "authored", "procedure": procedure, "records": []},
            "cases": [case], "partitions": {"development": ["case-a"], "calibration": [], "holdout": []},
            "leakage_review": "Exact normalized and trigram similarity are screening only; manually audit paraphrases and source relationships.",
            "protocol": {"primary": [metric], "secondary": [], "error_tolerances": [{"metric_id": "error_fraction", "lower": 0, "upper": 0.05}],
                         "resource_budgets": {"max_latency_seconds": 1, "max_peak_rss_bytes": 1024, "max_total_seconds": 10, "max_spend_usd": 0},
                         "sample_size": {"planned_holdout_groups": 0, "rationale": "Software fixtures are not an independent qualification sample.", "claim": "development_only"},
                         "optimisation_partitions": ["development", "calibration"], "final_holdout_used": False,
                         "configuration_freeze": None},
            "limitations": ["Authored software fixture; no real adjudication or model observations."]}


def add_case(value, identity, text, partition="development"):
    case = deepcopy(value["cases"][0])
    case.update(case_id=identity, input=text, input_sha256=digest(text.encode()))
    case["groups"] = {key: identity + "-" + key for key in case["groups"]}
    value["cases"].append(case)
    value["partitions"][partition].append(identity)
    return case


def test_authored_development_is_valid_but_blocked_from_qualification(manifest, tmp_path):
    report = validate_dataset(manifest, tmp_path)
    assert report["status"] == "blocked"
    assert report["partitions"] == {"development": 1, "calibration": 0, "holdout": 0}
    assert "labels_not_independently_adjudicated" in report["blockers"]
    assert report["independent_labels_authenticated"] is False
    assert report["task_qualified"] is False
    assert report["deployment_authorized"] is False


@pytest.mark.parametrize("change,reason", [
    (lambda m: m["cases"].append(deepcopy(m["cases"][0])), "dataset_duplicate_case"),
    (lambda m: m["partitions"]["holdout"].append("case-a"), "dataset_partition_membership"),
    (lambda m: m["partitions"]["development"].append("unknown"), "dataset_partition_membership"),
    (lambda m: m["cases"][0].update(input="Changed"), "dataset_input_changed"),
    (lambda m: m["cases"][0]["reference"].update(disposition="invented"), "dataset_reference_value"),
    (lambda m: m["protocol"].update(optimisation_partitions=["holdout"]), "dataset_holdout_optimisation"),
    (lambda m: m["protocol"].update(final_holdout_used=True), "dataset_unfrozen_holdout_use"),
    (lambda m: m["protocol"]["resource_budgets"].update(max_latency_seconds=float("nan")), "dataset_number"),
    (lambda m: m["protocol"]["error_tolerances"][0].update(upper=1.5), "dataset_tolerance"),
])
def test_invalid_manifest_is_rejected(manifest, tmp_path, change, reason):
    change(manifest)
    with pytest.raises(ContractError, match=reason):
        validate_dataset(manifest, tmp_path)


@pytest.mark.parametrize("group", ["source", "family", "related"])
def test_each_declared_group_must_be_disjoint(manifest, tmp_path, group):
    case = add_case(manifest, "case-b", "Unrelated installation documentation", "holdout")
    case["groups"][group] = manifest["cases"][0]["groups"][group]
    with pytest.raises(ContractError, match="dataset_group_leakage"):
        validate_dataset(manifest, tmp_path)


@pytest.mark.parametrize("text", ["  PARSER  empty input exception  ", "Ｐａｒｓｅｒ empty input exception"])
def test_normalized_exact_duplicates_cannot_cross_splits(manifest, tmp_path, text):
    add_case(manifest, "case-b", text, "calibration")
    with pytest.raises(ContractError, match="dataset_duplicate_leakage"):
        validate_dataset(manifest, tmp_path)


def test_near_duplicate_detection_is_cross_partition_and_reports_same_split(manifest, tmp_path):
    original = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty"
    manifest["cases"][0].update(input=original, input_sha256=digest(original.encode()))
    add_case(manifest, "case-b", original + " extra")
    assert validate_dataset(manifest, tmp_path)["within_partition_duplicate_pairs"] == 1
    manifest["partitions"]["development"].remove("case-b")
    manifest["partitions"]["calibration"].append("case-b")
    with pytest.raises(ContractError, match="dataset_duplicate_leakage"):
        validate_dataset(manifest, tmp_path)


def test_sources_are_byte_bound_and_paths_cannot_escape(manifest, tmp_path):
    (tmp_path / "source.txt").write_text("Changed bytes")
    with pytest.raises(ContractError, match="dataset_evidence_changed"):
        validate_dataset(manifest, tmp_path)
    manifest["sources"][0]["content"]["path"] = "../source.txt"
    with pytest.raises(ContractError, match="dataset_evidence_path"):
        validate_dataset(manifest, tmp_path)


def retrieval_manifest(manifest):
    definition = manifest["label_definitions"]["decision-v1"]
    definition.update(task_type="retrieval", required=[], fields={})
    case = manifest["cases"][0]
    case["candidates"] = [{"candidate_id": key, "text": text, "sha256": digest(text.encode())}
                          for key, text in [("relevant", "Parser fix release notes"), ("irrelevant", "Artwork colour palette")]]
    case["reference"] = {"relevant": 1, "irrelevant": 0}
    return case


def test_retrieval_requires_multiple_distinct_candidates_and_relevance(manifest, tmp_path):
    case = retrieval_manifest(manifest)
    assert validate_dataset(manifest, tmp_path)["meaningful_retrieval_cases"] == 1
    case["candidates"] = case["candidates"][:1]
    case["reference"].pop("irrelevant")
    with pytest.raises(ContractError, match="dataset_retrieval_candidates"):
        validate_dataset(manifest, tmp_path)


@pytest.mark.parametrize("reference", [{"relevant": 1, "irrelevant": 1}, {"relevant": 0, "irrelevant": 0}, {"relevant": True, "irrelevant": 0}, {"relevant": 4, "irrelevant": 0}])
def test_retrieval_rejects_uninformative_or_invalid_labels(manifest, tmp_path, reference):
    retrieval_manifest(manifest)["reference"] = reference
    with pytest.raises(ContractError, match="dataset_retrieval_relevance"):
        validate_dataset(manifest, tmp_path)


def test_no_relevant_controls_stay_in_denominator_without_ranking_benefit(manifest, tmp_path):
    case = retrieval_manifest(manifest)
    case["reference"] = {"relevant": 0, "irrelevant": 0}
    case["metadata"]["no_relevant_control"] = True
    report = validate_dataset(manifest, tmp_path)
    assert report["no_relevant_controls"] == 1
    assert report["meaningful_retrieval_cases"] == 0
    assert report["partitions"]["development"] == 1


def test_declared_adjudication_never_authenticates_independence(manifest, tmp_path):
    add_case(manifest, "case-b", "Documentation hyperlink was removed", "calibration")
    add_case(manifest, "case-c", "Release classifier marks routine dependency maintenance", "holdout")
    manifest["protocol"]["sample_size"].update(planned_holdout_groups=1, claim="external_prespecified")
    manifest["protocol"]["configuration_freeze"] = file_ref(tmp_path, "config.json", '{"fictional":true}\n')
    records = []
    for case in manifest["cases"]:
        records.append({"case_id": case["case_id"], "annotators": ["fictional-a", "fictional-b"],
                        "adjudicator": "fictional-c", "independent_of_authors": True, "blinded_to_outputs": True,
                        "case_sha256": digest(canonical_bytes(case)),
                        "definition_sha256": digest(canonical_bytes(manifest["label_definitions"][case["definition_id"]])),
                        "reference_sha256": digest(canonical_bytes(case["reference"])),
                        "evidence": file_ref(tmp_path, case["case_id"] + ".txt", "Fictional annotation record for software testing only.\n")})
    manifest["adjudication"].update(origin="independent_declared", records=records)
    report = validate_dataset(manifest, tmp_path)
    assert report["status"] == "prepared_for_external_review"
    assert report["independent_labels_authenticated"] is False
    assert report["task_qualified"] is False
    manifest["adjudication"]["records"][0]["reference_sha256"] = "0" * 64
    with pytest.raises(ContractError, match="dataset_adjudication_binding"):
        validate_dataset(manifest, tmp_path)
    manifest["adjudication"]["records"][0]["reference_sha256"] = digest(canonical_bytes(manifest["cases"][0]["reference"]))
    manifest["cases"][0].update(input="Changed question with old annotation", input_sha256=digest(b"Changed question with old annotation"))
    with pytest.raises(ContractError, match="dataset_adjudication_binding"):
        validate_dataset(manifest, tmp_path)


def test_unknown_resource_budgets_remain_blocked(manifest, tmp_path):
    manifest["protocol"]["resource_budgets"]["max_latency_seconds"] = None
    assert "resource_budgets_incomplete" in validate_dataset(manifest, tmp_path)["blockers"]


def test_brier_definition_cannot_silently_be_rescaled(manifest, tmp_path):
    metric = deepcopy(manifest["protocol"]["primary"][0])
    metric.update(metric_id="brier", unit="brier_0_2", range=[0, 2])
    manifest["protocol"]["secondary"].append(metric)
    validate_dataset(manifest, tmp_path)
    metric["range"] = [0, 1]
    with pytest.raises(ContractError, match="dataset_metric_range"):
        validate_dataset(manifest, tmp_path)


def test_shared_retrieval_passage_cannot_cross_splits(manifest, tmp_path):
    retrieval_manifest(manifest)
    add_case(manifest, "case-b", "Different retrieval query", "holdout")
    with pytest.raises(ContractError, match="dataset_duplicate_leakage"):
        validate_dataset(manifest, tmp_path)


def test_symlink_evidence_cannot_escape_declared_root(manifest, tmp_path):
    source = tmp_path / "source.txt"
    original = source.read_bytes()
    outside = tmp_path.parent / (tmp_path.name + "-outside.txt")
    outside.write_bytes(original)
    source.unlink()
    source.symlink_to(outside)
    with pytest.raises(ContractError, match="dataset_evidence_path"):
        validate_dataset(manifest, tmp_path)


def test_freeze_is_self_contained_byte_bound_and_never_overwrites(manifest, tmp_path):
    output = tmp_path / "frozen"
    report = freeze_dataset(manifest, tmp_path, output)
    frozen = json.loads((output / "manifest.json").read_bytes())
    assert frozen == manifest
    assert report["manifest_sha256"] == digest((output / "manifest.json").read_bytes())
    assert validate_dataset(frozen, output)["status"] == "blocked"
    original = (output / "manifest.json").read_bytes()
    with pytest.raises(FileExistsError):
        freeze_dataset(manifest, tmp_path, output)
    assert (output / "manifest.json").read_bytes() == original


def test_cli_and_committed_d03_remain_preparatory(capsys):
    path = ROOT / "catalog/datasets/d03-development-20261229/manifest.json"
    value = json.loads(path.read_bytes())
    jsonschema.Draft202012Validator(json.loads((ROOT / "contracts/qualification-dataset.schema.json").read_bytes())).validate(value)
    assert main(["validate", "--manifest", str(path), "--root", str(ROOT)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["partitions"] == {"development": 14, "calibration": 0, "holdout": 0}
    assert report["meaningful_retrieval_cases"] == 0
    assert report["status"] == "blocked"
    assert {case["metadata"]["original_partition"] for case in value["cases"]} == {"development", "diagnostic"}
    assert all(case["metadata"]["label_origin"] == "author_constructed_not_independently_adjudicated" for case in value["cases"])
    conversion = runpy.run_path(str(path.parent / "build_d03.py"))
    assert conversion["canonical"](conversion["build"]()) == path.read_bytes()


def test_committed_multicandidate_pilot_preserves_all_controls():
    path = ROOT / "catalog/datasets/d03-multicandidate-development-20261229/manifest.json"
    value = json.loads(path.read_bytes())
    jsonschema.Draft202012Validator(json.loads((ROOT / "contracts/qualification-dataset.schema.json").read_bytes())).validate(value)
    report = validate_dataset(value, ROOT)
    assert report["partitions"] == {"development": 16, "calibration": 0, "holdout": 0}
    assert report["meaningful_retrieval_cases"] == 12
    assert report["no_relevant_controls"] == 4
    assert report["status"] == "blocked"
    assert report["task_qualified"] is False
    assert sum(len(case["candidates"]) for case in value["cases"]) == 64
    conversion = runpy.run_path(str(path.parent / "build_pilot.py"))
    assert conversion["canonical"](conversion["build"]()) == path.read_bytes()


@pytest.mark.parametrize("dataset,filename,expected", [
    ("d03-development-20261229", "systemone_issue_benchmark.py", "59472d0930afb3e940db8cb8f4c64a907bdc7196"),
    ("d03-development-20261229", "paired_maintenance_evaluation.py", "439044bfb1be025ecc52f6c8178a07388385ecfa"),
    ("d03-development-20261229", "LICENSE", "d645695673349e3947e8e5ae42332d0ac3164cd7"),
    ("d03-multicandidate-development-20261229", "inputs.json", "3c05977d9b5551d81fe9b405e05d7d7248ac715c"),
    ("d03-multicandidate-development-20261229", "draft-reference.json", "cd8564e4d53c53dba8027c23dbd8681c19684afa"),
    ("d03-multicandidate-development-20261229", "LICENSE", "d645695673349e3947e8e5ae42332d0ac3164cd7"),
])
def test_copied_upstream_sources_match_exact_pinned_git_blobs(dataset, filename, expected):
    raw = (ROOT / "catalog/datasets" / dataset / "source" / filename).read_bytes()
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == expected
