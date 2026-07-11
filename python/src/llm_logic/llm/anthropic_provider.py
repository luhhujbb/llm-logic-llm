from __future__ import annotations

from anthropic import AsyncAnthropic

from llm_logic.extraction.prompt import DECOMPOSITION_SYSTEM_PROMPT


class AnthropicProvider:
    def __init__(self, *, api_key: str, model: str, timeout: float = 120.0) -> None:
        self._client = AsyncAnthropic(api_key=api_key, timeout=timeout)
        self._model = model

    async def complete_text(
        self,
        prompt: str,
        *,
        system: str | None = None,
        json_mode: bool = False,
    ) -> str:
        user_prompt = prompt
        if json_mode:
            user_prompt = f"{prompt}\n\nReturn ONLY valid JSON."

        response = await self._client.messages.create(
            model=self._model,
            max_tokens=4096,
            system=system or DECOMPOSITION_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
            temperature=0,
        )
        chunks = [block.text for block in response.content if block.type == "text"]
        content = "".join(chunks).strip()
        if not content:
            raise ValueError("Anthropic returned an empty response")
        return content
