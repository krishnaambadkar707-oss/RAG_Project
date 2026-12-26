from pydantic import BaseModel, ConfigDict, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

# --- Auth ---
class LoginRequest(BaseModel):
    username_or_email: str
    password: str

class UserOut(BaseModel):
    id: str
    email: str
    username: str
    role: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

class MeResponse(BaseModel):
    user: UserOut
    workspace_id: str
    workspace_name: str
    role: str

# --- Documents ---
class ChunkOut(BaseModel):
    id: str
    document_id: str
    chunk_index: int
    text: str
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    start_offset: Optional[int] = None
    end_offset: Optional[int] = None
    content_hash: str
    embedding_model: str
    ingestion_version: str

    model_config = ConfigDict(from_attributes=True)

class DocumentOut(BaseModel):
    id: str
    workspace_id: str
    collection_id: Optional[str] = None
    collection_name: Optional[str] = None
    original_name: str
    mime_type: str
    size_bytes: int
    content_hash: str
    status: str
    error_message: Optional[str] = None
    parser_version: str
    chunk_count: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class DocumentDetail(DocumentOut):
    chunks: List[ChunkOut] = []

class ClientChunkIn(BaseModel):
    chunk_index: int
    text: str
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    content_hash: Optional[str] = None

class ClientDocumentIn(BaseModel):
    id: Optional[str] = None
    original_name: str
    mime_type: str = "application/pdf"
    size_bytes: int = 0
    content_hash: str
    collection_id: Optional[str] = None
    collection_name: Optional[str] = None
    chunks: List[ClientChunkIn] = []

class DocumentUploadResponse(BaseModel):
    document_id: str
    original_name: str
    status: str
    message: str
    error_message: Optional[str] = None
    content_hash: Optional[str] = None
    size_bytes: Optional[int] = None
    mime_type: Optional[str] = None
    collection_id: Optional[str] = None
    collection_name: Optional[str] = None
    chunks: List[ChunkOut] = []

class DocumentUpdate(BaseModel):
    collection_id: Optional[str] = None

# --- System Info ---
class SystemInfoResponse(BaseModel):
    service: str
    version: str
    environment: str
    embedding_provider: str
    embedding_model: str
    embedding_dimension: int
    llm_provider: str
    llm_model: str
    chunk_size: int
    chunk_overlap: int
    top_k_retrieval: int
    similarity_threshold: float
    total_documents: int
    indexed_documents: int
    total_chunks: int
    ephemeral_storage: bool = False

# --- Collections ---
class CollectionCreate(BaseModel):
    name: str
    description: Optional[str] = ""

class CollectionOut(BaseModel):
    id: str
    workspace_id: str
    name: str
    description: str
    document_count: int = 0
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# --- Chat & Citations ---
class CitationOut(BaseModel):
    citation_num: int
    chunk_id: str
    document_id: Optional[str] = None
    filename: str
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    excerpt: str
    score: Optional[float] = None

class SearchStats(BaseModel):
    chunks_searched: int
    documents_matched: int
    retrieval_ms: int
    generation_ms: int
    total_latency_ms: int
    provider: str
    model: str

class AskRequest(BaseModel):
    question: str
    conversation_id: Optional[str] = None
    collection_ids: Optional[List[str]] = None
    client_documents: Optional[List[ClientDocumentIn]] = None

class AskResponse(BaseModel):
    answer: str
    conversation_id: str
    message_id: str
    status: str  # "success", "insufficient_evidence", "error"
    citations: List[CitationOut] = []
    search_stats: SearchStats
    suggested_actions: Optional[List[str]] = None

class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    status: str
    latency_ms: Optional[int] = None
    search_stats: Optional[Dict[str, Any]] = None
    citations: List[CitationOut] = []
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ConversationOut(BaseModel):
    id: str
    workspace_id: str
    title: str
    collection_id: Optional[str] = None
    message_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ConversationDetail(ConversationOut):
    messages: List[MessageOut] = []

# --- Feedback ---
class FeedbackCreate(BaseModel):
    message_id: str
    rating: str  # "helpful" or "not_helpful"
    comment: Optional[str] = ""

class FeedbackOut(BaseModel):
    id: str
    message_id: str
    rating: str
    comment: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# --- Evaluations ---
class EvaluationItemOut(BaseModel):
    id: str
    question: str
    expected_sources: Optional[List[str]] = None
    retrieved_sources: Optional[List[str]] = None
    generated_answer: str
    score: float
    citation_checked: bool
    passed: bool
    error_details: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class EvaluationRunOut(BaseModel):
    id: str
    name: str
    dataset_size: int
    hit_rate_at_k: float
    recall_at_k: float
    citation_validity: float
    groundedness_score: float
    avg_latency_ms: int
    error_rate: float
    status: str
    created_at: datetime
    items: Optional[List[EvaluationItemOut]] = None

    model_config = ConfigDict(from_attributes=True)

class EvaluationRunCreate(BaseModel):
    name: Optional[str] = "Evaluation Benchmark"

# --- Admin / Audit ---
class AuditEventOut(BaseModel):
    id: str
    actor_id: str
    action: str
    resource_type: str
    resource_id: str
    metadata_json: Optional[Dict[str, Any]] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
