import {
  MeResponse, DocumentItem, DocumentDetail, DocumentUploadResponse, CollectionItem,
  AskResponse, Conversation, ConversationDetail, EvaluationRun, AuditEvent, User,
  SystemInfo, ClientDocumentInput
} from '../types';
import { getCachedDocs } from '../utils/clientDocCache';

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/$/, '');

class ApiClient {
  private token: string | null = null;

  constructor() {
    this.token = localStorage.getItem('atlas_token');
  }

  setToken(token: string | null) {
    this.token = token;
    if (token) {
      localStorage.setItem('atlas_token', token);
    } else {
      localStorage.removeItem('atlas_token');
    }
  }

  getToken() {
    return this.token;
  }

  private async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const headers: Record<string, string> = {
      ...(options.headers as Record<string, string> || {}),
    };

    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`;
    }

    if (!headers['Content-Type'] && !(options.body instanceof FormData)) {
      headers['Content-Type'] = 'application/json';
    }

    const res = await fetch(`${API_BASE}${endpoint}`, {
      ...options,
      headers
    });

    if (!res.ok) {
      let errorMsg = `Request failed (${res.status})`;
      try {
        const errorJson = await res.json();
        if (typeof errorJson.detail === 'string') {
          errorMsg = errorJson.detail;
        } else if (Array.isArray(errorJson.detail)) {
          errorMsg = errorJson.detail.map((d: any) => d.msg || JSON.stringify(d)).join('; ');
        } else if (errorJson.message) {
          errorMsg = errorJson.message;
        } else if (errorJson.detail) {
          errorMsg = JSON.stringify(errorJson.detail);
        }
      } catch (e) {
        // use status text
      }
      throw new Error(errorMsg);
    }

    return res.json() as Promise<T>;
  }

  // --- Auth ---
  async getMe(): Promise<MeResponse> {
    return this.request<MeResponse>('/me');
  }

  async login(username_or_email: string, password: string): Promise<{ access_token: string; user: User }> {
    const data = await this.request<{ access_token: string; user: User }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username_or_email, password })
    });
    this.setToken(data.access_token);
    return data;
  }

  // --- System Info ---
  async getSystemInfo(): Promise<SystemInfo> {
    return this.request<SystemInfo>('/system/info');
  }

  // --- Documents ---
  async listDocuments(params?: { search?: string; status?: string; collection_id?: string }): Promise<DocumentItem[]> {
    const q = new URLSearchParams();
    if (params?.search) q.append('search', params.search);
    if (params?.status) q.append('status', params.status);
    if (params?.collection_id) q.append('collection_id', params.collection_id);
    const qs = q.toString() ? `?${q.toString()}` : '';
    return this.request<DocumentItem[]>(`/documents${qs}`);
  }

  async getDocument(id: string): Promise<DocumentDetail> {
    return this.request<DocumentDetail>(`/documents/${id}`);
  }

  async uploadDocument(file: File, collection_id?: string): Promise<DocumentUploadResponse> {
    const formData = new FormData();
    formData.append('file', file);
    if (collection_id) {
      formData.append('collection_id', collection_id);
    }
    return this.request<DocumentUploadResponse>('/documents', {
      method: 'POST',
      body: formData
    });
  }

  async syncDocuments(docs: ClientDocumentInput[]): Promise<{ restored_count: number; restored_ids: string[] }> {
    return this.request('/documents/sync', {
      method: 'POST',
      body: JSON.stringify(docs)
    });
  }

  async updateDocument(id: string, collection_id: string | null): Promise<DocumentItem> {
    return this.request<DocumentItem>(`/documents/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ collection_id })
    });
  }

  async reindexDocument(id: string): Promise<DocumentItem> {
    return this.request<DocumentItem>(`/documents/${id}/reindex`, {
      method: 'POST'
    });
  }

  async deleteDocument(id: string): Promise<{ status: string }> {
    return this.request<{ status: string }>(`/documents/${id}`, {
      method: 'DELETE'
    });
  }

  // --- Collections ---
  async listCollections(): Promise<CollectionItem[]> {
    return this.request<CollectionItem[]>('/collections');
  }

  async createCollection(name: string, description?: string): Promise<CollectionItem> {
    return this.request<CollectionItem>('/collections', {
      method: 'POST',
      body: JSON.stringify({ name, description })
    });
  }

  async deleteCollection(id: string): Promise<{ status: string }> {
    return this.request<{ status: string }>(`/collections/${id}`, {
      method: 'DELETE'
    });
  }

  // --- Chat ---
  async ask(question: string, conversation_id?: string, collection_ids?: string[]): Promise<AskResponse> {
    const cachedDocs = getCachedDocs();
    return this.request<AskResponse>('/chat/ask', {
      method: 'POST',
      body: JSON.stringify({
        question,
        conversation_id,
        collection_ids,
        client_documents: cachedDocs.length > 0 ? cachedDocs : undefined
      })
    });
  }

  async listConversations(): Promise<Conversation[]> {
    return this.request<Conversation[]>('/conversations');
  }

  async getConversation(id: string): Promise<ConversationDetail> {
    return this.request<ConversationDetail>(`/conversations/${id}`);
  }

  async deleteConversation(id: string): Promise<{ status: string }> {
    return this.request<{ status: string }>(`/conversations/${id}`, {
      method: 'DELETE'
    });
  }

  // --- Feedback ---
  async submitFeedback(message_id: string, rating: 'helpful' | 'not_helpful', comment?: string): Promise<any> {
    return this.request('/feedback', {
      method: 'POST',
      body: JSON.stringify({ message_id, rating, comment })
    });
  }

  // --- Evaluations ---
  async listEvaluationRuns(): Promise<EvaluationRun[]> {
    return this.request<EvaluationRun[]>('/evaluations/runs');
  }

  async triggerEvaluation(name?: string): Promise<EvaluationRun> {
    return this.request<EvaluationRun>('/evaluations/run', {
      method: 'POST',
      body: JSON.stringify({ name })
    });
  }

  async deleteEvaluationRun(id: string): Promise<{ status: string }> {
    return this.request<{ status: string }>(`/evaluations/runs/${id}`, {
      method: 'DELETE'
    });
  }

  // --- Admin ---
  async listUsers(): Promise<User[]> {
    return this.request<User[]>('/admin/users');
  }

  async createUser(payload: { username: string; email: string; password: string; role: string }): Promise<User> {
    return this.request<User>('/admin/users', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }

  async updateUserRole(id: string, role: string): Promise<User> {
    return this.request<User>(`/admin/users/${id}/role`, {
      method: 'PATCH',
      body: JSON.stringify({ role })
    });
  }

  async listAuditEvents(): Promise<AuditEvent[]> {
    return this.request<AuditEvent[]>('/admin/audit');
  }
}

export const api = new ApiClient();
