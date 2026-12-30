"""Describe two agents' annotation agreement; no model calls or label adjudication.

Actual pilot annotations are evaluated in GitHub Actions. Local tests use only
small inert fixtures. Source hashes bind exact bytes, including whitespace.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from typing import Any


PARTITIONS = ("development", "calibration", "holdout")
ISSUE_FIELDS = ("category", "applicability", "completeness", "abstention_expected")
RUBRIC_FIELDS = {
    "category": "category_definitions",
    "applicability": "applicability",
    "completeness": "completeness",
    "abstention_expected": "abstention_expected",
    "relation": "duplicate_relation",
}


class AgreementError(ValueError):
    """Incomplete, ambiguous or incorrectly bound annotation evidence."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AgreementError(message)


def object_value(value: Any, context: str) -> dict[str, Any]:
    require(isinstance(value, dict), f"{context}: object required")
    return value


def text_value(value: Any, context: str) -> str:
    require(isinstance(value, str) and bool(value.strip()), f"{context}: nonempty text required")
    return value


def exact_fields(value: dict[str, Any], fields: set[str], context: str) -> None:
    require(set(value) == fields, f"{context}: fields do not match contract")


def decode(raw: bytes, context: str) -> dict[str, Any]:
    def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result = {}
        for key, value in pairs:
            require(key not in result, f"{context}: duplicate JSON key")
            result[key] = value
        return result

    def invalid_constant(value: str) -> None:
        raise AgreementError(f"{context}: nonfinite JSON value {value}")

    try:
        result = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                            parse_constant=invalid_constant)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise AgreementError(f"{context}: invalid JSON") from error
    return object_value(result, context)


def binding(raw: bytes) -> dict[str, Any]:
    return {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}


def population(inputs: dict[str, Any]) -> tuple[dict[str, Any], set[str], dict[str, set[str]]]:
    text_value(inputs.get("dataset_id"), "dataset_id")
    text_value(inputs.get("version"), "dataset version")
    require(inputs.get("execution_enabled") is False, "inputs: execution_enabled must be false")
    require(inputs.get("model_outputs_seen") is False, "inputs: model_outputs_seen must be false")
    families = inputs.get("families")
    require(isinstance(families, list) and bool(families), "inputs: nonempty families required")
    counts = {name: {"declared_families": 0, "issue_presentations": 0,
                     "ranking_families": 0, "candidate_pairs": 0} for name in PARTITIONS}
    family_ids: set[str] = set()
    issue_ids: set[str] = set()
    ranking: dict[str, set[str]] = {}
    for item in families:
        family = object_value(item, "family")
        exact_fields(family, {"family_id", "partition", "issues", "candidates"}, "family")
        family_id = text_value(family["family_id"], "family_id")
        require(family_id not in family_ids, "inputs: duplicate family_id")
        family_ids.add(family_id)
        partition = family["partition"]
        require(isinstance(partition, str) and partition in PARTITIONS, "inputs: invalid partition")
        issues = family["issues"]
        candidates = family["candidates"]
        require(isinstance(issues, list) and bool(issues), "family: nonempty issues required")
        require(isinstance(candidates, list), "family: candidates list required")
        for item in issues:
            issue = object_value(item, "issue")
            exact_fields(issue, {"case_id", "title", "body"}, "issue")
            case_id = text_value(issue["case_id"], "case_id")
            require(case_id not in issue_ids, "inputs: duplicate case_id")
            require(isinstance(issue["title"], str) and isinstance(issue["body"], str),
                    "issue: title and body must be strings")
            issue_ids.add(case_id)
        candidate_ids: set[str] = set()
        for item in candidates:
            candidate = object_value(item, "candidate")
            exact_fields(candidate, {"candidate_id", "title", "body"}, "candidate")
            candidate_id = text_value(candidate["candidate_id"], "candidate_id")
            require(candidate_id not in candidate_ids, "inputs: duplicate candidate_id within family")
            require(isinstance(candidate["title"], str) and isinstance(candidate["body"], str),
                    "candidate: title and body must be strings")
            candidate_ids.add(candidate_id)
        if candidate_ids:
            ranking[family_id] = candidate_ids
        counts[partition]["declared_families"] += 1
        counts[partition]["issue_presentations"] += len(issues)
        counts[partition]["ranking_families"] += bool(candidate_ids)
        counts[partition]["candidate_pairs"] += len(candidate_ids)
    totals = {key: sum(row[key] for row in counts.values()) for key in counts[PARTITIONS[0]]}
    return {**totals, "partitions": counts}, issue_ids, ranking


def label_spaces(rubric: dict[str, Any]) -> dict[str, list[str]]:
    for field in ("rubric_id", "version", "completeness_task_id", "completeness_compatibility"):
        text_value(rubric.get(field), f"rubric {field}")
    result = {}
    for label_field, rubric_field in RUBRIC_FIELDS.items():
        definitions = object_value(rubric.get(rubric_field), f"rubric {rubric_field}")
        require(bool(definitions), f"rubric {rubric_field}: empty labels")
        for label, definition in definitions.items():
            text_value(label, f"rubric {rubric_field} label")
            text_value(definition, f"rubric {rubric_field} definition")
        result[label_field] = sorted(definitions)
    return result


def coverage(value: dict[str, Any], expected: set[str], context: str) -> None:
    require(set(value) == expected,
            f"{context}: coverage mismatch (missing={len(expected - set(value))}, "
            f"extra={len(set(value) - expected)})")


def validate_rater(rater: dict[str, Any], input_hash: str, rubric_hash: str,
                   issue_ids: set[str], ranking: dict[str, set[str]],
                   labels: dict[str, list[str]]) -> None:
    exact_fields(rater, {"rater_id", "input_sha256", "rubric_sha256", "blinded_to_outputs",
                         "independent_of_author", "method", "issues", "ranking"}, "rater")
    text_value(rater["rater_id"], "rater_id")
    text_value(rater["method"], "rater method")
    require(rater["input_sha256"] == input_hash, "rater input_sha256 mismatch")
    require(rater["rubric_sha256"] == rubric_hash, "rater rubric_sha256 mismatch")
    require(rater["blinded_to_outputs"] is True, "rater blinded_to_outputs must be true")
    require(rater["independent_of_author"] is True, "rater independent_of_author must be true")
    issues = object_value(rater["issues"], "rater issues")
    coverage(issues, issue_ids, "rater issues")
    for case_id in sorted(issue_ids):
        issue = object_value(issues[case_id], "issue annotation")
        exact_fields(issue, {*ISSUE_FIELDS, "reason"}, "issue annotation")
        text_value(issue["reason"], "issue annotation reason")
        for field in ISSUE_FIELDS:
            require(isinstance(issue[field], str) and issue[field] in labels[field],
                    f"issue annotation {field}: invalid label")
    ranked = object_value(rater["ranking"], "rater ranking")
    coverage(ranked, set(ranking), "rater ranking families")
    for family_id, candidate_ids in ranking.items():
        candidates = object_value(ranked[family_id], "rater candidate annotations")
        coverage(candidates, candidate_ids, "rater candidates")
        for candidate_id in sorted(candidate_ids):
            candidate = object_value(candidates[candidate_id], "candidate annotation")
            exact_fields(candidate, {"relation", "reason"}, "candidate annotation")
            text_value(candidate["reason"], "candidate annotation reason")
            require(isinstance(candidate["relation"], str) and candidate["relation"] in labels["relation"],
                    "candidate annotation relation: invalid label")


def nominal_agreement(labels: list[str], observations: list[tuple[Any, str, str]]) -> dict[str, Any]:
    confusion = {left: {right: 0 for right in labels} for left in labels}
    disagreements = []
    for identity, left, right in observations:
        confusion[left][right] += 1
        if left != right:
            disagreements.append(identity)
    count = len(observations)
    agreed = count - len(disagreements)
    rows = {label: sum(confusion[label].values()) for label in labels}
    columns = {label: sum(confusion[row][label] for row in labels) for label in labels}
    chance_numerator = sum(rows[label] * columns[label] for label in labels)
    denominator = count * count - chance_numerator
    # Integer arithmetic detects p_e == 1 without a floating-point tolerance.
    kappa = (agreed * count - chance_numerator) / denominator if denominator else None
    reason = ("no_observations" if count == 0 else "chance_agreement_is_one") if kappa is None else None
    return {
        "planned_observations": count, "observed_pairs": count,
        "agreed_pairs": agreed, "disagreed_pairs": len(disagreements),
        "percent_agreement": 100 * agreed / count if count else None,
        "expected_agreement": chance_numerator / (count * count) if count else None,
        "nominal_cohen_kappa": kappa, "kappa_undefined_reason": reason,
        "label_order": labels, "confusion_counts": confusion, "disagreement_ids": disagreements,
    }


def build_report(inputs_raw: bytes, rubric_raw: bytes, rater_a_raw: bytes,
                 rater_b_raw: bytes) -> dict[str, Any]:
    """Validate the complete evidence first, then compute descriptive agreement."""
    inputs = decode(inputs_raw, "inputs")
    rubric = decode(rubric_raw, "rubric")
    a, b = decode(rater_a_raw, "rater-a"), decode(rater_b_raw, "rater-b")
    counts, issue_ids, ranking = population(inputs)
    labels = label_spaces(rubric)
    for rater in (a, b):
        validate_rater(rater, binding(inputs_raw)["sha256"], binding(rubric_raw)["sha256"],
                       issue_ids, ranking, labels)
    require(a["rater_id"] != b["rater_id"], "raters must have distinct rater_id values")
    statistics = {}
    for field in ISSUE_FIELDS:
        name = {"completeness": "auxiliary_completeness",
                "applicability": "auxiliary_applicability"}.get(field, field)
        statistics[name] = nominal_agreement(labels[field], [
            (case_id, a["issues"][case_id][field], b["issues"][case_id][field])
            for case_id in sorted(issue_ids)
        ])
    statistics["candidate_relation"] = nominal_agreement(labels["relation"], [
        ({"family_id": family_id, "candidate_id": candidate_id},
         a["ranking"][family_id][candidate_id]["relation"],
         b["ranking"][family_id][candidate_id]["relation"])
        for family_id in sorted(ranking) for candidate_id in sorted(ranking[family_id])
    ])
    return {
        "schema_version": 1, "evidence_kind": "two_agent_reference_agreement", "status": "complete",
        "inputs": {**binding(inputs_raw), "dataset_id": inputs["dataset_id"], "version": inputs["version"]},
        "rubric": {**binding(rubric_raw), "rubric_id": rubric["rubric_id"], "version": rubric["version"]},
        "raters": [{**binding(raw), **{field: rater[field] for field in
                    ("rater_id", "method", "blinded_to_outputs", "independent_of_author")}}
                   for raw, rater in ((rater_a_raw, a), (rater_b_raw, b))],
        "reporter": {"path": "tools/prompt_reference_agreement.py", **binding(Path(__file__).read_bytes())},
        "population": counts, "agreement": statistics,
        "confusion_axes": {"rows": a["rater_id"], "columns": b["rater_id"]},
        "auxiliary_applicability": {
            "task_id": f"{rubric['rubric_id']}/applicability@{rubric['version']}",
            "rubric_field": "applicability", "definitions": rubric["applicability"],
            "compatibility": "The frozen rubric labels maintenance-scope presence. It does not label whether "
                             "one primary purpose is identifiable, the separate P02 target. "
                             "Direct P02 scoring or cross-rubric mapping is not admitted.",
            "p02_primary_purpose_identifiability_mapping_admitted": False,
        },
        "auxiliary_completeness": {
            "task_id": rubric["completeness_task_id"],
            "compatibility": rubric["completeness_compatibility"],
            "historical_prompt_mapping_admitted": False,
        },
        "independence_evidence": "Rater independence and output blinding are self-reported process declarations; "
                                 "distinct IDs and valid bindings do not establish statistical independence.",
        "independent_sampling_established": False, "uncertainty_intervals": None,
        "human_validation": False, "task_qualified": False, "native_execution": False, "model_calls": 0,
        "limitations": [
            "Agents may share the same AI family and correlated assumptions or errors; agreement is not correctness.",
            "Issue presentations and candidate pairs are nested within declared families. Counts are not independent sample sizes.",
            "Nominal Cohen kappa and percent agreement are descriptive; no IID uncertainty interval is claimed.",
            "Two agent judgments do not establish human task-owner validation, adjudicated gold labels or model qualification.",
            "This report evaluates annotation agreement only; it performs no native execution or model-quality scoring.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("inputs", "rubric", "rater-a", "rater-b", "output"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    args = parser.parse_args()
    sources = (args.inputs, args.rubric, args.rater_a, args.rater_b)
    try:
        require(args.output.resolve() not in {path.resolve() for path in sources},
                "output must not replace an input or annotation file")
        require(not args.output.exists(), "output already exists; preserve prior evidence")
        report = build_report(*(path.read_bytes() for path in sources))
        raw = (json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("xb") as destination:
            destination.write(raw)
    except (AgreementError, OSError) as error:
        print(f"agreement error: {error}", file=sys.stderr)
        return 2
    print(f"Wrote annotation agreement report: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
