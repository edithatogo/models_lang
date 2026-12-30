"""Acquire exact public PAWS-Wiki bytes and prepare a train-only reference pilot.

No scoring, model execution, new labels, holdout admission or qualification.
Run with PYTHONPATH=src; the core package supplies validation and freezing.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import tarfile
import tempfile
import urllib.request

from models_lang_decisions.contract import canonical_bytes
from models_lang_decisions.dataset import _words, freeze_dataset


ROOT = Path(__file__).resolve().parents[1]
PREPARATION = ROOT / "catalog/datasets/paws-wiki-development-20261230"
LOCK = json.loads((PREPARATION / "source-lock.json").read_bytes())
ASSETS = LOCK["assets"]
EXPECTED_ROWS = LOCK["original_split_counts"]
FINAL = "paws_wiki_labeled_final.tar.gz"
MAPPING = "wiki_raw_and_mapping.tar.gz"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked_archive(name, raw):
    expected = ASSETS[name]
    if len(raw) != expected["size_bytes"] or digest(raw) != expected["sha256"]:
        raise ValueError("archive_identity_changed: " + name)
    return raw


def acquire(destination):
    """Explicit fixed-source network operation; changed downloads remain rejected."""
    destination.mkdir(parents=True, exist_ok=False)
    for name, expected in ASSETS.items():
        with urllib.request.urlopen(LOCK["acquisition_base_url"] + name, timeout=60) as response:
            raw = response.read(expected["size_bytes"] + 1)
        checked_archive(name, raw)
        with (destination / name).open("xb") as stream:
            stream.write(raw)


def members(raw):
    """Read regular bounded members without extracting paths to the filesystem."""
    result = {}
    total = 0
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
        for item in archive:
            path = PurePosixPath(item.name)
            if path.is_absolute() or ".." in path.parts or "\\" in item.name:
                raise ValueError("archive_member_path")
            if item.isdir():
                continue
            if not item.isfile() or item.size > 64 * 1024 * 1024 or len(result) >= 32:
                raise ValueError("archive_member_type_or_budget")
            name = path.as_posix()
            if name in result:
                raise ValueError("archive_duplicate_member")
            total += item.size
            if total > 128 * 1024 * 1024:
                raise ValueError("archive_member_type_or_budget")
            with archive.extractfile(item) as stream:
                result[name] = stream.read(item.size + 1)
            if len(result[name]) != item.size:
                raise ValueError("archive_member_size")
    return result


def rows(raw, fields, *, quoting=csv.QUOTE_MINIMAL):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8")), delimiter="\t", quoting=quoting)
    if reader.fieldnames != fields:
        raise ValueError("unexpected_tsv_header")
    result = {}
    for row in reader:
        if set(row) != set(fields) or any(not isinstance(v, str) or not v.strip() for v in row.values()):
            raise ValueError("incomplete_tsv_row")
        if row["id"] in result:
            raise ValueError("duplicate_row_id")
        result[row["id"]] = row
    return result


def prepare(source_dir, output, *, limit=64):
    if type(limit) is not int or not 1 <= limit <= 2000:
        raise ValueError("case_limit")
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    originals = {}
    for name, expected in ASSETS.items():
        with (source_dir / name).open("rb") as stream:
            originals[name] = checked_archive(name, stream.read(expected["size_bytes"] + 1))
    final, mapping = members(originals[FINAL]), members(originals[MAPPING])
    prefix = "wiki_raw_and_mapping/"
    swaps = rows(mapping[prefix + "input_swap_wiki_50k.tsv"], ["id", "sentence1", "sentence2"], quoting=csv.QUOTE_NONE)
    tags = {key + "_" + side: key for key in swaps for side in ("1", "2")}
    translations = rows(mapping[prefix + "input_backtransl_wiki_with_swap_id.tsv"],
                        ["id", "sentence1", "sentence2", "swap_id"], quoting=csv.QUOTE_NONE)
    for key, row in translations.items():
        if row["swap_id"] not in tags or key + "_2" in tags:
            raise ValueError("unresolved_source_mapping")
        tags[key + "_2"] = tags[row["swap_id"]]
    label_rows, mapping_rows, roots = {}, {}, {}
    for split, expected in EXPECTED_ROWS.items():
        labels = rows(final[f"final/{split}.tsv"], ["id", "sentence1", "sentence2", "label"])
        links = rows(mapping[prefix + f"labeled_final_mapping/{split}.tsv"], ["id", "mapping1", "mapping2"])
        if len(labels) != expected:
            raise ValueError("original_split_count_changed")
        if set(labels) != set(links):
            raise ValueError("mapping_ids_differ")
        if any(row["label"] not in ("0", "1") for row in labels.values()):
            raise ValueError("invalid_label")
        used = set()
        for row in links.values():
            for field in ("mapping1", "mapping2"):
                if row[field] not in tags:
                    raise ValueError("unresolved_source_mapping")
                used.add(tags[row[field]])
        label_rows[split], mapping_rows[split], roots[split] = labels, links, used
    selected = sorted(label_rows["train"], key=lambda key: digest(("paws-wiki-development-v1:" + key).encode()))[:limit]
    cases = []
    for key in selected:
        row, links = label_rows["train"][key], mapping_rows["train"][key]
        source_ids = sorted({tags[links["mapping1"]], tags[links["mapping2"]]})
        text = canonical_bytes({"sentence1": row["sentence1"], "sentence2": row["sentence2"]}).decode()
        lineage = "+".join(source_ids)
        cases.append({"case_id": "paws-wiki-train-" + key, "source_id": "paws-labeled-final",
                      "input": text, "input_sha256": digest(text.encode()), "definition_id": "paws-paraphrase-v1",
                      "groups": {"source": "paws-wiki-unresolved-source-documents", "family": lineage, "related": lineage},
                      "reference": {"paraphrase": row["label"]}, "candidates": [],
                      "metadata": {"original_id": key, "original_split": "train", "original_label": row["label"],
                                   "label_origin": "published_paws_human_reference", "mapping1": links["mapping1"],
                                   "mapping2": links["mapping2"], "source_swap_ids": source_ids,
                                   "source_sentence_sha256": {identity: digest(swaps[identity]["sentence1"].encode()) for identity in source_ids}}})
    with tempfile.TemporaryDirectory(prefix="paws-preparation-") as directory:
        staging = Path(directory)
        (staging / "originals").mkdir()
        (staging / "source").mkdir()
        for name, raw in originals.items():
            (staging / "originals" / name).write_bytes(raw)
        licence = (PREPARATION / "source/LICENSE").read_bytes()
        if digest(licence) != LOCK["paws_repository"]["licence_sha256"] or len(licence) != LOCK["paws_repository"]["licence_size_bytes"]:
            raise ValueError("licence_identity_changed")
        (staging / "source/LICENSE").write_bytes(licence)
        (staging / "adjudication.md").write_bytes((PREPARATION / "adjudication.md").read_bytes())

        def reference(name):
            raw = (staging / name).read_bytes()
            return {"path": name, "sha256": digest(raw), "size_bytes": len(raw)}

        sources = [{"source_id": identity, "uri": LOCK["acquisition_base_url"] + name,
                    "revision": ASSETS[name]["sha256"], "content": reference("originals/" + name),
                    "licence_id": "LicenseRef-PAWS-Publisher-Free-Use", "licence": reference("source/LICENSE"),
                    "rights_scope": "Public PAWS-Wiki publisher dataset terms retained; no PAWS-QQP material. Exact bytes and scope require receiving review."}
                   for identity, name in (("paws-labeled-final", FINAL), ("paws-source-mapping", MAPPING))]
        manifest = {"schema_version": 1, "dataset_id": "paws-wiki-published-reference-development", "version": "1.0.0",
                    "sources": sources, "label_definitions": {"paws-paraphrase-v1": {
                        "version": "1.0.0", "task_type": "classification", "description": "Preserved published PAWS labels: 0 different meaning, 1 paraphrase. No mapping to maintenance scope labels.",
                        "required": ["paraphrase"], "fields": {"paraphrase": ["0", "1"]}}},
                    "adjudication": {"origin": "authored", "procedure": reference("adjudication.md"), "records": []},
                    "cases": cases, "partitions": {"development": [case["case_id"] for case in cases], "calibration": [], "holdout": []},
                    "leakage_review": "Original source-sentence mappings retained and overlap counts reported; Wikipedia article IDs, rater records and pretraining exposure are unresolved. All cases share one conservative source group. Original dev/test are archived without local scoring or split reassignment.",
                    "protocol": {"primary": [{"metric_id": "pair_classification_accuracy", "version": "proposal-1.0.0",
                        "definition": "Correct original binary labels / all planned pair cases; failed, missing, invalid and abstained responses are not counted correct. No scores computed here.",
                        "unit": "ratio", "range": [0, 1], "direction": "maximize", "denominator": "all planned pair cases"}],
                        "secondary": [], "error_tolerances": [], "resource_budgets": {"max_latency_seconds": None,
                            "max_peak_rss_bytes": None, "max_total_seconds": None, "max_spend_usd": 0},
                        "sample_size": {"planned_holdout_groups": 0, "rationale": "Bounded external-reference intake pilot, selected by ID hash without labels; no independent holdout or power claim.", "claim": "development_only"},
                        "optimisation_partitions": ["development"], "final_holdout_used": False, "configuration_freeze": None},
                    "limitations": ["Public historical benchmark contamination is unresolved.", "Published references do not provide per-case independent adjudication records.",
                        "Source-sentence mapping cannot establish article-level independence.", "Binary pair classification is not maintenance qualification, retrieval recall, ranking benefit or no-match coverage.",
                        "No predictions, metrics, calibration, task qualification or deployment authority are produced."]}
        validation = freeze_dataset(manifest, staging, output)
    lock_bytes = (PREPARATION / "source-lock.json").read_bytes()
    with (output / "source/source-lock.json").open("xb") as stream:
        stream.write(lock_bytes)
    normalized_sources = {split: {_words(swaps[key]["sentence1"])[0] for key in ids} for split, ids in roots.items()}
    split_pairs = (("train", "dev"), ("train", "test"), ("dev", "test"))
    receipt = {"schema_version": 1, "status": "prepared_development_only", "manifest_sha256": validation["manifest_sha256"],
               "source_lock_sha256": digest((PREPARATION / "source-lock.json").read_bytes()), "archive_identities": ASSETS,
               "original_split_counts": {split: len(rows_) for split, rows_ in label_rows.items()},
               "prepared_train_cases": len(cases), "source_sentence_split_overlap": {
                   f"{left}_{right}": len(roots[left] & roots[right]) for left, right in split_pairs},
               "normalized_source_text_split_overlap": {
                   f"{left}_{right}": len(normalized_sources[left] & normalized_sources[right]) for left, right in split_pairs},
               "near_duplicate_source_audit_completed": False,
               "source_document_independence_verified": False, "independent_labels_authenticated": False,
               "model_executed": False, "task_qualified": False, "deployment_authorized": False, "validation": validation}
    with (output / "preparation-receipt.json").open("xb") as stream:
        stream.write(canonical_bytes(receipt))
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=64)
    parser.add_argument("--acquire", action="store_true", help="Explicitly download only the two fixed, hash-verified archives into a new directory.")
    args = parser.parse_args()
    if args.acquire:
        acquire(args.archive_dir)
    print(json.dumps(prepare(args.archive_dir, args.output, limit=args.limit), sort_keys=True))


if __name__ == "__main__":
    main()
