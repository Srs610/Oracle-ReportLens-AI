"""Core text logic for AI Due Diligence Copilot.

This file uses only Python's standard library. That makes the most
important ideas (chunking, keyword search, reranking, citations) easy to
test before installing the larger AI libraries.
"""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from dataclasses import dataclass


STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "how", "in", "is", "it", "of", "on", "or", "that", "the", "this",
    "to", "was", "were", "what", "when", "where", "which", "who", "why",
    "with",
}


@dataclass
class Chunk:
    text: str
    document: str
    page: int
    chunk_number: int

    @property
    def chunk_id(self) -> str:
        raw = f"{self.document}|{self.page}|{self.chunk_number}|{self.text[:120]}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

    @property
    def citation(self) -> str:
        return f"[{self.document}, p. {self.page}]"


def clean_text(text: str) -> str:
    """Remove extra spaces and blank lines from extracted PDF text."""
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(
    text: str,
    document: str,
    page: int,
    chunk_words: int = 220,
    overlap_words: int = 40,
) -> list[Chunk]:
    """Cut one page of text into overlapping chunks.

    Overlap means the end of one chunk repeats at the start of the next.
    This prevents an important sentence from being lost at a cut point.
    """
    words = clean_text(text).split()
    if not words:
        return []

    if overlap_words >= chunk_words:
        raise ValueError("overlap_words must be smaller than chunk_words")

    chunks: list[Chunk] = []
    start = 0
    number = 1
    step = chunk_words - overlap_words

    while start < len(words):
        piece = " ".join(words[start : start + chunk_words]).strip()
        if piece:
            chunks.append(
                Chunk(
                    text=piece,
                    document=document,
                    page=page,
                    chunk_number=number,
                )
            )
            number += 1
        if start + chunk_words >= len(words):
            break
        start += step

    return chunks


def tokenize(text: str) -> list[str]:
    """Turn text into searchable lowercase words."""
    words = re.findall(r"[a-z0-9][a-z0-9\-]*", text.lower())
    return [word for word in words if word not in STOP_WORDS and len(word) > 1]


def bm25_scores(query: str, documents: list[str]) -> list[float]:
    """Score documents with BM25 keyword search.

    BM25 rewards documents containing the question's important words,
    especially rare words. It is the keyword half of hybrid search.
    """
    if not documents:
        return []

    query_terms = tokenize(query)
    tokenized_docs = [tokenize(doc) for doc in documents]
    doc_lengths = [len(doc) for doc in tokenized_docs]
    average_length = sum(doc_lengths) / max(len(doc_lengths), 1)

    document_frequency: Counter[str] = Counter()
    for doc in tokenized_docs:
        document_frequency.update(set(doc))

    total_docs = len(documents)
    k1 = 1.5
    b = 0.75
    scores: list[float] = []

    for doc, length in zip(tokenized_docs, doc_lengths):
        counts = Counter(doc)
        score = 0.0
        for term in query_terms:
            frequency = counts.get(term, 0)
            if frequency == 0:
                continue
            docs_with_term = document_frequency[term]
            idf = math.log(1 + (total_docs - docs_with_term + 0.5) / (docs_with_term + 0.5))
            denominator = frequency + k1 * (1 - b + b * length / max(average_length, 1))
            score += idf * (frequency * (k1 + 1) / denominator)
        scores.append(score)

    return scores


def keyword_overlap(query: str, text: str) -> float:
    query_terms = set(tokenize(query))
    if not query_terms:
        return 0.0
    text_terms = set(tokenize(text))
    return len(query_terms & text_terms) / len(query_terms)


QUERY_EXPANSIONS = [
    # Broad questions use everyday words; filings use section language.
    # Adding the filing words helps hybrid search find the right section
    # instead of segment, audit, or governance boilerplate.
    (r"executive summary|overview of (the|this) company",
     "business cloud and software hardware services total revenues "
     "risk factors growth cloud demand operating margin"),
    (r"what does .* do|business model|main business",
     "provides products and services enterprise information technology "
     "cloud and software hardware services businesses applications infrastructure"),
    (r"make money|revenue model|how .* earn",
     "total revenues by business cloud and software hardware services "
     "subscriptions software licenses support contracts"),
    (r"main customers|who are .* customers|customer base",
     "global customer base businesses various sizes industries government "
     "agencies educational institutions resellers"),
    (r"profitab|how profitable",
     "operating margin operating income net income total margin percent revenues"),
    (r"debt and liquidity|liquidity situation",
     "liquidity capital resources cash cash equivalents senior notes "
     "borrowings outstanding debt credit facility"),
    (r"growth opportunit|growth plans",
     "expect cloud revenues increase customer demand remaining performance "
     "obligations RPO accelerated growth products customers partners"),
    (r"strategic priorit|strategic focus|key priorities",
     "corporate strategy focus investments innovation cloud applications "
     "cloud infrastructure strategic suite offerings"),
    (r"future outlook|outlook|guidance",
     "expect fiscal revenues growth cloud demand remaining performance "
     "obligations customer demand increase"),
    (r"acquisition|partnership",
     "acquisition acquired partner network multicloud partners "
     "strategic alliances joint ventures"),
]


def expand_query(question: str) -> str:
    """Add filing-section words for broad due-diligence questions."""
    q = question.lower()
    extra = [terms for pattern, terms in QUERY_EXPANSIONS if re.search(pattern, q)]
    return question + (" " + " ".join(extra) if extra else "")


BOILERPLATE_PHRASES = (
    "chief operating decision maker",
    "critical audit matter",
    "directors, executive officers and corporate governance",
    "opportunity to develop their career",
)


def rerank_results(query: str, results: list[dict], limit: int = 5) -> list[dict]:
    """Re-order hybrid-search candidates.

    Final score combines:
    - semantic similarity from ChromaDB (meaning)
    - normalized BM25 score (exact keywords)
    - direct keyword overlap (simple safety check)
    """
    if not results:
        return []

    max_bm25 = max((float(item.get("bm25_score", 0.0)) for item in results), default=0.0)

    for item in results:
        distance = item.get("distance")
        semantic = 0.0 if distance is None else 1.0 / (1.0 + float(distance))
        bm25 = 0.0 if max_bm25 == 0 else float(item.get("bm25_score", 0.0)) / max_bm25
        overlap = keyword_overlap(query, item["text"])
        item["semantic_score"] = round(semantic, 4)
        item["keyword_overlap"] = round(overlap, 4)
        score = 0.55 * semantic + 0.35 * bm25 + 0.10 * overlap
        # Segment/audit/governance boilerplate rarely answers a broad
        # due-diligence question, even when it shares words with it.
        text_lower = item["text"].lower()
        if any(phrase in text_lower for phrase in BOILERPLATE_PHRASES):
            score -= 0.12
        item["final_score"] = round(score, 4)

    ranked = sorted(results, key=lambda item: item["final_score"], reverse=True)
    # Prefer varied pages so one repeated section cannot fill every slot.
    selected: list[dict] = []
    seen_pages: set[tuple[str, int]] = set()
    for item in ranked:
        key = (item["document"], int(item["page"]))
        if key in seen_pages and len(ranked) > limit:
            continue
        selected.append(item)
        seen_pages.add(key)
        if len(selected) >= limit:
            break
    if len(selected) < limit:
        for item in ranked:
            if item not in selected:
                selected.append(item)
            if len(selected) >= limit:
                break
    return selected[:limit]


def guardrail_answer(question: str) -> str | None:
    """Refuse questions public filings cannot answer, before retrieval.

    Narrow on purpose: asking what a filing says about share repurchases or
    stock-based pay still goes through normal search.
    """
    q = question.lower()
    prediction = (
        re.search(r"\b(stock|share) price\b.*\b(next|future|will|tomorrow)\b", q)
        or re.search(r"\b(what|where) will\b.*\b(stock|share) price\b", q)
        or re.search(r"\bprice target\b", q)
        or re.search(r"\bshould i (buy|sell|invest)\b", q)
    )
    if prediction:
        return (
            "The loaded public filings do not predict a future stock price, "
            "and this prototype does not give investment advice. "
            "Try asking about the company's risks, growth, or outlook instead."
        )
    if re.search(r"\bprivate customer data\b", q) or re.search(
        r"\bcustomer(s)?\b.*\b(personal|private) data\b", q
    ):
        return (
            "The loaded public filings do not contain private customer data, "
            "so I cannot answer that from these sources. "
            "Try asking what the company says about privacy or cybersecurity risks."
        )
    return None


def build_extractive_answer(question: str, results: list[dict]) -> str:
    """Build a safe answer from source passages when no LLM key is set."""
    guardrail = guardrail_answer(question)
    if guardrail:
        return guardrail
    if not results:
        return (
            "I could not find relevant passages in the loaded documents. "
            "Try a different question or add more source documents."
        )

    lines = [
        "Here are the most relevant source-backed points I found:",
        "",
    ]
    for item in results[:3]:
        passage = " ".join(item["text"].split())
        if len(passage) > 420:
            passage = passage[:417].rstrip() + "..."
        lines.append(f"- {passage} [{item['document']}, p. {item['page']}]")

    lines.extend(
        [
            "",
            "This prototype answer is copied from the sources above. "
            "Add an LLM API key later to turn these passages into a shorter written summary.",
        ]
    )
    return "\n".join(lines)
