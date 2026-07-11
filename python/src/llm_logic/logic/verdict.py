from __future__ import annotations

from llm_logic.extraction.schema import Lemma
from llm_logic.logic.conflicts import find_conflicting_atoms
from llm_logic.logic.relatedness import find_overlapping_keys, has_relatedness
from llm_logic.logic.solver import is_jointly_satisfiable
from llm_logic.types import CompareResult, Verdict


def compute_verdict(lemmas_a: list[Lemma], lemmas_b: list[Lemma]) -> CompareResult:
    overlapping_atoms = find_overlapping_keys(lemmas_a, lemmas_b)

    if not has_relatedness(lemmas_a, lemmas_b):
        return CompareResult(
            verdict=Verdict.NON_RELATED,
            lemmas_a=lemmas_a,
            lemmas_b=lemmas_b,
            overlapping_atoms=overlapping_atoms,
            explanation="No shared subject or (subject, predicate) overlap between the two texts.",
        )

    if is_jointly_satisfiable([*lemmas_a, *lemmas_b]):
        explanation = "Texts refer to related facts and contain no logical contradiction."
        if overlapping_atoms:
            explanation += f" Shared relations: {', '.join(overlapping_atoms)}."
        return CompareResult(
            verdict=Verdict.COMPATIBLE,
            lemmas_a=lemmas_a,
            lemmas_b=lemmas_b,
            overlapping_atoms=overlapping_atoms,
            explanation=explanation,
        )

    conflicting_atoms = find_conflicting_atoms(lemmas_a, lemmas_b)
    explanation = "Texts refer to related facts but assert contradictory values."
    if conflicting_atoms:
        explanation += f" Conflicting relations: {', '.join(conflicting_atoms)}."
    elif overlapping_atoms:
        explanation += f" Shared relations: {', '.join(overlapping_atoms)}."

    return CompareResult(
        verdict=Verdict.NON_COMPATIBLE,
        lemmas_a=lemmas_a,
        lemmas_b=lemmas_b,
        overlapping_atoms=overlapping_atoms,
        conflicting_atoms=conflicting_atoms,
        explanation=explanation,
    )
