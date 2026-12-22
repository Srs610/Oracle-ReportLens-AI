# Build it yourself (beginner steps)

This is the exact path used to build this project on a Mac. Anyone can repeat it with another public company.

## 1. Pick one company and 3 public documents

- Latest annual report (Form 10-K)
- Latest quarterly report (Form 10-Q)
- One investor or earnings presentation

Get them from the company's Investor Relations page or SEC EDGAR. Oracle sources used here are listed in [ORACLE_SOURCES.md](ORACLE_SOURCES.md). Use public documents only — no private or employer data.

## 2. Set up the project

Install VS Code and Python 3.13, open this folder in VS Code, then in Terminal:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Expected: tests pass. Use Python 3.13 — on Python 3.15, pip resolved an old ChromaDB that broke with new Pydantic. `tokenizers<1` is pinned for a similar version break.

## 3. Load the documents

Put PDF or TXT filings in `data/sample_docs/`, then:

```bash
python ingest.py
```

Expected: "Knowledge base built successfully" with a chunk count (Oracle: 560 chunks). This creates a local `chroma_db/` folder — never upload that, `.venv/`, or `.env` to GitHub.

## 4. Test search before the screen

```bash
python search.py
```

Check the top result is actually about the question and shows document + page. If search is wrong, the app answer will be wrong too.

## 5. Run the app

```bash
python -m streamlit run app.py
```

On Macs with Anaconda, `python -m streamlit` makes sure the project environment launches the app. Try the preset buttons, then ask your own questions. Open Source 1 and verify the cited page supports the answer.

## 6. Test like a BA (this is the important part)

Ask the 20 questions in [TEST_QUESTIONS.md](TEST_QUESTIONS.md). Judge each answer against its cited page:

- **Correct** — answer matches and the source supports it
- **Partly correct** — related but vague or incomplete
- **Wrong** — off-topic, unsupported, or invented

Include trick questions that must be refused, like future stock price and private customer data. Record the measured score honestly — see [TEST_RESULTS.md](TEST_RESULTS.md). Baseline here was 10/20 fully supported; after retrieval fixes it reached 15/20.

## 7. Improve retrieval

Broad questions ("main customers", "future outlook") often retrieve boilerplate. Fixes that worked here, in `core.py` and `search.py`:

- Expand questions into filing language ("main customers" → also search "global customer base")
- Penalise segment, audit, and governance boilerplate passages
- Prefer varied pages in the top results instead of near-duplicates

Re-run the same 20 questions and compare scores. Do not change the test to make the score look better.

## 8. Publish

- Upload separated files to GitHub (README at repo root), never a ZIP, never `chroma_db/`, `.venv/`, or `.env`
- Deploy `app.py` on Streamlit Community Cloud
- Put the live demo link at the top of the README
- State the honest scope: public-document prototype, not investment advice
