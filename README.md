# Agentic Deep-Research Copilot

Ask a question about a research paper, follow up in the same chat, and check the cited PDF page. The app uses Gemini to choose tools and write answers. It embeds the papers and searches them on the host CPU. The demo includes five papers on language-model reasoning and retrieval.

Try **“Which two kinds of steps does ReAct interleave? Cite the PDF page.”** Then ask **“How do observations affect the next step?”** Expand **Retrieved passages** and open a cited page to check the answer. Page 1 is the first page in the PDF viewer, including any cover sheet.

![Black and neon-red research notebook with three starter papers and the question composer](docs/notebook.webp)

## Run the demo locally

Use Python 3.12 and a Google AI Studio project with access to a tool-capable model. The tested model is `gemini-3.5-flash-lite`. Check your project's billing tier and available quota before using a key for a public app. [Google AI Studio](https://aistudio.google.com/) · [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing)

```bash
git clone https://github.com/AnshulDas007/Agentic-Deep-Research-Copilot.git
cd Agentic-Deep-Research-Copilot
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
cp -n .env.example .env
chmod 600 .env
```

Set `GOOGLE_API_KEY` in the local `.env`. Start Streamlit, then open the displayed localhost URL. The first visit downloads the five PDFs and the embedding model. The API starts after validating the index. Subsequent starts reuse it while the data directory exists.

```bash
DEMO_MODE=1 EMBEDDED_BACKEND=1 python -m streamlit run frontend/app.py --server.address 127.0.0.1
```

### Personal mode with PDF uploads

Keep the example's `DEMO_MODE=0` and `EMBEDDED_BACKEND=0`. Run the following in two terminals with the project venv active.

```bash
# Terminal 1
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
# Terminal 2
python -m streamlit run frontend/app.py --server.address 127.0.0.1
```

Select **Add a PDF** in the notebook, choose a text-based PDF up to 10 MiB, and select **Index paper**. The library confirms how many passages were indexed. Select **Ask about paper** to open an editable question about that file, then press Enter to send it. Personal mode starts with its own empty library. To seed it with the demo papers too, run `python scripts/ingest_demo.py` before starting the servers. Scanned pages need a text layer. API documentation is available at `http://127.0.0.1:8000/docs`.

## Where the answer comes from

1. FastAPI checks the chat owner and demo limits. SQLite returns the six most recent chat messages.
2. The LangGraph agent asks Gemini whether it needs a tool. For indexed papers, the search tool encodes the question and retrieves five passages from Chroma, each tagged with a filename and PDF page.
3. Gemini receives the passages and can request another tool or answer. The API saves the completed question and answer together. Expand **Retrieved passages** under the answer to read the exact excerpts the agent saw. In demo mode each passage links to its original PDF page. Conversations take their title from the first question.

Academic searches send search terms to Semantic Scholar. Questions, recent history and selected passages go to Google. A public visitor gets temporary access to their own chats. Uploads and SerpAPI web search are disabled in that mode. The API limits a visit to five questions by default, an instance to 30 per UTC day and concurrent demo questions to two. A new browser session gets a new visit, and restarting the API resets its in-memory quota. A question can require multiple model calls.

## Verification

```bash
python -m pip install pytest
python -m pytest -q
DEMO_MODE=1 python scripts/ingest_demo.py
DEMO_MODE=1 python evaluation/retrieval.py
```

On an Apple Silicon Mac with Python 3.12.16, a fresh embedded startup took **60.25 seconds**, including paper and model downloads. A restart with the index already built took **2.98 seconds** in a separate run. The five PDFs produced **623 chunks**. The expected paper appeared in the first five passages for **7 of 7** standalone questions. Both cross-paper questions retrieved both expected sources. The sample is small and several prompts name the paper. Hit@5 measures source retrieval. It does not score the generated answer. The question sheet also includes an academic search, a follow-up and an unanswerable question. [Evaluation questions](evaluation/questions.csv)

All ten offline tests passed. In a three-turn Streamlit test with the configured Gemini model, the initial ReAct answer cited pages 1–2, the follow-up cited pages 6 and 8, and the final answer acknowledged the requested information was absent. The turns took 6.15, 10.34 and 7.07 seconds, respectively. These are individual local measurements. The local upload check retrieved page 1 from a newly uploaded sample. Semantic Scholar returned HTTP 429 during the live check. Its availability is independent of local paper search.

## Project documents

- [Product requirements](Project_Requirement_Doc%28PRD%29.md) covers the users, scope and acceptance checks.
- [Project architecture](Project_Architecture.md) traces ingestion and a chat turn through the code.
- [Deployment guide](FINAL_DEPLOYMENT.md) describes storage, startup, Streamlit configuration and failure recovery.

## Demo sources

The app downloads the authors’ PDFs from arXiv and splits their text for retrieval. All five selected versions carry [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The source pages list all authors and link to the PDFs. The three notebook previews are reduced images of the corresponding first pages, displayed with a crop.

| Citation filename | Paper |
|---|---|
| ReAct.pdf | Yao et al., [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629) |
| Chain_of_Thought_Prompting.pdf | Wei et al., [Chain-of-Thought Prompting Elicits Reasoning in Large Language Models](https://arxiv.org/abs/2201.11903) |
| Tree_of_Thoughts.pdf | Yao et al., [Tree of Thoughts: Deliberate Problem Solving with Large Language Models](https://arxiv.org/abs/2305.10601) |
| Reflexion.pdf | Shinn et al., [Reflexion: Language Agents with Verbal Reinforcement Learning](https://arxiv.org/abs/2303.11366) |
| Self_RAG.pdf | Asai et al., [Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection](https://arxiv.org/abs/2310.11511) |
