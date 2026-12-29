"""Authored offline records test claim boundaries; they are not model evidence."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import jsonschema
import pytest
from referencing import Registry, Resource

from models_lang_decisions.contract import ContractError
from models_lang_decisions.qualification import (
    load_registry, main, render_dashboard, select_qualified, validate_registry,
)


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def authored_registry(tmp_path):
    references = []
    for role in ("run", "task_review", "rights"):
        path = tmp_path / f"{role}.txt"
        path.write_text(f"Authored {role} fixture only; no actual model result.\n", encoding="utf-8")
        references.append({"role": role, "path": path.name,
                           "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    record = {
        "schema_version": 2, "record_id": "authored-task-test",
        "candidate_id": "fictional/candidate", "checkpoint_revision": "a" * 40,
        "source_revision": "b" * 40, "task_id": "authored-task",
        "hardware_id": "authored-cpu", "runtime_id": "authored-runtime",
        "execution_mode": "local", "data_class": "synthetic",
        "rights_scope": "authored-test-only", "qualification_scope": "task",
        "status": "passed", "approval": "research_only", "evaluated_on": "2026-12-29",
        "valid_until": "2027-01-29",
        "evaluation": {
            "split": "holdout", "fixture_sha256": "c" * 64,
            "planned_cases": 10, "observed_cases": 10, "independent_groups": 5,
            "grouping": "authored source families", "quality_metric": "accuracy",
        },
        "metrics": {
            "accuracy": {"value": 0.9, "unit": "ratio", "sample_count": 10,
                         "independent_groups": 5, "interval": None},
            "latency_p95": {"value": 0.8, "unit": "seconds", "sample_count": 10,
                            "independent_groups": 5, "interval": None},
        },
        "evidence": references, "limitations": ["Synthetic software test record only"],
    }
    return {"schema_version": 1, "as_of": "2026-12-29", "records": [record], "invalidations": []}


def select(registry, root, **overrides):
    request = {
        "task_id": "authored-task", "hardware_id": "authored-cpu",
        "runtime_id": "authored-runtime", "data_class": "synthetic",
        "rights_scope": "authored-test-only", "as_of": "2026-12-29",
        "minimum": {"accuracy": 0.9}, "maximum": {"latency_p95": 0.8},
    }
    return select_qualified(registry, root=root, **{**request, **overrides})


def test_exact_match_retains_evidence_denominators_and_does_not_authorise_execution(authored_registry, tmp_path):
    second = deepcopy(authored_registry["records"][0])
    second["record_id"] = "a-second-authored-test"
    authored_registry["records"].append(second)
    before = deepcopy(authored_registry)
    result = select(authored_registry, tmp_path)
    assert result["status"] == "matched"
    assert [record["record_id"] for record in result["eligible"]] == [
        "a-second-authored-test", "authored-task-test",
    ]
    assert result["eligible"][0]["evaluation"]["planned_cases"] == 10
    assert result["selection_order"] == "record_id"
    assert result["execution_authorised"] is False
    assert authored_registry == before


@pytest.mark.parametrize("field,value", [
    ("task_id", "different-task"), ("hardware_id", "different-cpu"),
    ("runtime_id", "different-runtime"), ("data_class", "controlled_local"),
    ("rights_scope", "different-use"),
])
def test_constraints_require_exact_scope(authored_registry, tmp_path, field, value):
    result = select(authored_registry, tmp_path, **{field: value})
    assert result["status"] == "no_match"
    assert field + "_mismatch" in result["excluded"][0]["reasons"]


def test_functional_success_never_satisfies_task_selection(authored_registry, tmp_path):
    record = authored_registry["records"][0]
    record["qualification_scope"] = "functional"
    record["evaluation"]["split"] = "canary"
    record["evaluation"]["quality_metric"] = None
    record["approval"] = "none"
    record["evidence"] = record["evidence"][:1]
    result = select(authored_registry, tmp_path)
    assert result["status"] == "no_match"
    assert "no_passing_task_qualification" in result["excluded"][0]["reasons"]


def test_missing_or_excess_resource_measurement_fails_constraints(authored_registry, tmp_path):
    result = select(authored_registry, tmp_path, maximum={"memory_peak_bytes": 4096})
    assert result["status"] == "no_match"
    assert "missing_measurement:memory_peak_bytes" in result["excluded"][0]["reasons"]
    metric = authored_registry["records"][0]["metrics"]["latency_p95"]
    metric["value"] = None
    result = select(authored_registry, tmp_path)
    assert "missing_measurement:latency_p95" in result["excluded"][0]["reasons"]
    metric["value"] = 0.81
    result = select(authored_registry, tmp_path)
    assert "metric_constraint:latency_p95" in result["excluded"][0]["reasons"]


def test_expiry_invalidation_locality_and_snapshot_freshness(authored_registry, tmp_path):
    record = authored_registry["records"][0]
    record["evaluated_on"] = "2026-12-01"
    record["valid_until"] = "2026-12-29"
    assert select(authored_registry, tmp_path)["status"] == "matched"
    record["valid_until"] = "2026-12-28"
    assert "qualification_expired_or_unbounded" in select(authored_registry, tmp_path)["excluded"][0]["reasons"]
    record["valid_until"] = "2027-01-29"
    record["execution_mode"] = "hosted"
    assert "local_execution_required" in select(authored_registry, tmp_path)["excluded"][0]["reasons"]
    assert select(authored_registry, tmp_path, require_local=False)["status"] == "matched"
    record["execution_mode"] = "local"
    authored_registry["invalidations"] = [{
        "record_id": record["record_id"], "effective_on": "2026-12-29", "reason": "Authored revocation",
    }]
    before = deepcopy(record)
    result = select(authored_registry, tmp_path)
    assert result["status"] == "no_match"
    assert "invalidated" in result["excluded"][0]["reasons"]
    assert record == before and record["status"] == "passed"
    assert "invalidated" in render_dashboard(authored_registry)
    with pytest.raises(ContractError, match="snapshot_date_mismatch"):
        select(authored_registry, tmp_path, as_of="2026-12-30")


def test_changed_evidence_is_rejected_without_altering_history(authored_registry, tmp_path):
    (tmp_path / "run.txt").write_text("Changed authored bytes\n", encoding="utf-8")
    with pytest.raises(ContractError, match="evidence_changed"):
        select(authored_registry, tmp_path)


def test_local_requirement_is_explicit_boolean(authored_registry, tmp_path):
    with pytest.raises(ContractError, match="qualification_local_flag"):
        select(authored_registry, tmp_path, require_local=0)


@pytest.mark.parametrize("change", [
    {"observed_cases": 0}, {"split": "development"}, {"quality_metric": None},
    {"quality_metric": "absent_metric"}, {"independent_groups": 0},
])
def test_passing_task_requires_observations_holdout_and_measured_quality(authored_registry, tmp_path, change):
    authored_registry["records"][0]["evaluation"].update(change)
    with pytest.raises(ContractError):
        select(authored_registry, tmp_path)


def test_quality_denominator_preserves_missing_cases(authored_registry, tmp_path):
    record = authored_registry["records"][0]
    record["evaluation"]["observed_cases"] = 8
    assert select(authored_registry, tmp_path)["eligible"][0]["evaluation"] == record["evaluation"]
    record["metrics"]["accuracy"]["sample_count"] = 8
    with pytest.raises(ContractError, match="quality_denominator"):
        select(authored_registry, tmp_path)


@pytest.mark.parametrize("field,value", [
    ("schema_version", True), ("execution_mode", []), ("data_class", {}),
    ("qualification_scope", []), ("status", []), ("approval", {}),
    ("checkpoint_revision", "main"), ("source_revision", "1234567"),
    ("evaluated_on", "2026-02-30"), ("valid_until", "2026-12-28"),
])
def test_malformed_record_fields_raise_contract_error(authored_registry, tmp_path, field, value):
    authored_registry["records"][0][field] = value
    with pytest.raises(ContractError):
        validate_registry(authored_registry, tmp_path)


@pytest.mark.parametrize("field,value", [
    ("unit", []), ("value", float("inf")), ("value", True),
    ("sample_count", True), ("independent_groups", 11),
])
def test_malformed_metrics_raise_contract_error(authored_registry, tmp_path, field, value):
    authored_registry["records"][0]["metrics"]["accuracy"][field] = value
    with pytest.raises(ContractError):
        validate_registry(authored_registry, tmp_path)


def test_missing_review_unknown_invalidation_and_duplicate_ids_are_rejected(authored_registry, tmp_path):
    record = authored_registry["records"][0]
    record["evidence"] = record["evidence"][:1]
    with pytest.raises(ContractError, match="review_evidence_missing"):
        validate_registry(authored_registry, tmp_path)
    record["qualification_scope"] = "functional"
    authored_registry["records"].append(deepcopy(record))
    with pytest.raises(ContractError, match="duplicate_record"):
        validate_registry(authored_registry, tmp_path)
    authored_registry["records"].pop()
    authored_registry["invalidations"] = [{
        "record_id": "not-in-registry", "effective_on": "2026-12-29", "reason": "Unknown record",
    }]
    with pytest.raises(ContractError, match="invalidation_id"):
        validate_registry(authored_registry, tmp_path)


@pytest.mark.parametrize("raw", [
    '{"schema_version": 1, "schema_version": 1}',
    '{"schema_version": NaN}', '{"schema_version": Infinity}', '[]',
])
def test_registry_json_rejects_duplicates_nonfinite_numbers_and_nonobjects(tmp_path, raw):
    path = tmp_path / "registry.json"
    path.write_text(raw, encoding="utf-8")
    with pytest.raises(ContractError):
        load_registry(tmp_path, path)


def test_record_satisfies_published_schema_and_boolean_count_does_not(authored_registry):
    result_schema = json.loads((ROOT / "contracts/qualification-result-v2.schema.json").read_text())
    registry_schema = json.loads((ROOT / "contracts/qualification-registry.schema.json").read_text())
    schemas = Registry().with_resource(result_schema["$id"], Resource.from_contents(result_schema))
    validator = jsonschema.Draft202012Validator(
        registry_schema, registry=schemas, format_checker=jsonschema.FormatChecker(),
    )
    validator.validate(authored_registry)
    authored_registry["records"][0]["evaluation"]["observed_cases"] = True
    assert list(validator.iter_errors(authored_registry))


def test_current_catalogue_has_no_task_qualified_match():
    registry = load_registry(ROOT)
    assert registry["records"]
    record = registry["records"][0]
    result = select_qualified(
        registry, root=ROOT, task_id=record["task_id"], hardware_id=record["hardware_id"],
        runtime_id=record["runtime_id"], data_class=record["data_class"],
        rights_scope=record["rights_scope"], as_of=registry["as_of"],
    )
    assert result["status"] == "no_match" and result["eligible"] == []
    assert result["execution_authorised"] is False


def test_cli_reports_invalid_registry_without_traceback(tmp_path, capsys):
    catalog = tmp_path / "catalog"
    catalog.mkdir()
    (catalog / "qualifications.json").write_text('{"schema_version": true}', encoding="utf-8")
    with pytest.raises(SystemExit) as error:
        main(["validate", "--root", str(tmp_path)])
    assert error.value.code == 2
    assert "qualification:" in capsys.readouterr().err
