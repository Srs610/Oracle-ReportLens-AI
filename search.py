"""Hybrid search: semantic search + BM25 keyword search + reranking."""

from __future__ import annotations

from core import bm25_scores, expand_query, rerank_results
from ingest import get_collection


def hybrid_search(question: str, limit: int = 5) -> list[dict]:
    collection = get_collection()
    total = collection.count()
    if total == 0:
        return []

    candidate_count = min(25, total)
    search_question = expand_query(question)

    # 1) Semantic search: finds passages with similar meaning.
    semantic = collection.query(
        query_texts=[search_question],
        n_results=candidate_count,
        include=["documents", "metadatas", "distances"],
    )

    candidates: dict[str, dict] = {}
    ids = semantic.get("ids", [[]])[0]
    documents = semantic.get("documents", [[]])[0]
    metadatas = semantic.get("metadatas", [[]])[0]
    distances = semantic.get("distances", [[]])[0]

    for chunk_id, text, metadata, distance in zip(ids, documents, metadatas, distances):
        candidates[chunk_id] = {
            "id": chunk_id,
            "text": text,
            "document": metadata.get("document", "Unknown document"),
            "page": int(metadata.get("page", 1)),
            "distance": float(distance),
            "bm25_score": 0.0,
        }

    # 2) BM25 keyword search over every stored chunk.
    stored = collection.get(include=["documents", "metadatas"])
    stored_ids = stored.get("ids", [])
    stored_documents = stored.get("documents", [])
    stored_metadatas = stored.get("metadatas", [])
    scores = bm25_scores(search_question, stored_documents)

    keyword_ranked = sorted(
        zip(stored_ids, stored_documents, stored_metadatas, scores),
        key=lambda item: item[3],
        reverse=True,
    )[:candidate_count]

    for chunk_id, text, metadata, score in keyword_ranked:
        if score <= 0:
            continue
        if chunk_id not in candidates:
            candidates[chunk_id] = {
                "id": chunk_id,
                "text": text,
                "document": metadata.get("document", "Unknown document"),
                "page": int(metadata.get("page", 1)),
                "distance": None,
                "bm25_score": float(score),
            }
        else:
            candidates[chunk_id]["bm25_score"] = float(score)

    # Fill BM25 scores for semantic-only candidates too.
    score_by_id = dict(zip(stored_ids, scores))
    for chunk_id, item in candidates.items():
        if item["bm25_score"] == 0.0:
            item["bm25_score"] = float(score_by_id.get(chunk_id, 0.0))

    # 3) Rerank the merged candidates and keep the best results.
    return rerank_results(search_question, list(candidates.values()), limit=limit)


if __name__ == "__main__":
    test_question = "What are the company's biggest risks?"
    for result in hybrid_search(test_question):
        print(f"\nScore {result['final_score']} | {result['document']} p. {result['page']}")
        print(result["text"][:500])
