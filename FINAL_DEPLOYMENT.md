# Deployment guide

The deployment branch runs the existing Streamlit UI and FastAPI backend together on one host. Google AI Studio supplies Gemini inference. A local BGE embedding model searches five CC BY research papers. The local startup described here exercises the same entry point intended for Streamlit Community Cloud.

## Prepare and verify

1. Follow the README to create a Python 3.12 venv, install the pinned requirements and configure the local key. Google AI Studio must list the selected model for that project.
2. Run the offline test suite. Start the embedded demo and verify the first question and a follow-up. Check cited pages against the linked PDFs.
3. Open a second independent Streamlit session. It should show a fresh chat and the same five papers. Uploads should be hidden. The tests also check ownership and upload restrictions directly at the API.
4. Run the retrieval evaluation. A warm restart should verify the same counts without adding chunks. Record local timing separately from hosting timing.

To time a new installation without touching existing data, run this in the activated venv from the repository root. Open the displayed Streamlit URL to trigger initialization.

```bash
trial=$(mktemp -d "$PWD/.deploy-test.XXXXXX")
SQLITE_DB_PATH="$trial/app.db" CHROMA_PERSIST_DIR="$trial/chroma" \
DEMO_DOCS_DIR="$trial/papers" EMBEDDING_CACHE_DIR="$trial/models" \
UPLOAD_DIR="$trial/uploads" DEMO_MODE=1 EMBEDDED_BACKEND=1 \
python -m streamlit run frontend/app.py --server.address 127.0.0.1
```

## Streamlit Community Cloud configuration

For a future public release, select this repository, branch `deployment`, entry point `frontend/app.py` and Python 3.12. Configure the following in the app's Advanced settings. Use a dedicated key from a project whose free tier and model access you have verified in AI Studio. The app's request caps do not measure charges. [Streamlit deployment](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) · [Google project limits](https://ai.google.dev/gemini-api/docs/rate-limits)

```toml
GOOGLE_API_KEY = "replace-in-streamlit-secrets"
LLM_PROVIDER = "gemini"
LLM_MODEL = "gemini-3.5-flash-lite"
EMBEDDING_PROVIDER = "local"
DEMO_MODE = "1"
EMBEDDED_BACKEND = "1"
MAX_QUESTIONS_PER_VISITOR = "5"
DAILY_QUERY_LIMIT = "30"
AGENT_MAX_STEPS = "8"
LLM_MAX_TOKENS = "1024"
```

On the first visit, check the host logs for five positive chunk counts. FastAPI binds to 127.0.0.1 and verifies the corpus during startup. The UI checks the backend's identity, mode and availability. Before sharing a public link, check a real question from a fresh visitor session, another after a host restart, and the project's quota dashboard. Hosted cold-start timing and storage lifetime must be measured on the host.

## Data and recovery

| Setting | Default |
|---|---|
| Demo SQLite, vectors and paper downloads | `data/demo/{app.db,chroma,papers}` |
| Personal SQLite, vectors and uploads | `data/local_v2/{app.db,chroma,uploads}` |
| Shared CPU model cache | `data/models` |
| Private embedded API | `127.0.0.1:8000`, configurable with `BACKEND_PORT` |

If an index is incomplete or its embedding model changed, choose fresh `SQLITE_DB_PATH` and `CHROMA_PERSIST_DIR` paths together, then rerun ingestion. Keep previous directories for rollback. PDF downloads, caches and application data are ignored by Git and Docker. A provider 429 requires waiting for quota to become available. Academic search can also be rate-limited independently. If startup fails, inspect the server log for the failed download, count mismatch, unavailable port or missing model configuration, correct it and restart.

Docker Compose is optional for personal mode. It uses two non-root containers, a named data volume and loopback host ports. Only the backend receives the key. Build and runtime verification require a local Docker installation. Community Cloud uses the root Python requirements and does not need Docker.
