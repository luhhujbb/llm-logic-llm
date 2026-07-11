from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field

from llm_logic.extraction.schema import Lemma


class Verdict(StrEnum):
    COMPATIBLE = "compatible"
    NON_COMPATIBLE = "non_compatible"
    NON_RELATED = "non_related"


class CompareResult(BaseModel):
    verdict: Verdict
    lemmas_a: list[Lemma]
    lemmas_b: list[Lemma]
    overlapping_atoms: list[str] = Field(default_factory=list)
    conflicting_atoms: list[str] = Field(default_factory=list)
    explanation: str | None = None

    def to_cli_dict(self) -> dict:
        return {
            "verdict": self.verdict.value,
            "lemmas_a": [lemma.model_dump() for lemma in self.lemmas_a],
            "lemmas_b": [lemma.model_dump() for lemma in self.lemmas_b],
            "overlapping_atoms": self.overlapping_atoms,
            "conflicting_atoms": self.conflicting_atoms,
            "explanation": self.explanation,
        }
