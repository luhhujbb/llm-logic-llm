from __future__ import annotations

import os

from llm_logic.llm.anthropic_provider import AnthropicProvider
from llm_logic.llm.compatible_provider import CompatibleProvider
from llm_logic.llm.openai_provider import OpenAIProvider
from llm_logic.llm.provider import LLMProvider

LM_STUDIO_DEFAULTS = {
    "base_url": "http://localhost:1234/v1",
    "api_key": "lm-studio",
}


def create_provider(
    *,
    provider: str | None = None,
    model: str | None = None,
    base_url: str | None = None,
    api_key: str | None = None,
) -> LLMProvider:
    selected = (provider or os.getenv("LLM_PROVIDER", "openai")).strip().lower()
    selected_model = model or os.getenv("LLM_MODEL")
    if not selected_model:
        raise ValueError("LLM_MODEL is required (set env var or pass --model)")

    if selected == "openai":
        key = api_key or os.getenv("OPENAI_API_KEY")
        if not key:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
        return OpenAIProvider(api_key=key, model=selected_model)

    if selected == "anthropic":
        key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not key:
            raise ValueError("ANTHROPIC_API_KEY is required when LLM_PROVIDER=anthropic")
        return AnthropicProvider(api_key=key, model=selected_model)

    if selected in {"compatible", "lmstudio"}:
        resolved_base_url = base_url or os.getenv("LLM_BASE_URL")
        resolved_api_key = api_key or os.getenv("LLM_API_KEY")
        if selected == "lmstudio":
            resolved_base_url = resolved_base_url or LM_STUDIO_DEFAULTS["base_url"]
            resolved_api_key = resolved_api_key or LM_STUDIO_DEFAULTS["api_key"]
        if not resolved_base_url:
            raise ValueError("LLM_BASE_URL is required when LLM_PROVIDER=compatible")
        if not resolved_api_key:
            raise ValueError("LLM_API_KEY is required when LLM_PROVIDER=compatible")
        return CompatibleProvider(
            base_url=resolved_base_url,
            api_key=resolved_api_key,
            model=selected_model,
        )

    raise ValueError(
        f"Unsupported LLM_PROVIDER '{selected}'. "
        "Use one of: openai, anthropic, compatible, lmstudio."
    )
