import os
import shutil
import hashlib
from typing import Optional, List
from sqlalchemy.orm import Session
from fastapi import UploadFile
from app.config import settings
from app.models import Document, DocumentChunk, DocumentStatus, User
from app.services.parsers import get_parser
from app.services.chunking_service import ChunkingService
from app.services.embeddings import get_embedding_provider
from app.services.vector_store import get_vector_store, VectorRecord

class StorageService:
    def __init__(self):
        self.chunker = ChunkingService()
        self.embedder = get_embedding_provider()
        self.vector_store = get_vector_store()

    def save_file(self, file_content: bytes, filename: str) -> tuple[str, str]:
        content_hash = hashlib.sha256(file_content).hexdigest()
        ext = os.path.splitext(filename)[1].lower()
        storage_filename = f"{content_hash}{ext}"
        target_path = os.path.join(settings.STORAGE_PATH, storage_filename)

        with open(target_path, "wb") as f:
            f.write(file_content)

        return target_path, content_hash

    def ingest_document(
        self,
        db: Session,
        document_id: str
    ) -> Document:
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            raise ValueError(f"Document {document_id} not found")

        doc.status = DocumentStatus.PROCESSING.value
        doc.error_message = None
        db.commit()

        try:
            # 1. Parse document
            parser = get_parser(doc.original_name)
            parsed_doc = parser.parse(doc.storage_key, doc.original_name)

            # 2. Chunk document
            chunks = self.chunker.chunk_document(parsed_doc)
            if not chunks:
                raise ValueError("No readable text chunks could be extracted from document.")

            # 3. Embed chunks in batch BEFORE deleting existing index entries
            #    so a transient embedding failure preserves the previous working index.
            #    Include cleaned filename + section title for contextual retrieval accuracy.
            import re as _re
            name_stem = _re.sub(r"[_\-\.]+", " ", os.path.splitext(doc.original_name)[0]).strip()
            texts = [
                f"{name_stem}\n{c.section_title}\n{c.text}"
                if c.section_title and c.section_title not in c.text
                else f"{name_stem}\n{c.text}"
                for c in chunks
            ]
            vectors = self.embedder.embed_batch(texts)

            vector_records: List[VectorRecord] = []
            db_chunk_models: List[DocumentChunk] = []

            for idx, c in enumerate(chunks):
                vec = vectors[idx]
                chunk_model = DocumentChunk(
                    id=c.chunk_id,
                    document_id=doc.id,
                    chunk_index=c.chunk_index,
                    text=c.text,
                    page_number=c.page_number,
                    section_title=c.section_title,
                    start_offset=c.start_offset,
                    end_offset=c.end_offset,
                    content_hash=c.content_hash,
                    embedding_model=self.embedder.model_name,
                    ingestion_version=c.ingestion_version,
                    vector_id=c.chunk_id
                )
                db_chunk_models.append(chunk_model)

                vector_records.append(VectorRecord(
                    id=c.chunk_id,
                    vector=vec,
                    document_id=doc.id,
                    workspace_id=doc.workspace_id,
                    collection_id=doc.collection_id,
                    chunk_index=c.chunk_index,
                    text=c.text,
                    metadata={
                        "filename": doc.original_name,
                        "page_number": c.page_number,
                        "section_title": c.section_title
                    }
                ))

            # 4. Atomically replace old chunks and vector records
            db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete()
            self.vector_store.delete_by_document(doc.id)

            db.add_all(db_chunk_models)
            self.vector_store.add_records(vector_records)

            doc.chunk_count = len(chunks)
            doc.status = DocumentStatus.INDEXED.value
            doc.error_message = None
            db.commit()
            db.refresh(doc)
            return doc

        except Exception as e:
            db.rollback()
            doc.status = DocumentStatus.NEEDS_ATTENTION.value
            doc.error_message = str(e)
            db.commit()
            return doc

    def delete_document(self, db: Session, document_id: str):
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            return

        doc.status = DocumentStatus.DELETING.value
        db.commit()

        # Delete vectors
        self.vector_store.delete_by_document(document_id)

        # Delete file if no other document references this storage key
        other_refs = db.query(Document).filter(
            Document.storage_key == doc.storage_key,
            Document.id != doc.id
        ).count()

        if other_refs == 0 and os.path.exists(doc.storage_key):
            try:
                os.remove(doc.storage_key)
            except OSError:
                pass

        db.delete(doc)
        db.commit()

_storage_service = None

def get_storage_service() -> StorageService:
    global _storage_service
    if _storage_service is None:
        _storage_service = StorageService()
    return _storage_service
