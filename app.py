"""Streamlit screen for AI Due Diligence Copilot."""

from pathlib import Path

import streamlit as st

from answer import answer_question
from ingest import UPLOAD_FOLDER, build_knowledge_base, find_documents, get_collection
from search import hybrid_search


st.set_page_config(page_title="AI Due Diligence Copilot", page_icon="🔎", layout="wide")

st.title("AI Due Diligence Copilot")
st.write(
    "Ask questions about a company. Answers come only from the loaded "
    "public documents, and the exact sources are shown below."
)
st.caption("Portfolio prototype using public documents. Not investment advice.")

with st.sidebar:
    st.header("Documents")
    documents = find_documents()
    if documents:
        for document in documents:
            st.write(f"- {document.name}")
    else:
        st.warning("No documents found yet.")

    uploaded_files = st.file_uploader(
        "Add PDF or TXT filings",
        type=["pdf", "txt"],
        accept_multiple_files=True,
    )

    if uploaded_files and st.button("Save uploaded documents"):
        UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
        for uploaded in uploaded_files:
            (UPLOAD_FOLDER / uploaded.name).write_bytes(uploaded.getvalue())
        st.success("Documents saved. Now rebuild the knowledge base.")
        st.rerun()

    if st.button("Build / rebuild knowledge base", type="primary"):
        with st.spinner("Reading documents and building search..."):
            try:
                result = build_knowledge_base()
                st.success(
                    f"Ready: {result['stored']} searchable chunks from "
                    f"{len(result['documents'])} document(s)."
                )
            except Exception as error:
                st.error(str(error))

    try:
        chunk_count = get_collection().count()
    except Exception:
        chunk_count = 0

    # First run on a fresh deploy: build once from the included public filings.
    if chunk_count == 0 and documents:
        with st.spinner("First run: reading Oracle filings and building search..."):
            try:
                chunk_count = build_knowledge_base()["stored"]
            except Exception as error:
                st.error(str(error))

    st.metric("Searchable chunks", chunk_count)


preset_questions = {
    "Executive summary": (
        "Give an executive summary of this company: what it does, how it "
        "makes money, recent performance, main risks, and growth opportunities."
    ),
    "Top risks": "What are the company's biggest risks and risk factors?",
    "Growth opportunities": (
        "What growth opportunities, strategic priorities, and future plans "
        "does the company describe?"
    ),
}

if "question" not in st.session_state:
    st.session_state.question = ""

columns = st.columns(3)
for column, (label, preset) in zip(columns, preset_questions.items()):
    if column.button(label, use_container_width=True):
        st.session_state.question = preset

question = st.text_area(
    "Ask a question",
    key="question",
    placeholder="Example: What are the company's biggest risks?",
    height=90,
)

if st.button("Ask", type="primary"):
    if not question.strip():
        st.warning("Please type a question first.")
    else:
        with st.spinner("Searching the documents..."):
            results = hybrid_search(question.strip(), limit=5)

        if not results:
            st.warning(
                "No searchable documents yet. Click "
                "'Build / rebuild knowledge base' in the left sidebar first."
            )
        else:
            st.subheader("Answer")
            st.markdown(answer_question(question.strip(), results))

            st.subheader("Sources used")
            for index, result in enumerate(results, start=1):
                title = (
                    f"Source {index}: {result['document']}, page {result['page']} "
                    f"(score {result['final_score']})"
                )
                with st.expander(title):
                    st.write(result["text"])
