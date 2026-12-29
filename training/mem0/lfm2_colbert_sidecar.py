"""HTTP sidecar for mem0 retrieval with LFM2-ColBERT-350M.

The sidecar owns the PyLate ColBERT model and PLAID index. mem0 should keep
memory records and metadata in its normal store, then call this service to
upsert searchable memory text and run MaxSim late-interaction searches.
"""

import argparse
from contextlib import asynccontextmanager
import hashlib
import json
import os
import re
import tempfile
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from threading import RLock
from typing import Any, Protocol

from lfm2_colbert_config import COLBERT_MODEL_ID


DEFAULT_INDEX_FOLDER = Path("training/mem0/lfm2-colbert-index")
DEFAULT_INDEX_NAME = "mem0_memories"
DEFAULT_METADATA_PATH = Path("training/mem0/lfm2-colbert-documents.jsonl")


@dataclass(frozen=True)
class SidecarConfig:
    model_id: str = COLBERT_MODEL_ID
    model_revision: str | None = None
    index_folder: Path = DEFAULT_INDEX_FOLDER
    index_name: str = DEFAULT_INDEX_NAME
    metadata_path: Path = DEFAULT_METADATA_PATH
    batch_size: int = 32
    host: str = "127.0.0.1"
    port: int = 8766
    override_index: bool = False
    lazy_load: bool = True


@dataclass(frozen=True)
class DocumentRecord:
    id: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SearchResult:
    id: str
    score: float
    text: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class ColbertAdapter(Protocol):
    config: SidecarConfig

    def upsert(self, documents: list[DocumentRecord], rebuild: bool = False) -> int:
        ...

    def search(self, query: str, k: int = 10, subset: list[str] | None = None) -> list[SearchResult]:
        ...

    def delete(self, document_ids: list[str]) -> int:
        ...

    def get(self, document_id: str) -> DocumentRecord | None:
        ...

    def count(self) -> int:
        ...

    def ready(self) -> bool:
        ...


class SidecarUnavailable(RuntimeError):
    """Storage cannot be served until the owner explicitly repairs its state."""


def _sync_directory(path: Path) -> None:
    # Windows does not expose directory fsync through Python. The dirty marker
    # still covers process interruption; opaque PLAID power-loss durability is unqualified.
    if os.name != "nt":
        descriptor = os.open(path, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent,
            prefix=f".{path.name}.", suffix=".tmp", delete=False,
        ) as stream:
            temporary_path = Path(stream.name)
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_path, path)
        _sync_directory(path.parent)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def _claim_storage(path: Path):
    """Hold a local advisory lock until its descriptor closes; never unlink it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = path.open("a+b")
    try:
        if os.name == "nt":
            import msvcrt

            if stream.tell() == 0:
                stream.write(b"\0")
                stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        stream.close()
        raise SidecarUnavailable(f"Storage is already owned or cannot be locked: {path}") from exc
    return stream


class JsonlDocumentStore:
    """Single-writer metadata with atomic replacement, not a PLAID transaction."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._records: dict[str, DocumentRecord] = {}
        self._load()

    def _load(self) -> None:
        self._records = {}
        if not self.path.exists():
            return
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            raw = json.loads(line)
            self._records[str(raw["id"])] = DocumentRecord(
                id=str(raw["id"]),
                text=str(raw["text"]),
                metadata=dict(raw.get("metadata") or {}),
            )

    def upsert(self, documents: list[DocumentRecord]) -> None:
        records = self._records | {document.id: document for document in documents}
        self.replace(list(records.values()))

    def replace(self, documents: list[DocumentRecord]) -> None:
        records = {document.id: document for document in documents}
        lines = [json.dumps(asdict(record), sort_keys=True) for record in records.values()]
        try:
            _atomic_write(self.path, "\n".join(lines) + ("\n" if lines else ""))
        except OSError:
            # Replacement may have completed before directory fsync failed.
            # Recover from the actual committed metadata on this process too.
            self._load()
            raise
        self._records = records

    def all(self) -> list[DocumentRecord]:
        return list(self._records.values())

    def get(self, document_id: str) -> DocumentRecord | None:
        return self._records.get(document_id)

    def count(self) -> int:
        return len(self._records)


class PylateColbertAdapter:
    """One owner per metadata file and index folder, with explicit crash recovery.

    Locks require a local filesystem and cooperating owners. Native index-byte
    integrity, engine flush guarantees and network filesystems are not qualified.
    """

    def __init__(self, config: SidecarConfig) -> None:
        if config.model_revision is not None and not re.fullmatch(r"[0-9a-f]{40}", config.model_revision):
            raise ValueError("model_revision must be an exact 40-character checkpoint commit")
        if not config.index_name or config.index_name in {
            ".", "..", ".sidecar-state.json", ".sidecar-dirty", ".sidecar.lock",
        } or any(
            separator in config.index_name for separator in ("/", "\\")
        ):
            raise ValueError("index_name must be one directory name")
        self.config = replace(config, metadata_path=config.metadata_path.resolve(),
                              index_folder=config.index_folder.resolve())
        self._lock = RLock()
        self._owner_pid = os.getpid()
        self._closed = False
        self._leases = []
        self.model = None
        self.index = None
        self.retriever = None
        self._requires_rebuild = False
        self._state_path = self.config.index_folder / ".sidecar-state.json"
        self._dirty_path = self.config.index_folder / ".sidecar-dirty"
        if self.config.metadata_path in {
            self.config.index_folder, self._state_path, self._dirty_path,
            self.config.index_folder / ".sidecar.lock",
        } or self.config.metadata_path.is_relative_to(self.config.index_folder / config.index_name):
            raise ValueError("metadata_path must be outside the native index and sidecar control files")
        try:
            # ponytail: one owner for the entire index folder; use distinct folders
            # for concurrent services instead of coordinating multiple native indexes.
            paths = [self.config.index_folder / ".sidecar.lock",
                     self.config.metadata_path.with_name(f".{self.config.metadata_path.name}.lock")]
            for path in sorted(set(paths)):
                self._leases.append(_claim_storage(path))
            if self.config.metadata_path.exists() and self.config.metadata_path.stat().st_nlink != 1:
                raise ValueError("Hard-linked metadata is unsupported; use a dedicated local file")
            if (self.config.index_folder / config.index_name).is_symlink():
                raise ValueError("Symlinked native index directories are unsupported")
            self.store = JsonlDocumentStore(self.config.metadata_path)
            if self._dirty_path.exists():
                self._requires_rebuild = True
            elif self._state_path.exists():
                try:
                    self._requires_rebuild = (
                        self.config.model_revision is None
                        or json.loads(self._state_path.read_text(encoding="utf-8")) != self._storage_state()
                        or not (self.config.index_folder / config.index_name).is_dir()
                    )
                except (ValueError, OSError):
                    self._requires_rebuild = True
            elif self.config.metadata_path.exists() or (self.config.index_folder / config.index_name).exists():
                # --override-index can explicitly rebuild a legacy store once,
                # but never silently repair a persisted interrupted transaction.
                self._requires_rebuild = not config.override_index
            if not config.lazy_load:
                self._load_pylate(override=config.override_index and not self._requires_rebuild)
        except BaseException:
            self.close()
            raise

    def _assert_open(self) -> None:
        if self._closed or os.getpid() != self._owner_pid:
            raise SidecarUnavailable("Adapter is closed or belongs to another process")

    def close(self) -> None:
        with self._lock:
            self._closed = True
            self.index = self.retriever = self.model = None
            for stream in self._leases:
                stream.close()
            self._leases.clear()

    def _storage_state(self) -> dict[str, Any]:
        metadata = self.config.metadata_path
        return {
            "schema_version": 1, "model_id": self.config.model_id,
            "model_revision": self.config.model_revision,
            "index_folder": str(self.config.index_folder), "index_name": self.config.index_name,
            "metadata_path": str(metadata),
            "metadata_sha256": hashlib.sha256(metadata.read_bytes() if metadata.exists() else b"").hexdigest(),
        }

    def _begin_update(self) -> None:
        self._requires_rebuild = True
        with self._dirty_path.open("wb") as stream:
            stream.write(b"Explicit rebuild required after interruption.\n")
            stream.flush()
            os.fsync(stream.fileno())
        _sync_directory(self._dirty_path.parent)

    def _finish_update(self) -> None:
        _atomic_write(self._state_path, json.dumps(self._storage_state(), sort_keys=True) + "\n")
        self._dirty_path.unlink()
        try:
            _sync_directory(self._dirty_path.parent)
        except OSError:
            # Restore the marker before reporting an unsuccessful final flush.
            self._begin_update()
            raise
        self._requires_rebuild = False

    def _load_pylate(
        self, override: bool, rebuild_documents: list[DocumentRecord] | None = None,
    ) -> None:
        self._assert_open()
        if self._requires_rebuild and not override:
            raise SidecarUnavailable("Index state is unverified; an explicit rebuild is required")
        if self.ready() and not override:
            return
        from pylate import indexes, models, retrieve

        if self.model is None:
            kwargs = {"revision": self.config.model_revision} if self.config.model_revision else {}
            self.model = models.ColBERT(model_name_or_path=self.config.model_id, **kwargs)
            if getattr(self.model.tokenizer, "pad_token", None) is None:
                self.model.tokenizer.pad_token = self.model.tokenizer.eos_token
        documents = (self.store.all() if rebuild_documents is None else rebuild_documents) if override else []
        embeddings = self._encode_documents(documents) if documents else None
        # Encoding can fail without resetting the index. Mark the transaction
        # durably before calling any potentially mutating native index operation.
        self._begin_update()
        self.index = None
        self.retriever = None
        index = indexes.PLAID(
            index_folder=str(self.config.index_folder),
            index_name=self.config.index_name,
            override=override,
        )
        if documents:
            index.add_documents(
                documents_ids=[document.id for document in documents],
                documents_embeddings=embeddings,
            )
        retriever = retrieve.ColBERT(index=index)
        self.index = index
        self.retriever = retriever
        if override:
            self.store.replace(documents)
        self._finish_update()

    def _encode_documents(self, documents: list[DocumentRecord]):
        return self.model.encode(
            [document.text for document in documents],
            batch_size=self.config.batch_size,
            is_query=False,
            show_progress_bar=False,
        )

    def upsert(self, documents: list[DocumentRecord], rebuild: bool = False) -> int:
        with self._lock:
            self._assert_open()
            clean_documents = [validate_document(document) for document in documents]
            clean_documents = list({document.id: document for document in clean_documents}.values())
            if self._requires_rebuild and not rebuild:
                raise SidecarUnavailable("Index state is unverified; an explicit rebuild is required")
            rebuild = rebuild or (
                self.config.override_index and not self.ready() and not self._requires_rebuild
            ) or any(self.store.get(document.id) is not None for document in clean_documents)
            if rebuild:
                merged = {document.id: document for document in self.store.all()}
                merged.update({document.id: document for document in clean_documents})
                self._load_pylate(override=True, rebuild_documents=list(merged.values()))
            else:
                self._load_pylate(override=False)
                if clean_documents:
                    embeddings = self._encode_documents(clean_documents)
                    self._begin_update()
                    self.index.add_documents(
                        documents_ids=[document.id for document in clean_documents],
                        documents_embeddings=embeddings,
                    )
                    self.store.upsert(clean_documents)
                    self._finish_update()
            return self.store.count()

    def delete(self, document_ids: list[str]) -> int:
        with self._lock:
            self._assert_open()
            if self._requires_rebuild:
                raise SidecarUnavailable("Index state is unverified; an explicit rebuild is required")
            if any(not isinstance(value, str) or not value.strip() for value in document_ids):
                raise ValueError("document ids must be non-empty strings")
            removed = {value.strip() for value in document_ids}
            retained = [record for record in self.store.all() if record.id not in removed]
            if len(retained) != self.store.count():
                self._load_pylate(override=True, rebuild_documents=retained)
            return self.store.count()

    def search(self, query: str, k: int = 10, subset: list[str] | None = None) -> list[SearchResult]:
        with self._lock:
            self._assert_open()
            query_text = validate_query(query)
            self._load_pylate(override=(
                self.config.override_index and not self.ready() and not self._requires_rebuild
            ))
            if self.store.count() == 0:
                return []
            embeddings = self.model.encode(
                [query_text],
                batch_size=self.config.batch_size,
                is_query=True,
                show_progress_bar=False,
            )
            kwargs: dict[str, Any] = {"queries_embeddings": embeddings, "k": k}
            if subset:
                kwargs["subset"] = subset
            raw_results = self.retriever.retrieve(**kwargs)
            return [self._hydrate_result(item) for item in raw_results[0]]

    def _hydrate_result(self, item: dict[str, Any]) -> SearchResult:
        document_id = str(item["id"])
        record = self.store.get(document_id)
        if record is None:
            self._begin_update()
            raise SidecarUnavailable("Index and metadata differ; an explicit rebuild is required")
        return SearchResult(
            id=document_id,
            score=float(item["score"]),
            text=record.text,
            metadata=record.metadata,
        )

    def get(self, document_id: str) -> DocumentRecord | None:
        with self._lock:
            self._assert_open()
            return self.store.get(document_id)

    def count(self) -> int:
        with self._lock:
            self._assert_open()
            return self.store.count()

    def ready(self) -> bool:
        return (
            not self._closed and os.getpid() == self._owner_pid and not self._requires_rebuild
            and self.model is not None and self.index is not None and self.retriever is not None
        )


def validate_document(document: DocumentRecord) -> DocumentRecord:
    document_id = str(document.id).strip()
    text = str(document.text).strip()
    if not document_id:
        raise ValueError("document id is required")
    if not text:
        raise ValueError(f"document text is required for id={document_id}")
    return DocumentRecord(id=document_id, text=text, metadata=dict(document.metadata or {}))


def validate_query(query: str) -> str:
    query_text = str(query).strip()
    if not query_text:
        raise ValueError("query is required")
    return query_text


def create_app(adapter: ColbertAdapter):
    from fastapi import FastAPI, HTTPException
    from pydantic import BaseModel, Field

    class DocumentPayload(BaseModel):
        id: str
        text: str
        metadata: dict[str, Any] = Field(default_factory=dict)

    class UpsertRequest(BaseModel):
        documents: list[DocumentPayload]
        rebuild: bool = False

    class SearchRequest(BaseModel):
        query: str
        k: int = 10
        subset: list[str] | None = None

    class DeleteRequest(BaseModel):
        document_ids: list[str]

    @asynccontextmanager
    async def lifespan(app):
        try:
            yield
        finally:
            close = getattr(adapter, "close", None)
            if close is not None:
                close()

    app = FastAPI(title="LFM2-ColBERT mem0 Sidecar", version="1.0.0", lifespan=lifespan)

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "model_id": adapter.config.model_id,
            "model_revision": adapter.config.model_revision,
            "index_folder": str(adapter.config.index_folder),
            "index_name": adapter.config.index_name,
            "indexed_count": adapter.count(),
            "ready": adapter.ready(),
            "scoring": "maxsim",
        }

    @app.get("/mem0/config")
    def mem0_config() -> dict[str, Any]:
        return {
            "sidecar": {
                "provider": "lfm2-colbert-sidecar",
                "base_url": f"http://{adapter.config.host}:{adapter.config.port}",
                "model": adapter.config.model_id,
                "embedding_shape": "multi_vector_token_embeddings",
                "scoring": "maxsim",
            },
            "mem0_note": "Use this sidecar for retrieval upsert/search; do not configure it as a single-vector mem0 embedder.",
        }

    @app.post("/documents/upsert")
    def upsert(request: UpsertRequest) -> dict[str, Any]:
        try:
            indexed_count = adapter.upsert(
                [
                    DocumentRecord(
                        id=document.id,
                        text=document.text,
                        metadata=document.metadata,
                    )
                    for document in request.documents
                ],
                rebuild=request.rebuild,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except SidecarUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return {"indexed_count": indexed_count}

    @app.post("/documents/delete")
    def delete(request: DeleteRequest) -> dict[str, Any]:
        try:
            return {"indexed_count": adapter.delete(request.document_ids)}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except SidecarUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @app.post("/search")
    def search(request: SearchRequest) -> dict[str, Any]:
        try:
            results = adapter.search(query=request.query, k=request.k, subset=request.subset)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except SidecarUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return {"results": [asdict(result) for result in results]}

    @app.get("/documents/{document_id}")
    def get_document(document_id: str) -> dict[str, Any]:
        document = adapter.get(document_id)
        if document is None:
            raise HTTPException(status_code=404, detail="document not found")
        return asdict(document)

    return app


def parse_args() -> SidecarConfig:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-id", default=COLBERT_MODEL_ID)
    parser.add_argument("--model-revision", help="Exact checkpoint commit; required for verified storage reopen")
    parser.add_argument("--index-folder", type=Path, default=DEFAULT_INDEX_FOLDER)
    parser.add_argument("--index-name", default=DEFAULT_INDEX_NAME)
    parser.add_argument("--metadata-path", type=Path, default=DEFAULT_METADATA_PATH)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--override-index", action="store_true")
    parser.add_argument("--eager-load", action="store_true")
    args = parser.parse_args()
    return SidecarConfig(
        model_id=args.model_id,
        model_revision=args.model_revision,
        index_folder=args.index_folder,
        index_name=args.index_name,
        metadata_path=args.metadata_path,
        batch_size=args.batch_size,
        host=args.host,
        port=args.port,
        override_index=args.override_index,
        lazy_load=not args.eager_load,
    )


def main() -> None:
    import uvicorn

    config = parse_args()
    adapter = PylateColbertAdapter(config)
    try:
        uvicorn.run(create_app(adapter), host=config.host, port=config.port)
    finally:
        adapter.close()


if __name__ == "__main__":
    main()
