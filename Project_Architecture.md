# Project architecture

```mermaid
flowchart LR
    Browser --> UI[Streamlit]
    UI --> API[FastAPI]
    API --> DB[(SQLite)]
    API --> Agent[LangGraph]
    Agent <--> Gemini
    Agent --> Search[Paper search]
    Search --> Embed[FastEmbed on CPU]
    Embed --> Chroma[(Chroma)]
    Agent --> Scholar[Semantic Scholar]
    PDFs[PDF pages] --> Chunk[Split and label]
    Chunk --> Embed
    Chunk --> DB
```

## Follow a question through the code

1. The Streamlit session generates a random visitor token in demo mode. The Python HTTP client sends it with requests to private FastAPI. The browser never needs the Gemini key.
2. FastAPI hashes the token and checks the requested session. A separate SQLite ownership table also works with databases created before demo mode. Quota checks happen before inference.
3. The agent builds a prompt from the system instructions, six recent user/assistant messages and the new question. A LangGraph conditional edge reads the model's tool calls. With calls, the tool node runs them and returns observations to the model. After two tool rounds the agent must answer from the evidence already returned. A final text response ends the graph. The default step limit is eight and the whole turn has a 120-second deadline.
4. The local search tool embeds the question and requests five cosine neighbors. Each result includes source text and the PDF page. Semantic Scholar supplies paper metadata when available. Personal mode can optionally enable SerpAPI with its own key.
5. The paper tool returns two representations of the same search: formatted context for Gemini and structured passages for the UI. SQLite saves the question, answer and any distinct retrieved passages in one transaction. An optional row in the message_evidence table holds the snapshot. Older answers display normally. Session deletion cascades to the saved passages.

Code entry points are [API routes](backend/api/routes.py), [the graph](backend/core/agent.py), [tools](backend/core/tools.py) and [the UI client](frontend/api_client.py).

## Follow a paper into the index

The document loader extracts text page by page with pypdf. The recursive splitter creates passages of up to 1,000 characters with up to 200 characters of overlap. Each chunk retains the source filename and one-based PDF page. The notebook uses that page number in the demo paper’s `#page=` link. Both indexing and querying use the same local BGE model. Its 384-number vector represents the passage for similarity search.

Chroma stores the vectors, text, filename and page. SQLite stores the document summary, sessions, messages and ownership hashes. On startup the ingestion command compares every expected paper's SQLite count with its actual Chroma IDs. The Chroma collection records the embedding provider and model. A model change requires a fresh paired index and metadata database. [Ingestion](backend/ingestion/chunker.py) · [Index checks](backend/ingestion/demo.py) · [Storage](backend/database/vector_db.py)

## Hosting and trade-offs

Streamlit handles the public UI. In embedded mode it runs the ingestion command in a subprocess, then starts Uvicorn on loopback and verifies the service identity and mode. Ingestion failure or an unresponsive backend stops the UI with a visible error. For local development the same API and UI can run in separate terminals. [Bootstrap](frontend/bootstrap.py)

SQLite makes it easy to look up a chat or count a document's chunks. Chroma answers a different question, which passages are closest in meaning. Local embeddings save a remote call for each indexing batch but add CPU work and a model download at startup. LangGraph allows a second search when the first passage is insufficient, at the cost of additional model calls. These trade-offs matter more for this five-paper project than adding a separate database service.

The quota and concurrency counters live in one API process. Browser session tokens give anonymous visitors isolated chats without accounts. Lost tokens cannot recover old public chats. Chroma always returns its nearest passages, even for an unrelated question. A citation still needs a person to check that the retrieved text actually supports the answer.
