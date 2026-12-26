from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user, get_user_workspace
from app.models import User, Conversation, DocumentChunk
from app.schemas import (
    AskRequest, AskResponse, ConversationOut, ConversationDetail, MessageOut, CitationOut
)
from app.services.rag_service import get_rag_service
from app.services.storage_service import get_storage_service

router = APIRouter(prefix="/api/v1", tags=["Chat & RAG"])

@router.post("/chat/ask", response_model=AskResponse)
def ask_question(
    req: AskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not req.question or not req.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    workspace = get_user_workspace(current_user, db)

    # Restore any browser-cached uploaded docs if this serverless container missed them
    if req.client_documents:
        get_storage_service().sync_client_documents(
            db=db,
            workspace_id=workspace.id,
            user_id=current_user.id,
            client_docs=[d.model_dump() for d in req.client_documents]
        )

    rag = get_rag_service()
    return rag.ask(
        db=db,
        question=req.question.strip(),
        workspace_id=workspace.id,
        user_id=current_user.id,
        conversation_id=req.conversation_id,
        collection_ids=req.collection_ids
    )

@router.get("/conversations", response_model=List[ConversationOut])
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    workspace = get_user_workspace(current_user, db)
    convs = (
        db.query(Conversation)
        .filter(Conversation.workspace_id == workspace.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )
    results = []
    for c in convs:
        results.append(ConversationOut(
            id=c.id,
            workspace_id=c.workspace_id,
            title=c.title,
            collection_id=c.collection_id,
            message_count=len(c.messages),
            created_at=c.created_at,
            updated_at=c.updated_at
        ))
    return results

@router.get("/conversations/{id}", response_model=ConversationDetail)
def get_conversation_detail(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    workspace = get_user_workspace(current_user, db)
    conv = db.query(Conversation).filter(
        Conversation.id == id,
        Conversation.workspace_id == workspace.id
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    sorted_messages = sorted(conv.messages, key=lambda m: m.created_at)
    chunk_ids = [
        cit.chunk_id
        for m in sorted_messages
        for cit in m.citations
    ]
    chunk_map = {
        ch.id: ch for ch in db.query(DocumentChunk).filter(DocumentChunk.id.in_(chunk_ids)).all()
    } if chunk_ids else {}

    messages_out = []
    for m in sorted_messages:
        sorted_cits = sorted(m.citations, key=lambda c: c.citation_num)
        cits_out = []
        for cit in sorted_cits:
            ch = chunk_map.get(cit.chunk_id)
            cits_out.append(CitationOut(
                citation_num=cit.citation_num,
                chunk_id=cit.chunk_id,
                document_id=ch.document_id if ch else None,
                filename=cit.filename,
                page_number=cit.page_number,
                section_title=ch.section_title if ch else None,
                excerpt=cit.excerpt,
                score=cit.score
            ))
        messages_out.append(MessageOut(
            id=m.id,
            role=m.role,
            content=m.content,
            status=m.status,
            latency_ms=m.latency_ms,
            search_stats=m.search_stats,
            citations=cits_out,
            created_at=m.created_at
        ))

    return ConversationDetail(
        id=conv.id,
        workspace_id=conv.workspace_id,
        title=conv.title,
        collection_id=conv.collection_id,
        message_count=len(sorted_messages),
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=messages_out
    )

@router.delete("/conversations/{id}")
def delete_conversation(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    workspace = get_user_workspace(current_user, db)
    conv = db.query(Conversation).filter(
        Conversation.id == id,
        Conversation.workspace_id == workspace.id
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    db.delete(conv)
    db.commit()
    return {"status": "deleted", "conversation_id": id}
