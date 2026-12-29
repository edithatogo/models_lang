import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fastapi.testclient import TestClient


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "mem0" / "lfm2_colbert_sidecar.py"


def load_module():
    sys.path.insert(0, str(SCRIPT_PATH.parent))
    spec = importlib.util.spec_from_file_location("lfm2_colbert_sidecar", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class FakeAdapter:
    def __init__(self, module):
        self.config = module.SidecarConfig(port=8766)
        self.records = {}

    def upsert(self, documents, rebuild=False):
        for document in documents:
            clean = module.validate_document(document)
            self.records[clean.id] = clean
        return len(self.records)

    def search(self, query, k=10, subset=None):
        module.validate_query(query)
        ids = subset or list(self.records)
        results = []
        for document_id in ids[:k]:
            record = self.records[document_id]
            results.append(
                module.SearchResult(
                    id=document_id,
                    score=42.0 - len(results),
                    text=record.text,
                    metadata=record.metadata,
                )
            )
        return results

    def get(self, document_id):
        return self.records.get(document_id)

    def delete(self, document_ids):
        for document_id in document_ids:
            self.records.pop(document_id, None)
        return len(self.records)

    def count(self):
        return len(self.records)

    def ready(self):
        return True


module = load_module()


def test_sidecar_app_upserts_and_searches_documents():
    adapter = FakeAdapter(module)
    client = TestClient(module.create_app(adapter))

    response = client.post(
        "/documents/upsert",
        json={
            "documents": [
                {"id": "mem-1", "text": "User prefers local memory", "metadata": {"user_id": "u1"}},
                {"id": "mem-2", "text": "Use ColBERT MaxSim retrieval", "metadata": {"user_id": "u1"}},
            ]
        },
    )
    assert response.status_code == 200
    assert response.json() == {"indexed_count": 2}

    response = client.post("/search", json={"query": "local memory", "k": 1})
    assert response.status_code == 200
    assert response.json()["results"][0]["id"] == "mem-1"
    assert response.json()["results"][0]["metadata"] == {"user_id": "u1"}


def test_sidecar_health_and_mem0_config_expose_late_interaction_contract():
    adapter = FakeAdapter(module)
    client = TestClient(module.create_app(adapter))

    health = client.get("/health").json()
    config = client.get("/mem0/config").json()

    assert health["model_id"] == "LiquidAI/LFM2-ColBERT-350M"
    assert health["scoring"] == "maxsim"
    assert health["ready"] is True
    assert config["sidecar"]["embedding_shape"] == "multi_vector_token_embeddings"
    assert "single-vector" in config["mem0_note"]


def test_sidecar_rejects_blank_documents_and_queries():
    assert client_error("/documents/upsert", {"documents": [{"id": "x", "text": "  "}]}) == 400
    assert client_error("/search", {"query": " "}) == 400


def client_error(path, payload):
    adapter = FakeAdapter(module)
    client = TestClient(module.create_app(adapter))
    return client.post(path, json=payload).status_code


@pytest.mark.parametrize("failed_operation", ["fsync", "replace"])
def test_metadata_failed_write_preserves_memory_and_reopened_file(tmp_path, monkeypatch, failed_operation):
    path = tmp_path / "documents.jsonl"
    store = module.JsonlDocumentStore(path)
    original = module.DocumentRecord("old", "Original document")
    store.upsert([original])
    original_bytes = path.read_bytes()

    monkeypatch.setattr(module.os, failed_operation, Mock(side_effect=OSError("write failed")))
    with pytest.raises(OSError, match="write failed"):
        store.upsert([module.DocumentRecord("new", "New document")])

    assert store.all() == [original]
    assert path.read_bytes() == original_bytes
    assert module.JsonlDocumentStore(path).all() == [original]
    assert list(tmp_path.iterdir()) == [path]


def test_metadata_upsert_replaces_one_document_and_reopens(tmp_path):
    path = tmp_path / "documents.jsonl"
    store = module.JsonlDocumentStore(path)
    store.upsert([module.DocumentRecord("old", "Original")])
    replacement = module.DocumentRecord("old", "Replacement", {"source": "fictional"})
    added = module.DocumentRecord("new", "New")
    store.upsert([replacement, added])
    assert module.JsonlDocumentStore(path).all() == [replacement, added]


def test_rebuild_after_initialization_reuses_model_and_retains_all_documents(tmp_path, monkeypatch):
    model = Mock(tokenizer=SimpleNamespace(pad_token=None, eos_token="end"))
    model.encode.side_effect = lambda texts, **kwargs: [[text] for text in texts]
    model_factory = Mock(return_value=model)
    index_factory = Mock(side_effect=lambda **kwargs: Mock())
    retriever_factory = Mock(side_effect=lambda **kwargs: Mock(retrieve=Mock(return_value=[[]])))
    monkeypatch.setitem(sys.modules, "pylate", SimpleNamespace(
        models=SimpleNamespace(ColBERT=model_factory),
        indexes=SimpleNamespace(PLAID=index_factory),
        retrieve=SimpleNamespace(ColBERT=retriever_factory),
    ))
    adapter = module.PylateColbertAdapter(module.SidecarConfig(
        metadata_path=tmp_path / "documents.jsonl", index_folder=tmp_path / "index",
    ))
    adapter.upsert([
        module.DocumentRecord("retained", "Retained"),
        module.DocumentRecord("updated", "Old text"),
    ])
    adapter.upsert([
        module.DocumentRecord("updated", "New text"),
        module.DocumentRecord("added", "Added"),
    ], rebuild=True)

    assert model_factory.call_count == 1
    assert [call.kwargs["override"] for call in index_factory.call_args_list] == [False, True]
    adapter.index.add_documents.assert_called_once_with(
        documents_ids=["retained", "updated", "added"],
        documents_embeddings=[["Retained"], ["New text"], ["Added"]],
    )
    assert adapter.count() == 3
    assert adapter.get("updated").text == "New text"
    assert retriever_factory.call_args.kwargs["index"] is adapter.index
    adapter.search("Retained")
    assert index_factory.call_count == 2


def test_initial_override_rebuilds_saved_records_only_once(tmp_path, monkeypatch):
    path = tmp_path / "documents.jsonl"
    module.JsonlDocumentStore(path).upsert([module.DocumentRecord("old", "Retained")])
    model = Mock(tokenizer=SimpleNamespace(pad_token="pad"))
    model.encode.side_effect = lambda texts, **kwargs: [[text] for text in texts]
    index = Mock()
    index_factory = Mock(return_value=index)
    monkeypatch.setitem(sys.modules, "pylate", SimpleNamespace(
        models=SimpleNamespace(ColBERT=Mock(return_value=model)),
        indexes=SimpleNamespace(PLAID=index_factory),
        retrieve=SimpleNamespace(ColBERT=Mock(return_value=Mock(retrieve=Mock(return_value=[[]])))),
    ))
    adapter = module.PylateColbertAdapter(module.SidecarConfig(
        metadata_path=path, index_folder=tmp_path / "index", override_index=True,
    ))
    adapter.search("Retained")
    index.add_documents.assert_called_once_with(
        documents_ids=["old"], documents_embeddings=[["Retained"]],
    )
    adapter.search("Retained")
    adapter.upsert([module.DocumentRecord("new", "New")])
    assert index_factory.call_count == 1
    assert adapter.count() == 2


@pytest.mark.parametrize("override_index", [False, True])
def test_failed_rebuild_refuses_requests_until_explicit_success(tmp_path, monkeypatch, override_index):
    model = Mock(tokenizer=SimpleNamespace(pad_token="pad"))
    model.encode.side_effect = lambda texts, **kwargs: [[text] for text in texts]
    original_index, failed_index, recovered_index = Mock(), Mock(), Mock()
    failed_index.add_documents.side_effect = OSError("index write failed")
    index_factory = Mock(side_effect=[original_index, failed_index, recovered_index])
    monkeypatch.setitem(sys.modules, "pylate", SimpleNamespace(
        models=SimpleNamespace(ColBERT=Mock(return_value=model)),
        indexes=SimpleNamespace(PLAID=index_factory),
        retrieve=SimpleNamespace(ColBERT=Mock(return_value=Mock(retrieve=Mock(return_value=[[]])))),
    ))
    adapter = module.PylateColbertAdapter(module.SidecarConfig(
        metadata_path=tmp_path / "documents.jsonl", index_folder=tmp_path / "index",
        override_index=override_index,
    ))
    adapter.upsert([module.DocumentRecord("old", "Retained")])
    with pytest.raises(OSError, match="index write failed"):
        adapter.upsert([module.DocumentRecord("new", "Uncommitted")], rebuild=True)

    assert adapter.ready() is False
    assert adapter.get("new") is None
    with pytest.raises(RuntimeError, match="explicit rebuild"):
        adapter.search("Retained")
    with pytest.raises(RuntimeError, match="explicit rebuild"):
        adapter.upsert([module.DocumentRecord("another", "Also uncommitted")])
    assert index_factory.call_count == 2

    adapter.upsert([], rebuild=True)
    recovered_index.add_documents.assert_called_once_with(
        documents_ids=["old"], documents_embeddings=[["Retained"]],
    )
    assert adapter.ready() is True
    assert adapter.search("Retained") == []
    assert index_factory.call_count == 3


@pytest.fixture
def fake_pylate(monkeypatch):
    """Exercise sidecar storage orchestration; no PyLate or model execution."""
    model = Mock(tokenizer=SimpleNamespace(pad_token="pad"))
    model.encode.side_effect = lambda texts, **kwargs: [[text] for text in texts]
    def create_index(**kwargs):
        (Path(kwargs["index_folder"]) / kwargs["index_name"]).mkdir(parents=True, exist_ok=True)
        return Mock()

    indexes = Mock(side_effect=create_index)
    retrievers = Mock(side_effect=lambda **kwargs: Mock(retrieve=Mock(return_value=[[]])))
    models = Mock(return_value=model)
    monkeypatch.setitem(sys.modules, "pylate", SimpleNamespace(
        models=SimpleNamespace(ColBERT=models),
        indexes=SimpleNamespace(PLAID=indexes),
        retrieve=SimpleNamespace(ColBERT=retrievers),
    ))
    return SimpleNamespace(model=model, models=models, indexes=indexes, retrievers=retrievers)


def durable_config(tmp_path, **overrides):
    return module.SidecarConfig(**({
        "metadata_path": tmp_path / "documents.jsonl",
        "index_folder": tmp_path / "index",
        "model_revision": "a" * 40,
    } | overrides))


@pytest.mark.parametrize("failure", ["index", "metadata", "state", "marker_clear"])
def test_failed_transaction_survives_reopen_and_rebuilds_committed_records(
    tmp_path, monkeypatch, fake_pylate, failure,
):
    config = durable_config(tmp_path)
    adapter = module.PylateColbertAdapter(config)
    adapter.upsert([module.DocumentRecord("old", "Committed")])
    with monkeypatch.context() as fault:
        if failure == "index":
            fault.setattr(adapter.index, "add_documents", Mock(side_effect=OSError("interrupted")))
        elif failure == "metadata":
            fault.setattr(adapter.store, "upsert", Mock(side_effect=OSError("interrupted")))
        elif failure == "state":
            original_replace = module.os.replace

            def fail_state(source, destination):
                if Path(destination) == adapter._state_path:
                    raise OSError("interrupted")
                return original_replace(source, destination)

            fault.setattr(module.os, "replace", fail_state)
        else:
            original_unlink = Path.unlink

            def fail_marker(path, *args, **kwargs):
                if path == adapter._dirty_path:
                    raise OSError("interrupted")
                return original_unlink(path, *args, **kwargs)

            fault.setattr(Path, "unlink", fail_marker)
        with pytest.raises(OSError, match="interrupted"):
            adapter.upsert([module.DocumentRecord("new", "Pending")])
    assert adapter.ready() is False
    adapter.close()

    reopened = module.PylateColbertAdapter(config)
    with pytest.raises(RuntimeError, match="explicit rebuild"):
        reopened.search("Committed")
    with pytest.raises(RuntimeError, match="explicit rebuild"):
        reopened.upsert([module.DocumentRecord("later", "Not committed")])
    assert reopened.get("later") is None
    # Metadata committed before a later state-write failure is the recovery set.
    expected_ids = ["old", "new"] if failure in {"state", "marker_clear"} else ["old"]
    reopened.upsert([], rebuild=True)
    assert [record.id for record in reopened.store.all()] == expected_ids
    assert reopened.index.add_documents.call_args.kwargs["documents_ids"] == expected_ids
    assert reopened.search("Committed") == []
    reopened.close()


def test_dirty_marker_failure_prevents_index_mutation(tmp_path, monkeypatch, fake_pylate):
    adapter = module.PylateColbertAdapter(durable_config(tmp_path))
    adapter.upsert([module.DocumentRecord("old", "Committed")])
    calls = adapter.index.add_documents.call_count
    with monkeypatch.context() as fault:
        fault.setattr(module.os, "fsync", Mock(side_effect=OSError("marker not durable")))
        with pytest.raises(OSError, match="marker not durable"):
            adapter.upsert([module.DocumentRecord("new", "Pending")])
    assert adapter.index.add_documents.call_count == calls
    assert adapter.get("new") is None
    assert adapter.ready() is False
    adapter.close()


def test_clean_reopen_binds_checkpoint_storage_and_metadata(tmp_path, fake_pylate):
    config = durable_config(tmp_path)
    adapter = module.PylateColbertAdapter(config)
    adapter.upsert([module.DocumentRecord("old", "Committed")])
    adapter.close()
    reopened = module.PylateColbertAdapter(config)
    reopened.search("Committed")
    assert fake_pylate.models.call_args.kwargs["revision"] == "a" * 40
    assert fake_pylate.indexes.call_args.kwargs["override"] is False
    reopened.close()


@pytest.mark.parametrize("change", [
    "revision", "model", "index", "missing_index", "metadata", "missing_state", "broken_state", "unpinned",
])
def test_unverifiable_storage_requires_explicit_rebuild(tmp_path, fake_pylate, change):
    config = durable_config(tmp_path, **({"model_revision": None} if change == "unpinned" else {}))
    adapter = module.PylateColbertAdapter(config)
    adapter.upsert([module.DocumentRecord("old", "Committed")])
    state_path = adapter._state_path
    adapter.close()
    if change == "revision":
        config = durable_config(tmp_path, model_revision="b" * 40)
    elif change == "model":
        config = durable_config(tmp_path, model_id="Other/retriever")
    elif change == "index":
        config = durable_config(tmp_path, index_name="different")
    elif change == "missing_index":
        shutil.rmtree(config.index_folder / config.index_name)
    elif change == "metadata":
        config.metadata_path.write_text('{"id":"changed","text":"Outside owner"}\n')
    elif change == "missing_state":
        state_path.unlink()
    elif change == "broken_state":
        state_path.write_text("{")
    reopened = module.PylateColbertAdapter(config)
    with pytest.raises(RuntimeError, match="explicit rebuild"):
        reopened.search("Committed")
    reopened.upsert([], rebuild=True)
    assert reopened.ready() is True
    reopened.close()


@pytest.mark.parametrize("overlap", ["metadata", "index"])
def test_only_one_adapter_owns_each_storage_component(tmp_path, overlap):
    config = durable_config(tmp_path)
    adapter = module.PylateColbertAdapter(config)
    competing = durable_config(tmp_path, **(
        {"index_folder": tmp_path / "other-index"} if overlap == "metadata"
        else {"metadata_path": tmp_path / "other.jsonl"}
    ))
    with pytest.raises(RuntimeError, match="owned"):
        module.PylateColbertAdapter(competing)
    adapter.close()
    replacement = module.PylateColbertAdapter(competing)
    replacement.close()
    with pytest.raises(RuntimeError, match="closed"):
        adapter.upsert([])


def test_storage_lock_released_after_owner_process_exits(tmp_path):
    script = """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import lfm2_colbert_sidecar as sidecar
adapter = sidecar.PylateColbertAdapter(sidecar.SidecarConfig(
    metadata_path=Path(sys.argv[2]), index_folder=Path(sys.argv[3])))
print('owned', flush=True)
sys.stdin.read()
"""
    config = durable_config(tmp_path)
    child = subprocess.Popen([
        sys.executable, "-c", script, str(SCRIPT_PATH.parent),
        str(config.metadata_path), str(config.index_folder),
    ], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        assert child.stdout.readline().strip() == "owned"
        with pytest.raises(RuntimeError, match="owned"):
            module.PylateColbertAdapter(config)
    finally:
        child.kill()
        child.communicate(timeout=10)
    adapter = module.PylateColbertAdapter(config)
    adapter.close()


def test_process_exit_during_index_update_leaves_recoverable_dirty_state(tmp_path, fake_pylate):
    script = """
import os, sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
sys.path.insert(0, sys.argv[1])
import lfm2_colbert_sidecar as sidecar
model = Mock(tokenizer=SimpleNamespace(pad_token='pad'))
model.encode.side_effect = lambda texts, **kw: [[text] for text in texts]
sys.modules['pylate'] = SimpleNamespace(
    models=SimpleNamespace(ColBERT=Mock(return_value=model)),
    indexes=SimpleNamespace(PLAID=Mock(return_value=Mock())),
    retrieve=SimpleNamespace(ColBERT=Mock(return_value=Mock())))
adapter = sidecar.PylateColbertAdapter(sidecar.SidecarConfig(
    metadata_path=Path(sys.argv[2]), index_folder=Path(sys.argv[3]), model_revision='a' * 40))
adapter.upsert([sidecar.DocumentRecord('old', 'Committed')])
adapter.index.add_documents.side_effect = lambda **kw: os._exit(23)
adapter.upsert([sidecar.DocumentRecord('new', 'Interrupted')])
"""
    config = durable_config(tmp_path)
    result = subprocess.run([
        sys.executable, "-c", script, str(SCRIPT_PATH.parent),
        str(config.metadata_path), str(config.index_folder),
    ], capture_output=True, text=True, timeout=10)
    assert result.returncode == 23, result.stderr
    reopened = module.PylateColbertAdapter(config)
    with pytest.raises(RuntimeError, match="explicit rebuild"):
        reopened.search("Committed")
    assert reopened.get("new") is None
    reopened.upsert([], rebuild=True)
    assert reopened.count() == 1
    reopened.close()


def test_delete_rebuilds_retained_records_then_empty_store(tmp_path, fake_pylate):
    config = durable_config(tmp_path)
    adapter = module.PylateColbertAdapter(config)
    adapter.upsert([module.DocumentRecord("old", "Old"), module.DocumentRecord("keep", "Keep")])
    assert adapter.delete(["old", "unknown"]) == 1
    assert adapter.get("old") is None
    adapter.index.add_documents.assert_called_once_with(
        documents_ids=["keep"], documents_embeddings=[["Keep"]],
    )
    assert adapter.delete(["keep"]) == 0
    adapter.index.add_documents.assert_not_called()
    assert config.metadata_path.read_text() == ""
    adapter.close()
    reopened = module.PylateColbertAdapter(config)
    assert reopened.count() == 0
    assert reopened.search("Empty") == []
    reopened.close()


def test_failed_delete_preserves_committed_metadata_for_recovery(tmp_path, monkeypatch, fake_pylate):
    config = durable_config(tmp_path)
    adapter = module.PylateColbertAdapter(config)
    adapter.upsert([module.DocumentRecord("old", "Old"), module.DocumentRecord("keep", "Keep")])
    with monkeypatch.context() as fault:
        fault.setattr(adapter.store, "replace", Mock(side_effect=OSError("metadata failed")))
        with pytest.raises(OSError, match="metadata failed"):
            adapter.delete(["old"])
    adapter.close()
    reopened = module.PylateColbertAdapter(config)
    assert reopened.count() == 2
    with pytest.raises(RuntimeError, match="explicit rebuild"):
        reopened.delete(["old"])
    reopened.upsert([], rebuild=True)
    assert reopened.count() == 2
    reopened.close()


def test_orphan_index_result_invalidates_storage(tmp_path, fake_pylate):
    config = durable_config(tmp_path)
    adapter = module.PylateColbertAdapter(config)
    adapter.upsert([module.DocumentRecord("old", "Old")])
    adapter.retriever.retrieve.return_value = [[{"id": "orphan", "score": 1.0}]]
    with pytest.raises(RuntimeError, match="explicit rebuild"):
        adapter.search("Old")
    assert adapter.ready() is False
    adapter.close()
    reopened = module.PylateColbertAdapter(config)
    with pytest.raises(RuntimeError, match="explicit rebuild"):
        reopened.search("Old")
    reopened.close()


def test_http_delete_is_idempotent_and_recovery_requirement_is_503():
    adapter = FakeAdapter(module)
    adapter.upsert([module.DocumentRecord("old", "Old")])
    client = TestClient(module.create_app(adapter))
    assert client.post("/documents/delete", json={"document_ids": ["old"]}).json() == {"indexed_count": 0}
    assert client.post("/documents/delete", json={"document_ids": ["old"]}).status_code == 200
    adapter.search = Mock(side_effect=module.SidecarUnavailable("explicit rebuild required"))
    assert client.post("/search", json={"query": "Old"}).status_code == 503


def test_existing_id_update_replaces_native_index_without_duplicate_add(tmp_path, fake_pylate):
    adapter = module.PylateColbertAdapter(durable_config(tmp_path))
    adapter.upsert([module.DocumentRecord("old", "Original"), module.DocumentRecord("keep", "Keep")])
    adapter.upsert([module.DocumentRecord("old", "Changed")])
    assert fake_pylate.indexes.call_args.kwargs["override"] is True
    adapter.index.add_documents.assert_called_once_with(
        documents_ids=["old", "keep"], documents_embeddings=[["Changed"], ["Keep"]],
    )
    assert adapter.get("old").text == "Changed"
    adapter.close()


@pytest.mark.parametrize("location", ["native_index", "state", "dirty", "folder_lock"])
def test_metadata_cannot_be_deleted_by_rebuild_or_overwrite_control_files(tmp_path, location):
    paths = {
        "native_index": tmp_path / "index" / "mem0_memories" / "documents.jsonl",
        "state": tmp_path / "index" / ".sidecar-state.json",
        "dirty": tmp_path / "index" / ".sidecar-dirty",
        "folder_lock": tmp_path / "index" / ".sidecar.lock",
    }
    with pytest.raises(ValueError, match="metadata_path"):
        module.PylateColbertAdapter(durable_config(tmp_path, metadata_path=paths[location]))


def test_directory_alias_cannot_create_second_storage_owner(tmp_path):
    config = durable_config(tmp_path)
    first = module.PylateColbertAdapter(config)
    alias = tmp_path / "alias"
    try:
        alias.symlink_to(config.index_folder, target_is_directory=True)
    except OSError as exc:
        first.close()
        pytest.skip(f"Directory symlink unavailable: {exc}")
    with pytest.raises(RuntimeError, match="owned"):
        module.PylateColbertAdapter(durable_config(
            tmp_path, index_folder=alias, metadata_path=tmp_path / "another.jsonl",
        ))
    first.close()


def test_failed_marker_directory_flush_stays_dirty_after_restart(tmp_path, monkeypatch, fake_pylate):
    config = durable_config(tmp_path)
    adapter = module.PylateColbertAdapter(config)
    adapter.upsert([module.DocumentRecord("old", "Old")])
    sync = module._sync_directory

    def fail_after_unlink(path):
        if path == adapter._dirty_path.parent and not adapter._dirty_path.exists():
            raise OSError("marker directory flush failed")
        sync(path)

    with monkeypatch.context() as fault:
        fault.setattr(module, "_sync_directory", fail_after_unlink)
        with pytest.raises(OSError, match="marker directory flush failed"):
            adapter.upsert([module.DocumentRecord("new", "Committed")])
    adapter.close()
    reopened = module.PylateColbertAdapter(config)
    with pytest.raises(RuntimeError, match="explicit rebuild"):
        reopened.search("Committed")
    reopened.upsert([], rebuild=True)
    assert reopened.count() == 2
    reopened.close()
