from __future__ import annotations

import json
import re
from typing import Protocol, TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class LLMProvider(Protocol):
    async def complete_text(
        self,
        prompt: str,
        *,
        system: str | None = None,
        json_mode: bool = False,
    ) -> str: ...


def _extract_json_object(text: str) -> dict:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?\s*", "", stripped)
        stripped = re.sub(r"\s*```$", "", stripped)

    try:
        parsed = json.loads(stripped)
    except json.JSONDecodeError as exc:
        match = re.search(r"\{.*\}", stripped, re.DOTALL)
        if not match:
            raise ValueError("LLM response did not contain valid JSON") from exc
        parsed = json.loads(match.group(0))

    if not isinstance(parsed, dict):
        raise ValueError("LLM response JSON must be an object")
    return parsed


async def complete_json(provider: LLMProvider, prompt: str, schema: type[T]) -> T:
    last_error: Exception | None = None
    current_prompt = prompt

    for _ in range(2):
        response = await provider.complete_text(
            current_prompt,
            json_mode=True,
        )
        try:
            payload = _extract_json_object(response)
            return schema.model_validate(payload)
        except (ValidationError, ValueError) as exc:
            last_error = exc
            current_prompt = (
                f"{prompt}\n\n"
                "Your previous response failed validation.\n"
                f"Validation error: {exc}\n"
                "Return ONLY corrected JSON."
            )

    assert last_error is not None
    raise last_error
