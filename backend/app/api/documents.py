import os
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user, get_user_workspace
from app.models import User, Document, DocumentChunk, Collection, DocumentStatus, AuditEvent
from app.schemas import (
    DocumentOut, DocumentDetail, ChunkOut, DocumentUploadResponse, DocumentUpdate, ClientDocumentIn
)
from app.services.storage_service import get_storage_service
from app.services.vector_store import get_vector_store

router = APIRouter(prefix="/api/v1/documents", tags=["Documents"])

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt", ".md", ".markdown"}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB

@router.post("", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    collection_id: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    safe_name = os.path.basename(file.filename or "").strip()
    if not safe_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is missing a valid filename."
        )

    ext = os.path.splitext(safe_name)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported format '{ext}'. Supported file types: PDF, DOCX, TXT, Markdown."
        )

    content = await file.read()
    if not content or len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty."
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds maximum allowed size of 50 MB."
        )

    workspace = get_user_workspace(current_user, db)
    clean_collection_id = collection_id.strip() if collection_id and collection_id.strip() else None
    if clean_collection_id:
        col = db.query(Collection).filter(
            Collection.id == clean_collection_id,
            Collection.workspace_id == workspace.id
        ).first()
        if not col:
            raise HTTPException(status_code=404, detail="Selected collection not found in this workspace.")

    storage = get_storage_service()
    target_path, content_hash = storage.save_file(content, safe_name)

    # Create document record
    doc = Document(
        workspace_id=workspace.id,
        collection_id=clean_collection_id,
        original_name=safe_name,
        storage_key=target_path,
        mime_type=file.content_type or "application/octet-stream",
        size_bytes=len(content),
        content_hash=content_hash,
        status=DocumentStatus.QUEUED.value,
        created_by=current_user.id
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # Ingest document immediately
    ingested_doc = storage.ingest_document(db, doc.id)

    db.add(AuditEvent(
        actor_id=current_user.id,
        action="document_uploaded",
        resource_type="document",
        resource_id=ingested_doc.id,
        metadata_json={"filename": ingested_doc.original_name, "status": ingested_doc.status}
    ))
    db.commit()

    sorted_chunks = sorted(ingested_doc.chunks, key=lambda c: c.chunk_index)
    chunks_out = [
        ChunkOut(
            id=c.id,
            document_id=c.document_id,
            chunk_index=c.chunk_index,
            text=c.text,
            page_number=c.page_number,
            section_title=c.section_title,
            start_offset=c.start_offset,
            end_offset=c.end_offset,
            content_hash=c.content_hash,
            embedding_model=c.embedding_model,
            ingestion_version=c.ingestion_version
        )
        for c in sorted_chunks
    ]

    return DocumentUploadResponse(
        document_id=ingested_doc.id,
        original_name=ingested_doc.original_name,
        status=ingested_doc.status,
        message="Document uploaded and indexed successfully" if ingested_doc.status == DocumentStatus.INDEXED.value else f"Ingestion alert: {ingested_doc.error_message}",
        error_message=ingested_doc.error_message,
        content_hash=ingested_doc.content_hash,
        size_bytes=ingested_doc.size_bytes,
        mime_type=ingested_doc.mime_type,
        collection_id=ingested_doc.collection_id,
        collection_name=ingested_doc.collection.name if ingested_doc.collection else None,
        chunks=chunks_out
    )

@router.post("/sync")
def sync_documents(
    client_docs: List[ClientDocumentIn],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    workspace = get_user_workspace(current_user, db)
    storage = get_storage_service()
    restored = storage.sync_client_documents(
        db=db,
        workspace_id=workspace.id,
        user_id=current_user.id,
        client_docs=[d.model_dump() for d in client_docs]
    )
    return {"restored_count": len(restored), "restored_ids": restored}

@router.get("", response_model=List[DocumentOut])
def list_documents(
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    collection_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    workspace = get_user_workspace(current_user, db)
    query = db.query(Document).filter(Document.workspace_id == workspace.id)

    if search:
        query = query.filter(Document.original_name.ilike(f"%{search}%"))
    if status_filter:
        query = query.filter(Document.status == status_filter)
    if collection_id:
        query = query.filter(Document.collection_id == collection_id)

    docs = query.order_by(Document.created_at.desc()).all()
    results = []
    for d in docs:
        col_name = d.collection.name if d.collection else None
        results.append(DocumentOut(
            id=d.id,
            workspace_id=d.workspace_id,
            collection_id=d.collection_id,
            collection_name=col_name,
            original_name=d.original_name,
            mime_type=d.mime_type,
            size_bytes=d.size_bytes,
            content_hash=d.content_hash,
            status=d.status,
            error_message=d.error_message,
            parser_version=d.parser_version,
            chunk_count=d.chunk_count,
            created_at=d.created_at,
            updated_at=d.updated_at
        ))
    return results

@router.get("/{id}", response_model=DocumentDetail)
def get_document(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    workspace = get_user_workspace(current_user, db)
    doc = db.query(Document).filter(Document.id == id, Document.workspace_id == workspace.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    col_name = doc.collection.name if doc.collection else None
    sorted_chunks = sorted(doc.chunks, key=lambda c: c.chunk_index)
    chunks_out = [
        ChunkOut(
            id=c.id,
            document_id=c.document_id,
            chunk_index=c.chunk_index,
            text=c.text,
            page_number=c.page_number,
            section_title=c.section_title,
            start_offset=c.start_offset,
            end_offset=c.end_offset,
            content_hash=c.content_hash,
            embedding_model=c.embedding_model,
            ingestion_version=c.ingestion_version
        )
        for c in sorted_chunks
    ]

    return DocumentDetail(
        id=doc.id,
        workspace_id=doc.workspace_id,
        collection_id=doc.collection_id,
        collection_name=col_name,
        original_name=doc.original_name,
        mime_type=doc.mime_type,
        size_bytes=doc.size_bytes,
        content_hash=doc.content_hash,
        status=doc.status,
        error_message=doc.error_message,
        parser_version=doc.parser_version,
        chunk_count=doc.chunk_count,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
        chunks=chunks_out
    )

@router.patch("/{id}", response_model=DocumentOut)
def update_document(
    id: str,
    req: DocumentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    workspace = get_user_workspace(current_user, db)
    doc = db.query(Document).filter(Document.id == id, Document.workspace_id == workspace.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    new_col_id = req.collection_id.strip() if req.collection_id and req.collection_id.strip() else None
    if new_col_id:
        col = db.query(Collection).filter(Collection.id == new_col_id, Collection.workspace_id == workspace.id).first()
        if not col:
            raise HTTPException(status_code=404, detail="Collection not found in this workspace")

    doc.collection_id = new_col_id
    db.commit()
    db.refresh(doc)
    get_vector_store().update_document_collection(doc.id, new_col_id)

    return DocumentOut(
        id=doc.id,
        workspace_id=doc.workspace_id,
        collection_id=doc.collection_id,
        collection_name=doc.collection.name if doc.collection else None,
        original_name=doc.original_name,
        mime_type=doc.mime_type,
        size_bytes=doc.size_bytes,
        content_hash=doc.content_hash,
        status=doc.status,
        error_message=doc.error_message,
        parser_version=doc.parser_version,
        chunk_count=doc.chunk_count,
        created_at=doc.created_at,
        updated_at=doc.updated_at
    )

@router.post("/{id}/reindex", response_model=DocumentOut)
def reindex_document(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    workspace = get_user_workspace(current_user, db)
    existing = db.query(Document).filter(Document.id == id, Document.workspace_id == workspace.id).first()
    if not existing:
        raise HTTPException(status_code=404, detail="Document not found")

    storage = get_storage_service()
    doc = storage.ingest_document(db, id)
    if doc.status == DocumentStatus.INDEXED.value:
        action = "document_reindexed"
    else:
        action = "document_reindex_failed"
    db.add(AuditEvent(
        actor_id=current_user.id,
        action=action,
        resource_type="document",
        resource_id=doc.id,
        metadata_json={"filename": doc.original_name, "status": doc.status}
    ))
    db.commit()
    col_name = doc.collection.name if doc.collection else None
    return DocumentOut(
        id=doc.id,
        workspace_id=doc.workspace_id,
        collection_id=doc.collection_id,
        collection_name=col_name,
        original_name=doc.original_name,
        mime_type=doc.mime_type,
        size_bytes=doc.size_bytes,
        content_hash=doc.content_hash,
        status=doc.status,
        error_message=doc.error_message,
        parser_version=doc.parser_version,
        chunk_count=doc.chunk_count,
        created_at=doc.created_at,
        updated_at=doc.updated_at
    )

@router.delete("/{id}")
def delete_document(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    workspace = get_user_workspace(current_user, db)
    doc = db.query(Document).filter(Document.id == id, Document.workspace_id == workspace.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    filename = doc.original_name
    storage = get_storage_service()
    storage.delete_document(db, id)

    db.add(AuditEvent(
        actor_id=current_user.id,
        action="document_deleted",
        resource_type="document",
        resource_id=id,
        metadata_json={"filename": filename}
    ))
    db.commit()
    return {"status": "deleted", "document_id": id}
