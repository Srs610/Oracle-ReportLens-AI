import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import bm25_scores, build_extractive_answer, chunk_text, guardrail_answer, rerank_results


class CoreTests(unittest.TestCase):
    def test_chunking_keeps_document_and_page(self):
        text = " ".join(f"word{i}" for i in range(500))
        chunks = chunk_text(text, "filing.pdf", page=7)
        self.assertGreater(len(chunks), 1)
        self.assertEqual(chunks[0].document, "filing.pdf")
        self.assertEqual(chunks[0].page, 7)

    def test_bm25_finds_keyword_document(self):
        docs = [
            "Revenue grew because cloud subscriptions increased.",
            "The biggest risks are competition, cybersecurity, and debt.",
            "The company opened a new office cafeteria.",
        ]
        scores = bm25_scores("What are the biggest risks and debt?", docs)
        self.assertEqual(max(range(len(scores)), key=scores.__getitem__), 1)

    def test_rerank_and_citation_answer(self):
        results = [
            {
                "text": "Competition and cybersecurity are major risks.",
                "document": "annual-report.pdf",
                "page": 42,
                "distance": 0.4,
                "bm25_score": 3.0,
            },
            {
                "text": "The cafeteria serves lunch at noon.",
                "document": "annual-report.pdf",
                "page": 90,
                "distance": 1.2,
                "bm25_score": 0.0,
            },
        ]
        ranked = rerank_results("What are the major risks?", results)
        self.assertEqual(ranked[0]["page"], 42)
        answer = build_extractive_answer("What are the major risks?", ranked)
        self.assertIn("[annual-report.pdf, p. 42]", answer)

    def test_guardrail_refuses_prediction_and_private_data(self):
        self.assertIn("do not predict", guardrail_answer("What will the stock price be next year?"))
        self.assertIn("do not contain private customer data", guardrail_answer("What private customer data does the company hold?"))
        self.assertIsNone(guardrail_answer("What does the filing say about stock repurchases?"))


if __name__ == "__main__":
    unittest.main()
