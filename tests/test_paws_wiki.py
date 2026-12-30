"""Synthetic source archives exercise preparation only; no benchmark or inference."""
from copy import deepcopy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tarfile

import jsonschema
import pytest

from models_lang_decisions.dataset import validate_dataset


ROOT = Path(__file__).resolve().parents[1]


def archive_bytes(members):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w:gz") as archive:
        for name, data in members.items():
            item = tarfile.TarInfo(name)
            item.size = len(data)
            archive.addfile(item, io.BytesIO(data))
    return stream.getvalue()


@pytest.fixture
def fixture_sources(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("prepare_paws_wiki", ROOT / "tools/prepare_paws_wiki.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    final = {
        "final/train.tsv": b"id\tsentence1\tsentence2\tlabel\n1\tA folder contains notes.\tNotes are in a folder.\t1\n2\tA folder contains notes.\tA note contains folders.\t0\n",
        "final/dev.tsv": b"id\tsentence1\tsentence2\tlabel\n1\tWindows show a toolbar.\tA toolbar shows windows.\t0\n",
        "final/test.tsv": b"id\tsentence1\tsentence2\tlabel\n1\tAn icon is grey.\tA grey icon.\t1\n",
    }
    mappings = {
        "wiki_raw_and_mapping/input_swap_wiki_50k.tsv": b"id\tsentence1\tsentence2\nswap_00001\tA folder contains notes.\tA note contains folders.\nswap_00002\tWindows show a toolbar.\tA toolbar shows windows.\nswap_00003\tAn icon is grey.\tA grey icon.\n",
        "wiki_raw_and_mapping/input_backtransl_wiki_with_swap_id.tsv": b"id\tsentence1\tsentence2\tswap_id\nbacktransl_set1_00001\tA folder contains notes.\tNotes are in a folder.\tswap_00001_1\n",
        "wiki_raw_and_mapping/labeled_final_mapping/train.tsv": b"id\tmapping1\tmapping2\n1\tswap_00001_1\tbacktransl_set1_00001_2\n2\tswap_00001_1\tswap_00001_2\n",
        "wiki_raw_and_mapping/labeled_final_mapping/dev.tsv": b"id\tmapping1\tmapping2\n1\tswap_00002_1\tswap_00002_2\n",
        "wiki_raw_and_mapping/labeled_final_mapping/test.tsv": b"id\tmapping1\tmapping2\n1\tswap_00003_1\tswap_00003_2\n",
    }
    assets = deepcopy(module.ASSETS)
    source_dir = tmp_path / "input"
    source_dir.mkdir()

    def write(final_members=final, mapping_members=mappings):
        for name, members in zip(assets, (final_members, mapping_members)):
            raw = archive_bytes(members)
            (source_dir / name).write_bytes(raw)
            assets[name]["sha256"] = hashlib.sha256(raw).hexdigest()
            assets[name]["size_bytes"] = len(raw)
        monkeypatch.setattr(module, "ASSETS", assets)

    write()
    monkeypatch.setattr(module, "EXPECTED_ROWS", {"train": 2, "dev": 1, "test": 1})
    return module, source_dir, final, mappings, write


def test_preparation_preserves_originals_labels_lineage_and_split_names(fixture_sources, tmp_path):
    module, source, _, _, _ = fixture_sources
    output = tmp_path / "prepared"
    receipt = module.prepare(source, output, limit=2)
    manifest = json.loads((output / "manifest.json").read_bytes())
    jsonschema.validate(manifest, json.loads((ROOT / "contracts/qualification-dataset.schema.json").read_bytes()))
    assert receipt["original_split_counts"] == {"train": 2, "dev": 1, "test": 1}
    assert receipt["source_sentence_split_overlap"] == {"train_dev": 0, "train_test": 0, "dev_test": 0}
    assert receipt["source_document_independence_verified"] is False
    assert receipt["normalized_source_text_split_overlap"] == {"train_dev": 0, "train_test": 0, "dev_test": 0}
    assert receipt["near_duplicate_source_audit_completed"] is False
    assert receipt["model_executed"] is False
    assert receipt["task_qualified"] is False
    assert {c["metadata"]["original_split"] for c in manifest["cases"]} == {"train"}
    assert {c["metadata"]["original_label"] for c in manifest["cases"]} == {"0", "1"}
    assert {c["reference"]["paraphrase"] for c in manifest["cases"]} == {"0", "1"}
    assert {c["metadata"]["label_origin"] for c in manifest["cases"]} == {"published_paws_human_reference"}
    assert {tuple(c["metadata"]["source_swap_ids"]) for c in manifest["cases"]} == {("swap_00001",)}
    assert len({c["groups"]["source"] for c in manifest["cases"]}) == 1
    assert manifest["partitions"] == {"development": [c["case_id"] for c in manifest["cases"]], "calibration": [], "holdout": []}
    assert validate_dataset(manifest, output)["status"] == "blocked"
    assert (output / "source/source-lock.json").read_bytes() == (module.PREPARATION / "source-lock.json").read_bytes()
    for name in module.ASSETS:
        assert (output / "originals" / name).read_bytes() == (source / name).read_bytes()


def test_existing_destination_is_never_overwritten(fixture_sources, tmp_path):
    module, source, _, _, _ = fixture_sources
    output = tmp_path / "existing"
    output.mkdir()
    (output / "keep").write_text("original")
    with pytest.raises(FileExistsError):
        module.prepare(source, output, limit=2)
    assert (output / "keep").read_text() == "original"


def test_changed_source_bytes_fail_before_manifest(fixture_sources, tmp_path):
    module, source, _, _, _ = fixture_sources
    (source / next(iter(module.ASSETS))).write_bytes(b"unverified replacement")
    with pytest.raises(ValueError, match="archive_identity_changed"):
        module.prepare(source, tmp_path / "output", limit=2)
    assert not (tmp_path / "output" / "manifest.json").exists()


@pytest.mark.parametrize("change, error", [
    (lambda f, m: f.update({"final/train.tsv": f["final/train.tsv"].replace(b"\t0\n", b"\t2\n")}), "invalid_label"),
    (lambda f, m: m.update({"wiki_raw_and_mapping/labeled_final_mapping/train.tsv": m["wiki_raw_and_mapping/labeled_final_mapping/train.tsv"].replace(b"\n2\t", b"\n1\t")}), "duplicate_row_id"),
    (lambda f, m: m.update({"wiki_raw_and_mapping/labeled_final_mapping/train.tsv": m["wiki_raw_and_mapping/labeled_final_mapping/train.tsv"].replace(b"swap_00001_2", b"swap_99999_2")}), "unresolved_source_mapping"),
    (lambda f, m: m.update({"wiki_raw_and_mapping/labeled_final_mapping/train.tsv": m["wiki_raw_and_mapping/labeled_final_mapping/train.tsv"].replace(b"\n2\t", b"\n3\t")}), "mapping_ids_differ"),
    (lambda f, m: f.update({"../escape.tsv": b"untrusted"}), "archive_member_path"),
    (lambda f, m: f.update({"final/train.tsv": f["final/train.tsv"].replace(b"\n2\t", b"\n1\t")}), "duplicate_row_id"),
])
def test_invalid_original_rows_or_mappings_fail_closed(fixture_sources, tmp_path, change, error):
    module, source, final, mappings, write = fixture_sources
    change(final, mappings)
    write()
    with pytest.raises(ValueError, match=error):
        module.prepare(source, tmp_path / "output", limit=2)
    assert not (tmp_path / "output" / "manifest.json").exists()


def test_source_sentence_overlap_is_reported_without_relabelling_holdout(fixture_sources, tmp_path):
    module, source, final, mappings, write = fixture_sources
    path = "wiki_raw_and_mapping/labeled_final_mapping/dev.tsv"
    mappings[path] = mappings[path].replace(b"swap_00002", b"swap_00001")
    write()
    receipt = module.prepare(source, tmp_path / "prepared", limit=2)
    assert receipt["source_sentence_split_overlap"]["train_dev"] == 1
    assert receipt["source_document_independence_verified"] is False
    assert receipt["original_split_counts"]["dev"] == 1


def test_distinct_source_ids_cannot_hide_identical_normalized_source_text(fixture_sources, tmp_path):
    module, source, final, mappings, write = fixture_sources
    name = "wiki_raw_and_mapping/input_swap_wiki_50k.tsv"
    mappings[name] = mappings[name].replace(b"Windows show a toolbar.", b"A FOLDER contains notes!")
    write()
    receipt = module.prepare(source, tmp_path / "prepared", limit=2)
    assert receipt["source_sentence_split_overlap"]["train_dev"] == 0
    assert receipt["normalized_source_text_split_overlap"]["train_dev"] == 1


def test_repeated_preparation_is_byte_reproducible(fixture_sources, tmp_path):
    module, source, _, _, _ = fixture_sources
    first = module.prepare(source, tmp_path / "first", limit=2)
    second = module.prepare(source, tmp_path / "second", limit=2)
    assert first == second
    for name in ("manifest.json", "preparation-receipt.json"):
        assert (tmp_path / "first" / name).read_bytes() == (tmp_path / "second" / name).read_bytes()


def test_sampling_is_deterministic_and_ignores_labels(fixture_sources, tmp_path):
    module, source, final, mappings, write = fixture_sources
    module.prepare(source, tmp_path / "first", limit=1)
    first = json.loads((tmp_path / "first/manifest.json").read_bytes())["cases"][0]["case_id"]
    final["final/train.tsv"] = final["final/train.tsv"].replace(b"\t1\n", b"\t9\n").replace(b"\t0\n", b"\t1\n").replace(b"\t9\n", b"\t0\n")
    write()
    module.prepare(source, tmp_path / "second", limit=1)
    assert json.loads((tmp_path / "second/manifest.json").read_bytes())["cases"][0]["case_id"] == first


@pytest.mark.parametrize("limit", [0, -1, 2001, True])
def test_case_budget_is_explicit_and_bounded(fixture_sources, tmp_path, limit):
    module, source, _, _, _ = fixture_sources
    with pytest.raises(ValueError, match="case_limit"):
        module.prepare(source, tmp_path / "output", limit=limit)


def test_acquisition_checks_expected_size_and_hash_before_return(fixture_sources, tmp_path, monkeypatch):
    module, source, _, _, _ = fixture_sources
    calls = []

    def fake_open(url, timeout):
        calls.append((url, timeout))
        name = url.rsplit("/", 1)[-1]
        return io.BytesIO((source / name).read_bytes())

    monkeypatch.setattr(module.urllib.request, "urlopen", fake_open)
    target = tmp_path / "acquired"
    module.acquire(target)
    assert len(calls) == 2
    assert all(timeout == 60 for _, timeout in calls)
    for name in module.ASSETS:
        assert (target / name).read_bytes() == (source / name).read_bytes()
    with pytest.raises(FileExistsError):
        module.acquire(target)


def test_acquisition_rejects_oversized_or_changed_responses(fixture_sources, tmp_path, monkeypatch):
    module, _, _, _, _ = fixture_sources
    monkeypatch.setattr(module.urllib.request, "urlopen", lambda url, timeout: io.BytesIO(b"x" * 100000))
    with pytest.raises(ValueError, match="archive_identity_changed"):
        module.acquire(tmp_path / "bad-download")
