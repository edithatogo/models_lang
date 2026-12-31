"""Fictional local QA records exercise intake only; no public payload or model."""
from copy import deepcopy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import urllib.error
import urllib.request

import jsonschema
import pytest

from models_lang_decisions.dataset import validate_dataset


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def intake(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("squad2_intake", ROOT / "tools/prepare_squad2_answerability.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    documents = {}
    for split, count in (("train", 16), ("dev", 5)):
        articles = []
        for index in range(count):
            token = f"{split}code{index}"
            context = f"  Élan {token} configures item{index}. Route{index} reads {token.upper()}."
            answers = [{"text": token, "answer_start": context.index(token)},
                       {"text": token.upper(), "answer_start": context.index(token.upper())}]
            qas = [{"id": f"{split}-{index}-a", "question": f"Which token configures item{index}?",
                    "is_impossible": False, "answers": answers},
                   {"id": f"{split}-{index}-b", "question": f"Who approved item{index}?",
                    "is_impossible": True, "answers": [], "plausible_answers": [answers[0]]}]
            articles.append({"title": f"{split}_Article_{index}", "paragraphs": [{"context": context, "qas": qas}]})
        documents[split] = {"version": "v2.0", "data": articles}
    source = tmp_path / "originals"
    source.mkdir()
    assets = deepcopy(module.ASSETS)

    def write():
        counts = {}
        for split, document in documents.items():
            name = split + "-v2.0.json"
            raw = json.dumps(document, ensure_ascii=False).encode()
            (source / name).write_bytes(raw)
            assets[name].update(size_bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                                git_blob_sha1=hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest())
            counts[split] = sum(len(p["qas"]) for a in document["data"] for p in a["paragraphs"])
        monkeypatch.setattr(module, "ASSETS", assets)
        monkeypatch.setattr(module, "EXPECTED_COUNTS", counts)

    write()
    return module, source, documents, write


def prepared(intake, output):
    module, source, _, _ = intake
    receipt = module.prepare(source, output, groups_per_partition=4, cases_per_group=2)
    manifest = json.loads((output / "dataset/manifest.json").read_bytes())
    return receipt, manifest


def test_original_references_spans_and_upstream_splits_survive(intake, tmp_path):
    module, source, documents, _ = intake
    receipt, manifest = prepared(intake, tmp_path / "prepared")
    jsonschema.validate(manifest, json.loads((ROOT / "contracts/qualification-dataset.schema.json").read_bytes()))
    assert all(manifest["partitions"].values())
    membership = {key: name for name, keys in manifest["partitions"].items() for key in keys}
    group_partitions = {}
    for case in manifest["cases"]:
        meta = case["metadata"]
        paragraph = documents[meta["original_split"]]["data"][meta["original_article_index"]]["paragraphs"][meta["original_paragraph_index"]]
        original = next(q for q in paragraph["qas"] if q["id"] == meta["original_qa"]["id"])
        assert meta["original_qa"] == original
        assert json.loads(case["input"])["context"] == paragraph["context"]
        assert case["reference"] == {"answerability": "unanswerable" if original["is_impossible"] else "answerable"}
        assert manifest["label_definitions"][case["definition_id"]]["task_type"] == "classification"
        part = membership[case["case_id"]]
        assert (meta["original_split"] == "dev") == (part == "holdout")
        for kind, group in case["groups"].items():
            assert group_partitions.setdefault((kind, group), part) == part
    for name in module.ASSETS:
        assert (tmp_path / "prepared/dataset/originals" / name).read_bytes() == (source / name).read_bytes()
    assert receipt["original_split_counts"] == {"train": 32, "dev": 10}
    assert receipt["extractive_multi_reference_scoring_supported"] is False
    assert receipt["model_executed"] is receipt["task_qualified"] is receipt["deployment_authorized"] is False
    assert receipt["validation"]["status"] == "blocked"
    assert validate_dataset(manifest, tmp_path / "prepared/dataset")["status"] == "blocked"


def test_repeat_is_byte_reproducible_and_preserves_terms(intake, tmp_path):
    module, _, _, _ = intake
    a, _ = prepared(intake, tmp_path / "a")
    b, _ = prepared(intake, tmp_path / "b")
    assert a == b
    for path in sorted((tmp_path / "a").rglob("*")):
        if path.is_file():
            assert path.read_bytes() == (tmp_path / "b" / path.relative_to(tmp_path / "a")).read_bytes()
    terms = "source/CC-BY-SA-4.0-legalcode.html"
    assert (tmp_path / "a/dataset" / terms).read_bytes() == (module.PREPARATION / terms).read_bytes()
    lineage = json.loads((tmp_path / "a/lineage.json").read_bytes())
    original_ids = [identity for group in lineage["groups"] for article in group["original_articles"]
                    for paragraph in article["paragraphs"] for identity in paragraph["original_question_ids"]]
    assert len(original_ids) == len(set(original_ids)) == 42
    for name, expected in a["files"].items():
        raw = (tmp_path / "a" / name).read_bytes()
        assert len(raw) == expected["size_bytes"] and hashlib.sha256(raw).hexdigest() == expected["sha256"]


def test_prepared_terms_keep_complete_legal_spans_without_web_contact_wrappers(intake, tmp_path):
    module, _, _, _ = intake
    output = tmp_path / "prepared"
    receipt, manifest = prepared(intake, output)
    terms = "source/CC-BY-SA-4.0-legalcode.html"
    publisher = "source/publisher-dataset-licence.txt"
    assert {source["licence"]["path"] for source in manifest["sources"]} == {terms}
    metadata = {item["path"]: item for item in module.LOCK["metadata_files"]}
    # Independently reviewed original spans include the complete legal code,
    # closing CC0/trademark notice, and publisher dataset terms/download links.
    for name, length, sha in [
        (terms, 27150, "c161e4cb6767afbb17dc2fecb51e33da30deee720af0ef5f7f6cfd44ed0be865"),
        (publisher, 562, "daf64046e7c42fe96a2b71fc16ddc3a65151da46c3ddb5b54f24ae13caa1602c"),
    ]:
        raw = (output / "dataset" / name).read_bytes()
        body = raw[metadata[name]["derivation"]["prefix_bytes"]:]
        assert len(body) == length and hashlib.sha256(body).hexdigest() == sha
        assert metadata[name]["representation"] == "deterministic_derivative"
    for old in ("source/CC-BY-SA-4.0.html", "source/publisher-index.pug"):
        assert not (output / "dataset" / old).exists()
        assert "dataset/" + old not in receipt["files"]
    notice = (output / "dataset/source/publisher-code-LICENSE").read_bytes()
    assert hashlib.sha256(notice).hexdigest() == "9c92e90621a47dc8508ddd78f0ee41a7b6a8fd5d37fd00709ff1c6eb1a7d7019"
    assert receipt["validation"]["status"] == "blocked"
    assert receipt["model_executed"] is receipt["task_qualified"] is receipt["deployment_authorized"] is False


def test_group_selection_and_membership_ignore_all_reference_labels(intake):
    module, source, _, _ = intake
    rows = [row for split in ("train", "dev") for row in module.parse_payload((source / (split + "-v2.0.json")).read_bytes(), split)]
    before, lineage = module.plan_rows(rows, groups_per_partition=3, cases_per_group=1)
    changed = deepcopy(rows)
    for row in changed:
        row["qa"].update(is_impossible=not row["qa"]["is_impossible"], answers=[], plausible_answers=[])
    after, changed_lineage = module.plan_rows(changed, groups_per_partition=3, cases_per_group=1)
    identity = lambda selected: [(partition, row["split"], row["qa"]["id"], row["group"]) for partition, row in selected]
    assert identity(before) == identity(after)
    assert lineage == changed_lineage


@pytest.mark.parametrize("same_context", [False, True])
def test_shared_article_or_context_across_upstream_splits_is_quarantined(intake, tmp_path, same_context):
    _, _, documents, write = intake
    train = documents["train"]["data"][0]
    dev = documents["dev"]["data"][0]
    if same_context:
        dev["paragraphs"] = deepcopy(train["paragraphs"])
        for qa in dev["paragraphs"][0]["qas"]:
            qa["id"] = "shared-context-" + qa["id"]
    else:
        dev["title"] = train["title"].upper().replace("_", " ")
    write()
    receipt, manifest = prepared(intake, tmp_path / "prepared")
    assert receipt["quarantined_cross_split_groups"] == 1
    assert receipt["quarantined_cross_split_cases"] == 4
    assert not any(c["metadata"]["original_article_index"] == 0 for c in manifest["cases"])
    assert receipt["article_aliases_reviewed"] is False
    assert receipt["near_duplicate_source_audit_completed"] is False


def test_exhausted_holdout_stays_empty_and_blocked_without_replacement(intake, tmp_path):
    _, _, documents, write = intake
    for index, article in enumerate(documents["dev"]["data"]):
        article["title"] = documents["train"]["data"][index]["title"]
    write()
    receipt, manifest = prepared(intake, tmp_path / "prepared")
    assert manifest["partitions"]["holdout"] == []
    assert "holdout_partition_missing" in receipt["validation"]["blockers"]
    assert receipt["quarantined_cross_split_groups"] == 5
    assert receipt["quarantined_cross_split_cases"] == 20
    assert receipt["original_split_counts"] == {"train": 32, "dev": 10}


def test_lineage_budget_failure_keeps_originals_and_no_completion_receipt(intake, tmp_path, monkeypatch):
    module, source, _, _ = intake
    monkeypatch.setattr(module, "MAX_LINEAGE_BYTES", 1)
    before = {p.name: p.read_bytes() for p in source.iterdir()}
    with pytest.raises(ValueError, match="lineage_byte_budget"):
        module.prepare(source, tmp_path / "failed")
    assert {p.name: p.read_bytes() for p in source.iterdir()} == before
    assert not (tmp_path / "failed/preparation-receipt.json").exists()


@pytest.mark.parametrize("change,error", [
    ("offset", "answer_span"), ("nonbool", "answerability_label"),
    ("negative_with_answer", "answerability_reference"), ("duplicate_id", "duplicate_question_id"),
    ("missing_title", "article_title"), ("duplicate_key", "duplicate"),
])
def test_invalid_references_fail_without_rewriting_originals(intake, tmp_path, change, error):
    module, source, documents, write = intake
    article = documents["train"]["data"][0]
    qa = article["paragraphs"][0]["qas"][0]
    if change == "offset":
        qa["answers"][0]["answer_start"] += 1
    elif change == "nonbool":
        qa["is_impossible"] = "false"
    elif change == "negative_with_answer":
        qa["is_impossible"] = True
    elif change == "duplicate_id":
        article["paragraphs"][0]["qas"][1]["id"] = qa["id"]
    elif change == "missing_title":
        article["title"] = " "
    elif change == "duplicate_key":
        with pytest.raises(ValueError, match=error):
            module.parse_payload(b'{"version":"v2.0","version":"v2.0","data":[]}', "train")
        return
    write()
    before = (source / "train-v2.0.json").read_bytes()
    with pytest.raises(ValueError, match=error):
        module.prepare(source, tmp_path / "failed")
    assert (source / "train-v2.0.json").read_bytes() == before
    assert not (tmp_path / "failed/dataset/manifest.json").exists()


def test_changed_source_and_existing_output_are_refused(intake, tmp_path):
    module, source, _, _ = intake
    output = tmp_path / "existing"
    output.mkdir()
    (output / "original").write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        module.prepare(source, output)
    assert (output / "original").read_bytes() == b"keep"
    (source / "train-v2.0.json").write_bytes(b"changed")
    with pytest.raises(ValueError, match="source_identity"):
        module.prepare(source, tmp_path / "changed")


def test_duplicate_question_identity_across_original_files_is_rejected(intake, tmp_path):
    module, source, documents, write = intake
    documents["dev"]["data"][0]["paragraphs"][0]["qas"][0]["id"] = "train-0-a"
    write()
    with pytest.raises(ValueError, match="duplicate_question_id"):
        module.prepare(source, tmp_path / "duplicate")


def test_original_counts_and_metadata_are_bound_before_freezing(intake, tmp_path, monkeypatch):
    module, source, _, _ = intake
    monkeypatch.setattr(module, "EXPECTED_COUNTS", {"train": 33, "dev": 10})
    with pytest.raises(ValueError, match="original_split_count_changed"):
        module.prepare(source, tmp_path / "count")
    monkeypatch.setattr(module, "EXPECTED_COUNTS", {"train": 32, "dev": 10})
    changed = deepcopy(module.LOCK)
    changed["metadata_files"][0]["sha256"] = "0" * 64
    monkeypatch.setattr(module, "LOCK", changed)
    with pytest.raises(ValueError, match="source_identity"):
        module.prepare(source, tmp_path / "terms")


@pytest.mark.parametrize("groups,cases", [(0, 2), (65, 2), (True, 2), (8, 0), (8, 9), (8, False)])
def test_preparation_case_and_group_budgets_are_bounded(intake, tmp_path, groups, cases):
    module, source, _, _ = intake
    with pytest.raises(ValueError, match="selection_budget"):
        module.prepare(source, tmp_path / "output", groups_per_partition=groups, cases_per_group=cases)


def hosted_values():
    revision = "a" * 40
    event = {"repository": {"full_name": "edithatogo/models_lang", "id": 1255096671,
                             "private": False, "visibility": "public"}, "inputs": {"acquire": "true"}}
    env = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch",
           "GITHUB_REPOSITORY": "edithatogo/models_lang", "GITHUB_REPOSITORY_ID": "1255096671",
           "GITHUB_REF": "refs/heads/main", "GITHUB_RUN_ATTEMPT": "1", "GITHUB_RUN_ID": "1234",
           "GITHUB_SHA": revision, "GITHUB_WORKFLOW_SHA": revision,
           "GITHUB_WORKFLOW_REF": "edithatogo/models_lang/.github/workflows/squad2-answerability-preparation.yml@refs/heads/main",
           "RUNNER_ENVIRONMENT": "github-hosted", "RUNNER_OS": "Linux", "RUNNER_ARCH": "X64",
           "SQUAD2_RUNNER_LABEL": "ubuntu-24.04"}
    return event, env, revision


@pytest.mark.parametrize("change", ["none", "private", "branch", "rerun", "false_input", "runner", "source"])
def test_acquisition_requires_exact_public_manual_main_first_attempt(intake, change):
    module, _, _, _ = intake
    event, env, revision = hosted_values()
    if change == "private":
        event["repository"]["private"] = True
    elif change == "branch":
        env["GITHUB_REF"] = "refs/heads/candidate"
    elif change == "rerun":
        env["GITHUB_RUN_ATTEMPT"] = "2"
    elif change == "false_input":
        event["inputs"]["acquire"] = "false"
    elif change == "runner":
        env["RUNNER_ENVIRONMENT"] = "self-hosted"
    elif change == "source":
        env["GITHUB_WORKFLOW_SHA"] = "b" * 40
    if change == "none":
        assert module.hosted_context(event, env, revision)["source_revision"] == revision
    else:
        with pytest.raises(ValueError, match="hosted_admission"):
            module.hosted_context(event, env, revision)


def test_local_acquisition_stops_before_network_or_destination(intake, tmp_path, monkeypatch):
    module, _, _, _ = intake
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.setattr(module, "open_source", lambda *a, **k: pytest.fail("network attempted"))
    with pytest.raises(ValueError, match="hosted_admission"):
        module.acquire(tmp_path / "not-created")
    assert not (tmp_path / "not-created").exists()


def test_inert_acquisition_preserves_exact_streams_and_rejects_changes(intake, tmp_path, monkeypatch):
    module, source, _, _ = intake
    monkeypatch.setattr(module, "hosted_admission", lambda: {"source_revision": "a" * 40})

    class Response(io.BytesIO):
        def __init__(self, url, data):
            super().__init__(data)
            self.url = url

        def geturl(self):
            return self.url

    calls = []

    def opened(url, timeout):
        calls.append(url)
        return Response(url, (source / url.rsplit("/", 1)[-1]).read_bytes())

    monkeypatch.setattr(module, "open_source", opened)
    target = tmp_path / "acquired"
    module.acquire(target)
    assert len(calls) == 2 and set(calls) == {row["url"] for row in module.ASSETS.values()}
    for name in module.ASSETS:
        assert (target / name).read_bytes() == (source / name).read_bytes()
    monkeypatch.setattr(module, "open_source", lambda url, timeout: Response(url, b"altered"))
    with pytest.raises(ValueError, match="source_identity"):
        module.acquire(tmp_path / "bad")
    assert list((tmp_path / "bad").glob("*.partial"))
    assert (tmp_path / "bad/acquisition-failed.json").is_file()


def test_transport_refuses_redirects_without_requesting_another_url(intake):
    module, _, _, _ = intake
    request = urllib.request.Request(next(iter(module.ASSETS.values()))["url"])
    with pytest.raises(urllib.error.HTTPError, match="redirect"):
        module.FixedSourceRedirect().redirect_request(request, None, 302, "redirect", {}, "https://example.invalid/other")


def test_expired_acquisition_keeps_partial_failure_without_success(intake, tmp_path, monkeypatch):
    module, _, _, _ = intake
    monkeypatch.setattr(module, "hosted_admission", lambda: {"source_revision": "a" * 40})
    ticks = iter([0, 181])
    monkeypatch.setattr(module.time, "monotonic", lambda: next(ticks))

    class Response(io.BytesIO):
        def geturl(self):
            return next(iter(module.ASSETS.values()))["url"]

    monkeypatch.setattr(module, "open_source", lambda *a, **k: Response(b"unread fictional bytes"))
    with pytest.raises(TimeoutError):
        module.acquire(tmp_path / "expired")
    assert (tmp_path / "expired/acquisition-failed.json").is_file()
    assert not (tmp_path / "expired/acquisition-receipt.json").exists()
    assert list((tmp_path / "expired").glob("*.partial"))
