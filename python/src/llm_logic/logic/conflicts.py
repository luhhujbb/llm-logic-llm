from __future__ import annotations

from collections import defaultdict

from llm_logic.extraction.schema import Lemma
from llm_logic.logic.atoms import atom_name, atom_name_from_parts, lemma_key
from llm_logic.logic.relations import is_functional_predicate


def find_conflicting_atoms(lemmas_a: list[Lemma], lemmas_b: list[Lemma]) -> list[str]:
    conflicts: set[str] = set()
    all_lemmas = [*lemmas_a, *lemmas_b]

    polarities_by_atom: dict[str, set[bool]] = defaultdict(set)
    for lemma in all_lemmas:
        polarities_by_atom[atom_name(lemma)].add(lemma.polarity)
    for name, polarities in polarities_by_atom.items():
        if True in polarities and False in polarities:
            conflicts.add(name)

    grouped: dict[tuple[str, str], list[Lemma]] = defaultdict(list)
    for lemma in all_lemmas:
        if lemma.object is not None:
            grouped[lemma_key(lemma)].append(lemma)

    for (subject, predicate), group in grouped.items():
        if not is_functional_predicate(predicate):
            continue

        affirmed_objects = {
            lemma.object
            for lemma in group
            if lemma.polarity and lemma.object is not None
        }
        if len(affirmed_objects) > 1:
            conflicts.add(atom_name_from_parts(predicate, subject))

    return sorted(conflicts)
