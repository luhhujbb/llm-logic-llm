from __future__ import annotations

from llm_logic.extraction.prompt import build_decomposition_prompt
from llm_logic.extraction.schema import Lemma, LemmaSet
from llm_logic.llm.factory import create_provider
from llm_logic.llm.provider import LLMProvider, complete_json


async def decompose_text(
    text: str,
    *,
    provider: LLMProvider | None = None,
) -> list[Lemma]:
    selected_provider = provider or create_provider()
    prompt = build_decomposition_prompt(text)
    lemma_set = await complete_json(selected_provider, prompt, LemmaSet)
    return lemma_set.lemmas
