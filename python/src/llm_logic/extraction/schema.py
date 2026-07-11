from __future__ import annotations

import re
from typing import Self

from pydantic import BaseModel, Field, field_validator, model_validator

from llm_logic.extraction.normalize import (
    UNRESOLVED_PRONOUNS,
    normalize_negated_predicate,
    normalize_predicate_alias,
    unary_is_predicate_with_object,
)


class Lemma(BaseModel):
    subject: str
    predicate: str
    polarity: bool
    object: str | None = None
    raw: str | None = None

    @field_validator("subject", "predicate")
    @classmethod
    def normalize_identifier(cls, value: str) -> str:
        normalized = value.strip().lower()
        normalized = re.sub(r"[\s\-]+", "_", normalized)
        normalized = re.sub(r"[^a-z0-9_]", "", normalized)
        if not normalized:
            raise ValueError("identifier must contain at least one alphanumeric character")
        return normalized

    @field_validator("object")
    @classmethod
    def normalize_object(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().lower()
        if not normalized:
            return None
        normalized = re.sub(r"[\s\-]+", "_", normalized)
        normalized = re.sub(r"[^a-z0-9_]", "", normalized)
        if not normalized:
            raise ValueError("object must contain at least one alphanumeric character")
        return normalized

    @field_validator("subject")
    @classmethod
    def reject_unresolved_pronouns(cls, value: str) -> str:
        if value in UNRESOLVED_PRONOUNS:
            raise ValueError(
                f"subject '{value}' must be a resolved entity name, not a pronoun"
            )
        return value

    @model_validator(mode="after")
    def canonicalize_negated_predicate(self) -> Self:
        predicate = normalize_predicate_alias(self.predicate)
        predicate, polarity = normalize_negated_predicate(predicate, self.polarity)
        self.predicate = predicate
        self.polarity = polarity
        return self

    @model_validator(mode="after")
    def reject_compound_is_properties(self) -> Self:
        if unary_is_predicate_with_object(self.predicate, self.object):
            raise ValueError(
                f"predicate '{self.predicate}' with object '{self.object}' must be split "
                "into separate atomic lemmas (e.g. is_tall + is_doctor), not merged into one"
            )
        return self


class LemmaSet(BaseModel):
    lemmas: list[Lemma]
    entities: list[str] = Field(default_factory=list)
