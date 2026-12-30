"""Prepare frozen authored inputs using the existing dataset contract; never score models."""
import argparse
import hashlib
import json
from pathlib import Path

from models_lang_decisions.contract import canonical_bytes
from models_lang_decisions.dataset import validate_dataset

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EXPECTED = {
    "inputs.json": "b8706e06d9f573cf60af30e1c20428888cc63440993e72ca051467dc22a4b9e9",
    "rubric.json": "92970dbface9c28f522bfc2fb51a754213e9157214f427630063cc30b4a7a4f3",
    "draft-reference.json": "f71d220ed1e2f8478d17c598a79ce7158827a40624ceff397337150c0b3baa34",
    "LICENSE": "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
}
ANNOTATIONS = {
    "rater-a.json": "9322122d6a6e37d8026e7674b5934c79761c364a91e0ae9ebbf594fba70b656c",
    "rater-b.json": "7129d9f139e0bcdc17eae0a95f88cde82e65597a4342cb9867bc66d2cd7a6907",
    "adjudication.json": "c6c18f3baf0f8d7ebfc21792f674ea98ccfb1836cd863077395206a7ac996d66",
}
RELATIONS = {"same_outcome_same_scope", "related_distinct", "broader_or_narrower", "unrelated"}
canonical = canonical_bytes


def digest(data):
    return hashlib.sha256(data).hexdigest()


def reference(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": digest(raw), "size_bytes": len(raw)}


def metric(identity, definition, denominator):
    return {"metric_id": identity, "version": "pilot-proposal-1.0.0", "definition": definition,
            "unit": "ratio", "range": [0, 1], "direction": "maximize", "denominator": denominator}


def build():
    for filename, expected in EXPECTED.items():
        if digest((HERE / "source" / filename).read_bytes()) != expected:
            raise ValueError("frozen_source_changed")
    inputs = json.loads((HERE / "source/inputs.json").read_bytes())
    rubric = json.loads((HERE / "source/rubric.json").read_bytes())
    draft = json.loads((HERE / "source/draft-reference.json").read_bytes())
    assert inputs["model_outputs_seen"] is False and inputs["execution_enabled"] is False
    assert draft["independently_adjudicated"] is False and draft["model_outputs_seen"] is False
    sources = []
    for filename in ("inputs.json", "rubric.json", "draft-reference.json"):
        sources.append({"source_id": filename, "uri": "https://github.com/edithatogo/models_lang",
                        "revision": EXPECTED[filename], "content": reference(HERE / "source" / filename),
                        "licence_id": "Apache-2.0", "licence": reference(HERE / "source/LICENSE"),
                        "rights_scope": "Original synthetic Apache-2.0 material. Revision is content SHA-256, not a Git commit or public-scrape claim."})
    definitions = {
        "maintenance-pilot-issue-v1": {
            "version": "1.0.0", "task_type": "structured_decision",
            "description": "Primary category/applicability and auxiliary completeness/abstention under the frozen rubric. Completeness is not directly compatible with historical/P03. Author draft labels only.",
            "required": ["category", "applicability", "completeness", "abstention_expected"],
            "fields": {"category": list(rubric["category_definitions"]), "applicability": list(rubric["applicability"]),
                       "completeness": list(rubric["completeness"]), "abstention_expected": list(rubric["abstention_expected"])},
        },
        "maintenance-pilot-equivalence-v1": {
            "version": "1.0.0", "task_type": "retrieval",
            "description": "Same-outcome/same-scope is 1; other relations 0. Preserve original relations and no-equivalent controls. Author draft labels only.",
            "required": [], "fields": {},
        },
    }
    cases = []
    partitions = {name: [] for name in ("development", "calibration", "holdout")}
    ordered = sorted(inputs["families"], key=lambda f: digest(("maintenance-prompt-split-v1:" + f["family_id"]).encode()))
    expected_partition = {f["family_id"]: "development" if i < 18 else ("calibration" if i < 27 else "holdout")
                          for i, f in enumerate(ordered)}
    for family in inputs["families"]:
        identity = family["family_id"]
        assert family["partition"] == expected_partition[identity]
        groups = {"source": identity, "family": identity, "related": identity}
        for issue in family["issues"]:
            text = issue["title"] + "\n\n" + issue["body"]
            case = {"case_id": issue["case_id"], "source_id": "inputs.json", "input": text,
                    "input_sha256": digest(text.encode()), "definition_id": "maintenance-pilot-issue-v1",
                    "groups": groups.copy(), "reference": draft["issues"][issue["case_id"]], "candidates": [],
                    "metadata": {"label_origin": draft["label_origin"], "original_synthetic": True,
                                 "completeness_task_id": rubric["completeness_task_id"]}}
            cases.append(case)
            partitions[family["partition"]].append(case["case_id"])
        if family["candidates"]:
            query = family["issues"][0]
            text = query["title"] + "\n\n" + query["body"]
            relations = draft["ranking"][identity]
            assert set(relations) == {c["candidate_id"] for c in family["candidates"]}
            assert set(relations.values()) <= RELATIONS
            candidates = []
            for candidate in family["candidates"]:
                passage = candidate["title"] + "\n\n" + candidate["body"]
                candidates.append({"candidate_id": candidate["candidate_id"], "text": passage,
                                   "sha256": digest(passage.encode())})
            relevance = {key: int(value == "same_outcome_same_scope") for key, value in relations.items()}
            case = {"case_id": identity + "-R", "source_id": "inputs.json", "input": text,
                    "input_sha256": digest(text.encode()), "definition_id": "maintenance-pilot-equivalence-v1",
                    "groups": groups.copy(), "reference": relevance, "candidates": candidates,
                    "metadata": {"label_origin": draft["label_origin"], "original_synthetic": True,
                                 "original_relations": relations, "no_relevant_control": not any(relevance.values())}}
            cases.append(case)
            partitions[family["partition"]].append(case["case_id"])
    assert len(cases) == 88 and len(inputs["families"]) == 36
    return {"schema_version": 1, "dataset_id": inputs["dataset_id"], "version": "1.0.0", "sources": sources,
            "label_definitions": definitions,
            "adjudication": {"origin": "authored", "procedure": reference(HERE / "adjudication.md"), "records": []},
            "cases": cases, "partitions": partitions,
            "leakage_review": "Frozen source-family split precedes model outputs. Paraphrases, query and candidates share source/family/related identities. Existing exact/trigram checks screen text overlap; semantic independence and pretraining contamination remain unverified.",
            "protocol": {
                "primary": [
                    metric("category_accuracy", "Correct categories / all planned issue variants; missing/invalid predictions unsuccessful. Report per partition and family; no scores computed here.", "all 72 issue variants grouped into 36 families"),
                    metric("equivalence_reciprocal_rank", "Reciprocal rank of first equivalent candidate; missing rankings contribute zero. No-equivalent controls are separate and never perfect-ranked.", "ranking families with an adjudicated equivalent, alongside full-cohort counts")],
                "secondary": [
                    metric("no_equivalent_abstention", "Correct abstention when no candidate is equivalent; failures stay in denominator.", "all planned no-equivalent ranking controls"),
                    metric("response_coverage", "Valid responses / all planned requests, retaining failures and missingness.", "all planned requests in each named partition")],
                "error_tolerances": [],
                "resource_budgets": {"max_latency_seconds": None, "max_peak_rss_bytes": None, "max_total_seconds": None, "max_spend_usd": 0},
                "sample_size": {"planned_holdout_groups": 385, "claim": "development_only",
                    "rationale": "Exploratory 36-family pilot: 18 development, 9 calibration, 9 reserved holdout. Paraphrases/candidates do not increase independent n. Approximately 385 independent held-out binary units is a worst-case 95% +/-5pp planning target, not comparative power or approved error tolerance. Target unmet."},
                "optimisation_partitions": ["development", "calibration"], "final_holdout_used": False, "configuration_freeze": None},
            "limitations": [
                "Smaller than requested 64–96 families: 36 families, 72 variants, 16 four-candidate ranking cases and 88 rows; expansion remains work.",
                "Author draft labels are not independent adjudication; agent review alone does not establish human task validity.",
                "Label-blind family splitting is not stratified; categories or controls can be absent from a partition. Report actual denominators.",
                "Auxiliary completeness differs from historical/P03 semantic contracts and is not directly comparable.",
                "No model outputs, prompt benefit, calibration, ranking improvement or native execution for this new cohort.",
                "Task-owner tolerances, cost tradeoffs, resource budgets and final experimental configuration remain unresolved.",
                "Reserved holdout precedes model observations; this is not a claim that authors cannot inspect public synthetic inputs."]}


def build_adjudicated():
    """Append a byte-bound reference version; this does not score agreement or models."""
    data = build()
    if canonical(data) != (HERE / "manifest.json").read_bytes():
        raise ValueError("authored_snapshot_changed")
    freeze = json.loads((HERE / "input-freeze.json").read_bytes())
    if digest((HERE / "blind-bundle-freeze.json").read_bytes()) != freeze["blind_bundle_freeze_sha256"]:
        raise ValueError("blind_freeze_changed")
    annotations = {}
    for filename, expected in ANNOTATIONS.items():
        path = HERE / "annotations" / filename
        raw = path.read_bytes()
        if digest(raw) != expected:
            raise ValueError("annotation_bytes_changed")
        value = json.loads(raw)
        if (value["input_sha256"] != EXPECTED["inputs.json"]
                or value["rubric_sha256"] != EXPECTED["rubric.json"]
                or value["independent_of_author"] is not True
                or value["blinded_to_outputs"] is not True
                or value["method"] != "independent_AI_agent_context_not_human_reference"):
            raise ValueError("annotation_declarations_changed")
        annotations[filename] = value
        data["sources"].append({
            "source_id": filename, "uri": "https://github.com/edithatogo/models_lang",
            "revision": expected, "content": reference(path), "licence_id": "Apache-2.0",
            "licence": reference(HERE / "source/LICENSE"),
            "rights_scope": "Original synthetic Apache-2.0 annotation. Revision is exact content SHA-256; independence is a recorded process declaration, not authenticated by this validator.",
        })
    raters = [annotations[name]["rater_id"] for name in ("rater-a.json", "rater-b.json")]
    adjudicated = annotations["adjudication.json"]
    if (len(set(raters)) != 2 or adjudicated["rater_ids"] != raters
            or adjudicated["adjudicator_id"] in raters):
        raise ValueError("annotation_roles_changed")
    data["version"] = "1.1.0"
    definitions = data["label_definitions"]
    definitions["maintenance-pilot-issue-v1"]["version"] = "1.1.0"
    definitions["maintenance-pilot-issue-v1"]["description"] = (
        "Primary category and auxiliary applicability/completeness/abstention under the frozen rubric. "
        "Applicability is not P02's primary-purpose-identifiability task; completeness is not historical/P03. "
        "Two separate AI raters and a third AI adjudicator supplied the references, without model outputs. "
        "No human reference validation is claimed.")
    definitions["maintenance-pilot-equivalence-v1"]["version"] = "1.1.0"
    definitions["maintenance-pilot-equivalence-v1"]["description"] = (
        "Same-outcome/same-scope is 1; other relations 0. Original relations and no-equivalent controls "
        "are retained from the separate AI adjudication process; no human reference validation is claimed.")
    records = []
    for case in data["cases"]:
        if case["candidates"]:
            relations = {key: value["relation"] for key, value in
                         adjudicated["ranking"][case["groups"]["family"]].items()}
            case["reference"] = {key: int(value == "same_outcome_same_scope") for key, value in relations.items()}
            case["metadata"]["original_relations"] = relations
            case["metadata"]["no_relevant_control"] = not any(case["reference"].values())
        else:
            case["reference"] = {field: adjudicated["issues"][case["case_id"]][field]
                                 for field in definitions[case["definition_id"]]["required"]}
            case["metadata"]["applicability_compatibility"] = "auxiliary_not_P02"
        case["metadata"]["label_origin"] = "independent_declared_AI_adjudication_not_human_reference"
        records.append({
            "case_id": case["case_id"], "annotators": raters.copy(),
            "adjudicator": adjudicated["adjudicator_id"], "independent_of_authors": True,
            "blinded_to_outputs": True, "case_sha256": digest(canonical(case)),
            "definition_sha256": digest(canonical(definitions[case["definition_id"]])),
            "reference_sha256": digest(canonical(case["reference"])),
            "evidence": reference(HERE / "annotations/adjudication.json"),
        })
    data["adjudication"] = {"origin": "independent_declared",
                            "procedure": reference(HERE / "adjudication-v1.1.0.md"), "records": records}
    data["limitations"] = [
        "Exploratory pilot: 36 declared source families, 72 presentations, 16 ranking sets, 64 candidate slots and 88 rows. The earlier 64-96 range was an internal author planning target, not a user-specified requirement.",
        "References come from two fresh AI-agent contexts plus a separate adjudicator. All were blinded to author labels and model outputs. Agent models may share systematic biases; no human task-owner validity or authenticated independence is claimed.",
        "Label-blind family splitting is not stratified; categories or controls can be absent from a partition. Report actual denominators.",
        "Applicability asks whether a repository-maintenance request is present, not P02 primary-purpose identifiability. Completeness is likewise auxiliary and differs from historical/P03. Neither label set is directly admissible for those prompt comparisons.",
        "All candidate titles are Candidate request. Freeze a full-text lexical baseline and deterministic tie rule before ranking comparison; the historical title-only baseline would be degenerate here.",
        "Nine calibration families are below the calibration engine's 20/40/100 family minimums. Nine reserved holdout families, including three ranking sets, cannot establish the planned precision or model selection.",
        "No model outputs, prompt benefit, calibration fit, ranking improvement or native execution for this cohort. Construction and annotation do not authorize execution or operational changes.",
        "Task-owner tolerances, cost tradeoffs, native resource budgets and final experimental configuration remain unresolved. Maximum spend remains zero.",
        "Reserved holdout precedes model observations. Public synthetic input visibility is not a guarantee against future contamination; all related content remains grouped.",
    ]
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--adjudicated", action="store_true", help="prepare the separate v1.1.0 annotation version")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or HERE / ("adjudicated-manifest-v1.1.0.json" if args.adjudicated else "manifest.json")
    data = build_adjudicated() if args.adjudicated else build()
    payload = canonical(data)
    report = validate_dataset(data, ROOT)
    if args.check:
        if output.read_bytes() != payload:
            raise ValueError("prepared_manifest_changed")
    else:
        with output.open("xb") as stream:
            stream.write(payload)
    print(json.dumps({"manifest_sha256": digest(payload), "rows": len(data["cases"]),
                      "status": report["status"], "model_executed": False,
                      "task_qualified": False, "blockers": report["blockers"]}, sort_keys=True))


if __name__ == "__main__":
    main()
