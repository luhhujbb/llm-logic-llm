from __future__ import annotations

import asyncio

from llm_logic.extraction.decompose import decompose_text
from llm_logic.extraction.schema import Lemma
from llm_logic.llm.provider import LLMProvider
from llm_logic.logic.verdict import compute_verdict
from llm_logic.types import CompareResult, Verdict

__all__ = [
    "CompareResult",
    "Lemma",
    "Verdict",
    "compare_texts",
    "compare_texts_sync",
    "compute_verdict",
    "decompose_text",
    "decompose_text_sync",
]


async def compare_texts(
    text_a: str,
    text_b: str,
    *,
    provider: LLMProvider | None = None,
) -> CompareResult:
    lemmas_a, lemmas_b = await asyncio.gather(
        decompose_text(text_a, provider=provider),
        decompose_text(text_b, provider=provider),
    )
    return compute_verdict(lemmas_a, lemmas_b)


def compare_texts_sync(
    text_a: str,
    text_b: str,
    *,
    provider: LLMProvider | None = None,
) -> CompareResult:
    return asyncio.run(compare_texts(text_a, text_b, provider=provider))


def decompose_text_sync(
    text: str,
    *,
    provider: LLMProvider | None = None,
) -> list[Lemma]:
    return asyncio.run(decompose_text(text, provider=provider))
