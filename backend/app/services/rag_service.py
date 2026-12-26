import time
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from app.config import settings
from app.models import (
    Document, DocumentChunk, Collection, Conversation, Message, MessageCitation, utc_now
)
from app.schemas import CitationOut, SearchStats, AskResponse
from app.services.embeddings import get_embedding_provider
from app.services.llm import get_llm_provider
from app.services.vector_store import get_vector_store
from app.core.security import sanitize_user_prompt

class RAGService:
    def __init__(self):
        self.embedding_provider = get_embedding_provider()
        self.llm_provider = get_llm_provider()
        self.vector_store = get_vector_store()

    def ask(
        self,
        db: Session,
        question: str,
        workspace_id: str,
        user_id: str,
        conversation_id: Optional[str] = None,
        collection_ids: Optional[List[str]] = None,
        persist_conversation: bool = True
    ) -> AskResponse:
        start_time = time.time()
        sanitized_q = sanitize_user_prompt(question)

        # Validate collection filter belongs to workspace
        valid_collection_ids: Optional[List[str]] = None
        if collection_ids:
            clean_ids = [cid for cid in collection_ids if cid]
            if clean_ids:
                ws_cols = (
                    db.query(Collection.id)
                    .filter(Collection.workspace_id == workspace_id, Collection.id.in_(clean_ids))
                    .all()
                )
                valid_collection_ids = [c.id for c in ws_cols]

        conversation: Optional[Conversation] = None
        conversation_history: List[Dict[str, str]] = []

        if persist_conversation:
            # 1. Retrieve or create conversation
            if conversation_id:
                conversation = db.query(Conversation).filter(
                    Conversation.id == conversation_id,
                    Conversation.workspace_id == workspace_id
                ).first()
                if conversation:
                    prior_msgs = (
                        db.query(Message)
                        .filter(Message.conversation_id == conversation.id)
                        .order_by(Message.created_at.asc())
                        .all()
                    )
                    conversation_history = [
                        {"role": m.role, "content": m.content}
                        for m in prior_msgs[-6:]
                    ]
                    conversation.updated_at = utc_now()
            if not conversation:
                conversation = Conversation(
                    workspace_id=workspace_id,
                    user_id=user_id,
                    collection_id=valid_collection_ids[0] if valid_collection_ids and len(valid_collection_ids) == 1 else None,
                    title=sanitized_q[:50] + ("..." if len(sanitized_q) > 50 else "")
                )
                db.add(conversation)
                db.commit()
                db.refresh(conversation)

            # Record user query message
            user_message = Message(
                conversation_id=conversation.id,
                role="user",
                content=sanitized_q,
                status="success"
            )
            db.add(user_message)
            db.commit()

        # 2. Embed query
        retrieval_start = time.time()
        query_vector = self.embedding_provider.embed_text(sanitized_q)

        # 3. Vector search with strict scope isolation
        search_results = []
        if collection_ids and valid_collection_ids == []:
            # Requested collections do not belong to workspace (or none exist) -> empty result
            search_results = []
        else:
            search_results = self.vector_store.search(
                query_vector=query_vector,
                workspace_id=workspace_id,
                collection_ids=valid_collection_ids,
                top_k=settings.TOP_K_RETRIEVAL,
                similarity_threshold=settings.SIMILARITY_THRESHOLD
            )
        retrieval_ms = int((time.time() - retrieval_start) * 1000)

        # Resolve chunks & documents from DB (double-check workspace_id!)
        chunk_ids = [r.chunk_id for r in search_results]
        db_chunks = {
            c.id: c for c in db.query(DocumentChunk).filter(DocumentChunk.id.in_(chunk_ids)).all()
        } if chunk_ids else {}

        doc_ids = list({c.document_id for c in db_chunks.values()})
        db_docs = {
            d.id: d for d in db.query(Document).filter(
                Document.id.in_(doc_ids),
                Document.workspace_id == workspace_id
            ).all()
        } if doc_ids else {}

        # Prepare retrieved context blocks for LLM
        retrieved_contexts: List[Dict[str, Any]] = []
        for r in search_results:
            chunk = db_chunks.get(r.chunk_id)
            if not chunk:
                continue
            doc = db_docs.get(chunk.document_id)
            if not doc:
                continue
            page_or_sec = f"Page {chunk.page_number}" if chunk.page_number else (chunk.section_title or "Excerpt")

            retrieved_contexts.append({
                "chunk_id": chunk.id,
                "document_id": chunk.document_id,
                "filename": doc.original_name,
                "page_or_section": page_or_sec,
                "page_number": chunk.page_number,
                "section_title": chunk.section_title,
                "text": chunk.text,
                "score": r.score
            })

        # 4. Generate grounded response
        gen_start = time.time()
        llm_resp = self.llm_provider.generate_grounded_answer(
            question=sanitized_q,
            retrieved_contexts=retrieved_contexts,
            conversation_history=conversation_history or None
        )
        generation_ms = int((time.time() - gen_start) * 1000)
        total_latency_ms = int((time.time() - start_time) * 1000)

        # 5. Citation validation (Server-side validation against retrieved chunks)
        valid_citations: List[CitationOut] = []
        if not llm_resp.is_abstention and retrieved_contexts:
            raw_indices = llm_resp.cited_indices if (llm_resp.cited_indices and len(llm_resp.cited_indices) > 0) else [1]
            indices_to_use = sorted({idx for idx in raw_indices if 1 <= idx <= len(retrieved_contexts)})

            for idx in indices_to_use:
                ctx = retrieved_contexts[idx - 1]
                excerpt_text = ctx["text"]
                if len(excerpt_text) > 1200:
                    excerpt_text = excerpt_text[:1200] + "..."
                valid_citations.append(CitationOut(
                    citation_num=idx,
                    chunk_id=ctx["chunk_id"],
                    document_id=ctx["document_id"],
                    filename=ctx["filename"],
                    page_number=ctx["page_number"],
                    section_title=ctx["section_title"],
                    excerpt=excerpt_text,
                    score=ctx["score"]
                ))

        # Determine status
        ans_status = "insufficient_evidence" if llm_resp.is_abstention else "success"
        suggested_actions = None
        if llm_resp.is_abstention:
            suggested_actions = [
                "Try a narrower question",
                "Change collection scope",
                "Add a document in Library"
            ]

        # Total chunks searched across accessible documents in the requested scope
        if collection_ids and valid_collection_ids == []:
            total_chunks_in_scope = 0
        else:
            total_chunks_in_scope = self.vector_store.count(workspace_id, valid_collection_ids)

        stats = SearchStats(
            chunks_searched=total_chunks_in_scope,
            documents_matched=len(db_docs),
            retrieval_ms=retrieval_ms,
            generation_ms=generation_ms,
            total_latency_ms=total_latency_ms,
            provider=settings.LLM_PROVIDER.lower(),
            model=self.llm_provider.model_name
        )

        # 6. Save assistant message and citations in DB (when persisting conversation)
        conv_id = conversation.id if conversation else "eval-ephemeral"
        msg_id = "eval-ephemeral"

        if persist_conversation and conversation is not None:
            assistant_message = Message(
                conversation_id=conversation.id,
                role="assistant",
                content=llm_resp.text,
                status=ans_status,
                latency_ms=total_latency_ms,
                search_stats=stats.model_dump()
            )
            db.add(assistant_message)
            conversation.updated_at = utc_now()
            db.commit()
            db.refresh(assistant_message)
            msg_id = assistant_message.id

            for cit in valid_citations:
                db_cit = MessageCitation(
                    message_id=assistant_message.id,
                    chunk_id=cit.chunk_id,
                    citation_num=cit.citation_num,
                    excerpt=cit.excerpt,
                    page_number=cit.page_number,
                    filename=cit.filename,
                    score=cit.score
                )
                db.add(db_cit)
            db.commit()

        return AskResponse(
            answer=llm_resp.text,
            conversation_id=conv_id,
            message_id=msg_id,
            status=ans_status,
            citations=valid_citations,
            search_stats=stats,
            suggested_actions=suggested_actions
        )

_rag_service = None

def get_rag_service() -> RAGService:
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
