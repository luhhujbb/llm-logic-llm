from __future__ import annotations

from openai import APIConnectionError, AsyncOpenAI

from llm_logic.extraction.prompt import DECOMPOSITION_SYSTEM_PROMPT


class CompatibleProvider:
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = 300.0,
    ) -> None:
        self._client = AsyncOpenAI(base_url=base_url, api_key=api_key, timeout=timeout)
        self._model = model
        self._base_url = base_url

    async def complete_text(
        self,
        prompt: str,
        *,
        system: str | None = None,
        json_mode: bool = False,
    ) -> str:
        messages = [
            {"role": "system", "content": system or DECOMPOSITION_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ]
        kwargs: dict = {
            "model": self._model,
            "messages": messages,
            "temperature": 0,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        try:
            response = await self._client.chat.completions.create(**kwargs)
        except APIConnectionError as exc:
            raise ConnectionError(
                f"Could not reach the LLM server at {self._base_url}. "
                "If you are using LM Studio, ensure the local server is running."
            ) from exc
        except Exception:
            kwargs.pop("response_format", None)
            response = await self._client.chat.completions.create(**kwargs)

        content = response.choices[0].message.content
        if not content:
            raise ValueError("Compatible provider returned an empty response")
        return content
