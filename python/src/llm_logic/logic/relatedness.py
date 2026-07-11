from __future__ import annotations

from llm_logic.extraction.schema import Lemma
from llm_logic.logic.atoms import atom_name_from_parts, lemma_key


def find_overlapping_keys(lemmas_a: list[Lemma], lemmas_b: list[Lemma]) -> list[str]:
    keys_a = {lemma_key(lemma) for lemma in lemmas_a}
    keys_b = {lemma_key(lemma) for lemma in lemmas_b}
    overlap = sorted(keys_a & keys_b)
    return [atom_name_from_parts(predicate, subject) for subject, predicate in overlap]


def has_relatedness(lemmas_a: list[Lemma], lemmas_b: list[Lemma]) -> bool:
    if not lemmas_a or not lemmas_b:
        return False

    keys_a = {lemma_key(lemma) for lemma in lemmas_a}
    keys_b = {lemma_key(lemma) for lemma in lemmas_b}
    if keys_a & keys_b:
        return True

    subjects_a = {lemma.subject for lemma in lemmas_a}
    subjects_b = {lemma.subject for lemma in lemmas_b}
    return bool(subjects_a & subjects_b)
