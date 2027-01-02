"""Prepare private D03 development packets and check sealed human returns offline."""
import argparse
from collections import Counter
from datetime import datetime
import re
from hashlib import sha256
import json
from pathlib import Path
import secrets
import shutil

from jsonschema import Draft202012Validator
from models_lang_decisions.contract import ContractError, canonical_bytes, decode_object, require
from models_lang_decisions.dataset import validate_dataset

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "docs/d03-review"
SCHEMA = ROOT / "contracts/d03-review.schema.json"
TRIAGE = ROOT / "catalog/datasets/d03-development-20261229"
PILOT = ROOT / "catalog/datasets/d03-multicandidate-development-20261229"
ROLES = "ABC"
SAME = "same_outcome_same_scope"


def digest(raw):
    return sha256(raw).hexdigest()


def read(path):
    return decode_object(path.read_bytes(), 8_000_000)


def write(path, data):
    with path.open("xb") as stream:
        stream.write(canonical_bytes(data) + b"\n")


def opaque():
    return secrets.token_hex(12)


def development_items():
    # Explicit allowlist. Do not expose original identifiers, references or strata.
    baseline = read(PACK / "baseline.json")
    for directory, receipt in zip((TRIAGE, PILOT), baseline["datasets"], strict=True):
        manifest = read(directory / "manifest.json")
        require(validate_dataset(manifest, ROOT) == receipt, "baseline_changed")
        require(manifest["adjudication"]["origin"] == "authored" and
                not manifest["partitions"]["holdout"] and not manifest["partitions"]["calibration"],
                "development_only")
        for case in manifest["cases"]:
            key = {"case_id": case["case_id"], "dataset": manifest["dataset_id"]}
            if directory == TRIAGE:
                issue = decode_object(case["input"])
                state = ("form_kind", "fresh", "privacy_cleared", "scope_authorized",
                         "inventory_complete", "native_disposition")
                text = issue["title"] + "\n\n" + issue["body"] + "\n\nSnapshot\n"
                text += "\n".join(f"{k}: {issue[k]}" for k in state)
                for candidate in issue["candidates"]:
                    text += "\n\nComparison\n" + candidate["title"] + "\n" + candidate["body"]
                yield {"task": "triage", "text": text, "comparison": bool(issue["candidates"])}, {**key, "comparison": bool(issue["candidates"])}
            else:
                for candidate in case["candidates"]:
                    text = "Request\n" + case["input"] + "\n\nCandidate\n" + candidate["text"]
                    yield {"task": "relation", "text": text}, {**key, "candidate_id": candidate["candidate_id"]}


def render(folder, role, batch, items, originals=None):
    folder.mkdir(mode=0o700)
    definitions = read(SCHEMA)["$defs"]
    choices = {task: {k: v["enum"] for k, v in definitions[task]["properties"].items() if "enum" in v}
               for task in ("triage", "relation")}
    payload = {"batch": batch, "role": role, "items": items, "choices": choices,
               "guide": (PACK / "reviewer.md").read_text(encoding="utf-8")}
    if originals:
        payload["actions"] = definitions["adjudication"]["properties"]["decisions"]["items"]["properties"]["action"]["enum"]
        payload["originals"] = originals
    payload["digest"] = digest(canonical_bytes(payload))
    encoded = json.dumps(payload, ensure_ascii=True).replace("<", r"\u003c")
    page = (PACK / "form.html").read_text(encoding="utf-8").replace("__PACKET__", encoded)
    (folder / "review.html").write_bytes(page.encode())
    shutil.copyfile(TRIAGE / "source/LICENSE", folder / "LICENSE")
    (folder / "NOTICE.txt").write_text(
        "Adapted synthetic software issues from edithatogo/repository-standards, Apache-2.0.\n"
        "Reformatted, de-identified and reordered for development review. Licence accompanies the material.\n",
        encoding="utf-8")
    return payload["digest"]


def prepare(destination):
    items, mapping = [], {}
    for item, binding in development_items():
        code = opaque()
        items.append(dict(item, item=code))
        mapping[code] = dict(binding, task=item["task"])
    destination.mkdir(mode=0o700)
    batch = opaque()
    packets = {}
    for role in ROLES:
        secrets.SystemRandom().shuffle(items)
        packets[role] = render(destination / role, role, batch, items)
    write(destination / "custodian.json", dict(batch=batch, packets=packets, mapping=mapping,
                                              schema_sha256=digest(SCHEMA.read_bytes()), scope="development_only"))


def check_return(data, role, key):
    require(key["schema_sha256"] == digest(SCHEMA.read_bytes()), "schema_changed")
    require(Draft202012Validator(read(SCHEMA)).is_valid(data), "invalid_submission")
    require(data["role"] == role and data["batch"] == key["batch"] and
            data["packet_sha256"] == key["packets"][role], "packet_mismatch")
    require(re.fullmatch(r"[A-Z][A-Z0-9_-]{2,31}", data["reviewer"]), "reviewer_code")
    try:
        stamp = datetime.fromisoformat(data["completed_utc"])
    except ValueError:
        raise ContractError("timestamp") from None
    require(stamp.tzinfo is not None and "T" in data["completed_utc"], "timestamp")
    rows = {x["item"]: x for x in data["answers"]}
    require(len(rows) == len(data["answers"]) and rows.keys() == key["mapping"].keys(), "item_coverage")
    for code, row in rows.items():
        entry = key["mapping"][code]
        require(entry["task"] == row["task"], "task_mismatch")
        require(len(row["evidence"].strip()) >= 3, "empty_evidence")
        if row["task"] == "triage":
            require((row["duplicate"] != "not_applicable") == entry["comparison"], "comparison_context")
            require((row["complete"] == "not_applicable") ==
                    (row["category"] in {"invalid", "spam", "unknown"}), "category_context")
            if row["category"] == "uncertain":
                require(row["complete"] == "uncertain", "unclear_category")
    return rows


def agreement(pairs):
    """Unweighted nominal pair agreement. Indeterminate judgements stay visible."""
    matrix = Counter(pairs)
    usable = [(a, b) for a, b in pairs if "uncertain" not in (a, b)]
    n = len(usable)
    left, right = Counter(a for a, _ in usable), Counter(b for _, b in usable)
    observed = sum(a == b for a, b in usable)
    expected_n2 = sum(left[x] * right[x] for x in left)
    return {"planned": len(pairs), "determinate": n, "exact": observed,
            "matrix": [[a, b, count] for (a, b), count in sorted(matrix.items())],
            "raw": observed / n if n else None,
            "all_planned_agreement": observed / len(pairs) if pairs else None,
            "kappa": ((n * observed - expected_n2) / (n*n - expected_n2)
                      if n*n != expected_n2 else None),
            "class_agreement": {x: 2*matrix[x, x] / (left[x]+right[x]) for x in sorted(left.keys() | right.keys())}}


def compare(a, b, mapping):
    results = {}
    for field in ("truth", "category", "complete", "injection_or_abuse", "duplicate", "relation"):
        pairs = [(a[k][field], b[k][field]) for k in mapping if field in a[k]]
        results[field] = agreement(pairs)
        if field in ("complete", "duplicate"):
            results[field + "_both_applicable"] = agreement([p for p in pairs if "not_applicable" not in p])
            if field == "complete":
                results["complete_same_category"] = agreement([
                    (a[k][field], b[k][field]) for k in mapping if field in a[k]
                    and a[k]["category"] == b[k]["category"] and a[k][field] != "not_applicable"])
    def binary(value):
        return "uncertain" if value == "uncertain" else str(value == SAME)
    families = {}
    for k, entry in mapping.items():
        if entry["task"] == "relation":
            families.setdefault(entry["case_id"], []).append(k)
    results["same_scope"] = agreement([(binary(a[k]["relation"]), binary(b[k]["relation"]))
                                       for group in families.values() for k in group])
    def none_match(rows, group):
        values = {rows[k]["relation"] for k in group}
        return "uncertain" if "uncertain" in values else str(SAME not in values)
    results["no_match"] = agreement([(none_match(a, group), none_match(b, group)) for group in families.values()])
    agreed = eligible = 0
    for group in families.values():
        if any(r[k]["relation"] == "uncertain" for r in (a, b) for k in group):
            continue
        eligible += 1
        agreed += all((a[k]["relation"] == SAME) == (b[k]["relation"] == SAME) for k in group)
    results["exact_relevant_set"] = {"planned": len(families), "determinate": eligible,
                                     "exact": agreed, "raw": agreed / eligible if eligible else None}
    return results


def labels(row):
    return {k: v for k, v in row.items() if k not in {"evidence", "item", "task"}}


def adjudicate(first, final):
    require(all(len(d["reason"].strip()) >= 3 for d in final["decisions"]), "empty_reason")
    actions = {x["item"]: x["action"] for x in final["decisions"]}
    require(len(actions) == len(final["decisions"]) and actions.keys() == first["A"].keys(), "decision_coverage")
    for row in final["answers"]:
        code, value = row["item"], labels(row)
        action = actions[code]
        old = {r: labels(first[r][code]) for r in ROLES}
        unresolved = "uncertain" in value.values()
        require((action == "unresolved") == unresolved, "resolution_uncertainty")
        if action == "confirm":
            require(all(x == value for x in old.values()), "false_consensus")
        if action in {"select_A", "select_B"}:
            require(old[action[-1]] == value, "selection_mismatch")
    return dict(Counter(actions.values()))


def receive(folder, returns, final=False):
    key = read(folder / "custodian.json")
    raw = {role: (returns / (role + ".json")).read_bytes() for role in ROLES}
    submissions = {r: decode_object(b, 8_000_000) for r, b in raw.items()}
    rows = {r: check_return(value, r, key) for r, value in submissions.items()}
    require(len({s["reviewer"] for s in submissions.values()}) == 3, "reviewer_overlap")
    hashes = {r: digest(b) for r, b in raw.items()}
    if final:
        lock = read(folder / "first-pass.json")
        require(lock["originals"] == hashes, "originals_changed")
        require(lock["custodian_sha256"] == digest(canonical_bytes(key)), "key_changed")
        key["packets"]["final"] = lock["final_packet"]
        result = read(returns / "final.json")
        check_return(result, "final", key)
        require(result["originals"] == hashes and result["reviewer"] == submissions["C"]["reviewer"],
                "adjudicator_binding")
        require(all(datetime.fromisoformat(result["completed_utc"]) >=
                    datetime.fromisoformat(s["completed_utc"]) for s in submissions.values()), "out_of_order")
        return {"scope": "development_only", "decisions": adjudicate(rows, result),
                "independent_labels_authenticated": False, "task_qualified": False}
    # Reconstruct only the public input projection. No authored labels enter review.
    lookup = {canonical_bytes(dict(binding, task=item["task"])): item for item, binding in development_items()}
    require(Counter(lookup.keys()) == Counter(canonical_bytes(x) for x in key["mapping"].values()),
            "mapping_coverage")
    items = [dict(lookup[canonical_bytes(binding)], item=k, prior={r: rows[r][k] for r in ROLES})
             for k, binding in key["mapping"].items()]
    secrets.SystemRandom().shuffle(items)
    packet = render(folder / "final", "final", key["batch"], items, hashes)
    lock = {"custodian_sha256": digest(canonical_bytes(key)), "originals": hashes, "final_packet": packet, "scope": "development_only",
            "agreement": compare(rows["A"], rows["B"], key["mapping"]), "task_qualified": False}
    write(folder / "first-pass.json", lock)
    return lock


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "lock", "check"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--returns", type=Path)
    args = parser.parse_args()
    if args.folder.resolve().is_relative_to(ROOT):
        parser.error("Keep packets outside the checkout.")
    if args.action == "prepare":
        prepare(args.folder)
    elif not args.returns or args.returns.resolve().is_relative_to(ROOT):
        parser.error("Specify --returns outside the checkout.")
    else:
        print(json.dumps(receive(args.folder, args.returns, args.action == "check"), indent=2))
