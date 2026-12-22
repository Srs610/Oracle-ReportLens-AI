# AI Due Diligence Copilot

Ask plain-English questions about a company and get answers only from its public filings, with the exact document and page shown for every source.

**Live demo:** coming soon (Streamlit Community Cloud)

> Portfolio prototype built with public documents. Not a real company deployment and not investment advice.

![Demo: ask a question, get a cited answer](assets/demo.svg)

Want to build this yourself? Follow [docs/BUILD_IT_YOURSELF.md](docs/BUILD_IT_YOURSELF.md) — the exact beginner steps used here, including the version problems and how they were fixed.

## What it does

- Loads 3 public Oracle documents: FY2026 Form 10-K, Q2 FY27 Form 10-Q, and Q2 FY27 earnings slides (560 searchable chunks)
- Answers questions like "What are the biggest risk factors?" or "How did revenue change recently?"
- Shows Source 1–5 with document name, page number, and score, so every answer can be checked
- Preset buttons: Executive summary, Top risks, Growth opportunities
- Refuses questions the filings cannot answer, such as future stock price or private customer data

## How it works

1. **Ingest** (`ingest.py`) — reads PDFs page by page, splits text into chunks, stores embeddings + metadata in ChromaDB
2. **Hybrid search** (`search.py`) — combines semantic (embedding) search with BM25 keyword search
3. **Reranking** (`core.py`) — merges candidates, expands questions into filing language (e.g. "main customers" also searches "global customer base"), penalises segment/audit/governance boilerplate, and prefers varied pages
4. **Answer** (`answer.py`) — without an API key, returns source-backed passages with citations; with an optional LLM key, writes a short summary using only the retrieved sources

Built with Python, Streamlit, and ChromaDB.

## Measured test results

I tested 20 manual questions and judged each answer against its cited PDF page: Correct / Partly correct / Wrong. Full table in [docs/TEST_RESULTS.md](docs/TEST_RESULTS.md).

| Version | Fully supported | Partly correct | Wrong |
| --- | --- | --- | --- |
| Baseline | 10/20 | 9 | 1 |
| Retrieval v2 | **15/20** | 5 | 0 |

What I learned: specific finance, risk, and competitor questions worked well from the start. Broad overview and outlook questions failed first because they retrieved segment, audit, and governance boilerplate. Query expansion plus boilerplate penalty fixed most of them. Executive-summary style questions are still partly correct without an LLM writing the final bullets.

## Run it locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python ingest.py
python -m streamlit run app.py
```

Note: use Python 3.13. On Python 3.15, pip resolved an old ChromaDB that broke with new Pydantic; `tokenizers<1` is pinned for the same reason. On Macs with Anaconda, use `python -m streamlit` so the project environment launches the app.

## Sources

Official Oracle filing details and links: [docs/ORACLE_SOURCES.md](docs/ORACLE_SOURCES.md)

## Limits

- One company, 3 documents, extractive answers by default
- No stock prediction, no private data, no investment advice
- Next version ideas: LLM-written cited summaries, a second company for comparison, and section-aware chunking
