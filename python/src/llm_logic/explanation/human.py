from __future__ import annotations

import asyncio

from llm_logic.explanation.prompt import (
    HUMAN_EXPLANATION_SYSTEM_PROMPT,
    build_human_explanation_prompt,
)
from llm_logic.llm.factory import create_provider
from llm_logic.llm.provider import LLMProvider
from llm_logic.types import CompareResult, Verdict


async def explain_result_human(
    result: CompareResult,
    *,
    text_a: str,
    text_b: str,
    provider: LLMProvider | None = None,
) -> str:
    if result.verdict == Verdict.COMPATIBLE:
        return (
            "The two texts describe related facts that fit together without contradiction."
        )
    if result.verdict == Verdict.NON_RELATED:
        return "The two texts do not appear to be about the same subject or situation."

    selected_provider = provider or create_provider()
    prompt = build_human_explanation_prompt(
        text_a=text_a,
        text_b=text_b,
        verdict=result.verdict.value,
        technical_explanation=result.explanation,
        shared_relations=result.overlapping_atoms,
        conflicting_relations=result.conflicting_atoms,
        lemmas_a=[lemma.model_dump() for lemma in result.lemmas_a],
        lemmas_b=[lemma.model_dump() for lemma in result.lemmas_b],
    )

    response = await selected_provider.complete_text(
        prompt,
        system=HUMAN_EXPLANATION_SYSTEM_PROMPT,
        json_mode=False,
    )
    return response.strip()


def explain_result_human_sync(
    result: CompareResult,
    *,
    text_a: str,
    text_b: str,
    provider: LLMProvider | None = None,
) -> str:
    return asyncio.run(
        explain_result_human(
            result,
            text_a=text_a,
            text_b=text_b,
            provider=provider,
        )
    )
