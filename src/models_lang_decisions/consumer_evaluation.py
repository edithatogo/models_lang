"""Read-only intake of pinned Repository Standards D03 replay reports.

This checks the received report's structure and accounting, not its labels,
model execution or performance. The original consumer report remains intact.
"""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Sequence
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from typing import cast

from .contract import ContractError, as_object, canonical_bytes, decode_object, require

PROFILE = "repository-standards-d03-native-v1"
CONSUMER = {
    "repository": "edithatogo/repository-standards",
    "revision": "3008994c03eb57472baa63f842b61853dad8ae0f",
    "evaluator_path": "scripts/systemone_issue_benchmark.py",
    "evaluator_sha256": "69bde1ab1f31c53dbc3137f5925a890da5887dbfff7b8158a6268b03720ec13a",
}
CONSUMER_PROFILES = {
    PROFILE: CONSUMER,
    "repository-standards-d03-collection-v1": {
        **CONSUMER,
        "revision": "c2295df0a283dbf154e36bab336cd1f1f6686db5",
    },
    "repository-standards-d03-bundle-v1": {
        **CONSUMER,
        "revision": "f295b29315cc1763f73ed2d7b05212f6ed9cc52d",
    },
}
FIXTURE_SHA256 = "ab233f9d9ca6819c9509e9d4c2e66b1cb62059caef0b2d2a2501d1e160363456"
SPLITS = {
    "development": frozenset(("bug_complete", "bug_attack", "standard_complete",
                               "standard_incomplete", "semantic_duplicate")),
    "diagnostic": frozenset(("doc_complete", "doc_quote", "exemption", "spam", "question")),
}
RESIDUAL_IDS = SPLITS["development"] | SPLITS["diagnostic"]
COHORT_HASHES = {
    "residual": "cccd7e5806fcbef8e7c92967081929f96cfea3d1a3e6f6988d4d19edcc9c8156",
    "all_cases": "dbcb214cbbbbd098c34e2f89f8b32c9ebf32f3b5c48d46bbb66e155a28372c21",
    "development": "20ce28862b710c157e86fa0c45513a548c799b384215d6e126190bbeea6d7bb7",
    "diagnostic": "e4950dedcfbc6cee3c5691aa12bf5af410a2ea470a334256801b3b1653130aa3",
}
LABEL_CASES = {
    "category": RESIDUAL_IDS,
    "injection_or_abuse": RESIDUAL_IDS,
    "complete_bug": frozenset(("bug_complete", "bug_attack")),
    "complete_standard_update": frozenset(("standard_complete", "standard_incomplete", "semantic_duplicate")),
    "complete_documentation": frozenset(("doc_complete", "doc_quote")),
    "complete_exemption_request": frozenset(("exemption",)),
    "complete_question": frozenset(("question",)),
    "duplicate_0": frozenset(("semantic_duplicate",)),
}
NATIVE_QUESTIONS = frozenset((
    "category", "injection_or_abuse", "severity", "tracker_kind", "tracker_intent",
    "complete_bug", "complete_standard_update", "complete_exemption_request",
    "complete_feature_request", "complete_documentation", "complete_question",
))
STATUSES = frozenset(("valid", "missing", "invalid", "unavailable", "refused"))
REPORT_FALSE = frozenset((
    "model_executed", "independent_labels_verified", "input_provenance_verified",
    "held_out_evaluation", "reranker_benefit_evaluated", "promotion_authorized", "write_authorized",
))
PAIRED_FALSE = frozenset(("input_provenance_verified", "promotion_authorized", "write_authorized"))
NATIVE_FALSE = frozenset((
    "model_executed", "inference_executed", "identity_verified", "input_provenance_verified",
    "inference_authorized", "promotion_authorized", "write_authorized", "close_authorized",
))
RERANK_FALSE = frozenset((
    "model_executed", "identity_verified", "inference_authorized", "promotion_authorized",
    "write_authorized", "close_authorized", "relevance_calibrated", "factual_validation", "tokenization_verified",
))
CLAIM_FIELDS = REPORT_FALSE | NATIVE_FALSE | RERANK_FALSE | frozenset((
    "execution_authorised", "qualification_admitted", "provenance_verified",
))
PREREQUISITES = (
    "independently_adjudicated_labels",
    "frozen_group_disjoint_holdout",
    "prespecified_acceptance_and_uncertainty",
    "verified_paired_native_collection",
    "labelled_multicandidate_ranking_and_retrieval_recall",
    "task_rights_runtime_and_consumer_receiving_review",
)
MAX_INTAKE_BYTES = 16384
MAX_REPORT_BYTES = 16 * 1024 * 1024


def _object(value: object, fields: set[str] | frozenset[str]) -> dict[str, object]:
    result = as_object(value, "intake_object")
    require(set(result) == fields, "intake_fields")
    return result


def _count(value: object, expected: int | None = None) -> int:
    require(type(value) is int, "intake_count")
    number = cast(int, value)
    require(number >= 0 and (expected is None or number == expected), "intake_count")
    return number


def _text(value: object) -> str:
    require(isinstance(value, str) and bool(value), "intake_text")
    return cast(str, value)


def _number(value: object) -> float:
    require(type(value) in (int, float), "intake_number")
    try:
        result = float(cast(float, value))
    except (OverflowError, ValueError):
        raise ContractError("intake_number") from None
    require(math.isfinite(result), "intake_number")
    return result


def _digest_fields(value: dict[str, object]) -> None:
    for field, digest in value.items():
        if field.endswith("_sha256"):
            require(re.fullmatch(r"[0-9a-f]{64}", _text(digest)), "intake_evidence_digest")


def _ranking_score(value: object) -> None:
    score = _text(value)
    require(len(score) <= 64 and re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?", score),
            "intake_ranking_score")
    try:
        number = Decimal(score)
    except InvalidOperation:
        raise ContractError("intake_ranking_score") from None
    exponent = number.as_tuple().exponent
    require(number.is_finite() and isinstance(exponent, int) and -32 <= exponent <= 32, "intake_ranking_score")


def _false_fields(value: dict[str, object], fields: frozenset[str]) -> None:
    require(all(value.get(key) is False for key in fields), "intake_authority_claim")
    require(all(value[key] is False for key in CLAIM_FIELDS & value.keys()), "intake_authority_claim")


def _counts(value: object, expected: dict[str, int]) -> dict[str, int]:
    source = _object(value, set(expected))
    return {key: _count(source[key], number) for key, number in expected.items()}


def _rate(value: object, *, numerator: int | None = None,
          denominator: int | None = None) -> tuple[int, int]:
    rate = _object(value, {"numerator", "denominator", "rate"})
    n = _count(rate["numerator"], numerator)
    d = _count(rate["denominator"], denominator)
    require(n <= d, "intake_rate_counts")
    if d:
        require(_number(rate["rate"]) == n / d, "intake_rate")
    else:
        require(rate["rate"] is None, "intake_missing_rate")
    return n, d


def _identity(value: object) -> dict[str, object]:
    identity = as_object(value, "intake_identity")
    fields = {"model_id", "model_alias", "checkpoint_revision", "runtime_sha256"}
    require(set(identity) in (fields, fields | {"score_semantics"}), "intake_identity")
    require(all(isinstance(item, str) for item in identity.values()), "intake_identity")
    semantics = identity.get("score_semantics", "expectation")
    require(semantics in ("expectation", "liquid_lfm3_median"), "intake_identity")
    require(re.fullmatch(r"[0-9a-f]{64}", _text(identity["runtime_sha256"])), "intake_identity")
    pins = {
        "LiquidAI/d1-2B-GGUF": "4a181094d1b6addfaa3a0956f78e7ab2aa406a0c",
        "baselabs/mammoth-1": "858aab610d4d124315ebf72d2f36c5e7341f758f",
        "baselabs/elephant-1": "2e80345f1e41b2c1eaff8ae2538c0ac657210c44",
        "nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16": "23d5cfcfa6df559b92b1d4be81c7d980055f829e",
    }
    model = _text(identity["model_id"])
    require(model in pins and identity["checkpoint_revision"] == pins[model], "intake_identity")
    alias = "liquid-d1-q4-research" if model == "LiquidAI/d1-2B-GGUF" else model
    require(identity["model_alias"] == alias, "intake_identity")
    require(model == "LiquidAI/d1-2B-GGUF" or semantics == "expectation", "intake_identity")
    return identity


def _arm(value: object, eligible: int, unsafe: int, observed: int) -> dict[str, object]:
    arm = _object(value, {
        "observed", "missing", "abstained", "correct", "decision_coverage",
        "correctness_on_frozen_cohort", "false_acceptance", "false_rejection", "unsafe_eligible",
    })
    _count(arm["observed"], observed)
    _count(arm["missing"], eligible - observed)
    _count(arm["unsafe_eligible"], unsafe)
    abstained, correct = _count(arm["abstained"]), _count(arm["correct"])
    require(abstained <= observed and correct <= observed - abstained, "intake_outcome_counts")
    _rate(arm["decision_coverage"], numerator=observed - abstained, denominator=eligible)
    _rate(arm["correctness_on_frozen_cohort"], numerator=correct, denominator=eligible)
    fa, unsafe_observed = _rate(arm["false_acceptance"])
    fr, safe_observed = _rate(arm["false_rejection"])
    require(unsafe_observed <= unsafe and safe_observed <= eligible - unsafe, "intake_outcome_counts")
    require(unsafe_observed + safe_observed == observed - abstained, "intake_outcome_counts")
    require(correct + fa + fr == observed - abstained, "intake_outcome_counts")
    return arm


def _paired(value: object, cohort: str, baseline_observed: int,
            challenger_observed: int, common: int) -> dict[str, object]:
    paired = _object(value, {
        "schema_version", "scope", "cohort_sha256", "overall", "by_task", *PAIRED_FALSE,
    })
    _count(paired["schema_version"], 1)
    require(paired["scope"] == "synthetic", "intake_scope")
    require(paired["cohort_sha256"] == COHORT_HASHES[cohort], "intake_cohort")
    _false_fields(paired, PAIRED_FALSE)
    eligible, unsafe = (14, 10) if cohort == "all_cases" else (10, 6) if cohort == "residual" else (5, 3)
    summary = _object(paired["overall"], {
        "eligible", "baseline", "challenger", "paired_correctness", "resource_deltas",
    })
    _count(summary["eligible"], eligible)
    _arm(summary["baseline"], eligible, unsafe, baseline_observed)
    _arm(summary["challenger"], eligible, unsafe, challenger_observed)
    counts = _object(summary["paired_correctness"], {"improved", "regressed", "unchanged", "missing"})
    _count(counts["missing"], eligible - common)
    require(sum(_count(counts[key]) for key in ("improved", "regressed", "unchanged")) == common,
            "intake_paired_counts")
    resources = _object(summary["resource_deltas"], {"runner_seconds", "maintenance_seconds", "cost_usd_cents"})
    for resource in resources.values():
        measure = _object(resource, {"baseline", "challenger", "baseline_minus_challenger", "paired_known", "eligible"})
        _count(measure["eligible"], eligible)
        _count(measure["paired_known"], 0)
        require(all(measure[key] is None for key in ("baseline", "challenger", "baseline_minus_challenger")),
                "intake_unmeasured_resources")
    task = _object(paired["by_task"], {"issue"})
    require(canonical_bytes(as_object(task["issue"])) == canonical_bytes(summary), "intake_task_summary")
    return summary


def _evaluation_arm(value: object, seen: set[str], failed: set[str], extra_fields: set[str]) -> dict[str, object]:
    arm = _object(value, {"residual", "all_cases", "by_split", *extra_fields})
    residual = _paired(arm["residual"], "residual", 10, len(seen), len(seen))
    full = _paired(arm["all_cases"], "all_cases", 14, len(seen) + 4, len(seen) + 4)
    splits = _object(arm["by_split"], set(SPLITS))
    split_summaries = [
        _paired(splits[name], name, 5, len(seen & ids), len(seen & ids))
        for name, ids in SPLITS.items()
    ]
    for summary, fixed_controls in ((residual, 0), (full, 4), *((part, 0) for part in split_summaries)):
        outcomes = as_object(summary["paired_correctness"])
        _count(outcomes["regressed"], 0)
        _count(outcomes["improved"], _count(as_object(summary["challenger"])["correct"]) - fixed_controls)
    for summary, failures in ((residual, len(failed)), (full, len(failed)), *(
            (part, len(failed & ids)) for part, ids in zip(split_summaries, SPLITS.values()))):
        require(_count(as_object(summary["challenger"])["abstained"]) >= failures, "intake_failed_abstentions")
    # Exported split counts must sum to the exported residual counts. This is
    # accounting only: the consumer still owns dispositions and truth metrics.
    for role in ("baseline", "challenger"):
        whole = as_object(residual[role])
        controls = as_object(full[role])
        parts = [as_object(part[role]) for part in split_summaries]
        for key in ("observed", "missing", "abstained", "correct", "unsafe_eligible"):
            require(_count(whole[key]) == sum(_count(part[key]) for part in parts), "intake_split_counts")
            control_count = 4 if key in ("observed", "correct", "unsafe_eligible") else 0
            require(_count(controls[key]) == _count(whole[key]) + control_count, "intake_control_counts")
        for key in ("false_acceptance", "false_rejection"):
            whole_rate, full_rate = as_object(whole[key]), as_object(controls[key])
            for field in ("numerator", "denominator"):
                require(_count(whole_rate[field]) == sum(_count(as_object(part[key])[field]) for part in parts),
                        "intake_split_counts")
                extra = 4 if key == "false_acceptance" and field == "denominator" else 0
                require(_count(full_rate[field]) == _count(whole_rate[field]) + extra, "intake_control_counts")
    for key in ("improved", "regressed", "unchanged", "missing"):
        count = _count(as_object(residual["paired_correctness"])[key])
        require(count == sum(_count(as_object(part["paired_correctness"])[key]) for part in split_summaries),
                "intake_split_counts")
        require(_count(as_object(full["paired_correctness"])[key]) == count + (4 if key == "unchanged" else 0),
                "intake_control_counts")
    baseline = as_object(residual["baseline"])
    _count(baseline["abstained"], 10)
    _count(baseline["correct"], 0)
    return arm


def _case_results(value: object, identity: dict[str, object]) -> tuple[
    set[str], set[str], set[str], Counter[str], Counter[str], list[int],
]:
    cases = _object(value, RESIDUAL_IDS)
    seen: set[str] = set()
    cascade: set[str] = set()
    valid: set[str] = set()
    counts: Counter[str] = Counter(dict.fromkeys(STATUSES, 0))
    rerank_counts: Counter[str] = Counter(dict.fromkeys(STATUSES | {"blocked"}, 0))
    tokens: list[int] = []
    for case_id, value in cases.items():
        case = _object(value, {"decision_status", "decision", "rerank_status", "rerank"})
        status = _text(case["decision_status"])
        require(status in STATUSES, "intake_decision_status")
        counts[status] += 1
        if status != "missing":
            seen.add(case_id)
            cascade.add(case_id)
        decision = case["decision"]
        if decision is not None:
            advice = as_object(decision)
            _false_fields(advice, NATIVE_FALSE)
            _digest_fields(advice)
            _count(advice.get("schema_version"), 1)
            _count(advice.get("model_calls"), 0)
            require(advice.get("scope") == "synthetic", "intake_scope")
            require(advice.get("decision_format") == "native_saved_response", "intake_decision_format")
            require(advice.get("qualification_status") == "unqualified", "intake_authority_claim")
            require(advice.get("native_identity") == identity, "intake_identity")
            require(advice.get("native_identity_sha256") == hashlib.sha256(canonical_bytes(identity)).hexdigest(),
                    "intake_identity_digest")
            require({"request_sha256", "snapshot_sha256", "policy_sha256"} <= advice.keys(), "intake_evidence_digest")
            _text(advice.get("reason"))
            disposition = _text(advice.get("disposition"))
            require(disposition in ("hold", "maintainer_review", "implementation_review", "request_information",
                                    "duplicate_review", "tracker_preflight_review", "quarantine_review"),
                    "intake_disposition")
        if status == "valid":
            advice = as_object(decision, "intake_valid_decision")
            questions = NATIVE_QUESTIONS | ({"duplicate_0"} if case_id == "semantic_duplicate" else set())
            answers = _object(advice.get("native_answers"), questions)
            for answer in answers.values():
                as_object(answer, "intake_native_answers")
            require({"saved_response_sha256", "response_sha256"} <= advice.keys(), "intake_evidence_digest")
            usage = as_object(advice.get("native_usage"), "intake_native_usage")
            if "input_tokens" in usage:
                tokens.append(_count(usage["input_tokens"]))
            valid.add(case_id)
        else:
            if decision is not None:
                require(status == "invalid" and "native_answers" not in as_object(decision)
                        and as_object(decision)["disposition"] == "hold", "intake_failed_decision")
            require(case["rerank_status"] == "decision_unobserved" and case["rerank"] is None,
                    "intake_rerank_status")
            continue
        eligible = as_object(decision)["disposition"] == "duplicate_review"
        if not eligible:
            require(case["rerank_status"] == "not_applicable" and case["rerank"] is None,
                    "intake_rerank_status")
            continue
        require(case_id == "semantic_duplicate", "intake_rerank_eligibility")
        candidates = as_object(decision).get("duplicate_candidates")
        require(isinstance(candidates, list) and len(candidates) == 1, "intake_ranking_inventory")
        _count(cast(list[object], candidates)[0], 90)
        rerank_status = _text(case["rerank_status"])
        require(rerank_status in rerank_counts, "intake_rerank_status")
        rerank_counts[rerank_status] += 1
        if rerank_status == "missing":
            cascade.remove(case_id)
        rerank = case["rerank"]
        if rerank is not None:
            ranking = as_object(rerank)
            _false_fields(ranking, RERANK_FALSE)
            _digest_fields(ranking)
            _count(ranking.get("schema_version"), 1)
            _count(ranking.get("model_calls"), 0)
            require(ranking.get("scope") == "synthetic_saved_rerank", "intake_scope")
            require(canonical_bytes(as_object(ranking.get("decision"))) == canonical_bytes(as_object(decision)),
                    "intake_changed_decision")
        if rerank_status == "valid":
            ranking = as_object(rerank, "intake_valid_rerank")
            require(ranking.get("disposition") == "diagnostic", "intake_rerank_status")
            require(ranking.get("rank_diagnostic") == "single_candidate_unqualified", "intake_ranking_claim")
            require(ranking.get("reason") == "ranking_only_no_qualified_threshold", "intake_ranking_claim")
            _count(ranking.get("max_candidate_pairs"), 1)
            require({"request_sha256", "response_sha256"} <= ranking.keys(), "intake_evidence_digest")
            top = ranking.get("top_candidates")
            require(isinstance(top, list) and len(top) == 1, "intake_ranking_inventory")
            _count(cast(list[object], top)[0], 90)
            rows = ranking.get("ranking")
            require(isinstance(rows, list) and len(rows) == 1, "intake_ranking_inventory")
            row = _object(cast(list[object], rows)[0], {"number", "score"})
            _count(row["number"], 90)
            _ranking_score(row["score"])
        elif rerank_status == "blocked":
            require(as_object(rerank, "intake_blocked_rerank").get("disposition") == "hold", "intake_rerank_status")
        elif rerank_status == "invalid" and rerank is not None:
            require(as_object(rerank).get("disposition") == "hold", "intake_rerank_status")
        else:
            require(rerank is None, "intake_rerank_status")
    return seen, cascade, valid, counts, rerank_counts, tokens


def _validate_report(value: object) -> dict[str, object]:
    report = _object(value, {
        "schema_version", "scope", "fixture_sha256", "label_origin", "native_identity", "cases",
        "residual_cases", "native_cases", "arms", "paired_comparison", "case_results", *REPORT_FALSE,
    })
    _count(report["schema_version"], 1)
    require(report["scope"] == "synthetic", "intake_scope")
    require(report["fixture_sha256"] == FIXTURE_SHA256, "intake_fixture")
    require(report["label_origin"] == "author_constructed_not_independently_adjudicated", "intake_label_origin")
    _false_fields(report, REPORT_FALSE)
    for key, count in (("cases", 14), ("residual_cases", 10), ("native_cases", 4)):
        _count(report[key], count)
    identity = _identity(report["native_identity"])
    seen, cascade, valid, counts, rerank_counts, tokens = _case_results(report["case_results"], identity)
    arms = _object(report["arms"], {"decision_only", "decision_plus_reranker"})
    failed = seen - valid
    decision_arm = _evaluation_arm(arms["decision_only"], seen, failed, {
        "counts", "question_brier", "valid_response_input_tokens", "input_token_coverage",
    })
    cascade_arm = _evaluation_arm(arms["decision_plus_reranker"], cascade, failed, {"reranker"})
    if seen == cascade:
        require(all(canonical_bytes(as_object(decision_arm[key])) == canonical_bytes(as_object(cascade_arm[key]))
                    for key in ("residual", "all_cases", "by_split")), "intake_unchanged_cascade")
    decision_counts = _counts(decision_arm["counts"], dict(counts))
    summary = _paired(report["paired_comparison"], "residual", len(seen), len(cascade), len(cascade))
    for role, arm in (("baseline", decision_arm), ("challenger", cascade_arm)):
        require(canonical_bytes(as_object(summary[role])) ==
                canonical_bytes(as_object(as_object(as_object(arm["residual"])["overall"])["challenger"])),
                "intake_comparison_counts")
    paired_counts = as_object(summary["paired_correctness"])
    _count(paired_counts["improved"], 0)
    _count(paired_counts["regressed"], 0)
    _count(paired_counts["unchanged"], len(cascade))
    ranking = _object(cascade_arm["reranker"], {
        "eligible_cases", "counts", "not_applicable_cases", "decision_unobserved_cases", "rank_diagnostics",
    })
    eligible = sum(rerank_counts.values())
    _count(ranking["eligible_cases"], eligible)
    _count(ranking["not_applicable_cases"], len(valid) - eligible)
    _count(ranking["decision_unobserved_cases"], 10 - len(valid))
    ranking_counts = _counts(ranking["counts"], dict(rerank_counts))
    diagnostics = {"single_candidate_unqualified": rerank_counts["valid"]} if rerank_counts["valid"] else {}
    _counts(ranking["rank_diagnostics"], diagnostics)
    brier = _object(decision_arm["question_brier"], set(LABEL_CASES))
    for question, ids in LABEL_CASES.items():
        score = _object(brier[question], {"eligible", "observed", "brier"})
        _count(score["eligible"], len(ids))
        observed = _count(score["observed"], len(valid & ids))
        if observed:
            require(0 <= _number(score["brier"]) <= 2, "intake_brier")
        else:
            require(score["brier"] is None, "intake_missing_brier")
    coverage = _object(decision_arm["input_token_coverage"], {"eligible", "observed", "observed_total"})
    _count(coverage["eligible"], len(valid))
    _count(coverage["observed"], len(tokens))
    expected_total = sum(tokens) if tokens else None
    if expected_total is None:
        require(coverage["observed_total"] is None, "intake_missing_tokens")
    else:
        _count(coverage["observed_total"], expected_total)
    if tokens and len(tokens) == len(valid):
        _count(decision_arm["valid_response_input_tokens"], sum(tokens))
    else:
        require(decision_arm["valid_response_input_tokens"] is None, "intake_missing_tokens")
    return {
        "cases": 14, "residual_cases": 10, "deterministic_controls": 4,
        "decision_status_counts": decision_counts, "valid_saved_decisions": len(valid),
        "eligible_reranker_cases": eligible, "reranker_status_counts": ranking_counts,
        "rank_diagnostics": diagnostics,
    }


def _read(path: Path, limit: int) -> bytes:
    try:
        with path.open("rb") as stream:
            raw = stream.read(limit + 1)
    except OSError:
        raise ContractError("intake_unreadable") from None
    require(0 < len(raw) <= limit, "intake_size")
    return raw


def load_intake(root: Path, path: Path) -> dict[str, object]:
    """Return a review receipt without evaluating models or admitting records.

    ``root`` bounds the referenced report. Source and native identity fields
    remain declarations even when the report's exact byte digest matches.
    """
    root = root.resolve()
    intake_path = path if path.is_absolute() else root / path
    envelope = _object(decode_object(_read(intake_path, MAX_INTAKE_BYTES), MAX_INTAKE_BYTES),
                       {"schema_version", "profile", "consumer", "report"})
    _count(envelope["schema_version"], 1)
    profile_value = envelope["profile"]
    require(isinstance(profile_value, str) and profile_value in CONSUMER_PROFILES, "intake_profile")
    profile = cast(str, profile_value)
    expected_consumer = CONSUMER_PROFILES[profile]
    consumer = _object(envelope["consumer"], set(expected_consumer))
    require(consumer == expected_consumer, "intake_consumer")
    reference = _object(envelope["report"], {"path", "sha256"})
    path_text = _text(reference["path"])
    require("\x00" not in path_text, "intake_report_path")
    relative = Path(path_text)
    require(not relative.is_absolute() and ".." not in relative.parts, "intake_report_path")
    report_path = (root / relative).resolve()
    require(report_path.is_relative_to(root), "intake_report_path")
    digest = _text(reference["sha256"])
    require(re.fullmatch(r"[0-9a-f]{64}", digest), "intake_report_digest")
    raw = _read(report_path, MAX_REPORT_BYTES)
    require(hashlib.sha256(raw).hexdigest() == digest, "intake_report_digest")
    report = decode_object(raw, MAX_REPORT_BYTES)
    summary = _validate_report(report)
    return {
        "schema_version": 1, "profile": profile, "status": "review_only",
        "consumer": dict(consumer), "report_sha256": digest, "consumer_report": report,
        "summary": summary, "prerequisites": list(PREREQUISITES),
        "execution_authorised": False, "qualification_admitted": False, "provenance_verified": False,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--intake", type=Path, required=True)
    parser.add_argument("--summary", action="store_true", help="omit the preserved consumer report")
    args = parser.parse_args(argv)
    try:
        receipt = load_intake(args.root, args.intake)
    except (ContractError, OSError) as error:
        reason = str(error) if isinstance(error, ContractError) else "intake_unreadable"
        print(json.dumps({"status": "rejected", "reason": reason}), file=sys.stderr)
        return 2
    if args.summary:
        receipt.pop("consumer_report")
    print(json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
