import os
import json
import math
import threading
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from app.config import settings

class VectorRecord(BaseModel):
    id: str
    vector: List[float]
    document_id: str
    workspace_id: str
    collection_id: Optional[str] = None
    chunk_index: int
    text: str
    metadata: Dict[str, Any] = {}

class QueryResult(BaseModel):
    chunk_id: str
    document_id: str
    workspace_id: str
    collection_id: Optional[str] = None
    chunk_index: int
    text: str
    score: float
    metadata: Dict[str, Any] = {}

class LocalVectorStore:
    """
    Thread-safe, durable vector store with scope filtering and cosine similarity.
    Persists data atomically to JSON on disk and works without external C++ compilers.
    """
    def __init__(self, persistence_file: Optional[str] = None):
        self.persistence_file = persistence_file or os.path.join(settings.VECTOR_STORE_PATH, "index.json")
        self._lock = threading.RLock()
        self._last_mtime: float = 0.0
        self.records: Dict[str, VectorRecord] = {}
        self._load()

    def _reload_if_changed(self):
        with self._lock:
            if os.path.exists(self.persistence_file):
                try:
                    mtime = os.path.getmtime(self.persistence_file)
                    if mtime > self._last_mtime:
                        self._load()
                except OSError:
                    pass

    def _load(self):
        with self._lock:
            if os.path.exists(self.persistence_file):
                try:
                    with open(self.persistence_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        loaded: Dict[str, VectorRecord] = {}
                        for item in data:
                            rec = VectorRecord(**item)
                            loaded[rec.id] = rec
                        self.records = loaded
                    self._last_mtime = os.path.getmtime(self.persistence_file)
                except Exception:
                    self.records = {}

    def _save(self):
        with self._lock:
            parent_dir = os.path.dirname(os.path.abspath(self.persistence_file))
            os.makedirs(parent_dir, exist_ok=True)
            tmp_path = f"{self.persistence_file}.tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump([rec.model_dump() for rec in self.records.values()], f, ensure_ascii=False)
            os.replace(tmp_path, self.persistence_file)
            try:
                self._last_mtime = os.path.getmtime(self.persistence_file)
            except OSError:
                pass

    def add_records(self, new_records: List[VectorRecord]):
        with self._lock:
            for r in new_records:
                self.records[r.id] = r
            self._save()

    def delete_by_document(self, document_id: str):
        with self._lock:
            keys_to_del = [k for k, v in self.records.items() if v.document_id == document_id]
            for k in keys_to_del:
                del self.records[k]
            if keys_to_del:
                self._save()

    def clear_collection(self, collection_id: str, workspace_id: Optional[str] = None):
        with self._lock:
            changed = False
            for rec in self.records.values():
                if rec.collection_id == collection_id and (workspace_id is None or rec.workspace_id == workspace_id):
                    rec.collection_id = None
                    changed = True
            if changed:
                self._save()

    def update_document_collection(self, document_id: str, collection_id: Optional[str]):
        with self._lock:
            changed = False
            for rec in self.records.values():
                if rec.document_id == document_id:
                    rec.collection_id = collection_id
                    changed = True
            if changed:
                self._save()

    def delete_by_workspace(self, workspace_id: str):
        with self._lock:
            keys_to_del = [k for k, v in self.records.items() if v.workspace_id == workspace_id]
            for k in keys_to_del:
                del self.records[k]
            if keys_to_del:
                self._save()

    @staticmethod
    def _cosine_similarity(v1: List[float], v2: List[float]) -> float:
        if len(v1) != len(v2) or not v1:
            return 0.0
        dot = sum(a * b for a, b in zip(v1, v2))
        norm1 = math.sqrt(sum(a * a for a in v1))
        norm2 = math.sqrt(sum(b * b for b in v2))
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return dot / (norm1 * norm2)

    def search(
        self,
        query_vector: List[float],
        workspace_id: str,
        collection_ids: Optional[List[str]] = None,
        top_k: int = 4,
        similarity_threshold: float = 0.18
    ) -> List[QueryResult]:
        self._reload_if_changed()
        scored_candidates: List[QueryResult] = []
        allowed_cols = set(collection_ids) if collection_ids else None

        with self._lock:
            for record in self.records.values():
                # Scope validation: NEVER expose cross-workspace records
                if record.workspace_id != workspace_id:
                    continue

                # Scope validation: filter by specific collections if provided
                if allowed_cols is not None:
                    if not record.collection_id or record.collection_id not in allowed_cols:
                        continue

                sim = self._cosine_similarity(query_vector, record.vector)
                if sim >= similarity_threshold:
                    scored_candidates.append(QueryResult(
                        chunk_id=record.id,
                        document_id=record.document_id,
                        workspace_id=record.workspace_id,
                        collection_id=record.collection_id,
                        chunk_index=record.chunk_index,
                        text=record.text,
                        score=round(sim, 4),
                        metadata=record.metadata
                    ))

        # Sort descending by score
        scored_candidates.sort(key=lambda x: x.score, reverse=True)
        return scored_candidates[:top_k]

    def count(self, workspace_id: Optional[str] = None, collection_ids: Optional[List[str]] = None) -> int:
        allowed_cols = set(collection_ids) if collection_ids else None
        with self._lock:
            total = 0
            for r in self.records.values():
                if workspace_id is not None and r.workspace_id != workspace_id:
                    continue
                if allowed_cols is not None and (not r.collection_id or r.collection_id not in allowed_cols):
                    continue
                total += 1
            return total

_vector_store_instance = None

def get_vector_store() -> LocalVectorStore:
    global _vector_store_instance
    if _vector_store_instance is None:
        _vector_store_instance = LocalVectorStore()
    return _vector_store_instance
