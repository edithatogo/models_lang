import importlib.util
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
