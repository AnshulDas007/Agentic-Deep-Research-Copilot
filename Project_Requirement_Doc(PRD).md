# 📋 Product Requirements Document (PRD)

## Agentic Deep-Research Copilot

**Version:** 1.0  
**Last Updated:** February 2026  
**Author:** Anshu  
**Status:** ✅ v1.0 Complete — Active Development

---

## 1. Product Overview

### 1.1 Vision Statement

Build an **AI-powered research assistant** that goes beyond simple retrieval-augmented generation (RAG) by employing an **autonomous agentic workflow**. The system ingests academic PDFs, autonomously searches the web for missing context, and synthesizes findings through a conversational chat interface — enabling researchers to accelerate literature review by 5–10×.

### 1.2 Problem Statement

Researchers and students face three critical pain points:

| Pain Point | Today's Workaround | Cost |
|---|---|---|
| **Information Overload** | Manually reading dozens of PDFs | Hours of time per literature review |
| **Scattered Sources** | Switching between Google Scholar, Semantic Scholar, and web search | Fragmented context and missed connections |
| **Shallow RAG Tools** | Existing tools paste retrieved chunks into a prompt with no reasoning | Answers lack synthesis, citations, and multi-source comparison |

### 1.3 Solution

An **agentic AI system** that:

1. **Ingests** academic PDFs → extracts text → splits into semantic chunks → stores vector embeddings
2. **Autonomously reasons** about user queries via a LangGraph state machine, deciding which tools to use
3. **Chains tools** — knowledge base search, Semantic Scholar API, web search — to gather comprehensive context
4. **Synthesizes** findings into a single, well-cited response across all sources

---

## 2. Target Users

### 2.1 Primary Personas

| Persona | Description | Key Need |
|---|---|---|
| 🎓 **Graduate Researcher** | Writing thesis or research papers | Quick synthesis of uploaded papers with broader academic context |
| 👨‍🔬 **Industry R&D Engineer** | Evaluating technologies from academic literature | Compare methods, verify citation authority, cross-reference with current industry standards |
| 📚 **Student** | Course projects and literature reviews | Understand complex papers and find related work efficiently |

### 2.2 User Stories

| ID | As a... | I want to... | So that... |
|---|---|---|---|
| US-01 | Researcher | Upload multiple PDFs and ask cross-paper questions | I can synthesize findings without reading every page |
| US-02 | Researcher | See which tool the AI used to answer my question | I can trust and verify the response |
| US-03 | Student | Ask "compare method A vs method B" across my uploaded papers | I can quickly build comparison tables for my review |
| US-04 | R&D Engineer | Get citation counts and related work for a topic | I can prioritize high-impact papers |
| US-05 | Any User | Maintain multiple chat sessions with full history | I can organize research by topic |
| US-06 | Any User | See the list of documents I've uploaded and their chunk counts | I know what's in my knowledge base |

---

## 3. Functional Requirements

### 3.1 Document Ingestion

| Req ID | Requirement | Priority |
|---|---|---|
| FR-01 | Upload PDF files via the UI (drag & drop or file browser) | P0 |
| FR-02 | Extract text from all pages using `pypdf` | P0 |
| FR-03 | Split text into ~1,000-character overlapping chunks (200-char overlap) | P0 |
| FR-04 | Generate vector embeddings via OpenAI `text-embedding-3-small` | P0 |
| FR-05 | Store chunks + embeddings in ChromaDB (cosine similarity) | P0 |
| FR-06 | Record document metadata (filename, upload time, chunk count) in SQLite | P0 |
| FR-07 | Display uploaded documents with chunk counts in the sidebar | P1 |

### 3.2 Agentic Chat System

| Req ID | Requirement | Priority |
|---|---|---|
| FR-08 | Conversational chat interface with session management | P0 |
| FR-09 | LangGraph state machine with conditional tool routing | P0 |
| FR-10 | **Tool 1: Knowledge Base Search** — Vector similarity search over ingested PDFs (top-5 results with source + page citations) | P0 |
| FR-11 | **Tool 2: Semantic Scholar Search** — Query academic papers, return title, authors, citation count, abstract | P0 |
| FR-12 | **Tool 3: Web Search** — SerpAPI-powered web search for current information | P1 |
| FR-13 | Multi-step reasoning — agent may chain multiple tool calls before responding | P0 |
| FR-14 | System prompt defines ResearchCopilot persona with behavioral rules | P0 |
| FR-15 | Full conversation history persisted and loaded per session | P0 |

### 3.3 Session Management

| Req ID | Requirement | Priority |
|---|---|---|
| FR-16 | Create new chat sessions | P0 |
| FR-17 | List all sessions (newest first) | P0 |
| FR-18 | Switch between sessions in the sidebar | P0 |
| FR-19 | Delete sessions (cascade deletes all messages) | P0 |
| FR-20 | Persist sessions across page reloads | P0 |

### 3.4 Frontend (Streamlit)

| Req ID | Requirement | Priority |
|---|---|---|
| FR-21 | Premium dark-themed UI with glassmorphism and gradient effects | P1 |
| FR-22 | Sidebar: brand logo, session list, PDF uploader, document library | P0 |
| FR-23 | Chat area: styled message bubbles, onboarding screen for new users | P0 |
| FR-24 | Loading spinner during AI processing | P0 |
| FR-25 | Responsive layout with custom scrollbar styling | P2 |

---

## 4. Non-Functional Requirements

| Category | Requirement | Target |
|---|---|---|
| **Performance** | Chat response latency (including tool calls) | < 15 seconds for single-tool queries |
| **Scalability** | Number of PDFs per instance | 50+ documents, 10,000+ chunks |
| **Reliability** | Graceful error handling for API failures | Tool failures surfaced to user transparently |
| **Security** | API keys stored in `.env`, not committed to git | No secrets in source code |
| **Compatibility** | Python version support | 3.10+ (tested on 3.14) |
| **Deployment** | Docker Compose for multi-container orchestration | Single `docker-compose up` setup |
| **Maintainability** | Clean separation of concerns (API / Agent / Database / Ingestion) | Modular, documented codebase |

---

## 5. Technical Constraints

| Constraint | Details |
|---|---|
| **LLM Provider** | OpenAI GPT-4o (required API key) |
| **Embedding Model** | OpenAI `text-embedding-3-small` (1536 dimensions) |
| **Vector Store** | ChromaDB with persistent local storage |
| **Relational DB** | SQLite via async SQLAlchemy (`aiosqlite`) |
| **Agent Framework** | LangGraph + LangChain for state machine orchestration |
| **Frontend** | Streamlit (Python-only, no custom JS build step) |
| **Backend** | FastAPI with async/await, Pydantic validation |

---

## 6. Success Metrics

| Metric | Target | Measurement |
|---|---|---|
| **PDF Processing** | 100% text extraction success rate for standard PDFs | Automated testing |
| **Tool Routing Accuracy** | Agent selects appropriate tool(s) for 90%+ of queries | Manual evaluation |
| **Citation Quality** | Source filename + page number included for all KB-sourced claims | Output review |
| **User Satisfaction** | Synthesized answers rated "useful" by users | Qualitative feedback |
| **Uptime** | System runs reliably for multi-hour research sessions | Integration testing |

---

## 7. Scope & Boundaries

### 7.1 In Scope (v1.0)

- ✅ PDF ingestion with text extraction and chunking
- ✅ Three-tool agentic workflow (KB, Semantic Scholar, Web)
- ✅ Conversational chat with session management
- ✅ Premium Streamlit UI with dark theme
- ✅ Docker Compose deployment
- ✅ REST API with Swagger documentation

### 7.2 Out of Scope (Future)

- ❌ Multi-user authentication and authorization
- ❌ Support for non-PDF document types (Word, HTML, etc.)
- ❌ Real-time collaborative research sessions
- ❌ Export research notes to LaTeX, BibTeX, or Zotero
- ❌ Fine-tuned or self-hosted LLM support
- ❌ Advanced analytics dashboard (query trends, tool usage stats)

---

## 8. Risks & Mitigations

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| OpenAI API rate limits during heavy usage | High | Medium | Implement exponential backoff; cache embeddings |
| ChromaDB performance at scale (>100K chunks) | Medium | Low | Monitor query latency; migrate to Pinecone/Weaviate if needed |
| SerpAPI key exhaustion | Low | Medium | Web search is optional; graceful fallback message |
| Python 3.14 compatibility issues | Medium | Low | `_compat.py` patches included; tested on 3.14 |
| PDF parsing failures (scanned/image PDFs) | Medium | Medium | Document limitation; plan OCR support (Tesseract) for v2 |

---

## 9. Release Plan

| Phase | Milestone | Status |
|---|---|---|
| **Phase 1** | Core ingestion + agentic chat | ✅ Complete |
| **Phase 2** | Premium UI with dark theme | ✅ Complete |
| **Phase 3** | Docker deployment | ✅ Complete |
| **Phase 4** | Authentication & multi-user | 🔲 Planned |
| **Phase 5** | Advanced export & analytics | 🔲 Planned |
