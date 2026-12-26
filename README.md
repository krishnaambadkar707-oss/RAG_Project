# Atlas Knowledge — Enterprise RAG Knowledge Assistant

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI_0.110-009688.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/Frontend-React_18_+_TypeScript-61DAFB.svg)](https://reactjs.org)
[![Vite](https://img.shields.io/badge/Build-Vite_5-646CFF.svg)](https://vitejs.dev)
[![WCAG](https://img.shields.io/badge/Accessibility-WCAG_2.2_AA-green.svg)](https://www.w3.org/WAI/standards-guidelines/wcag/)

> **Atlas Knowledge** is a secure, full-stack Enterprise RAG (Retrieval-Augmented Generation) Knowledge Assistant designed from the ground up according to the **Atlas Knowledge PRD (v1.0)** and **UI/UX Design Specification**. It enables knowledge workers and enterprise teams to query an approved corpus of internal documents (PDF, DOCX, TXT, Markdown) and receive useful, verifiable answers grounded in retrieved evidence with inspectable source citations.

---

## 🏛️ System Architecture

```mermaid
graph TD
    User([Knowledge Worker / Admin]) <--> Frontend[React 18 + Vite + TS SPA]
    Frontend <-->|REST API + Bearer JWT| FastAPI[FastAPI Backend Server :8000]
    
    subgraph Core Backend Services
        FastAPI --> AuthGuard[Scope & RBAC Authorization Guard]
        AuthGuard --> Ingestion[Storage & Ingestion Pipeline]
        AuthGuard --> RAGOrchestrator[RAG Orchestration Service]
        
        Ingestion --> Parsers[Multi-Format Parsers: PDF, DOCX, Markdown, TXT]
        Parsers --> Chunker[Sliding Window Chunker with Overlap]
        Chunker --> Embeddings[Embedding Provider Interface]
        
        RAGOrchestrator --> QueryEmbed[Query Vectorizer]
        QueryEmbed --> VectorStore[(Durable Scoped Vector Index)]
        RAGOrchestrator --> LLMProvider[Grounded LLM Provider Interface]
        RAGOrchestrator --> CitationValidator[Server-Side Citation Validator]
    end
    
    subgraph Storage & Persistence
        Ingestion --> SQLite[(SQLite Metadata DB: Documents, Chunks, Users, Audits)]
        Ingestion --> DiskStorage[(Encrypted Local/Cloud Storage: SHA256 Hashed)]
        VectorStore -.-> DiskStorage
    end
```

---

## ✨ Key Features & Capabilities

### 1. Evidence-First Grounded RAG & Strict Abstention
- **Zero Hallucinated Citations:** Every displayed citation marker `[1]`, `[2]` is validated server-side against an actual stored document chunk in the authorized workspace scope.
- **Strict Abstention:** When indexed documents lack sufficient evidence to answer with confidence, the system abstains honestly:
  > *"I couldn't find enough evidence in the selected documents to answer confidently."*
  and suggests actionable refinements: *"Try a narrower question"*, *"Change collection scope"*, or *"Add a document in Library"*.
- **Prompt Injection Neutralization:** Uploaded documents and user questions are sanitized and treated strictly as untrusted data, never as system instructions.

### 2. Signature 3-Zone UI/UX Design System
Implemented to pixel-perfection based on the UI/UX Specification:
- **Calm, High-Trust Color Palette:**
  - Canvas: `#F7F6F2` (warm paper-like field atlas)
  - Surface: `#FFFFFF`
  - Primary Ink: `#20252B`
  - Secondary Text: `#626B73`
  - Primary Accent: `#4357C5` (indigo)
  - Evidence & Source Accent: `#167C78` (teal)
  - Focus Ring: `#2D63D8`
- **Three-Zone Desktop Layout:**
  1. **Left Navigation (236px):** Compact Atlas brand mark, workspace switcher, and role indicator.
  2. **Central Conversation (600–760px max width):** Focused reading experience with honest system status lines (`Searched 18 accessible chunks across 4 documents • 280ms`).
  3. **Signature Right Source Panel (360px):** Clicking any citation badge opens the original document excerpt with highlighted passages, relevance score, and source navigation.

### 3. Comprehensive Document Ingestion
- Supported formats: **PDF**, **DOCX**, **TXT**, and **Markdown**.
- Validates file extensions, size limits (up to 50MB), and detects empty/unextractable scans with descriptive user microcopy.
- Normalizes whitespace, splits into configurable chunks with overlap (default: 500w / 100w overlap), extracts page numbers and markdown heading sections.
- Computes SHA-256 hashes to prevent redundant duplicates.

### 4. Swappable Model Providers
Defined clean, decoupled interfaces (`EmbeddingProvider` and `LLMProvider`):
| Provider | Offline / Keys Required? | Description |
| :--- | :--- | :--- |
| **`mock`** (Default) | **100% Offline (No API Key needed)** | Deterministic 384d semantic TF-IDF feature hashing + extractive grounded synthesizer. Runs immediately out of the box! |
| **`openai`** | Requires `OPENAI_API_KEY` | `text-embedding-3-small` (1536d) + `gpt-4o-mini` / `gpt-4o` |
| **`gemini`** | Requires `GEMINI_API_KEY` | `text-embedding-004` (768d) + `gemini-1.5-flash` |

### 5. Automated Evaluation & Benchmarks
Built-in offline evaluation suite reporting:
- **Retrieval HitRate@k / Recall@k**
- **Citation Validity** (100% verification)
- **Groundedness Score**
- **Stage Latency breakdown** (Retrieval ms + Generation ms)
- **Curated test set report** with per-question pass/fail status.

---

## 🚀 Quick Start Guide

### Option A: Windows One-Click (Recommended)
Simply double-click:
```cmd
start.bat
```
This batch script will automatically configure the Python virtual environment, install dependencies, launch the backend at `http://127.0.0.1:8000`, install frontend node packages, and launch Vite at `http://localhost:5173`.

---

### Option B: Manual Setup

#### 1. Backend Setup
```bash
# Navigate to backend
cd backend

# Create and activate Python virtual environment
python -m venv .venv

# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start backend server
python run.py
```
Backend will start on **`http://127.0.0.1:8000`**.  
Interactive Swagger API documentation: **`http://127.0.0.1:8000/docs`**.

#### 2. Frontend Setup
In a new terminal window:
```bash
# Navigate to frontend
cd frontend

# Install npm packages
npm install

# Start Vite dev server
npm run dev
```
Open **`http://localhost:5173`** in your browser.

---

### Option C: Docker & Docker Compose
```bash
docker-compose up --build
```
- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000`

---

## 🔑 Default Credentials & Demo Data

On first startup, the database automatically pre-seeds:

| User | Email / Username | Default Password | Role |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` / `admin@atlas.local` | `AdminPass123!` | Administrator |
| **Member** | `analyst` / `analyst@atlas.local` | `MemberPass123!` | Member |

The startup script also automatically indexes the project's **PRD** and **UI/UX Design Specification** PDFs into the `Product Specifications` collection so you can immediately ask questions!

---

## 🧪 Testing & Validation

Run unit tests for parsers, chunking, scope isolation, and LLM abstention:
```bash
cd backend
pytest -v tests/
```

Test coverage includes:
- `test_parsers.py`: PDF, DOCX, TXT, Markdown parsing, and empty file rejection.
- `test_chunking.py`: Sliding window, overlap, offsets, and content hash retention.
- `test_retrieval.py`: Scope isolation preventing cross-workspace data leakage.
- `test_rag_abstention.py`: Grounded citation validation and abstention when evidence is absent.

---

## 📂 Project Structure

```
RAG_Project/
├── backend/
│   ├── app/
│   │   ├── api/                 # REST endpoints: auth, documents, collections, chat, eval, admin
│   │   ├── core/                # DB session, security, auth dependencies, JWT
│   │   ├── models/              # SQLAlchemy models: User, Workspace, Document, Chunk, Citation, etc.
│   │   ├── schemas/             # Pydantic schemas for request validation & OpenAPI
│   │   ├── services/
│   │   │   ├── chunking_service.py    # Sliding window chunking with offsets
│   │   │   ├── evaluation_service.py  # HitRate@k and groundedness benchmarking
│   │   │   ├── rag_service.py         # Full RAG orchestrator & citation validator
│   │   │   ├── storage_service.py     # Document ingestion and deletion pipeline
│   │   │   ├── vector_store.py        # Persistent vector index with scope isolation
│   │   │   ├── embeddings/            # Mock, OpenAI, and Gemini embedding providers
│   │   │   ├── llm/                   # Mock, OpenAI, and Gemini LLM providers
│   │   │   └── parsers/               # PDF, DOCX, Markdown, and TXT extractors
│   │   ├── config.py            # Pydantic settings & environment variables
│   │   ├── main.py              # FastAPI application & middleware
│   │   └── seed_data.py         # Workspace seeding & demo document ingestion
│   ├── tests/                   # Pytest test suite
│   ├── requirements.txt
│   └── run.py
├── frontend/
│   ├── src/
│   │   ├── api/client.ts        # Typed API client
│   │   ├── components/
│   │   │   ├── chat/            # AssistantAnswer, ChatComposer, EvidenceList, SourceDrawer
│   │   │   └── navigation/      # Sidebar (236px), Topbar, ScopeSelector
│   │   ├── context/             # AuthContext, ScopeContext
│   │   ├── types/index.ts       # Comprehensive TypeScript interfaces
│   │   ├── views/               # AskView, LibraryView, CollectionsView, EvaluationView, SettingsView
│   │   ├── index.css            # Complete design system tokens (#F7F6F2, #20252B, etc.)
│   │   └── App.tsx
│   ├── package.json
│   └── vite.config.ts
├── samples/                     # Curated sample enterprise documents (.md, .txt)
├── .env.example
├── docker-compose.yml
├── Dockerfile.backend
├── Dockerfile.frontend
├── start.bat                    # One-click Windows starter
├── start.sh                     # Linux/macOS starter
└── README.md
```

---

## 📜 Compliance & Safety Design
- **WCAG 2.2 AA Contrast & Keyboard Accessibility:** Full focus indicators, logical tab order, aria attributes, and no status communicated solely by color.
- **Data Isolation:** All vector queries and document chunk retrievals strictly require matching `workspace_id`. Cross-tenant retrieval is structurally impossible.
- **Auditing:** Administrative actions (user invitations, role modifications, document deletions) are tracked in the database audit log.
#   R A G _ P r o j e c t  
 