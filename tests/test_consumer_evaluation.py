"""Offline intake accounting tests. Authored variants are not model evidence."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import jsonschema
import pytest

from models_lang_decisions.consumer_evaluation import load_intake, main
from models_lang_decisions.contract import ContractError, canonical_bytes


ROOT = Path(__file__).resolve().parents[1]
INTAKE = Path("catalog/evaluations/repository-standards-d03-20261229.json")
RECEIVED_INTAKE = Path("catalog/evaluations/repository-standards-d03-received-20261229.json")
ENVELOPE = json.loads((ROOT / INTAKE).read_text(encoding="utf-8"))
REPORT = json.loads((ROOT / ENVELOPE["report"]["path"]).read_text(encoding="utf-8"))
PROFILE_PAIRS = (
    ("repository-standards-d03-native-v1", "3008994c03eb57472baa63f842b61853dad8ae0f"),
    ("repository-standards-d03-collection-v1", "c2295df0a283dbf154e36bab336cd1f1f6686db5"),
    ("repository-standards-d03-bundle-v1", "f295b29315cc1763f73ed2d7b05212f6ed9cc52d"),
)


def write_intake(tmp_path, report, *, raw=None, envelope=None):
    raw = json.dumps(report, sort_keys=True, allow_nan=False).encode() if raw is None else raw
    (tmp_path / "report.json").write_bytes(raw)
    envelope = deepcopy(ENVELOPE if envelope is None else envelope)
    envelope["report"] = {"path": "report.json", "sha256": hashlib.sha256(raw).hexdigest()}
    path = tmp_path / "intake.json"
    path.write_text(json.dumps(envelope), encoding="utf-8")
    return path


def copy_task(report):
    report["by_task"]["issue"] = deepcopy(report["overall"])


def native_advice():
    # Authored structural data only. These are not native observations.
    names = ("category", "injection_or_abuse", "severity", "tracker_kind", "tracker_intent",
             "complete_bug", "complete_standard_update", "complete_exemption_request",
             "complete_feature_request", "complete_documentation", "complete_question")
    identity = deepcopy(REPORT["native_identity"])
    return {
        "schema_version": 1, "scope": "synthetic", "decision_format": "native_saved_response",
        "disposition": "maintainer_review", "reason": "uncertain_content_safety",
        "qualification_status": "unqualified", "model_calls": 0,
        "model_executed": False, "inference_executed": False, "identity_verified": False,
        "input_provenance_verified": False, "inference_authorized": False,
        "promotion_authorized": False, "write_authorized": False, "close_authorized": False,
        "native_identity": identity,
        "native_identity_sha256": hashlib.sha256(canonical_bytes(identity)).hexdigest(),
        "native_answers": {name: {"authored_structural_marker": True} for name in names}, "native_usage": {},
        "request_sha256": "a" * 64, "snapshot_sha256": "b" * 64, "policy_sha256": "c" * 64,
        "saved_response_sha256": "d" * 64, "response_sha256": "e" * 64,
    }


def one_abstention(status="valid"):
    """Explicit single-case accounting fixture, without calculating task scores."""
    report = deepcopy(REPORT)
    valid = status == "valid"
    case = report["case_results"]["bug_complete"]
    case.update(decision_status=status, decision=native_advice() if valid else None,
                rerank_status="not_applicable" if valid else "decision_unobserved")
    decision = report["arms"]["decision_only"]
    decision["counts"].update(missing=9, **{status: 1})
    for arm in report["arms"].values():
        for pair in (arm["residual"], arm["all_cases"], arm["by_split"]["development"]):
            summary = pair["overall"]
            challenger = summary["challenger"]
            challenger["observed"] += 1
            challenger["missing"] -= 1
            challenger["abstained"] += 1
            summary["paired_correctness"]["missing"] -= 1
            summary["paired_correctness"]["unchanged"] += 1
            copy_task(pair)
    comparison = report["paired_comparison"]
    for arm in ("baseline", "challenger"):
        comparison["overall"][arm].update(observed=1, missing=9, abstained=1)
    comparison["overall"]["paired_correctness"].update(missing=9, unchanged=1)
    copy_task(comparison)
    if valid:
        for question in ("category", "injection_or_abuse", "complete_bug"):
            decision["question_brier"][question].update(observed=1, brier=1.7)
        decision["input_token_coverage"]["eligible"] = 1
        report["arms"]["decision_plus_reranker"]["reranker"].update(
            not_applicable_cases=1, decision_unobserved_cases=9,
        )
    return report


def one_duplicate(rerank_status):
    """Authored one-candidate example with explicit known accounting values."""
    report = one_abstention()
    report["case_results"]["semantic_duplicate"] = report["case_results"]["bug_complete"]
    report["case_results"]["bug_complete"] = deepcopy(REPORT["case_results"]["bug_complete"])
    case = report["case_results"]["semantic_duplicate"]
    advice = case["decision"]
    advice.update(disposition="duplicate_review", reason="possible_duplicate", duplicate_candidates=[90])
    advice["native_answers"]["duplicate_0"] = {"authored_structural_marker": True}
    case["rerank_status"] = rerank_status
    decision = report["arms"]["decision_only"]
    decision["question_brier"]["complete_bug"].update(observed=0, brier=None)
    for question in ("complete_standard_update", "duplicate_0"):
        decision["question_brier"][question].update(observed=1, brier=1.7)
    for arm in report["arms"].values():
        for pair, correct, eligible in ((arm["residual"], 1, 10), (arm["all_cases"], 5, 14),
                                       (arm["by_split"]["development"], 1, 5)):
            challenger = pair["overall"]["challenger"]
            challenger.update(abstained=0, correct=correct)
            for metric in ("decision_coverage", "correctness_on_frozen_cohort"):
                challenger[metric] = {"numerator": correct, "denominator": eligible, "rate": correct / eligible}
            challenger["false_acceptance"] = {"numerator": 0, "denominator": correct, "rate": 0.0}
            pair["overall"]["paired_correctness"]["improved"] = 1
            pair["overall"]["paired_correctness"]["unchanged"] -= 1
            copy_task(pair)
    if rerank_status == "missing":
        report["arms"]["decision_plus_reranker"] = deepcopy(REPORT["arms"]["decision_plus_reranker"])
    ranking = report["arms"]["decision_plus_reranker"]["reranker"]
    ranking.update(eligible_cases=1, not_applicable_cases=0, decision_unobserved_cases=9)
    ranking["counts"][rerank_status] = 1
    if rerank_status in ("valid", "blocked"):
        result = {
            "schema_version": 1, "scope": "synthetic_saved_rerank", "decision": deepcopy(advice),
            "disposition": "diagnostic" if rerank_status == "valid" else "hold",
            "reason": "ranking_only_no_qualified_threshold" if rerank_status == "valid" else "reranker_manifest_unavailable",
            "max_candidate_pairs": 1 if rerank_status == "valid" else 0, "model_calls": 0,
            "model_executed": False, "identity_verified": False, "inference_authorized": False,
            "promotion_authorized": False, "write_authorized": False, "close_authorized": False,
            "relevance_calibrated": False, "factual_validation": False, "tokenization_verified": False,
        }
        if rerank_status == "valid":
            result.update(rank_diagnostic="single_candidate_unqualified", top_candidates=[90],
                          ranking=[{"number": 90, "score": "-2.500e+1"}],
                          request_sha256="f" * 64, response_sha256="1" * 64)
            ranking["rank_diagnostics"] = {"single_candidate_unqualified": 1}
        case["rerank"] = result
    comparison = report["paired_comparison"]
    comparison["overall"]["baseline"] = deepcopy(decision["residual"]["overall"]["challenger"])
    comparison["overall"]["challenger"] = deepcopy(report["arms"]["decision_plus_reranker"]["residual"]["overall"]["challenger"])
    if rerank_status == "missing":
        comparison["overall"]["paired_correctness"].update(missing=10, unchanged=0)
    copy_task(comparison)
    return report


def test_committed_preflight_preserves_missing_data_and_does_not_admit():
    result = load_intake(ROOT, INTAKE)
    assert result["status"] == "review_only"
    assert result["consumer_report"] == REPORT
    assert result["report_sha256"] == ENVELOPE["report"]["sha256"]
    assert result["summary"]["decision_status_counts"]["missing"] == 10
    assert result["summary"]["valid_saved_decisions"] == 0
    assert result["summary"]["deterministic_controls"] == 4
    assert result["summary"]["eligible_reranker_cases"] == 0
    assert result["summary"]["rank_diagnostics"] == {}
    assert result["execution_authorised"] is False
    assert result["qualification_admitted"] is False
    assert result["provenance_verified"] is False
    assert "independently_adjudicated_labels" in result["prerequisites"]
    assert "verified_paired_native_collection" in result["prerequisites"]
    assert REPORT["arms"]["decision_only"]["question_brier"]["category"]["brier"] is None


def test_received_replay_preserves_original_wrapper_imports_and_unscaled_metrics():
    envelope = json.loads((ROOT / RECEIVED_INTAKE).read_text(encoding="utf-8"))
    directory = (ROOT / envelope["report"]["path"]).parent
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    for name, binding in manifest["files"].items():
        raw = (directory / name).read_bytes()
        assert len(raw) == binding["bytes"]
        assert hashlib.sha256(raw).hexdigest() == binding["sha256"]
    wrapper_raw = (directory / "paired-evaluation.json").read_bytes()
    assert hashlib.sha256(wrapper_raw).hexdigest() == (
        "7bb7d392d815d957ab6958e2055afde761bfc73f17179f8de53411a7233688fc"
    )
    wrapper = json.loads(wrapper_raw)
    result = load_intake(ROOT, RECEIVED_INTAKE)
    assert result["consumer_report"] == wrapper["evaluation"]
    assert wrapper["imports"]["decision"]["present_records"] == 10
    assert wrapper["imports"]["decision"]["verified_artifacts"] == 11
    assert result["summary"]["decision_status_counts"] == {
        "valid": 10, "missing": 0, "invalid": 0, "unavailable": 0, "refused": 0,
    }
    assert result["summary"]["eligible_reranker_cases"] == 0
    assert result["consumer_report"]["arms"]["decision_only"]["question_brier"]["category"] == {
        "eligible": 10, "observed": 10, "brier": 0.1300668757412843,
    }
    assert result["status"] == "review_only"
    assert result["qualification_admitted"] is False
    assert result["execution_authorised"] is False
    assert result["provenance_verified"] is False
    assert {key: value for key, value in result.items() if key != "consumer_report"} == (
        json.loads((directory / "intake-receipt.json").read_text(encoding="utf-8"))
    )
    schema = json.loads((ROOT / "contracts/consumer-evaluation-intake.schema.json").read_text())
    jsonschema.Draft202012Validator(schema).validate(envelope)


def test_published_schema_agrees_on_received_envelope_and_invalid_claims(tmp_path):
    schema = json.loads((ROOT / "contracts/consumer-evaluation-intake.schema.json").read_text())
    jsonschema.Draft202012Validator.check_schema(schema)
    validator = jsonschema.Draft202012Validator(schema)
    validator.validate(ENVELOPE)
    for field, value in (("schema_version", True), ("profile", "unreceived-profile"), ("qualification", "passed")):
        envelope = deepcopy(ENVELOPE)
        envelope[field] = value
        assert list(validator.iter_errors(envelope))
        path = write_intake(tmp_path, REPORT, envelope=envelope)
        with pytest.raises(ContractError):
            load_intake(tmp_path, path)


def test_cli_full_and_summary_outputs_are_distinct_and_read_only(tmp_path, capsys):
    path = write_intake(tmp_path, REPORT)
    before = {file.name: file.read_bytes() for file in tmp_path.iterdir()}
    assert main(["--root", str(tmp_path), "--intake", path.name]) == 0
    complete = json.loads(capsys.readouterr().out)
    assert complete["consumer_report"] == REPORT
    assert main(["--root", str(tmp_path), "--intake", path.name, "--summary"]) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary == {key: value for key, value in complete.items() if key != "consumer_report"}
    assert {file.name: file.read_bytes() for file in tmp_path.iterdir()} == before


def test_cli_rejection_is_a_reason_code(tmp_path, capsys):
    path = write_intake(tmp_path, REPORT)
    (tmp_path / "report.json").write_text("altered bytes", encoding="utf-8")
    assert main(["--root", str(tmp_path), "--intake", str(path)]) == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert json.loads(output.err) == {"status": "rejected", "reason": "intake_report_digest"}


@pytest.mark.parametrize("field,value", [
    ("repository", "other/repository"), ("revision", "0" * 40),
    ("evaluator_path", "scripts/different.py"), ("evaluator_sha256", "0" * 64),
])
@pytest.mark.parametrize("profile,revision", PROFILE_PAIRS)
def test_source_profile_is_exact(tmp_path, field, value, profile, revision):
    envelope = deepcopy(ENVELOPE)
    envelope["profile"] = profile
    envelope["consumer"]["revision"] = revision
    envelope["consumer"][field] = value
    path = write_intake(tmp_path, REPORT, envelope=envelope)
    with pytest.raises(ContractError, match="intake_consumer"):
        load_intake(tmp_path, path)


@pytest.mark.parametrize("profile,revision", PROFILE_PAIRS)
def test_compatible_profiles_preserve_raw_report_and_review_boundaries(tmp_path, profile, revision):
    envelope = deepcopy(ENVELOPE)
    envelope["profile"] = profile
    envelope["consumer"]["revision"] = revision
    result = load_intake(tmp_path, write_intake(tmp_path, REPORT, envelope=envelope))
    assert result["profile"] == profile
    assert result["consumer"] == envelope["consumer"]
    assert result["consumer_report"] == REPORT
    assert result["status"] == "review_only"
    assert result["execution_authorised"] is False
    assert result["qualification_admitted"] is False
    assert result["provenance_verified"] is False
    schema = json.loads((ROOT / "contracts/consumer-evaluation-intake.schema.json").read_text())
    jsonschema.Draft202012Validator(schema).validate(envelope)


@pytest.mark.parametrize("profile,revision", [
    (profile, other_revision)
    for profile, revision in PROFILE_PAIRS
    for _, other_revision in PROFILE_PAIRS if other_revision != revision
])
def test_consumer_revision_cannot_cross_profile_pair(tmp_path, profile, revision):
    envelope = deepcopy(ENVELOPE)
    envelope["profile"] = profile
    envelope["consumer"]["revision"] = revision
    with pytest.raises(ContractError, match="intake_consumer"):
        load_intake(tmp_path, write_intake(tmp_path, REPORT, envelope=envelope))
    schema = json.loads((ROOT / "contracts/consumer-evaluation-intake.schema.json").read_text())
    assert list(jsonschema.Draft202012Validator(schema).iter_errors(envelope))


@pytest.mark.parametrize("raw", [
    b'{"schema_version":1,"schema_version":1}', b'{"number":NaN}',
    b'{"number":Infinity}', b'{"number":1e999}', b'[]', b'{',
])
def test_report_json_is_strict(tmp_path, raw):
    path = write_intake(tmp_path, REPORT, raw=raw)
    with pytest.raises(ContractError):
        load_intake(tmp_path, path)


def test_envelope_json_rejects_duplicate_keys(tmp_path):
    path = write_intake(tmp_path, REPORT)
    path.write_text('{"schema_version":1,"schema_version":1}', encoding="utf-8")
    with pytest.raises(ContractError, match="duplicate_key"):
        load_intake(tmp_path, path)


@pytest.mark.parametrize("profile", [None, {}, ""])
def test_invalid_profile_keeps_existing_diagnostic(tmp_path, profile):
    envelope = deepcopy(ENVELOPE)
    envelope["profile"] = profile
    path = write_intake(tmp_path, REPORT, envelope=envelope)
    with pytest.raises(ContractError, match="^intake_profile$"):
        load_intake(tmp_path, path)


@pytest.mark.parametrize("relative", ["../report.json", "/tmp/report.json", "sub/../report.json", "\x00"])
def test_report_path_must_be_root_relative_without_parent_traversal(tmp_path, relative):
    path = write_intake(tmp_path, REPORT)
    envelope = json.loads(path.read_text())
    envelope["report"]["path"] = relative
    path.write_text(json.dumps(envelope))
    with pytest.raises(ContractError, match="intake_report_path"):
        load_intake(tmp_path, path)


def test_report_symlink_cannot_leave_root(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    path = write_intake(root, REPORT)
    outside = tmp_path / "outside.json"
    outside.write_bytes((root / "report.json").read_bytes())
    (root / "report.json").unlink()
    (root / "report.json").symlink_to(outside)
    with pytest.raises(ContractError, match="intake_report_path"):
        load_intake(root, path)


@pytest.mark.parametrize("keys,value", [
    (("schema_version",), True), (("cases",), 10), (("native_cases",), 0),
    (("fixture_sha256",), "0" * 64), (("label_origin",), "independent"),
    (("native_identity", "runtime_sha256"), None),
    (("native_identity", "checkpoint_revision"), "0" * 40),
    (("case_results", "unexpected_control"), {}),
    (("arms", "decision_only", "counts", "missing"), 9),
    (("arms", "decision_only", "counts", "valid"), False),
    (("arms", "decision_only", "question_brier", "category", "eligible"), 0),
    (("arms", "decision_only", "question_brier", "category", "brier"), 0),
    (("arms", "decision_only", "valid_response_input_tokens"), 0),
    (("arms", "decision_plus_reranker", "reranker", "eligible_cases"), 1),
    (("paired_comparison", "overall", "eligible"), 0),
    (("paired_comparison", "overall", "baseline", "correctness_on_frozen_cohort", "rate"), 0.5),
    (("paired_comparison", "overall", "baseline", "false_acceptance", "rate"), 0.0),
    (("paired_comparison", "overall", "resource_deltas", "runner_seconds", "baseline"), 0),
    (("paired_comparison", "by_task", "issue", "baseline", "observed"), False),
])
def test_inconsistent_received_accounting_or_shape_is_rejected(tmp_path, keys, value):
    report = deepcopy(REPORT)
    target = report
    for key in keys[:-1]:
        target = target[key]
    target[keys[-1]] = value
    with pytest.raises(ContractError):
        load_intake(tmp_path, write_intake(tmp_path, report))


def test_missing_residual_case_is_rejected(tmp_path):
    report = deepcopy(REPORT)
    report["case_results"].pop("bug_complete")
    with pytest.raises(ContractError, match="intake_fields"):
        load_intake(tmp_path, write_intake(tmp_path, report))


@pytest.mark.parametrize("scope,field", [
    ("report", "held_out_evaluation"), ("report", "model_executed"),
    ("report", "independent_labels_verified"), ("report", "promotion_authorized"),
    ("paired", "input_provenance_verified"), ("paired", "write_authorized"),
    ("native", "identity_verified"), ("native", "inference_authorized"),
    ("native", "qualification_admitted"),
])
def test_intended_authority_fields_cannot_claim_true(tmp_path, scope, field):
    report = one_abstention()
    target = report if scope == "report" else report["paired_comparison"] if scope == "paired" else report["case_results"]["bug_complete"]["decision"]
    target[field] = True
    with pytest.raises(ContractError, match="intake_authority_claim"):
        load_intake(tmp_path, write_intake(tmp_path, report))


@pytest.mark.parametrize("status", ["invalid", "unavailable", "refused"])
def test_explicit_failure_is_observed_abstention_and_absence_stays_missing(tmp_path, status):
    report = one_abstention(status)
    received = load_intake(tmp_path, write_intake(tmp_path, report))
    assert received["summary"]["decision_status_counts"][status] == 1
    assert received["summary"]["decision_status_counts"]["missing"] == 9
    challenger = received["consumer_report"]["arms"]["decision_only"]["residual"]["overall"]["challenger"]
    assert (challenger["observed"], challenger["abstained"], challenger["missing"]) == (1, 1, 9)
    assert challenger["decision_coverage"] == {"numerator": 0, "denominator": 10, "rate": 0.0}


def test_unscaled_brier_and_unknown_tokens_are_preserved_without_execution_claim(tmp_path):
    report = one_abstention()
    report["case_results"]["bug_complete"]["decision"]["source_response"] = {"write_authorized": True}
    result = load_intake(tmp_path, write_intake(tmp_path, report))
    assert result["consumer_report"] == report
    decision = result["consumer_report"]["arms"]["decision_only"]
    assert decision["question_brier"]["category"]["brier"] == 1.7
    assert decision["valid_response_input_tokens"] is None
    assert decision["input_token_coverage"] == {"eligible": 1, "observed": 0, "observed_total": None}
    assert result["provenance_verified"] is False
    assert result["qualification_admitted"] is False


def test_zero_reported_tokens_are_measured_zero_not_missing(tmp_path):
    report = one_abstention()
    report["case_results"]["bug_complete"]["decision"]["native_usage"]["input_tokens"] = 0
    arm = report["arms"]["decision_only"]
    arm["input_token_coverage"].update(observed=1, observed_total=0)
    arm["valid_response_input_tokens"] = 0
    result = load_intake(tmp_path, write_intake(tmp_path, report))
    assert result["consumer_report"]["arms"]["decision_only"]["valid_response_input_tokens"] == 0


def test_all_abstain_baseline_cannot_have_paired_regressions(tmp_path):
    report = one_abstention("unavailable")
    for arm in report["arms"].values():
        for pair in (arm["residual"], arm["all_cases"], arm["by_split"]["development"]):
            counts = pair["overall"]["paired_correctness"]
            counts["unchanged"] -= 1
            counts["regressed"] += 1
            copy_task(pair)
    with pytest.raises(ContractError, match="intake_count"):
        load_intake(tmp_path, write_intake(tmp_path, report))


@pytest.mark.parametrize("field,value", [
    ("native_answers", {}), ("native_identity_sha256", "0" * 64),
    ("request_sha256", "short"), ("qualification_status", "qualified"),
])
def test_saved_native_structure_cannot_be_overstated(tmp_path, field, value):
    report = one_abstention()
    report["case_results"]["bug_complete"]["decision"][field] = value
    with pytest.raises(ContractError):
        load_intake(tmp_path, write_intake(tmp_path, report))


def test_explicit_failure_cannot_be_counted_as_correct_coverage(tmp_path):
    report = one_abstention("unavailable")
    for arm in report["arms"].values():
        for pair, correct, eligible in ((arm["residual"], 1, 10), (arm["all_cases"], 5, 14),
                                       (arm["by_split"]["development"], 1, 5)):
            challenger = pair["overall"]["challenger"]
            challenger.update(abstained=0, correct=correct)
            for metric in ("decision_coverage", "correctness_on_frozen_cohort"):
                challenger[metric] = {"numerator": correct, "denominator": eligible, "rate": correct / eligible}
            challenger["false_rejection"] = {"numerator": 0, "denominator": 1, "rate": 0.0}
            pair["overall"]["paired_correctness"]["improved"] = 1
            pair["overall"]["paired_correctness"]["unchanged"] -= 1
            copy_task(pair)
    comparison = report["paired_comparison"]
    for role in ("baseline", "challenger"):
        comparison["overall"][role] = deepcopy(report["arms"]["decision_only"]["residual"]["overall"]["challenger"])
    copy_task(comparison)
    with pytest.raises(ContractError, match="intake_failed_abstentions"):
        load_intake(tmp_path, write_intake(tmp_path, report))


@pytest.mark.parametrize("status", ["missing", "invalid", "unavailable", "refused", "blocked", "valid"])
def test_missing_rerank_remains_missing_and_explicit_failure_retains_native_observation(tmp_path, status):
    report = one_duplicate(status)
    result = load_intake(tmp_path, write_intake(tmp_path, report))
    assert result["consumer_report"] == report
    assert result["summary"]["eligible_reranker_cases"] == 1
    assert result["summary"]["reranker_status_counts"][status] == 1
    assert result["summary"]["valid_saved_decisions"] == 1
    comparison = result["consumer_report"]["paired_comparison"]["overall"]
    assert comparison["baseline"]["observed"] == 1
    assert comparison["challenger"]["observed"] == (0 if status == "missing" else 1)
    assert comparison["paired_correctness"]["missing"] == (10 if status == "missing" else 9)
    assert comparison["paired_correctness"]["improved"] == 0
    assert result["qualification_admitted"] is False
    if status == "valid":
        assert result["summary"]["rank_diagnostics"] == {"single_candidate_unqualified": 1}
        assert result["consumer_report"]["case_results"]["semantic_duplicate"]["rerank"]["ranking"][0]["score"] == "-2.500e+1"


@pytest.mark.parametrize("score", ["1e33", "1e-33", "1" * 65, "NaN", "+1", ".5", "01", "1."])
def test_ranking_literals_match_received_decimal_format_and_bounds(tmp_path, score):
    report = one_duplicate("valid")
    report["case_results"]["semantic_duplicate"]["rerank"]["ranking"][0]["score"] = score
    with pytest.raises(ContractError, match="intake_ranking_score"):
        load_intake(tmp_path, write_intake(tmp_path, report))


@pytest.mark.parametrize("field,value", [
    ("write_authorized", True), ("relevance_calibrated", True),
    ("rank_diagnostic", "rank_agrees"), ("top_candidates", [91]), ("top_candidates", [90.0]),
])
def test_single_candidate_ranking_cannot_claim_authority_or_benefit(tmp_path, field, value):
    report = one_duplicate("valid")
    report["case_results"]["semantic_duplicate"]["rerank"][field] = value
    with pytest.raises(ContractError):
        load_intake(tmp_path, write_intake(tmp_path, report))


def test_rerank_cannot_replace_original_decision(tmp_path):
    report = one_duplicate("valid")
    report["case_results"]["semantic_duplicate"]["rerank"]["decision"]["reason"] = "changed"
    with pytest.raises(ContractError, match="intake_changed_decision"):
        load_intake(tmp_path, write_intake(tmp_path, report))


def test_original_four_field_native_identity_remains_compatible(tmp_path):
    report = deepcopy(REPORT)
    report["native_identity"].pop("score_semantics")
    result = load_intake(tmp_path, write_intake(tmp_path, report))
    assert result["consumer_report"]["native_identity"] == report["native_identity"]


def test_same_observations_cannot_have_different_cascade_outcomes(tmp_path):
    report = one_duplicate("refused")
    arm = report["arms"]["decision_plus_reranker"]
    for pair in (arm["residual"], arm["all_cases"], arm["by_split"]["development"]):
        challenger = pair["overall"]["challenger"]
        challenger["correct"] -= 1
        challenger["abstained"] = 1
        correct = challenger["correct"]
        eligible = pair["overall"]["eligible"]
        for metric in ("decision_coverage", "correctness_on_frozen_cohort"):
            challenger[metric].update(numerator=correct, rate=correct / eligible)
        challenger["false_acceptance"].update(denominator=correct, rate=0.0 if correct else None)
        pair["overall"]["paired_correctness"]["improved"] = 0
        pair["overall"]["paired_correctness"]["unchanged"] += 1
        copy_task(pair)
    comparison = report["paired_comparison"]
    comparison["overall"]["challenger"] = deepcopy(arm["residual"]["overall"]["challenger"])
    copy_task(comparison)
    with pytest.raises(ContractError, match="intake_unchanged_cascade"):
        load_intake(tmp_path, write_intake(tmp_path, report))
