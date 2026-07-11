from __future__ import annotations

from collections import defaultdict

from z3 import Bool, Not, Or, Solver, sat

from llm_logic.extraction.schema import Lemma
from llm_logic.logic.atoms import atom_name
from llm_logic.logic.relations import is_functional_predicate


def _add_mutex_constraints(
    solver: Solver,
    variables: dict[str, object],
    lemmas: list[Lemma],
) -> None:
    grouped: dict[tuple[str, str], list[Lemma]] = defaultdict(list)
    for lemma in lemmas:
        if lemma.object is not None:
            grouped[(lemma.subject, lemma.predicate)].append(lemma)

    for (subject, predicate), group in grouped.items():
        if not is_functional_predicate(predicate):
            continue

        affirmed = [lemma for lemma in group if lemma.polarity]
        if len(affirmed) < 2:
            continue

        affirmed_atoms = [atom_name(lemma) for lemma in affirmed]
        unique_atoms = list(dict.fromkeys(affirmed_atoms))
        if len(unique_atoms) < 2:
            continue

        for index, left_name in enumerate(unique_atoms):
            left = variables[left_name]
            for right_name in unique_atoms[index + 1 :]:
                right = variables[right_name]
                solver.add(Or(Not(left), Not(right)))


def is_jointly_satisfiable(lemmas: list[Lemma]) -> bool:
    solver = Solver()
    variables: dict[str, object] = {}

    for lemma in lemmas:
        name = atom_name(lemma)
        if name not in variables:
            variables[name] = Bool(name)

        variable = variables[name]
        constraint = variable if lemma.polarity else Not(variable)
        solver.add(constraint)

    _add_mutex_constraints(solver, variables, lemmas)
    return solver.check() == sat
