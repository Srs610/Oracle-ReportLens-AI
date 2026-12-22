"""Read PDF/TXT documents, chunk them, and store them in ChromaDB."""

from __future__ import annotations

from pathlib import Path

import chromadb
import pymupdf as fitz  # PyMuPDF

from core import Chunk, chunk_text


PROJECT_FOLDER = Path(__file__).resolve().parent
SAMPLE_FOLDER = PROJECT_FOLDER / "data" / "sample_docs"
UPLOAD_FOLDER = PROJECT_FOLDER / "data" / "uploads"
DATABASE_FOLDER = PROJECT_FOLDER / "chroma_db"
COLLECTION_NAME = "company_filings"


def get_collection():
    """Open (or create) the local ChromaDB collection."""
    client = chromadb.PersistentClient(path=str(DATABASE_FOLDER))
    return client.get_or_create_collection(name=COLLECTION_NAME)


def read_pdf(path: Path) -> list[Chunk]:
    chunks: list[Chunk] = []
    with fitz.open(path) as pdf:
        for page_index, page in enumerate(pdf, start=1):
            chunks.extend(chunk_text(page.get_text(), path.name, page_index))
    return chunks


def read_text_file(path: Path) -> list[Chunk]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    # Treat separated sections as pages so citations still make sense.
    sections = [section.strip() for section in text.split("\n---\n") if section.strip()]
    if not sections:
        sections = [text]

    chunks: list[Chunk] = []
    for page_number, section in enumerate(sections, start=1):
        chunks.extend(chunk_text(section, path.name, page_number))
    return chunks


def find_documents() -> list[Path]:
    documents: list[Path] = []
    for folder in (SAMPLE_FOLDER, UPLOAD_FOLDER):
        if folder.exists():
            documents.extend(sorted(folder.glob("*.pdf")))
            documents.extend(sorted(folder.glob("*.txt")))
    return documents


def build_knowledge_base(reset: bool = True) -> dict:
    """Build the searchable knowledge base from all loaded documents."""
    documents = find_documents()
    if not documents:
        raise FileNotFoundError(
            "No PDF or TXT files found. Add documents to data/sample_docs first."
        )

    all_chunks: list[Chunk] = []
    for document in documents:
        if document.suffix.lower() == ".pdf":
            all_chunks.extend(read_pdf(document))
        else:
            all_chunks.extend(read_text_file(document))

    if not all_chunks:
        raise ValueError(
            "Documents were found, but no readable text was extracted. "
            "Use a text-based PDF from the company or SEC EDGAR."
        )

    client = chromadb.PersistentClient(path=str(DATABASE_FOLDER))
    if reset:
        try:
            client.delete_collection(COLLECTION_NAME)
        except Exception:
            pass
    collection = client.get_or_create_collection(name=COLLECTION_NAME)

    # ChromaDB creates embeddings automatically with its default model.
    # The first run may download that small model, so it can take a minute.
    batch_size = 100
    for start in range(0, len(all_chunks), batch_size):
        batch = all_chunks[start : start + batch_size]
        collection.upsert(
            ids=[chunk.chunk_id for chunk in batch],
            documents=[chunk.text for chunk in batch],
            metadatas=[
                {
                    "document": chunk.document,
                    "page": chunk.page,
                    "chunk_number": chunk.chunk_number,
                }
                for chunk in batch
            ],
        )

    return {
        "documents": [document.name for document in documents],
        "chunks": len(all_chunks),
        "stored": collection.count(),
    }


if __name__ == "__main__":
    result = build_knowledge_base()
    print("Knowledge base built successfully")
    print("Documents:", ", ".join(result["documents"]))
    print("Chunks created:", result["chunks"])
    print("Chunks stored:", result["stored"])
