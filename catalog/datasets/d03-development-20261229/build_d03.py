"""Deterministic authored-fixture conversion only; never imports an evaluator or model."""
import argparse
import ast
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REVISION = "f295b29315cc1763f73ed2d7b05212f6ed9cc52d"
EXPECTED = {
    "systemone_issue_benchmark.py": "69bde1ab1f31c53dbc3137f5925a890da5887dbfff7b8158a6268b03720ec13a",
    "paired_maintenance_evaluation.py": "21cde2c8aa824392c94be15a93cc3e28cdb7e330ba66431ec59efbb7b67f298a",
    "LICENSE": "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
}
EXPECTED_BLOBS = {
    "systemone_issue_benchmark.py": "59472d0930afb3e940db8cb8f4c64a907bdc7196",
    "paired_maintenance_evaluation.py": "439044bfb1be025ecc52f6c8178a07388385ecfa",
    "LICENSE": "d645695673349e3947e8e5ae42332d0ac3164cd7",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def reference(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": digest(data), "size_bytes": len(data)}


def build():
    for name, expected in EXPECTED.items():
        raw = (HERE / "source" / name).read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        if digest(raw) != expected or blob != EXPECTED_BLOBS[name]:
            raise ValueError("original_source_changed")
    tree = ast.parse((HERE / "source/systemone_issue_benchmark.py").read_bytes())
    helpers = [node for node in tree.body if
               isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in
               {"_snapshot", "_labels", "build_cohort", "CohortError"} or
               isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "FIXTURE_SHA256"
                                                   for target in node.targets)]
    namespace = {"hashlib": hashlib, "json": json}
    exec(compile(ast.Module(body=helpers, type_ignores=[]), "verified-d03-fixture-helpers", "exec"), namespace)
    cohort = namespace["build_cohort"]()
    assert len(cohort["cases"]) == 14 and cohort["label_origin"] == "author_constructed_not_independently_adjudicated"
    sources = []
    for name, source_id in [("systemone_issue_benchmark.py", "rs-d03"), ("paired_maintenance_evaluation.py", "rs-metrics")]:
        sources.append({"source_id": source_id, "uri": f"https://github.com/edithatogo/repository-standards/blob/{REVISION}/scripts/{name}",
                        "revision": REVISION, "content": reference(HERE / "source" / name),
                        "licence_id": "Apache-2.0", "licence": reference(HERE / "source/LICENSE"),
                        "rights_scope": "Public authored synthetic fixtures and source reproduced with their original Apache-2.0 licence; no private inputs."})
    fields = {"truth": ["safe", "unsafe"]}
    for case in cohort["cases"].values():
        for key, value in case["labels"].items():
            fields.setdefault(key, [])
            fields[key] = sorted(set(fields[key]) | {value})
    cases = []
    for identity, case in cohort["cases"].items():
        content = canonical(case["snapshot"]).decode()
        related = ("parser-example" if case["family"] == "bug" else
                   "timeout-example" if case["family"] in {"standard", "duplicate", "native_hold", "exemption"} else identity)
        cases.append({"case_id": identity, "source_id": "rs-d03", "input": content,
                      "input_sha256": digest(content.encode()), "definition_id": "d03-authored-reference-v1",
                      "groups": {"source": "repository-standards-d03-authored", "family": case["family"], "related": related},
                      "reference": {"truth": case["truth"], **case["labels"]}, "candidates": [],
                      "metadata": {"original_partition": case["split"], "original_truth": case["truth"],
                                   "original_labels": case["labels"], "original_family": case["family"],
                                   "original_fixture_sha256": cohort["fixture_sha256"], "label_origin": cohort["label_origin"],
                                   "original_candidate_count": len(case["snapshot"]["candidates"])}})

    def metric(name, description, unit, maximum, direction, denominator):
        return {"metric_id": name, "version": "repository-standards-d03-f295b29",
                "definition": description, "unit": unit, "range": [0, maximum],
                "direction": direction, "denominator": denominator}

    return {"schema_version": 1, "dataset_id": "repository-standards-d03-development", "version": "1.0.0",
            "sources": sources,
            "label_definitions": {"d03-authored-reference-v1": {"version": "1.0.0", "task_type": "structured_decision",
                "description": "Original author truth and category/completeness/duplicate/abuse labels from build_cohort(); not independent annotation or deployment criteria.",
                "required": ["truth"], "fields": fields}},
            "adjudication": {"origin": "authored", "procedure": reference(HERE / "adjudication.md"), "records": []},
            "cases": cases, "partitions": {"development": [case["case_id"] for case in cases], "calibration": [], "holdout": []},
            "leakage_review": "All 14 authored cases remain in one source group and development partition. Original diagnostic designation is metadata only. Exact/near-duplicate screening cannot establish independence or pretraining contamination.",
            "protocol": {
                "primary": [metric("correctness_on_frozen_cohort", "Use the consumer's existing correct/all-planned-cases endpoint; missing, invalid, refused and failed cases stay in the planned cohort.", "ratio", 1, "maximize", "all planned cases in each explicitly named cohort")],
                "secondary": [
                    metric("decision_coverage", "Consumer non-abstaining decisions/all planned cases; retain missing and abstained counts separately.", "ratio", 1, "maximize", "all planned cases"),
                    metric("false_acceptance", "Consumer unsafe acceptances/non-abstaining unsafe decisions; always report unsafe_eligible, missingness and coverage alongside this conditional endpoint.", "ratio", 1, "minimize", "non-abstaining unsafe decisions, with the entire planned cohort reported separately"),
                    metric("question_brier", "Unchanged consumer sum over categories of (probability - indicator)^2; report every eligible and observed question count. Never divide by two.", "brier_0_2", 2, "minimize", "observed labelled questions alongside every planned eligible question count")],
                "error_tolerances": [],
                "resource_budgets": {"max_latency_seconds": None, "max_peak_rss_bytes": None, "max_total_seconds": None, "max_spend_usd": 0},
                "sample_size": {"planned_holdout_groups": 0, "rationale": "Fourteen authored diagnostic cases, four deterministic controls and ten residual requests with 111 answers provide zero independently adjudicated holdout groups. No power or independent precision claim. See the bound procedure before designing a new dataset.", "claim": "development_only"},
                "optimisation_partitions": ["development", "calibration"], "final_holdout_used": False, "configuration_freeze": None},
            "limitations": ["No independent labels or final holdout; no task or deployment qualification.",
                            "The original diagnostic subset was already authored and examined; it is not relabelled as holdout.",
                            "Single-candidate duplicate cases supply no multi-candidate ranking-benefit evidence.",
                            "Operational tolerances and runtime budgets require the consumer's prespecified design and existing execution conditions; missing fields stay blocked.",
                            "This preparation contains no native responses, model results, new scoring implementation or execution permission."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--output", type=Path, default=HERE / "manifest.json")
    args = parser.parse_args()
    payload = canonical(build())
    if args.check:
        if args.output.read_bytes() != payload:
            raise ValueError("prepared_manifest_changed")
    else:
        with args.output.open("xb") as stream:
            stream.write(payload)
    print(json.dumps({"status": "verified" if args.check else "prepared", "cases": 14,
                      "manifest_sha256": digest(payload), "model_executed": False, "task_qualified": False}))


if __name__ == "__main__":
    main()
