"""Offline dataset preparation and byte freezing; no scoring or model admission."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
from typing import Sequence, cast
import unicodedata

from .contract import ContractError, as_object, canonical_bytes, decode_object, require

PARTITIONS = ("development", "calibration", "holdout")
TASKS = {"classification", "extraction", "structured_decision", "retrieval"}


def _fields(value: object, fields: str) -> dict[str, object]:
    result = as_object(value)
    require(set(result) == set(fields.split()), "dataset_fields")
    return result


def _text(value: object) -> str:
    require(isinstance(value, str) and bool(value.strip()), "dataset_text")
    return cast(str, value)


def _items(value: object) -> list[object]:
    require(isinstance(value, list), "dataset_list")
    return cast(list[object], value)


def _texts(value: object) -> list[str]:
    result = [_text(item) for item in _items(value)]
    require(len(set(result)) == len(result), "dataset_duplicate_value")
    return result


def _number(value: object) -> float:
    require(type(value) in (int, float), "dataset_number")
    try:
        result = float(cast(float, value))
    except (ValueError, OverflowError):
        raise ContractError("dataset_number") from None
    require(math.isfinite(result), "dataset_number")
    return result


def _count(value: object) -> int:
    require(type(value) is int and value >= 0, "dataset_count")
    return cast(int, value)


def _digest(value: object, lengths: tuple[int, ...] = (64,)) -> str:
    result = _text(value)
    require(len(result) in lengths and re.fullmatch("[0-9a-f]+", result), "dataset_digest")
    return result


def _hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file_bytes(value: object, root: Path) -> bytes:
    ref = _fields(value, "path sha256 size_bytes")
    relative = PurePosixPath(_text(ref["path"]))
    require(not relative.is_absolute() and ".." not in relative.parts and "\\" not in str(relative)
            and str(relative) != "manifest.json", "dataset_evidence_path")
    path = root / str(relative)
    require(not path.is_symlink() and path.resolve().is_relative_to(root.resolve())
            and path.is_file(), "dataset_evidence_path")
    data = path.read_bytes()
    require(len(data) == _count(ref["size_bytes"]) and _hash(data) == _digest(ref["sha256"]),
            "dataset_evidence_changed")
    return data


def _references(value: dict[str, object]) -> list[object]:
    refs: list[object] = []
    for source in _items(value["sources"]):
        item = as_object(source)
        refs.extend((item["content"], item["licence"]))
    adjudication = as_object(value["adjudication"])
    refs.append(adjudication["procedure"])
    refs.extend(as_object(record)["evidence"] for record in _items(adjudication["records"]))
    configuration = as_object(value["protocol"])["configuration_freeze"]
    if configuration is not None:
        refs.append(configuration)
    return refs


def _words(value: str) -> tuple[str, set[tuple[str, ...]]]:
    words = re.findall(r"\w+", unicodedata.normalize("NFKC", value).casefold())
    normalized = " ".join(words)
    width = min(3, len(words))
    return normalized, {tuple(words[i:i + width]) for i in range(len(words) - width + 1)}


def _similar(left: str, right: str) -> bool:
    a, aset = _words(left)
    b, bset = _words(right)
    return a == b or len(aset & bset) / len(aset | bset) >= 0.85


def validate_dataset(value: object, root: Path) -> dict[str, object]:
    """Check supplied bytes and declarations. Independence and rights remain external review facts."""
    data = _fields(value, "schema_version dataset_id version sources label_definitions adjudication "
                   "cases partitions leakage_review protocol limitations")
    require(type(data["schema_version"]) is int and data["schema_version"] == 1, "dataset_version")
    for name in ("dataset_id", "version", "leakage_review"):
        _text(data[name])
    for limitation in _items(data["limitations"]):
        _text(limitation)
    sources: set[str] = set()
    for item in _items(data["sources"]):
        source = _fields(item, "source_id uri revision content licence_id licence rights_scope")
        identity = _text(source["source_id"])
        require(identity not in sources, "dataset_duplicate_source")
        sources.add(identity)
        require(_text(source["uri"]).startswith("https://"), "dataset_source_uri")
        _digest(source["revision"], (40, 64))
        _text(source["licence_id"])
        _text(source["rights_scope"])
    require(sources, "dataset_sources_missing")
    definitions = as_object(data["label_definitions"])
    require(definitions, "dataset_definitions_missing")
    for identity, item in definitions.items():
        _text(identity)
        definition = _fields(item, "version task_type description required fields")
        _text(definition["version"])
        _text(definition["description"])
        require(_text(definition["task_type"]) in TASKS, "dataset_task_type")
        fields = as_object(definition["fields"])
        require(set(_texts(definition["required"])) <= set(fields), "dataset_reference_definition")
        for name, labels in fields.items():
            _text(name)
            _texts(labels)
        require(bool(fields) or definition["task_type"] == "retrieval", "dataset_reference_definition")
    cases: dict[str, dict[str, object]] = {}
    texts: dict[str, list[str]] = {}
    retrieval_count = 0
    no_relevant_controls = 0
    for item in _items(data["cases"]):
        case = _fields(item, "case_id source_id input input_sha256 definition_id groups reference candidates metadata")
        identity = _text(case["case_id"])
        require(identity not in cases, "dataset_duplicate_case")
        cases[identity] = case
        require(_text(case["source_id"]) in sources, "dataset_unknown_source")
        content = _text(case["input"])
        require(_hash(content.encode("utf-8")) == _digest(case["input_sha256"]), "dataset_input_changed")
        texts[identity] = [content]
        require(_text(case["definition_id"]) in definitions, "dataset_unknown_definition")
        definition = as_object(definitions[_text(case["definition_id"])])
        for group in _fields(case["groups"], "source family related").values():
            _text(group)
        as_object(case["metadata"])
        reference = as_object(case["reference"])
        candidates = _items(case["candidates"])
        if definition["task_type"] == "retrieval":
            require(len(candidates) >= 2, "dataset_retrieval_candidates")
            ids: set[str] = set()
            passages: set[str] = set()
            for candidate in candidates:
                row = _fields(candidate, "candidate_id text sha256")
                key, passage = _text(row["candidate_id"]), _text(row["text"])
                require(key not in ids and _words(passage)[0] not in passages, "dataset_retrieval_candidates")
                require(_hash(passage.encode("utf-8")) == _digest(row["sha256"]), "dataset_input_changed")
                ids.add(key)
                passages.add(_words(passage)[0])
                texts[identity].append(passage)
            relevance = list(reference.values())
            require(set(reference) == ids and all(type(v) is int and 0 <= v <= 3 for v in relevance),
                    "dataset_retrieval_relevance")
            control = as_object(case["metadata"]).get("no_relevant_control", False)
            require(type(control) is bool and ((control and all(v == 0 for v in relevance))
                    or (not control and len(set(relevance)) > 1)), "dataset_retrieval_relevance")
            no_relevant_controls += int(control is True)
            retrieval_count += int(not control)
        else:
            fields = as_object(definition["fields"])
            require(not candidates and set(_texts(definition["required"])) <= set(reference) <= set(fields),
                    "dataset_reference_definition")
            for name, label in reference.items():
                allowed = _texts(fields[name])
                require(isinstance(label, str) and (not allowed or label in allowed), "dataset_reference_value")
    require(0 < len(cases) <= 2000, "dataset_case_count")
    partitions = _fields(data["partitions"], "development calibration holdout")
    membership: dict[str, str] = {}
    for name, members in partitions.items():
        for identity in _texts(members):
            require(identity in cases and identity not in membership, "dataset_partition_membership")
            membership[identity] = name
    require(set(membership) == set(cases), "dataset_partition_membership")
    groups: dict[tuple[str, str], str] = {}
    for identity, case in cases.items():
        for name, group in as_object(case["groups"]).items():
            group_key = (name, _text(group))
            require(group_key not in groups or groups[group_key] == membership[identity], "dataset_group_leakage")
            groups[group_key] = membership[identity]
    duplicate_pairs = 0
    # ponytail: bounded quadratic screen; a larger corpus needs a reviewed external leakage audit.
    case_ids = list(cases)
    for offset, left in enumerate(case_ids):
        for right in case_ids[offset + 1:]:
            if any(_similar(a, b) for a in texts[left] for b in texts[right]):
                require(membership[left] == membership[right], "dataset_duplicate_leakage")
                duplicate_pairs += 1
    adjudication = _fields(data["adjudication"], "origin procedure records")
    require(_text(adjudication["origin"]) in {"authored", "independent_declared"}, "dataset_label_origin")
    annotated: set[str] = set()
    for item in _items(adjudication["records"]):
        record = _fields(item, "case_id annotators adjudicator independent_of_authors blinded_to_outputs "
                         "case_sha256 definition_sha256 reference_sha256 evidence")
        identity = _text(record["case_id"])
        require(identity in cases and identity not in annotated, "dataset_adjudication_case")
        annotated.add(identity)
        annotators = _texts(record["annotators"])
        require(len(annotators) >= 2 and _text(record["adjudicator"]) not in annotators
                and record["independent_of_authors"] is True and record["blinded_to_outputs"] is True,
                "dataset_adjudication_independence")
        require(_digest(record["reference_sha256"]) == _hash(canonical_bytes(as_object(cases[identity]["reference"]))),
                "dataset_adjudication_binding")
        require(_digest(record["case_sha256"]) == _hash(canonical_bytes(cases[identity]))
                and _digest(record["definition_sha256"]) == _hash(canonical_bytes(as_object(
                    definitions[_text(cases[identity]["definition_id"])]))), "dataset_adjudication_binding")
    blockers = []
    if adjudication["origin"] != "independent_declared":
        blockers.append("labels_not_independently_adjudicated")
    elif annotated != set(cases):
        blockers.append("adjudication_incomplete")
    for name in PARTITIONS:
        if not partitions[name]:
            blockers.append(name + "_partition_missing")
    protocol = _fields(data["protocol"], "primary secondary error_tolerances resource_budgets sample_size "
                       "optimisation_partitions final_holdout_used configuration_freeze")
    require(_items(protocol["primary"]), "dataset_primary_metric_missing")
    metrics: dict[str, tuple[float, float]] = {}
    for item in _items(protocol["primary"]) + _items(protocol["secondary"]):
        metric = _fields(item, "metric_id version definition unit range direction denominator")
        identity = _text(metric["metric_id"])
        require(identity not in metrics, "dataset_duplicate_metric")
        for field in ("version", "definition", "denominator"):
            _text(metric[field])
        unit = _text(metric["unit"])
        require(unit in {"ratio", "brier_0_2", "seconds", "bytes", "count"}
                and _text(metric["direction"]) in {"minimize", "maximize"}, "dataset_metric_definition")
        bounds = _items(metric["range"])
        require(len(bounds) == 2, "dataset_metric_range")
        low, high = _number(bounds[0]), _number(bounds[1])
        require(0 <= low < high and (unit != "ratio" or high <= 1)
                and (unit != "brier_0_2" or (low, high) == (0, 2)), "dataset_metric_range")
        metrics[identity] = (low, high)
    bounded: set[str] = set()
    for item in _items(protocol["error_tolerances"]):
        tolerance = _fields(item, "metric_id lower upper")
        identity = _text(tolerance["metric_id"])
        require(identity in metrics and identity not in bounded, "dataset_tolerance")
        bounded.add(identity)
        low, high = metrics[identity]
        require(low <= _number(tolerance["lower"]) <= _number(tolerance["upper"]) <= high, "dataset_tolerance")
    if not {_text(as_object(item)["metric_id"]) for item in _items(protocol["primary"])} <= bounded:
        blockers.append("primary_tolerances_incomplete")
    budgets = _fields(protocol["resource_budgets"], "max_latency_seconds max_peak_rss_bytes max_total_seconds max_spend_usd")
    for name, budget in budgets.items():
        if budget is not None:
            require(_number(budget) >= 0 and (name == "max_spend_usd" or _number(budget) > 0), "dataset_resource_budget")
    if any(value is None for value in budgets.values()):
        blockers.append("resource_budgets_incomplete")
    sample = _fields(protocol["sample_size"], "planned_holdout_groups rationale claim")
    planned = _count(sample["planned_holdout_groups"])
    _text(sample["rationale"])
    require(_text(sample["claim"]) in {"development_only", "external_prespecified"}, "dataset_sample_claim")
    held_groups = {_text(as_object(cases[key]["groups"])["source"]) for key in _texts(partitions["holdout"])}
    if sample["claim"] == "development_only" or planned == 0 or len(held_groups) < planned:
        blockers.append("independent_sample_size_not_established")
    require(set(_texts(protocol["optimisation_partitions"])) <= {"development", "calibration"}, "dataset_holdout_optimisation")
    require(type(protocol["final_holdout_used"]) is bool, "dataset_holdout_flag")
    require(not protocol["final_holdout_used"] or protocol["configuration_freeze"] is not None, "dataset_unfrozen_holdout_use")
    if protocol["configuration_freeze"] is None:
        blockers.append("configuration_not_frozen")
    for ref in _references(data):
        _file_bytes(ref, root)
    return {"status": "blocked" if blockers else "prepared_for_external_review", "dataset_id": data["dataset_id"],
            "manifest_sha256": _hash(canonical_bytes(data)), "partitions": {k: len(_items(v)) for k, v in partitions.items()},
            "within_partition_duplicate_pairs": duplicate_pairs, "meaningful_retrieval_cases": retrieval_count,
            "no_relevant_controls": no_relevant_controls,
            "blockers": blockers, "independent_labels_authenticated": False, "rights_authenticated": False,
            "task_qualified": False, "deployment_authorized": False, "execution_authorized": False}


def freeze_dataset(value: object, root: Path, output: Path) -> dict[str, object]:
    """Write a new self-contained bundle. Failed partial freezes are never accepted or overwritten."""
    report = validate_dataset(value, root)
    data = as_object(value)
    output.mkdir(parents=True, exist_ok=False)
    copied: set[str] = set()
    for value in _references(data):
        ref = as_object(value)
        name = _text(ref["path"])
        if name not in copied:
            content = _file_bytes(ref, root)
            path = output / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(content)
            copied.add(name)
    payload = canonical_bytes(data)
    with (output / "manifest.json").open("xb") as stream:
        stream.write(payload)
    return {**report, "manifest_sha256": _hash(payload), "frozen": True}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("validate", "freeze"))
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        value = decode_object(args.manifest.read_bytes(), maximum_bytes=16 * 1024 * 1024)
        root = args.root
        if args.command == "freeze":
            require(args.output is not None, "dataset_output_required")
            result = freeze_dataset(value, root, args.output)
        else:
            result = validate_dataset(value, root)
        print(json.dumps(result, sort_keys=True, allow_nan=False))
    except (ContractError, OSError) as error:
        parser.exit(2, f"dataset: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
