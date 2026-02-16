# 🏗️ Project Architecture

## Agentic Deep-Research Copilot

**Version:** 1.0  
**Last Updated:** February 2026

---

## 1. System Overview

The Agentic Deep-Research Copilot is a **three-tier application** built around an autonomous AI agent that orchestrates multiple research tools to answer academic questions.

```
┌────────────────────────────────────────────────────────────────────────────┐
│                        SYSTEM ARCHITECTURE                                 │
│                                                                            │
│   ┌─────────────────┐           ┌──────────────────────────────────────┐  │
│   │  Streamlit UI    │  HTTP     │          FastAPI Backend             │  │
│   │  (Port 8501)     │ ◄──────► │          (Port 8000)                 │  │
│   │                  │           │                                      │  │
│   │  • Chat UI       │           │  ┌────────────┐   ┌──────────────┐  │  │
│   │  • PDF Upload    │           │  │  REST API   │──►│  LangGraph   │  │  │
│   │  • Sessions      │           │  │  (routes)   │   │  Agent       │  │  │
│   │  • Documents     │           │  └────────────┘   └──────┬───────┘  │  │
│   └─────────────────┘           │                    ┌──────┼──────┐   │  │
│                                  │                    ▼      ▼      ▼   │  │
│                                  │              ┌──────┐ ┌─────┐ ┌───┐ │  │
│                                  │              │ KB   │ │Sem. │ │Web│ │  │
│                                  │              │Search│ │Schol│ │API│ │  │
│                                  │              └──┬───┘ └─────┘ └───┘ │  │
│                                  │                 │                    │  │
│                                  │          ┌──────▼──────┐            │  │
│                                  │          │  ChromaDB   │            │  │
│                                  │          │  (Vectors)  │            │  │
│                                  │          └─────────────┘            │  │
│                                  │          ┌─────────────┐            │  │
│                                  │          │   SQLite     │            │  │
│                                  │          │ (Sessions,   │            │  │
│                                  │          │  Messages,   │            │  │
│                                  │          │  Documents)  │            │  │
│                                  │          └─────────────┘            │  │
│                                  └──────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────────┘
```

**Tech Stack:** FastAPI • LangGraph • LangChain • OpenAI GPT-4o • ChromaDB • SQLite • Streamlit • Docker Compose

---

## 2. Project Structure

```text
agentic-research-copilot/
│
├── backend/                              # ⚙️ FastAPI Backend
│   ├── __init__.py
│   │
│   ├── api/                              # REST API Layer
│   │   ├── __init__.py
│   │   ├── routes.py                     # Endpoints: /upload, /chat, /sessions
│   │   └── schemas.py                    # Pydantic request/response models
│   │
│   ├── core/                             # AI Agent & Orchestration
│   │   ├── __init__.py
│   │   ├── agent.py                      # LangGraph state machine & routing logic
│   │   ├── tools.py                      # Tool defs (KB search, Semantic Scholar, Web)
│   │   └── prompts.py                    # System prompts & persona instructions
│   │
│   ├── database/                         # Data Persistence
│   │   ├── __init__.py
│   │   ├── vector_db.py                  # ChromaDB connection & similarity search
│   │   └── relational_db.py              # SQLite via SQLAlchemy (sessions, messages, docs)
│   │
│   ├── ingestion/                        # Document Processing Pipeline
│   │   ├── __init__.py
│   │   ├── document_loader.py            # PDF parsing & text extraction (pypdf)
│   │   └── chunker.py                    # Text splitting & embedding generation
│   │
│   └── main.py                           # FastAPI app entry point
│
├── frontend/                             # 🖥️ Streamlit Frontend
│   ├── app.py                            # Main UI loop & chat interface
│   ├── api_client.py                     # HTTP client for backend communication
│   └── components.py                     # Custom widgets (sidebar, uploader, chat)
│
├── data/                                 # 🗄️ Local Data Storage (git-ignored)
│   ├── chroma_db/                        # ChromaDB persistent vector store
│   ├── app.db                            # SQLite database file
│   └── uploads/                          # Temporary storage for uploaded PDFs
│
├── .env                                  # 🔐 API keys & configuration
├── .gitignore                            # Git exclusions
├── docker-compose.yml                    # 🐳 Multi-container orchestration
├── requirements-backend.txt              # Backend Python dependencies
├── requirements-frontend.txt             # Frontend Python dependencies
├── PRD.md                                # Product Requirements Document
├── Project_Architecture.md               # This file
└── README.md                             # Project documentation
```

---

## 3. Key Files at a Glance

| File | Purpose |
|------|---------|
| `backend/main.py` | App entry point — CORS, startup hooks, router registration |
| `backend/api/routes.py` | REST endpoints for upload, chat, and session management |
| `backend/api/schemas.py` | Pydantic models for request/response validation |
| `backend/core/agent.py` | LangGraph orchestrator — decides when to use tools vs. answer directly |
| `backend/core/tools.py` | Callable tools: knowledge-base search, Semantic Scholar, web search |
| `backend/core/prompts.py` | System prompt defining AI research-assistant persona |
| `backend/database/vector_db.py` | ChromaDB wrapper for storing/querying document embeddings |
| `backend/database/relational_db.py` | SQLAlchemy models for chat sessions, messages, and documents |
| `backend/ingestion/document_loader.py` | Extracts raw text from uploaded PDFs page-by-page |
| `backend/ingestion/chunker.py` | Splits text into overlapping chunks and generates embeddings |
| `frontend/app.py` | Streamlit main page — sidebar + chat area |
| `frontend/api_client.py` | Thin HTTP wrapper around backend endpoints |
| `frontend/components.py` | Reusable Streamlit UI widgets |

---

## 4. Architectural Layers

### 4.1 Presentation Layer — Streamlit Frontend

| Component | File | Responsibility |
|---|---|---|
| Main App | `frontend/app.py` | Page layout, sidebar, chat interface, CSS theming |
| API Client | `frontend/api_client.py` | HTTP wrapper for all backend REST calls |
| Components | `frontend/components.py` | Reusable widgets — session list, PDF uploader, chat renderer |

**Design Highlights:**
- Premium dark theme with glassmorphism and gradient backgrounds
- Onboarding screen with step-by-step guide for new users
- Styled chat bubbles with role-based coloring
- Custom scrollbar and hover effects

### 4.2 API Layer — FastAPI Backend

| Endpoint | Method | Handler | Description |
|---|---|---|---|
| `/` | GET | `root()` | Health check & service info |
| `/api/upload` | POST | `upload_pdf()` | Upload PDF → extract → chunk → embed → store |
| `/api/chat` | POST | `chat()` | Send query → invoke agent → return response |
| `/api/sessions` | POST | `create_session()` | Create a new chat session |
| `/api/sessions` | GET | `list_sessions()` | List all sessions (newest first) |
| `/api/sessions/{id}` | DELETE | `delete_session()` | Delete session + cascade messages |
| `/api/sessions/{id}/messages` | GET | `get_messages()` | Retrieve session message history |
| `/api/documents` | GET | `list_documents()` | List all ingested documents |

**Features:**
- Async request handling (`async/await` throughout)
- Pydantic v2 request/response validation
- CORS middleware for cross-origin Streamlit access
- Lifespan hooks for database initialization
- Auto-generated Swagger UI at `/docs`

### 4.3 Agent Orchestration Layer — LangGraph

This is the core differentiator. Instead of a linear RAG pipeline, the system uses a **LangGraph state machine** that gives the AI agent autonomy.

```
                    ┌─────────────────────────┐
                    │      User Query          │
                    └────────────┬────────────┘
                                 │
                                 ▼
                    ┌─────────────────────────┐
                    │    System Prompt         │
                    │    (ResearchCopilot      │
                    │     persona loaded)      │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
              ┌────►│      Agent Node          │◄────┐
              │     │    (GPT-4o + Tools)      │     │
              │     └────────────┬────────────┘     │
              │                  │                   │
              │          ┌───────┴───────┐          │
              │          │               │          │
              │     Has tool calls?  No tool calls  │
              │          │               │          │
              │          ▼               ▼          │
              │   ┌──────────────┐  ┌──────────┐   │
              │   │  Tool Node    │  │   END    │   │
              └───│  (Execute)    │  │  Return  │   │
                  └──────────────┘  │  Answer   │   │
                                    └──────────┘   │
```

**State Machine Components:**

| Component | Function | File Location |
|---|---|---|
| `AgentState` | TypedDict with message history | `backend/core/agent.py` |
| `agent_node` | Invokes GPT-4o with bound tools | `backend/core/agent.py` |
| `tool_node` | Executes tool calls (LangGraph `ToolNode`) | `backend/core/agent.py` |
| `should_continue` | Conditional router: tools or END | `backend/core/agent.py` |
| `_build_graph` | Constructs the full StateGraph | `backend/core/agent.py` |
| `run_agent` | Public API: loads history, runs graph, persists result | `backend/core/agent.py` |

**Key Design Decisions:**
- **Conditional looping** — the agent can call tools multiple times before responding
- **Conversation memory** — full history loaded from SQLite before each invocation
- **Streaming-ready** — LLM configured with `streaming=True`
- **Temperature 0.2** — low creativity for factual, research-focused responses

### 4.4 Tool Layer

| Tool | Source | API | Purpose |
|---|---|---|---|
| `search_knowledge_base` | Local | ChromaDB | Vector similarity search over ingested PDF chunks (top-5) |
| `search_semantic_scholar` | External | Semantic Scholar API | Academic paper search with titles, authors, citations, abstracts |
| `web_search` | External | SerpAPI | General web search for current information |

Each tool is decorated with `@tool` (LangChain) and is async. The agent autonomously chooses which tools to invoke based on the user's query.

### 4.5 Data Layer

#### ChromaDB (Vector Store)
```
Collection: research_documents
├── Distance Metric: Cosine Similarity
├── Embedding Dim: 1536 (text-embedding-3-small)
├── Storage: Local persistent (data/chroma_db/)
└── Operations: add_documents, similarity_search, count_documents
```

#### SQLite (Relational Store)
```
┌───────────────┐     ┌────────────────┐     ┌────────────────┐
│ chat_sessions  │     │ chat_messages   │     │   documents    │
├───────────────┤     ├────────────────┤     ├────────────────┤
│ id (PK, UUID) │◄────│ session_id (FK)│     │ id (PK, UUID)  │
│ title          │     │ id (PK, AUTO)  │     │ filename       │
│ created_at     │     │ role           │     │ upload_time    │
└───────────────┘     │ content        │     │ chunk_count    │
                      │ timestamp      │     └────────────────┘
                      └────────────────┘
```

**ORM:** SQLAlchemy (async with `aiosqlite`)  
**Cascade:** Deleting a session auto-deletes all its messages

---

## 5. Data Flow Diagrams

### 5.1 High-Level Data Flow

```text
┌──────────────────┐       HTTP        ┌──────────────────────────────────────┐
│   Streamlit UI   │ ◄──────────────►  │          FastAPI Backend             │
│   (frontend/)    │                   │          (backend/)                  │
└──────────────────┘                   │                                      │
                                       │  ┌─────────┐    ┌────────────────┐  │
                                       │  │ routes.py│───►│   agent.py     │  │
                                       │  └─────────┘    │  (LangGraph)   │  │
                                       │                 └───────┬────────┘  │
                                       │           ┌─────────────┼────────┐  │
                                       │           ▼             ▼        ▼  │
                                       │   ┌───────────┐ ┌──────────┐ ┌────┐│
                                       │   │vector_db  │ │ Semantic │ │Web ││
                                       │   │(ChromaDB) │ │ Scholar  │ │API ││
                                       │   └───────────┘ └──────────┘ └────┘│
                                       │           ▲                         │
                                       │   ┌───────┴──────┐                 │
                                       │   │ ingestion/   │                 │
                                       │   │ (PDF→chunks) │                 │
                                       │   └──────────────┘                 │
                                       └──────────────────────────────────────┘
```

### 5.2 Chat Query Flow

```
User types question
        │
        ▼
┌─────────────────┐     POST /api/chat      ┌──────────────────┐
│  Streamlit UI    │ ─────────────────────►  │  FastAPI Router   │
└─────────────────┘                          └────────┬─────────┘
                                                      │
                                                      ▼
                                             ┌──────────────────┐
                                             │  run_agent()     │
                                             │  1. Load history │
                                             │  2. Add query    │
                                             │  3. Invoke graph │
                                             └────────┬─────────┘
                                                      │
                                    ┌─────────────────┼─────────────────┐
                                    ▼                 ▼                 ▼
                            ┌──────────────┐  ┌────────────┐  ┌──────────────┐
                            │ KB Search    │  │ Sem.Scholar│  │ Web Search   │
                            │ (ChromaDB)   │  │ (API)      │  │ (SerpAPI)    │
                            └──────┬───────┘  └─────┬──────┘  └──────┬───────┘
                                   │                │                │
                                   └────────────────┼────────────────┘
                                                    │
                                                    ▼
                                          ┌──────────────────┐
                                          │ GPT-4o synthesizes│
                                          │ final response    │
                                          └────────┬─────────┘
                                                   │
                                                   ▼
                                          ┌──────────────────┐
                                          │ Persist to SQLite │
                                          │ Return to user    │
                                          └──────────────────┘
```

### 5.3 PDF Ingestion Flow

```
User selects PDF
        │
        ▼
┌─────────────────┐   POST /api/upload   ┌──────────────────┐
│  Streamlit UI    │ ────────────────────►│  FastAPI Router   │
└─────────────────┘                       └────────┬─────────┘
                                                   │
                                          ┌────────▼─────────┐
                                          │ Save to disk      │
                                          │ data/uploads/     │
                                          └────────┬─────────┘
                                                   │
                                          ┌────────▼─────────┐
                                          │ pypdf: extract    │
                                          │ text per page     │
                                          └────────┬─────────┘
                                                   │
                                          ┌────────▼─────────┐
                                          │ Split into chunks │
                                          │ (1000 char, 200   │
                                          │  overlap)         │
                                          └────────┬─────────┘
                                                   │
                                     ┌─────────────┼─────────────┐
                                     ▼                           ▼
                            ┌──────────────────┐       ┌──────────────────┐
                            │ ChromaDB:        │       │ SQLite:          │
                            │ Embeddings +     │       │ Document record  │
                            │ chunks stored    │       │ (filename, count)│
                            └──────────────────┘       └──────────────────┘
```

**Ingestion Pipeline Details:**

| Step | Module | Details |
|---|---|---|
| 1. Upload | `routes.py` | File saved to `data/uploads/`, validated as PDF |
| 2. Parse | `document_loader.py` | `pypdf` extracts text per page → `PageContent` objects |
| 3. Chunk | `chunker.py` | `RecursiveCharacterTextSplitter` (1000 chars, 200 overlap) |
| 4. Embed | `chunker.py` | `OpenAIEmbeddings` batch embeds all chunks |
| 5. Store | `vector_db.py` + `relational_db.py` | Chunks → ChromaDB; metadata → SQLite |

---

## 6. Deployment Architecture

### 6.1 Local Development

```
┌─────────────────────┐    ┌─────────────────────┐
│  Terminal 1           │    │  Terminal 2           │
│  uvicorn backend...   │    │  streamlit run ...    │
│  Port 8000            │    │  Port 8501            │
└──────────┬────────────┘    └──────────┬────────────┘
           │                            │
           └────────────┬───────────────┘
                        │
              ┌─────────▼─────────┐
              │   Local Filesystem │
              │   data/chroma_db/  │
              │   data/app.db      │
              │   data/uploads/    │
              └───────────────────┘
```

### 6.2 Docker Compose

```yaml
services:
  backend:                      # FastAPI server
    build: Dockerfile.backend
    port: 8000
    volumes: ./data → /app/data
    env_file: .env

  frontend:                     # Streamlit app
    build: Dockerfile.frontend
    port: 8501
    depends_on: backend
    env: BACKEND_URL=http://backend:8000
```

---

## 7. External Dependencies

### 7.1 APIs

| Service | Endpoint | Auth | Required |
|---|---|---|---|
| OpenAI | `api.openai.com` | Bearer token | ✅ Yes |
| Semantic Scholar | `api.semanticscholar.org` | API key header (optional) | ❌ Optional |
| SerpAPI | `serpapi.com` | Query param | ❌ Optional |

### 7.2 Key Python Packages

| Package | Purpose |
|---|---|
| `fastapi` | Async web framework |
| `uvicorn` | ASGI server |
| `langchain-core` | Tool/message abstractions |
| `langchain-openai` | OpenAI LLM + Embeddings |
| `langgraph` | State machine agent framework |
| `chromadb` | Vector similarity search |
| `sqlalchemy` + `aiosqlite` | Async ORM for SQLite |
| `pypdf` | PDF text extraction |
| `streamlit` | Frontend framework |
| `httpx` | Async HTTP client |
| `pydantic` | Data validation |

---

## 8. Security Considerations

| Area | Implementation |
|---|---|
| **API Keys** | Stored in `.env`, loaded via `python-dotenv`, excluded from git |
| **CORS** | Configured for `*` origins (restrict in production) |
| **Input Validation** | Pydantic schemas enforce types and constraints on all API inputs |
| **File Upload** | Only `.pdf` files accepted; stored in isolated `data/uploads/` directory |
| **Database** | SQLite is local-only; no network exposure |

---

## 9. Future Architecture Considerations

| Enhancement | Architectural Impact |
|---|---|
| **Multi-user auth** | Add JWT middleware, user-scoped sessions and documents |
| **Scalable vector DB** | Swap ChromaDB for Pinecone/Weaviate (API-compatible change in `vector_db.py`) |
| **Streaming responses** | WebSocket endpoint + LangGraph streaming callbacks |
| **Background ingestion** | Celery/Redis queue for async PDF processing |
| **Observability** | LangSmith tracing for agent runs; Prometheus metrics |
