"""Create an answer from retrieved source passages.

Without an API key, the app returns source passages directly.
With OPENAI_API_KEY and OPENAI_MODEL in .env, it asks the model to write
a short answer using only those passages.
"""

from __future__ import annotations

import os

from dotenv import load_dotenv

from core import build_extractive_answer, guardrail_answer


load_dotenv()


def answer_question(question: str, results: list[dict]) -> str:
    guardrail = guardrail_answer(question)
    if guardrail:
        return guardrail
    if not results:
        return build_extractive_answer(question, results)

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    model = os.getenv("OPENAI_MODEL", "").strip()

    if not api_key or not model:
        return build_extractive_answer(question, results)

    try:
        from openai import OpenAI

        sources = "\n\n".join(
            f"Source {index}: [{item['document']}, p. {item['page']}]\n{item['text']}"
            for index, item in enumerate(results, start=1)
        )

        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model=model,
            input=[
                {
                    "role": "system",
                    "content": (
                        "You are a due diligence assistant. Answer only from the "
                        "provided sources. Cite every factual claim like "
                        "[document-name, p. 12]. If the sources do not answer "
                        "the question, say that clearly. Do not give investment advice."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Question: {question}\n\nSources:\n{sources}",
                },
            ],
        )
        text = (response.output_text or "").strip()
        return text or build_extractive_answer(question, results)
    except Exception:
        # Never crash the demo because the optional LLM step failed.
        return build_extractive_answer(question, results)
