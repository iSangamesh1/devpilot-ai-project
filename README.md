# DevPilot AI

A RAG assistant with a LangGraph agent for developer documentation (Serverless Framework, Terraform, AWS Lambda).

- Answers questions **from the docs only**, with citations, and says "I don't know" when the docs don't cover the question.
- **Drafts `serverless.yml` / Terraform snippets** on request, and waits for a **human to approve** before returning them.
- Has a FastAPI backend and a small React chat UI.

> Learning project. The four documents in `docs/` are short summaries I wrote for testing, not official documentation.

## How it works

```mermaid
flowchart LR
  Q["Question"] --> D{"decide"}
  D -- "asks for a config" --> DR["draft_config tool"] --> AP{"human approval"} --> OUT["Config returned"]
  D -- "a question" --> R["retrieve top 3 chunks"] --> G{"docs relevant?"}
  G -- "no" --> N["I don't know"]
  G -- "yes" --> GEN["generate answer"] --> C{"answer supported?"}
  C -- "yes" --> ANS["Answer with citations"]
  C -- "no" --> N
```

1. **Ingest:** Markdown docs are split by heading, embedded with `nomic-embed-text`, and stored in ChromaDB with source and heading metadata.
2. **Retrieve:** the question is embedded and the 3 most similar chunks are returned.
3. **Agent (LangGraph):** a `decide` step uses tool calling to choose between answering and drafting a config. Answers pass a relevance check before generation and a support check after it.
4. **Human in the loop:** drafted configs pause at an `interrupt` and resume when the user approves or rejects.
5. **API and UI:** `POST /ask` and `POST /approve` (FastAPI), plus a React chat page.

## Tech stack
Python, ChromaDB, Ollama (`nomic-embed-text` embeddings), Groq (`gpt-oss-120b`), LangChain, LangGraph, FastAPI, React (Vite).

## Run it

**Prerequisites:** Python 3.11+, Node.js 18+, [Ollama](https://ollama.com) (installed and running), and a free [Groq](https://console.groq.com) API key.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

ollama pull nomic-embed-text          # embeddings (used for ingestion and search)

cp .env.example .env                  # then put your GROQ_API_KEY in .env
```

Start the backend (the first run builds the vector database from `docs/`):
```bash
uvicorn api:api --reload              # API docs at http://127.0.0.1:8000/docs
```

Start the UI in a second terminal:
```bash
cd devpilot-ui
npm install
npm run dev
```

To run the LLM locally instead of Groq, set `USE_OLLAMA=1` in `.env` and run `ollama pull llama3.2`.

## Evaluation
I built a 29-question test set (`eval_set.json`: 23 answerable, 6 that the docs do not answer, such as "How do I enable provisioned concurrency?") and measured retrieval separately from answers.

| Experiment | Result |
|---|---|
| Retrieval: right chunk in the top 3 (vector search) | 23/23 |
| Retrieval: right chunk ranked first | Vector 22/23, vector + cross-encoder reranker 21/23, hybrid BM25 + vector 21/23 |
| Tightening the prompt (initial 14-question set) | Invented answers on out-of-scope questions removed: 12/14 to 14/14 |
| LangChain version with `llama3.2` (answers) | 28/29 |
| Agent without checks, `gpt-oss-20b` (answers) | 27/29 |

The retrieval rows can be reproduced with `experiments/compare.py`; the others were measured during development. Reranking and hybrid search gave no gain on this small corpus, so the app uses plain vector search. The full agent (with relevance and support checks) was not fully scored because of free-tier request limits.

```bash
pip install -r requirements-experiments.txt
python experiments/ingest.py           # builds the vector database for the experiments
python experiments/eval_simple.py      # retrieval and answer checks (plain Python pipeline)
python experiments/compare.py          # vector vs reranker vs hybrid retrieval
python agent_eval.py                   # scores the full agent (uses Groq requests)
```

## Project layout
```
api.py                        FastAPI backend (/ask, /approve)
agent.py                      LangGraph agent with the human-approval pause
agent_graph.py                agent steps, routing and the config-drafting tool
retrieval.py                  LangChain retriever, prompt and Chroma store
agent_eval.py                 scores the agent on eval_set.json
eval_set.json                 29 test questions
docs/                         sample documents
experiments/                  the pipeline built from scratch, plus retrieval experiments
devpilot-ui/                  React chat UI
requirements.txt              app dependencies
requirements-experiments.txt  extra dependencies for experiments/
.env.example                  settings template (copy to .env)
```

## Limitations
- Small corpus (4 pages, 27 chunks), so results are an indication, not proof.
- Answer checks use keyword matching, which can miss correct answers in different words.
- Approval state is held in memory, so it is lost when the server restarts.
- Free-tier LLM limits restrict how often the full agent can be evaluated.

## Possible next steps
Persistent approval state (database), streaming responses, tracing, a larger document set, and an LLM-based faithfulness check.
