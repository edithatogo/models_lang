"""Convert exact authored ranking inputs/references without executing a scorer."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REVISION = "6df7e32428b66b90773524cce719e18b259fc566"
EXPECTED = {
    "inputs.json": "a19ea31ecf8e5569cefbe341c5fc819030db4e23f75cc6b26c0db24c8b0d4eb2",
    "draft-reference.json": "3f5203fe7192b018d65df56a54a0ed3127f9fab707c17a112a356114215f1728",
    "LICENSE": "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
}
EXPECTED_BLOBS = {
    "inputs.json": "3c05977d9b5551d81fe9b405e05d7d7248ac715c",
    "draft-reference.json": "cd8564e4d53c53dba8027c23dbd8681c19684afa",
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
    inputs = json.loads((HERE / "source/inputs.json").read_bytes())
    labels = json.loads((HERE / "source/draft-reference.json").read_bytes())
    assert inputs["execution_enabled"] is False and labels["independently_adjudicated"] is False and labels["held_out"] is False
    assert len(inputs["families"]) == 16 and set(labels["families"]) == {f["family_id"] for f in inputs["families"]}
    sources = []
    for name, source_id in [("inputs.json", "rs-pilot-inputs"), ("draft-reference.json", "rs-pilot-labels")]:
        sources.append({"source_id": source_id, "uri": f"https://github.com/edithatogo/repository-standards/blob/{REVISION}/tests/fixtures/d03-multicandidate-pilot/{name}",
                        "revision": REVISION, "content": reference(HERE / "source" / name), "licence_id": "Apache-2.0",
                        "licence": reference(HERE / "source/LICENSE"), "rights_scope": "Public authored synthetic development pilot; original Apache-2.0 source licence retained and verified at this revision."})
    cases = []
    for family in inputs["families"]:
        identity = family["family_id"]
        annotation = labels["families"][identity]
        relations = annotation["relations"]
        assert set(relations.values()) <= {"same_outcome_same_scope", "related_distinct", "broader_or_narrower", "unrelated"}
        assert len(family["candidates"]) == 4 and set(relations) == {c["candidate_id"] for c in family["candidates"]}
        content = family["query"]["title"] + "\n\n" + family["query"]["body"]
        candidates = []
        for candidate in family["candidates"]:
            passage = candidate["title"] + "\n\n" + candidate["body"]
            candidates.append({"candidate_id": candidate["candidate_id"], "text": passage, "sha256": digest(passage.encode())})
        relevance = {key: int(relation == "same_outcome_same_scope") for key, relation in relations.items()}
        cases.append({"case_id": identity, "source_id": "rs-pilot-inputs", "input": content, "input_sha256": digest(content.encode()),
                      "definition_id": "same-scope-relevance-v1", "groups": {"source": "rs-authored-multicandidate-pilot", "family": identity, "related": identity},
                      "reference": relevance, "candidates": candidates,
                      "metadata": {"label_origin": labels["label_origin"], "original_relations": relations,
                                   "original_review_status": annotation["review_status"], "no_relevant_control": not any(relevance.values()),
                                   "original_held_out": False, "original_execution_enabled": False}})
    assert sum(case["metadata"]["no_relevant_control"] for case in cases) == 4

    def metric(identity, description, denominator):
        return {"metric_id": identity, "version": "development-proposal-1.0.0", "definition": description,
                "unit": "ratio", "range": [0, 1], "direction": "maximize", "denominator": denominator}

    return {"schema_version": 1, "dataset_id": "repository-standards-d03-multicandidate-development", "version": "1.0.0", "sources": sources,
            "label_definitions": {"same-scope-relevance-v1": {"version": "1.0.0", "task_type": "retrieval",
                "description": "Binary projection of original draft relations: same_outcome_same_scope=1, all other relations=0. Four no-relevant controls remain explicit. Author proposals only; no independent adjudication.", "required": [], "fields": {}}},
            "adjudication": {"origin": "authored", "procedure": reference(HERE / "adjudication.md"), "records": []},
            "cases": cases, "partitions": {"development": [case["case_id"] for case in cases], "calibration": [], "holdout": []},
            "leakage_review": "All 16 authored families and 64 candidate slots remain development data. Preserve source/family/related grouping and audit shared passages; this does not create an independent holdout.",
            "protocol": {"primary": [metric("reciprocal_rank", "Proposed consumer-owned endpoint: reciprocal rank of the first same-outcome/same-scope candidate. Failed or missing planned ranking cases contribute zero; no-relevant controls are evaluated separately. No scores computed here.", "all 12 planned families with a draft relevant candidate, alongside the full 16-family cohort")],
                         "secondary": [metric("no_relevant_abstention_fraction", "Correct abstention on the four no-relevant controls; failures/missing responses remain in the denominator. Not ranking-benefit evidence.", "all 4 planned no-relevant control families"), metric("response_coverage", "Valid completed responses divided by all planned families; retain failure, refusal, unavailable, invalid and missing counts.", "all 16 planned families")],
                         "error_tolerances": [], "resource_budgets": {"max_latency_seconds": None, "max_peak_rss_bytes": None, "max_total_seconds": None, "max_spend_usd": 0},
                         "sample_size": {"planned_holdout_groups": 0, "rationale": "16 authored families with 64 candidate slots, including 4 no-relevant controls, provide zero independently adjudicated holdout groups. No paired-power or rare-error precision claim; consumer design and external review remain required.", "claim": "development_only"},
                         "optimisation_partitions": ["development", "calibration"], "final_holdout_used": False, "configuration_freeze": None},
            "limitations": ["Draft authored relations are not independently adjudicated labels; calibration and holdout are empty.",
                            "Twelve declared ranking cases and four no-relevant controls remain in their separate eligible denominators and complete 16-family population.",
                            "The same-scope binary projection does not claim broader/narrower material is irrelevant to every retrieval use.",
                            "Metric definitions are development proposals awaiting the existing consumer evaluator/design; no second scoring implementation or scores are produced.",
                            "No native execution, ranking benefit, task qualification or deployment authority is established."]}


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
    print(json.dumps({"status": "verified" if args.check else "prepared", "families": 16,
                      "ranking_eligible": 12, "no_relevant_controls": 4, "manifest_sha256": digest(payload),
                      "model_executed": False, "task_qualified": False}))


if __name__ == "__main__":
    main()
