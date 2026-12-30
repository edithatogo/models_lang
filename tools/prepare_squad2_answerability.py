"""Prepare original SQuAD2 answerability references without scoring or inference.

Acquisition is separately guarded to a manual first attempt on received main.
Local tests use fictional bytes. The unchanged v1 contract cannot score lists
of alternative extractive answers; those originals are retained as metadata.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

from models_lang_decisions.contract import canonical_bytes, decode_object
from models_lang_decisions.dataset import _words, freeze_dataset


ROOT = Path(__file__).resolve().parents[1]
PREPARATION = ROOT / "catalog/datasets/squad2-answerability-20261230"
LOCK = json.loads((PREPARATION / "source-lock.json").read_bytes())
ASSETS = LOCK["assets"]
EXPECTED_COUNTS = LOCK["original_split_counts"]
PARTITIONS = ("development", "calibration", "holdout")
MAX_LINEAGE_BYTES = 16 * 1024 * 1024


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def checked(raw, expected, name):
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    if (len(raw) != expected["size_bytes"] or digest(raw) != expected["sha256"]
            or blob != expected["git_blob_sha1"]):
        raise ValueError("source_identity: " + name)
    return raw


def text(value, error):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(error)
    return value


def parse_payload(raw, split):
    if split not in EXPECTED_COUNTS:
        raise ValueError("original_split")
    document = decode_object(raw, maximum_bytes=ASSETS[split + "-v2.0.json"]["size_bytes"])
    if document.get("version") != "v2.0" or not isinstance(document.get("data"), list):
        raise ValueError("source_structure")
    rows, ids = [], set()
    for ai, article in enumerate(document["data"]):
        title = text(article["title"], "article_title")
        article_key = _words(title.replace("_", " "))[0]
        if not article_key:
            raise ValueError("article_title")
        for pi, paragraph in enumerate(article["paragraphs"]):
            context = text(paragraph["context"], "paragraph_context")
            for qi, qa in enumerate(paragraph["qas"]):
                identity = text(qa["id"], "question_id")
                if identity in ids:
                    raise ValueError("duplicate_question_id")
                ids.add(identity)
                text(qa["question"], "question_text")
                if type(qa["is_impossible"]) is not bool:
                    raise ValueError("answerability_label")
                if not isinstance(qa["answers"], list) or bool(qa["answers"]) == qa["is_impossible"]:
                    raise ValueError("answerability_reference")
                for key in ("answers", "plausible_answers"):
                    answers = qa.get(key, [])
                    if not isinstance(answers, list):
                        raise ValueError("answer_span")
                    for answer in answers:
                        value = text(answer["text"], "answer_span")
                        start = answer["answer_start"]
                        if (type(start) is not int or start < 0
                                or context[start:start + len(value)] != value):
                            raise ValueError("answer_span")
                rows.append({"split": split, "article_index": ai, "title": title,
                             "article_key": article_key, "paragraph_index": pi,
                             "qa_index": qi, "context": context, "qa": qa})
    return rows


def budget(groups_per_partition, cases_per_group):
    if (type(groups_per_partition) is not int or not 1 <= groups_per_partition <= 64
            or type(cases_per_group) is not int or not 1 <= cases_per_group <= 8):
        raise ValueError("selection_budget")


def plan_rows(rows, *, groups_per_partition, cases_per_group):
    """Union titles/identical normalized paragraphs; no reference label is read."""
    budget(groups_per_partition, cases_per_group)
    parents = {row["article_key"]: row["article_key"] for row in rows}

    def root(key):
        while parents[key] != key:
            parents[key] = parents[parents[key]]
            key = parents[key]
        return key

    contexts, ids = {}, set()
    for row in rows:
        if row["qa"]["id"] in ids:
            raise ValueError("duplicate_question_id")
        ids.add(row["qa"]["id"])
        normalized = _words(row["context"])[0]
        previous = contexts.setdefault(normalized, row["article_key"])
        left, right = sorted((root(previous), root(row["article_key"])))
        parents[right] = left
    components = {}
    for row in rows:
        components.setdefault(root(row["article_key"]), []).append(row)
    groups = {}
    for members in components.values():
        keys = sorted({row["article_key"] for row in members})
        identity = "squad2-article-" + digest(canonical_bytes({"article_keys": keys}))
        splits = sorted({row["split"] for row in members})
        partition = None if len(splits) != 1 else ("holdout" if splits == ["dev"] else
                    "calibration" if int(digest(("squad2-partition-v1:" + identity).encode()), 16) % 4 == 0 else "development")
        articles = {}
        for row in members:
            article = articles.setdefault((row["split"], row["article_index"]), {
                "original_split": row["split"], "original_article_index": row["article_index"],
                "original_title": row["title"], "paragraphs": {}})
            paragraph = article["paragraphs"].setdefault(row["paragraph_index"], {
                "original_paragraph_index": row["paragraph_index"],
                "context_sha256": digest(row["context"].encode()), "original_question_ids": []})
            paragraph["original_question_ids"].append(row["qa"]["id"])
        inventory = []
        for key in sorted(articles):
            article = articles[key]
            article["paragraphs"] = [article["paragraphs"][p] for p in sorted(article["paragraphs"])]
            inventory.append(article)
        groups[identity] = {"group_id": identity, "article_keys": keys, "original_splits": splits,
                            "original_articles": inventory, "proposed_partition": partition,
                            "quarantined_cross_split": partition is None, "original_cases": len(members),
                            "selected_question_ids": [], "rows": members}
    selected = []
    for partition in PARTITIONS:
        eligible = [key for key, group in groups.items() if group["proposed_partition"] == partition]
        chosen = sorted(eligible, key=lambda key: digest(("squad2-group-selection-v1:" + key).encode()))[:groups_per_partition]
        for key in chosen:
            group = groups[key]
            cases = sorted(group["rows"], key=lambda row: digest(("squad2-case-selection-v1:" + row["qa"]["id"]).encode()))[:cases_per_group]
            group["selected_question_ids"] = [row["qa"]["id"] for row in cases]
            selected.extend((partition, {**row, "group": key}) for row in cases)
    lineage = {"schema_version": 1, "grouping_version": "squad2-article-components-v1",
               "groups": [{k: v for k, v in groups[key].items() if k != "rows"} for key in sorted(groups)]}
    return selected, lineage


def prepare(source_dir, output, *, groups_per_partition=8, cases_per_group=2):
    budget(groups_per_partition, cases_per_group)
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    originals, rows, counts = {}, [], {}
    for name, expected in ASSETS.items():
        with (source_dir / name).open("rb") as stream:
            originals[name] = checked(stream.read(expected["size_bytes"] + 1), expected, name)
        split = name.split("-", 1)[0]
        parsed = parse_payload(originals[name], split)
        if len(parsed) != EXPECTED_COUNTS[split]:
            raise ValueError("original_split_count_changed")
        counts[split] = len(parsed)
        rows.extend(parsed)
    selected, lineage = plan_rows(rows, groups_per_partition=groups_per_partition, cases_per_group=cases_per_group)
    lineage_bytes = canonical_bytes(lineage)
    if len(lineage_bytes) > MAX_LINEAGE_BYTES:
        raise ValueError("lineage_byte_budget")
    cases, partitions = [], {name: [] for name in PARTITIONS}
    for partition, row in selected:
        identity = "squad2-" + row["split"] + "-" + row["qa"]["id"]
        content = canonical_bytes({"context": row["context"], "question": row["qa"]["question"]}).decode()
        cases.append({"case_id": identity, "source_id": "squad2-" + row["split"], "input": content,
                      "input_sha256": digest(content.encode()), "definition_id": "squad2-answerability-v1",
                      "groups": {kind: row["group"] for kind in ("source", "family", "related")},
                      "reference": {"answerability": "unanswerable" if row["qa"]["is_impossible"] else "answerable"},
                      "candidates": [], "metadata": {"original_split": row["split"],
                          "original_article_index": row["article_index"], "original_article_title": row["title"],
                          "original_paragraph_index": row["paragraph_index"], "original_qa_index": row["qa_index"],
                          "original_qa": row["qa"], "context_sha256": digest(row["context"].encode()),
                          "label_origin": "published_squad2_human_reference", "grouping_version": lineage["grouping_version"]}})
        partitions[partition].append(identity)
    metadata = {item["path"]: checked((PREPARATION / item["path"]).read_bytes(), item, item["path"])
                for item in LOCK["metadata_files"]}
    with tempfile.TemporaryDirectory(prefix="squad2-preparation-") as directory:
        staging = Path(directory)
        evidence = {**metadata, **{"originals/" + name: raw for name, raw in originals.items()},
                    "adjudication.md": (PREPARATION / "adjudication.md").read_bytes()}
        for name, raw in evidence.items():
            path = staging / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)

        def reference(name):
            return {"path": name, "sha256": digest(evidence[name]), "size_bytes": len(evidence[name])}

        manifest = {"schema_version": 1, "dataset_id": "squad2-public-answerability-preparation", "version": "1.0.0",
                    "sources": [{"source_id": "squad2-" + name.split("-", 1)[0], "uri": expected["url"],
                        "revision": LOCK["publisher_revision"], "content": reference("originals/" + name),
                        "licence_id": "CC-BY-SA-4.0", "licence": reference("source/CC-BY-SA-4.0-legalcode.html"),
                        "rights_scope": "SQuAD 2.0 by Rajpurkar, Jia and Liang; publisher CC BY-SA 4.0. Original bytes unchanged; answerability selection/grouping is an attributed adaptation retaining share-alike terms. Exact scope remains subject to receiving review."}
                        for name, expected in ASSETS.items()],
                    "label_definitions": {"squad2-answerability-v1": {"version": "1.0.0", "task_type": "classification",
                        "description": "Original is_impossible false maps to answerable, true to unanswerable, given the original paragraph and question. No extraction correctness or retrieval no-match claim.",
                        "required": ["answerability"], "fields": {"answerability": ["answerable", "unanswerable"]}}},
                    "adjudication": {"origin": "authored", "procedure": reference("adjudication.md"), "records": []},
                    "cases": cases, "partitions": partitions,
                    "leakage_review": "Full-source normalized article titles and exact normalized paragraph text form connected groups. Groups crossing original train/dev are quarantined. Train-only groups enter development/calibration; dev-only groups enter prospective holdout. Selection is label-blind. Article aliases, near duplicates and pretraining exposure remain unresolved.",
                    "protocol": {"primary": [{"metric_id": "answerability_accuracy", "version": "proposal-1.0.0",
                        "definition": "Correct preserved binary answerability references divided by all planned cases. Failed, missing, invalid or abstained responses are not correct. No metric is computed here.",
                        "unit": "ratio", "range": [0, 1], "direction": "maximize", "denominator": "all planned answerability cases"}],
                        "secondary": [], "error_tolerances": [], "resource_budgets": {"max_latency_seconds": None,
                            "max_peak_rss_bytes": None, "max_total_seconds": None, "max_spend_usd": 0},
                        "sample_size": {"planned_holdout_groups": 0, "rationale": "Bounded label-blind preparation; prospective partitions do not establish independent sample size, adequacy or power.", "claim": "development_only"},
                        "optimisation_partitions": ["development", "calibration"], "final_holdout_used": False, "configuration_freeze": None},
                    "limitations": ["Independent per-case adjudication, article aliases, full-source near duplicates and pretraining contamination are unresolved.",
                        "The public upstream development file is not an unexposed final test; hidden test references are not acquired.",
                        "Unchanged v1 cannot score multiple alternative extractive answers/spans. Every original answer is retained without collapse.",
                        "Answerability given a paragraph is not maintenance task transfer, retrieval relevance, retrieval no-match or calibrated abstention.",
                        "Rights review, final protocol, thresholds, uncertainty, resource budgets and sample adequacy remain external gates.",
                        "No model, prediction, score, task qualification or deployment authority is produced."]}
        if len(canonical_bytes(manifest)) > 16 * 1024 * 1024:
            raise ValueError("manifest_byte_budget")
        validation = freeze_dataset(manifest, staging, output / "dataset")
    for name, raw in metadata.items():
        path = output / "dataset" / name
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(raw)
    (output / "source-lock.json").write_bytes((PREPARATION / "source-lock.json").read_bytes())
    (output / "lineage.json").write_bytes(lineage_bytes)
    quarantined = [group for group in lineage["groups"] if group["quarantined_cross_split"]]
    receipt = {"schema_version": 1, "status": "prepared_answerability_only_scientific_gates_blocked",
               "original_split_counts": counts, "asset_identities": ASSETS,
               "preparer_sha256": digest(Path(__file__).read_bytes()), "groups_per_partition": groups_per_partition,
               "cases_per_group": cases_per_group, "selected_partition_cases": {k: len(v) for k, v in partitions.items()},
               "original_article_components": len(lineage["groups"]), "quarantined_cross_split_groups": len(quarantined),
               "quarantined_cross_split_cases": sum(group["original_cases"] for group in quarantined),
               "article_aliases_reviewed": False, "near_duplicate_source_audit_completed": False,
               "independent_labels_authenticated": False, "pretraining_contamination_excluded": False,
               "extractive_multi_reference_scoring_supported": False, "model_executed": False,
               "task_qualified": False, "deployment_authorized": False, "validation": validation,
               "files": {p.relative_to(output).as_posix(): {"size_bytes": p.stat().st_size, "sha256": digest(p.read_bytes())}
                         for p in sorted(output.rglob("*")) if p.is_file()}}
    with (output / "preparation-receipt.json").open("xb") as stream:
        stream.write(canonical_bytes(receipt))
    return receipt


def hosted_context(event, env, revision):
    repository = event.get("repository", {})
    expected = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch",
                "GITHUB_REPOSITORY": "edithatogo/models_lang", "GITHUB_REPOSITORY_ID": "1255096671",
                "GITHUB_REF": "refs/heads/main", "GITHUB_RUN_ATTEMPT": "1",
                "GITHUB_WORKFLOW_REF": "edithatogo/models_lang/.github/workflows/squad2-answerability-preparation.yml@refs/heads/main",
                "RUNNER_ENVIRONMENT": "github-hosted", "RUNNER_OS": "Linux", "RUNNER_ARCH": "X64",
                "SQUAD2_RUNNER_LABEL": "ubuntu-24.04"}
    if (any(env.get(k) != v for k, v in expected.items()) or not re.fullmatch(r"[0-9a-f]{40}", revision)
            or env.get("GITHUB_SHA") != revision or env.get("GITHUB_WORKFLOW_SHA") != revision
            or not re.fullmatch(r"[1-9][0-9]{0,19}", env.get("GITHUB_RUN_ID", ""))
            or repository.get("full_name") != "edithatogo/models_lang" or repository.get("id") != 1255096671
            or repository.get("private") is not False or repository.get("visibility") != "public"
            or event.get("inputs", {}).get("acquire") != "true"):
        raise ValueError("hosted_admission")
    return {"source_revision": revision, "run_id": env["GITHUB_RUN_ID"], "run_attempt": 1,
            "workflow_ref": env["GITHUB_WORKFLOW_REF"], "maximum_spend_usd": 0}


def hosted_admission():
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise ValueError("hosted_admission")
    with Path(os.environ["GITHUB_EVENT_PATH"]).open("rb") as stream:
        event = decode_object(stream.read(2 * 1024 * 1024 + 1), maximum_bytes=2 * 1024 * 1024)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    receipt = hosted_context(event, os.environ, revision)
    if subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=all"], cwd=ROOT):
        raise ValueError("hosted_admission: dirty source")
    return receipt


class FixedSourceRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        raise urllib.error.HTTPError(request.full_url, code, "source redirect refused", headers, fp)


def open_source(url, timeout):
    return urllib.request.build_opener(FixedSourceRedirect()).open(url, timeout=timeout)


def acquire(destination):
    admission = hosted_admission()
    destination.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    try:
        for name, expected in ASSETS.items():
            partial = destination / (name + ".partial")
            with partial.open("xb") as stream, open_source(expected["url"], timeout=30) as response:
                if response.geturl() != expected["url"]:
                    raise ValueError("source_identity: redirected source")
                remaining = expected["size_bytes"] + 1
                while remaining:
                    if time.monotonic() - started > 180:
                        raise TimeoutError("acquisition_time_budget")
                    chunk = response.read(min(65536, remaining))
                    if not chunk:
                        break
                    stream.write(chunk)
                    remaining -= len(chunk)
            if time.monotonic() - started > 180:
                raise TimeoutError("acquisition_time_budget")
            checked(partial.read_bytes(), expected, name)
            partial.rename(destination / name)
    except Exception as error:
        (destination / "acquisition-failed.json").write_bytes(canonical_bytes({
            "schema_version": 1, **admission, "failure_type": type(error).__name__,
            "completed_assets": [name for name in ASSETS if (destination / name).is_file()],
            "model_executed": False, "task_qualified": False}))
        raise
    (destination / "acquisition-receipt.json").write_bytes(canonical_bytes({
        "schema_version": 1, **admission, "asset_identities": ASSETS, "model_executed": False,
        "task_qualified": False, "deployment_authorized": False}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--groups-per-partition", type=int, default=8)
    parser.add_argument("--cases-per-group", type=int, default=2)
    parser.add_argument("--acquire", action="store_true")
    args = parser.parse_args()
    budget(args.groups_per_partition, args.cases_per_group)
    if args.acquire:
        acquire(args.source_dir)
    print(json.dumps(prepare(args.source_dir, args.output, groups_per_partition=args.groups_per_partition,
                             cases_per_group=args.cases_per_group), sort_keys=True))


if __name__ == "__main__":
    main()
