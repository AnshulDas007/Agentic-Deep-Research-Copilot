# 🔬 Agentic Deep-Research Copilot

**Accelerate academic research 10× with an AI agent that reads your papers, finds new ones, and synthesizes everything.**

An intelligent agentic system that ingests academic PDFs, autonomously decides which research tools to use, chains multiple searches together, and delivers comprehensive, multi-source answers — powered by a **LangGraph state machine**, not a simple RAG pipeline.

---

## 🏗️ Architecture

```
┌─────────────────┐           ┌──────────────────┐           ┌─────────────────────┐
│  Streamlit App   │  HTTP     │   FastAPI API     │           │    LangGraph Agent   │
│  (Chat + Upload) │ ◄──────► │   (REST Gateway)  │ ────────► │    (GPT-4o + Tools)  │
└─────────────────┘           └────────┬─────────┘           └──────────┬──────────┘
                                       │                        ┌───────┼───────┐
                                       │                        ▼       ▼       ▼
                              ┌────────▼─────────┐       ┌──────┐ ┌──────┐ ┌──────┐
                              │     SQLite        │       │  KB  │ │ Sem. │ │ Web  │
                              │   (Sessions,      │       │Search│ │Scholar│ │Search│
                              │    Messages,      │       └──┬───┘ └──────┘ └──────┘
                              │    Documents)      │          │
                              └──────────────────┘    ┌──────▼───────┐
                                                      │   ChromaDB   │
                                                      │  (Vectors)   │
                                                      └──────────────┘
```

**Tech Stack:** FastAPI • LangGraph • LangChain • OpenAI GPT-4o • ChromaDB • SQLite • Streamlit • Docker Compose

---

## ✨ What Makes It "Agentic"?

Traditional RAG retrieves chunks and pastes them into a prompt. This system uses a **LangGraph state machine** that gives the AI agent autonomy to:

1. **Decide which tool to use** — The agent reads your question and decides whether to search your uploaded papers, query Semantic Scholar for citation data, or perform a live web search.
2. **Chain multiple tools** — If the knowledge base doesn't have enough context, the agent will automatically call additional tools before responding.
3. **Synthesize across sources** — The agent combines findings from local PDFs, academic databases, and web results into a single, sourced answer.

---

## 🤖 AI Agent System

```
User Query ──► Agent Node (GPT-4o) ──► Tool Calls? ──► YES ──► Execute Tools ──► Back to Agent
                                           │
                                           NO ──► Return Final Answer
```

| Agent Component | Role |
|---|---|
| 🔍 **Knowledge Base Search** | Vector similarity search over your uploaded PDFs (ChromaDB) |
| 📚 **Semantic Scholar Search** | Find related papers, citation counts, and abstracts |
| 🌐 **Web Search** | Live web search via SerpAPI for current information |
| 🧠 **ResearchCopilot Persona** | System prompt enforcing citation discipline and synthesis |

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+** (tested on 3.14)
- **OpenAI API key** ([get one here](https://platform.openai.com/api-keys))

### 1. Clone & Setup

```bash
git clone <your-repo-url>
cd agentic-research-copilot

# Create virtual environment
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

# Install all dependencies
pip install -r requirements-backend.txt
pip install -r requirements-frontend.txt
```

### 2. Configure Environment

```bash
# Edit the .env file and add your API keys:

# Required
OPENAI_API_KEY=sk-your-openai-key-here

# Optional — enables web search tool
SERPAPI_API_KEY=your-serpapi-key-here

# Optional — higher rate limits for Semantic Scholar
SEMANTIC_SCHOLAR_API_KEY=your-key-here
```

### 3. Run the Application

```bash
# Terminal 1: FastAPI backend
uvicorn backend.main:app --reload --port 8000

# Terminal 2: Streamlit frontend
streamlit run frontend/app.py
```

### 4. Open the App

Visit **http://localhost:8501** → Upload a paper → Start asking questions!

---

## 🐳 Docker Deployment

```bash
docker-compose up --build
```

| Service | Port | Description |
|---|---|---|
| Backend | `8000` | FastAPI API server |
| Frontend | `8501` | Streamlit UI |

---

## 📱 Features

| Feature | Description |
|---|---|
| 📄 **PDF Ingestion** | Upload PDFs → text extraction → semantic chunking → vector embeddings |
| 💬 **Agentic Chat** | Multi-step reasoning with autonomous tool selection |
| 📚 **Academic Search** | Semantic Scholar integration for papers, citations, and abstracts |
| 🌐 **Web Search** | SerpAPI-powered search for current information |
| 🗂️ **Session Management** | Multiple chat sessions with full history persistence |
| 📊 **Document Library** | View all uploaded documents and their chunk counts |
| 🎨 **Premium UI** | Dark-themed glassmorphism design with animations |
| 🚀 **Onboarding** | Guided welcome screen for new users |

---

## 📁 Project Structure

```
agentic-research-copilot/
├── backend/                # ⚙️ FastAPI Backend
│   ├── main.py                    # App entry point
│   ├── _compat.py                 # Python 3.14 compatibility patch
│   ├── api/
│   │   ├── routes.py              # REST endpoints (/upload, /chat, /sessions)
│   │   └── schemas.py             # Pydantic request/response models
│   ├── core/
│   │   ├── agent.py               # LangGraph state machine & orchestrator
│   │   ├── tools.py               # Tool definitions (KB, Semantic Scholar, Web)
│   │   └── prompts.py             # System prompt & persona instructions
│   ├── database/
│   │   ├── vector_db.py           # ChromaDB wrapper (add, query, count)
│   │   └── relational_db.py       # SQLAlchemy models (sessions, messages, docs)
│   └── ingestion/
│       ├── document_loader.py     # PDF text extraction via pypdf
│       └── chunker.py             # Text splitting + embedding generation
├── frontend/               # 🖥️ Streamlit Frontend
│   ├── app.py                     # Main UI (sidebar + chat area)
│   ├── api_client.py              # HTTP client for backend APIs
│   └── components.py              # Reusable widgets (sessions, uploader, chat)
├── data/                   # 🗄️ Runtime Data (git-ignored)
│   ├── chroma_db/                 # ChromaDB persistent storage
│   ├── app.db                     # SQLite database
│   └── uploads/                   # Uploaded PDF files
├── docs/                   # 📄 Documentation
│   ├── PRD.md                     # Product Requirements Document
│   └── ARCHITECTURE.md            # System Architecture Document
├── .env                           # 🔐 API keys & configuration
├── docker-compose.yml             # 🐳 Multi-container orchestration
├── requirements-backend.txt
├── requirements-frontend.txt
└── README.md
```

---

## 🔌 API Endpoints

The backend exposes a REST API at `http://localhost:8000`. Interactive docs at `/docs` (Swagger UI).

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Health check |
| `POST` | `/api/upload` | Upload and process a PDF |
| `POST` | `/api/chat` | Send a message to the AI agent |
| `POST` | `/api/sessions` | Create a new chat session |
| `GET` | `/api/sessions` | List all chat sessions |
| `GET` | `/api/sessions/{id}/messages` | Get messages for a session |
| `DELETE` | `/api/sessions/{id}` | Delete a session |
| `GET` | `/api/documents` | List all indexed documents |
| `GET` | `/docs` | Auto-generated Swagger UI |

---

## ⚙️ Configuration

All configuration is via environment variables in `.env`:

| Variable | Required | Default | Description |
|---|---|---|---|
| `OPENAI_API_KEY` | ✅ | — | OpenAI API key for GPT-4o and embeddings |
| `SERPAPI_API_KEY` | ❌ | — | Enables the web search tool |
| `SEMANTIC_SCHOLAR_API_KEY` | ❌ | — | Higher rate limits for Semantic Scholar |
| `CHROMA_PERSIST_DIR` | ❌ | `data/chroma_db` | ChromaDB storage directory |
| `SQLITE_DB_PATH` | ❌ | `data/app.db` | SQLite database file path |
| `UPLOAD_DIR` | ❌ | `data/uploads` | Directory for uploaded PDFs |
| `BACKEND_HOST` | ❌ | `0.0.0.0` | Backend server host |
| `BACKEND_PORT` | ❌ | `8000` | Backend server port |

---

## 📖 Usage Guide

### 1. Upload a Research Paper

1. Use the **📁 Upload Papers** section in the sidebar
2. Drag & drop a PDF or click **Browse files**
3. Click **⬆️ Process & Index PDF**
4. The system extracts text, splits into ~1000-char chunks, generates embeddings, and stores in ChromaDB

### 2. Ask Research Questions

```
"Compare mechanical vs. chemical biomass pretreatment methods"
```

The agent will:
- 🔍 Search your uploaded papers for methodology sections
- 📚 Query Semantic Scholar for citation data on key papers
- 🌐 Optionally web-search for current industry standards
- ✍️ Synthesize everything into a comprehensive, cited answer

### 3. Manage Sessions

- Click **➕ New Chat** to start fresh
- Switch between sessions in the sidebar
- Delete sessions with the 🗑️ icon
- Full history persisted across page reloads

---

## 🔧 Troubleshooting

| Issue | Solution |
|---|---|
| ChromaDB error on Python 3.14 | The included `_compat.py` patches this automatically — run via `backend.main` |
| "Cannot reach backend" | Make sure backend is running on port 8000 before starting frontend |
| Chat returns errors | Verify `OPENAI_API_KEY` is valid with sufficient credits |
| Web search unavailable | Set `SERPAPI_API_KEY` in `.env` (optional feature) |



