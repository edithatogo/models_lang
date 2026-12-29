"""Offline evidence registry and deterministic selection; never starts a model."""
from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
from typing import Mapping, Sequence, cast

from .contract import ContractError, as_object, decode_object, require


def _fields(value: object, names: str) -> dict[str, object]:
    result = as_object(value)
    require(set(result) == set(names.split()), "qualification_fields")
    return result


def _text(value: object) -> str:
    require(isinstance(value, str) and bool(value.strip()), "qualification_text")
    return cast(str, value)


def _integer(value: object) -> int:
    require(type(value) is int and value >= 0, "qualification_count")
    return cast(int, value)


def _number(value: object) -> float:
    require(type(value) in (int, float), "qualification_number")
    try:
        result = float(cast(float, value))
    except (ValueError, OverflowError):
        raise ContractError("qualification_number") from None
    require(math.isfinite(result), "qualification_number")
    return result


def _date(value: object) -> date:
    text = _text(value)
    require(re.fullmatch(r"\d{4}-\d{2}-\d{2}", text), "qualification_date")
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise ContractError("qualification_date") from None


def _digest(value: object, length: int = 64) -> str:
    text = _text(value)
    require(re.fullmatch(r"[0-9a-f]{" + str(length) + r"}", text), "qualification_digest")
    return text


def _items(value: object) -> list[object]:
    require(isinstance(value, list), "qualification_list")
    return cast(list[object], value)


def _enum(value: object, allowed: set[str], reason: str) -> None:
    require(isinstance(value, str) and value in allowed, reason)


def _evidence(value: object, root: Path) -> set[str]:
    roles: set[str] = set()
    evidence = _items(value)
    require(evidence, "qualification_evidence_missing")
    for item in evidence:
        ref = _fields(item, "role path sha256")
        role = _text(ref["role"])
        require(role in {"run", "task_review", "rights"}, "qualification_evidence_role")
        relative = PurePosixPath(_text(ref["path"]))
        require(not relative.is_absolute() and ".." not in relative.parts
                and "\\" not in str(relative), "qualification_evidence_path")
        path = (root / str(relative)).resolve()
        require(path.is_relative_to(root.resolve()) and path.is_file(), "qualification_evidence_path")
        expected = _digest(ref["sha256"])
        require(hashlib.sha256(path.read_bytes()).hexdigest() == expected,
                "qualification_evidence_changed")
        roles.add(role)
    require("run" in roles, "qualification_run_evidence_missing")
    return roles


def _metric(value: object) -> dict[str, object]:
    metric = _fields(value, "value unit sample_count independent_groups interval")
    _enum(metric["unit"], {"ratio", "seconds", "bytes", "count"}, "qualification_unit")
    count = _integer(metric["sample_count"])
    groups = metric["independent_groups"]
    if groups is not None:
        require(_integer(groups) <= count, "qualification_metric_groups")
    number = metric["value"]
    if number is None:
        require(metric["interval"] is None, "qualification_unknown_interval")
    else:
        number = _number(number)
        require(count > 0 and number >= 0, "qualification_measurement")
        if metric["unit"] == "ratio":
            require(number <= 1, "qualification_ratio")
        if metric["interval"] is not None:
            interval = _fields(metric["interval"], "lower upper confidence method")
            require(_number(interval["lower"]) <= number <= _number(interval["upper"]),
                    "qualification_interval")
            require(0 < _number(interval["confidence"]) < 1, "qualification_confidence")
            _text(interval["method"])
    return metric


def validate_registry(value: object, root: Path) -> dict[str, object]:
    """Validate identities, evidence bytes and claim boundaries using only local files."""
    registry = _fields(value, "schema_version as_of records invalidations")
    require(type(registry["schema_version"]) is int and registry["schema_version"] == 1,
            "qualification_registry_version")
    as_of = _date(registry["as_of"])
    identities: set[str] = set()
    units: dict[str, object] = {}
    for value in _items(registry["records"]):
        record = _fields(value, "schema_version record_id candidate_id checkpoint_revision source_revision "
                         "task_id hardware_id runtime_id execution_mode data_class rights_scope "
                         "qualification_scope status approval evaluated_on valid_until evaluation "
                         "metrics evidence limitations")
        require(type(record["schema_version"]) is int and record["schema_version"] == 2,
                "qualification_result_version")
        identity = _text(record["record_id"])
        require(re.fullmatch(r"[a-z0-9][a-z0-9._-]*", identity), "qualification_record_id")
        require(identity not in identities, "qualification_duplicate_record")
        identities.add(identity)
        for key in ("candidate_id", "task_id", "hardware_id", "runtime_id", "rights_scope"):
            _text(record[key])
        _digest(record["checkpoint_revision"], 40)
        _digest(record["source_revision"], 40)
        _enum(record["execution_mode"], {"local", "hosted"}, "qualification_execution_mode")
        _enum(record["data_class"], {"synthetic", "public_rights_cleared", "controlled_local"},
              "qualification_data_class")
        _enum(record["qualification_scope"], {"functional", "task"}, "qualification_scope")
        _enum(record["status"], {"passed", "failed", "blocked", "unverified"}, "qualification_status")
        _enum(record["approval"], {"none", "research_only", "human_reviewed", "product_authorised"},
              "qualification_approval")
        evaluated = _date(record["evaluated_on"])
        require(evaluated <= as_of, "qualification_future_record")
        if record["valid_until"] is not None:
            require(_date(record["valid_until"]) >= evaluated, "qualification_validity")
        evaluation = _fields(record["evaluation"], "split fixture_sha256 planned_cases observed_cases "
                             "independent_groups grouping quality_metric")
        _enum(evaluation["split"], {"canary", "development", "holdout"}, "qualification_split")
        _digest(evaluation["fixture_sha256"])
        planned = _integer(evaluation["planned_cases"])
        require(planned > 0 and _integer(evaluation["observed_cases"]) <= planned,
                "qualification_denominator")
        groups = _integer(evaluation["independent_groups"])
        require(groups <= planned, "qualification_groups")
        _text(evaluation["grouping"])
        if evaluation["quality_metric"] is not None:
            require(re.fullmatch(r"[a-z][a-z0-9_]*", _text(evaluation["quality_metric"])),
                    "qualification_metric_name")
        for name, value in as_object(record["metrics"]).items():
            require(re.fullmatch(r"[a-z][a-z0-9_]*", name), "qualification_metric_name")
            metric = _metric(value)
            require(name not in units or units[name] == metric["unit"], "qualification_inconsistent_units")
            units[name] = metric["unit"]
        for limitation in _items(record["limitations"]):
            _text(limitation)
        roles = _evidence(record["evidence"], root)
        if record["qualification_scope"] == "task" and record["status"] == "passed":
            require(evaluation["split"] == "holdout" and groups > 0,
                    "qualification_holdout_required")
            require(_integer(evaluation["observed_cases"]) > 0, "qualification_observations_required")
            metrics = as_object(record["metrics"])
            primary = _text(evaluation["quality_metric"])
            require(primary in metrics, "qualification_quality_metric_required")
            quality = as_object(metrics[primary])
            require(quality["value"] is not None and quality["sample_count"] == planned
                    and quality["independent_groups"] == groups, "qualification_quality_denominator")
            require(record["approval"] != "none" and record["valid_until"] is not None,
                    "qualification_review_required")
            require({"task_review", "rights"} <= roles, "qualification_review_evidence_missing")
    invalidated: set[str] = set()
    for value in _items(registry["invalidations"]):
        invalidation = _fields(value, "record_id effective_on reason")
        identity = _text(invalidation["record_id"])
        require(identity in identities and identity not in invalidated, "qualification_invalidation_id")
        invalidated.add(identity)
        require(_date(invalidation["effective_on"]) <= as_of, "qualification_future_invalidation")
        _text(invalidation["reason"])
    return registry


def load_registry(root: Path, path: Path | None = None) -> dict[str, object]:
    """Load a checkout/export; a changed evidence file invalidates the read."""
    location = path if path is not None else root / "catalog/qualifications.json"
    return validate_registry(decode_object(location.read_bytes()), root)


def select_qualified(
    registry: Mapping[str, object], *, root: Path, task_id: str, hardware_id: str,
    data_class: str, rights_scope: str, as_of: str, runtime_id: str | None = None,
    require_local: bool = True, minimum: Mapping[str, float] | None = None,
    maximum: Mapping[str, float] | None = None,
) -> dict[str, object]:
    """Return all exact matches in stable ID order; never infer quality or start inference."""
    require(type(require_local) is bool, "qualification_local_flag")
    validated = validate_registry(dict(registry), root)
    on = _date(as_of)
    # A stale export cannot establish that no later invalidation exists.
    require(on == _date(validated["as_of"]), "qualification_snapshot_date_mismatch")
    requested = {"task_id": task_id, "hardware_id": hardware_id, "data_class": data_class,
                 "rights_scope": rights_scope}
    for item in requested.values():
        _text(item)
    if runtime_id is not None:
        requested["runtime_id"] = _text(runtime_id)
    lower, upper = dict(minimum or {}), dict(maximum or {})
    for name, bound in list(lower.items()) + list(upper.items()):
        _text(name)
        _number(bound)
    require(all(lower[name] <= upper[name] for name in lower.keys() & upper.keys()),
            "qualification_contradictory_bounds")
    invalidated = {_text(as_object(item)["record_id"]) for item in _items(validated["invalidations"])}
    eligible: list[dict[str, object]] = []
    excluded: list[dict[str, object]] = []
    for value in _items(validated["records"]):
        record = as_object(value)
        reasons = [key + "_mismatch" for key, expected in requested.items() if record[key] != expected]
        if record["qualification_scope"] != "task" or record["status"] != "passed":
            reasons.append("no_passing_task_qualification")
        if record["record_id"] in invalidated:
            reasons.append("invalidated")
        if require_local and record["execution_mode"] != "local":
            reasons.append("local_execution_required")
        if record["valid_until"] is None or _date(record["valid_until"]) < on:
            reasons.append("qualification_expired_or_unbounded")
        metrics = as_object(record["metrics"])
        for name in sorted(lower.keys() | upper.keys()):
            metric = as_object(metrics[name]) if name in metrics else {}
            value = metric.get("value")
            if value is None:
                reasons.append("missing_measurement:" + name)
            elif (name in lower and _number(value) < lower[name]) or (name in upper and _number(value) > upper[name]):
                reasons.append("metric_constraint:" + name)
        if reasons:
            excluded.append({"record_id": record["record_id"], "reasons": sorted(reasons)})
        else:
            eligible.append(record)
    return {"status": "matched" if eligible else "no_match", "as_of": as_of,
            "eligible": sorted(eligible, key=lambda item: str(item["record_id"])),
            "excluded": sorted(excluded, key=lambda item: str(item["record_id"])),
            "selection_order": "record_id", "execution_authorised": False}


def render_dashboard(registry: Mapping[str, object]) -> str:
    """Derived status only; no performance leaderboard or inferred promotion."""
    def cell(value: object) -> str:
        return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ")

    lines = ["# Qualification evidence status", "", "Generated from `catalog/qualifications.json`; do not edit by hand.",
             "", f"Registry snapshot: **{registry['as_of']}**. Selection never authorises execution.", "",
             "| Record | Candidate | Scope | Outcome | Observed / planned cases | Independent groups |",
             "| --- | --- | --- | --- | ---: | ---: |"]
    invalidated = {as_object(item)["record_id"] for item in _items(registry["invalidations"])}
    for value in sorted(_items(registry["records"]), key=lambda item: str(as_object(item)["record_id"])):
        record = as_object(value)
        evaluation = as_object(record["evaluation"])
        outcome = "invalidated" if record["record_id"] in invalidated else record["status"]
        lines.append("| " + " | ".join(cell(item) for item in (
            record["record_id"], record["candidate_id"], record["qualification_scope"], outcome,
            f"{evaluation['observed_cases']} / {evaluation['planned_cases']}", evaluation["independent_groups"],
        )) + " |")
    lines.extend(["", "A functional pass checks the recorded workload's execution. It does not establish task accuracy,",
                  "calibration, ranking benefit or permission for routine service. Historical failures remain visible.", ""])
    return "\n".join(lines)


def _bounds(values: Sequence[str]) -> dict[str, float]:
    result: dict[str, float] = {}
    for item in values:
        name, separator, value = item.partition("=")
        require(separator and name not in result, "qualification_metric_argument")
        try:
            result[name] = _number(float(value))
        except ValueError:
            raise ContractError("qualification_metric_argument") from None
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("validate", "dashboard", "select"):
        command = commands.add_parser(name)
        command.add_argument("--root", type=Path, default=Path.cwd())
        if name == "dashboard":
            command.add_argument("--output", type=Path, required=True)
            command.add_argument("--check", action="store_true")
        if name == "select":
            for field in ("task-id", "hardware-id", "data-class", "rights-scope", "as-of"):
                command.add_argument("--" + field, required=True)
            command.add_argument("--runtime-id")
            command.add_argument("--allow-hosted", action="store_true")
            command.add_argument("--minimum", action="append", default=[])
            command.add_argument("--maximum", action="append", default=[])
    args = parser.parse_args(argv)
    try:
        registry = load_registry(args.root)
        if args.command == "validate":
            print(json.dumps({"status": "valid", "records": len(_items(registry["records"]))}))
        elif args.command == "dashboard":
            rendered = render_dashboard(registry)
            if args.check:
                require(args.output.read_text(encoding="utf-8") == rendered, "qualification_dashboard_stale")
            else:
                args.output.write_text(rendered, encoding="utf-8")
        else:
            result = select_qualified(registry, root=args.root, task_id=args.task_id,
                                      hardware_id=args.hardware_id, data_class=args.data_class,
                                      rights_scope=args.rights_scope, as_of=args.as_of,
                                      runtime_id=args.runtime_id, require_local=not args.allow_hosted,
                                      minimum=_bounds(args.minimum), maximum=_bounds(args.maximum))
            print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    except (ContractError, OSError) as error:
        parser.exit(2, f"qualification: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
