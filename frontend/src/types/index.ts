export type UserRole = 'admin' | 'member';

export interface User {
  id: string;
  email: string;
  username: string;
  role: UserRole;
  status: string;
  created_at: string;
}

export interface Workspace {
  id: string;
  name: string;
}

export interface MeResponse {
  user: User;
  workspace_id: string;
  workspace_name: string;
  role: UserRole;
}

export type DocumentStatus = 'Queued' | 'Processing' | 'Indexed' | 'Needs attention' | 'Deleting';

export interface DocumentChunk {
  id: string;
  document_id: string;
  chunk_index: number;
  text: string;
  page_number?: number | null;
  section_title?: string | null;
  start_offset?: number | null;
  end_offset?: number | null;
  content_hash: string;
  embedding_model: string;
  ingestion_version: string;
}

export interface DocumentItem {
  id: string;
  workspace_id: string;
  collection_id?: string | null;
  collection_name?: string | null;
  original_name: string;
  mime_type: string;
  size_bytes: number;
  content_hash: string;
  status: DocumentStatus;
  error_message?: string | null;
  parser_version: string;
  chunk_count: number;
  created_at: string;
  updated_at: string;
}

export interface DocumentDetail extends DocumentItem {
  chunks: DocumentChunk[];
}

export interface CollectionItem {
  id: string;
  workspace_id: string;
  name: string;
  description: string;
  document_count: number;
  created_at: string;
}

export interface Citation {
  citation_num: number;
  chunk_id: string;
  document_id?: string;
  filename: string;
  page_number?: number | null;
  section_title?: string | null;
  excerpt: string;
  score?: number | null;
}

export interface SearchStats {
  chunks_searched: number;
  documents_matched: number;
  retrieval_ms: number;
  generation_ms: number;
  total_latency_ms: number;
  provider: string;
  model: string;
}

export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  status: 'success' | 'insufficient_evidence' | 'error';
  latency_ms?: number | null;
  search_stats?: SearchStats | null;
  citations: Citation[];
  suggested_actions?: string[] | null;
  created_at: string;
}

export interface ClientChunkInput {
  chunk_index: number;
  text: string;
  page_number?: number | null;
  section_title?: string | null;
  content_hash?: string | null;
}

export interface ClientDocumentInput {
  id?: string;
  original_name: string;
  mime_type: string;
  size_bytes: number;
  content_hash: string;
  collection_id?: string | null;
  collection_name?: string | null;
  chunks: ClientChunkInput[];
}

export interface DocumentUploadResponse {
  document_id: string;
  original_name: string;
  status: DocumentStatus;
  message: string;
  error_message?: string | null;
  content_hash?: string | null;
  size_bytes?: number | null;
  mime_type?: string | null;
  collection_id?: string | null;
  collection_name?: string | null;
  chunks?: DocumentChunk[];
}

export interface SystemInfo {
  service: string;
  version: string;
  environment: string;
  embedding_provider: string;
  embedding_model: string;
  embedding_dimension: number;
  llm_provider: string;
  llm_model: string;
  chunk_size: number;
  chunk_overlap: number;
  top_k_retrieval: number;
  similarity_threshold: number;
  total_documents: number;
  indexed_documents: number;
  total_chunks: number;
  ephemeral_storage?: boolean;
}

export interface Conversation {
  id: string;
  workspace_id: string;
  title: string;
  collection_id?: string | null;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetail extends Conversation {
  messages: Message[];
}

export interface AskResponse {
  answer: string;
  conversation_id: string;
  message_id: string;
  status: 'success' | 'insufficient_evidence' | 'error';
  citations: Citation[];
  search_stats: SearchStats;
  suggested_actions?: string[] | null;
}

export interface EvaluationItem {
  id: string;
  question: string;
  expected_sources?: string[] | null;
  retrieved_sources?: string[] | null;
  generated_answer: string;
  score: number;
  citation_checked: boolean;
  passed: boolean;
  error_details?: string | null;
}

export interface EvaluationRun {
  id: string;
  name: string;
  dataset_size: number;
  hit_rate_at_k: number;
  recall_at_k: number;
  citation_validity: number;
  groundedness_score: number;
  avg_latency_ms: number;
  error_rate: number;
  status: string;
  created_at: string;
  items?: EvaluationItem[];
}

export interface AuditEvent {
  id: string;
  actor_id: string;
  action: string;
  resource_type: string;
  resource_id: string;
  metadata_json?: Record<string, any>;
  created_at: string;
}
