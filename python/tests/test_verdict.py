import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from llm_logic.extraction.schema import Lemma, LemmaSet
from llm_logic.logic.relatedness import find_overlapping_keys, has_relatedness
from llm_logic.logic.solver import is_jointly_satisfiable
from llm_logic.logic.verdict import compute_verdict
from llm_logic.types import Verdict

FIXTURES = Path(__file__).parent / "fixtures"


def lemma(
    subject: str,
    predicate: str,
    polarity: bool,
    object_value: str | None = None,
) -> Lemma:
    return Lemma(
        subject=subject,
        predicate=predicate,
        polarity=polarity,
        object=object_value,
    )


def test_schema_parses_fixture() -> None:
    payload = json.loads((FIXTURES / "sample_lemma_set.json").read_text(encoding="utf-8"))
    parsed = LemmaSet.model_validate(payload)
    assert len(parsed.lemmas) == 2
    assert parsed.lemmas[0].subject == "john"


def test_schema_normalizes_identifiers() -> None:
    parsed = Lemma(subject="John", predicate="Is Tall", polarity=True)
    assert parsed.subject == "john"
    assert parsed.predicate == "is_tall"


def test_schema_rejects_empty_identifier() -> None:
    with pytest.raises(ValidationError):
        Lemma(subject="!!!", predicate="is_tall", polarity=True)


def test_relatedness_detects_subject_predicate_overlap() -> None:
    a = [lemma("john", "is_tall", True)]
    b = [lemma("john", "is_tall", False)]
    assert has_relatedness(a, b)
    assert find_overlapping_keys(a, b) == ["is_tall__john"]


def test_relatedness_detects_shared_subject_only() -> None:
    a = [lemma("john", "works_at_hospital", True)]
    b = [lemma("john", "treats_patients", True)]
    assert has_relatedness(a, b)
    assert find_overlapping_keys(a, b) == []


def test_relatedness_detects_unrelated_texts() -> None:
    a = [lemma("john", "is_tall", True)]
    b = [lemma("sp500", "market_fell", True)]
    assert not has_relatedness(a, b)


def test_solver_detects_contradiction() -> None:
    lemmas = [
        lemma("john", "is_tall", True),
        lemma("john", "is_tall", False),
    ]
    assert not is_jointly_satisfiable(lemmas)


def test_solver_allows_multiple_possessions() -> None:
    lemmas = [
        lemma("john", "has", True, "car"),
        lemma("john", "has", True, "horse"),
        lemma("john", "has", True, "house"),
    ]
    assert is_jointly_satisfiable(lemmas)


def test_compute_verdict_allows_house_with_car_and_horse() -> None:
    result = compute_verdict(
        [lemma("john", "has", True, "car"), lemma("john", "has", True, "horse")],
        [lemma("john", "has", True, "house")],
    )
    assert result.verdict == Verdict.COMPATIBLE


def test_solver_detects_conflicting_locations() -> None:
    lemmas = [
        lemma("john", "live_in", True, "paris"),
        lemma("john", "live_in", True, "berlin"),
    ]
    assert not is_jointly_satisfiable(lemmas)


def test_compute_verdict_only_live_in_conflicts_when_has_is_plural() -> None:
    lemmas_a = [
        lemma("john", "is_tall", True),
        lemma("john", "is_doctor", True),
        lemma("john", "live_in", True, "paris"),
        lemma("john", "has", True, "flat"),
        lemma("john", "has", True, "car"),
    ]
    lemmas_b = [
        lemma("john", "live_in", True, "berlin"),
        lemma("john", "has", True, "house"),
    ]
    result = compute_verdict(lemmas_a, lemmas_b)
    assert result.verdict == Verdict.NON_COMPATIBLE
    assert result.conflicting_atoms == ["live_in__john"]
    assert "has__john" in result.overlapping_atoms
    assert "has__john" not in result.conflicting_atoms


def test_compute_verdict_detects_conflicting_locations() -> None:
    result = compute_verdict(
        [lemma("john", "is_tall", True), lemma("john", "live_in", True, "paris")],
        [lemma("john", "live_in", True, "berlin")],
    )
    assert result.verdict == Verdict.NON_COMPATIBLE
    assert result.conflicting_atoms == ["live_in__john"]
    assert "live_in__john" in result.overlapping_atoms


def test_solver_allows_consistent_extension() -> None:
    lemmas = [
        lemma("john", "is_tall", True),
        lemma("john", "is_doctor", True),
    ]
    assert is_jointly_satisfiable(lemmas)


@pytest.mark.parametrize(
    ("lemmas_a", "lemmas_b", "expected"),
    [
        (
            [lemma("john", "is_tall", True)],
            [lemma("john", "is_doctor", True)],
            Verdict.COMPATIBLE,
        ),
        (
            [lemma("john", "is_tall", True)],
            [lemma("john", "is_tall", False)],
            Verdict.NON_COMPATIBLE,
        ),
        (
            [lemma("john", "is_tall", True)],
            [lemma("sp500", "market_fell", True)],
            Verdict.NON_RELATED,
        ),
        (
            [lemma("john", "works_at_hospital", True)],
            [lemma("john", "treats_patients", True)],
            Verdict.COMPATIBLE,
        ),
        (
            [lemma("john", "live_in", True, "paris")],
            [lemma("john", "live_in", True, "berlin")],
            Verdict.NON_COMPATIBLE,
        ),
        (
            [lemma("john", "live_in", True, "paris")],
            [lemma("john", "live_in", True, "paris")],
            Verdict.COMPATIBLE,
        ),
    ],
)
def test_compute_verdict(
    lemmas_a: list[Lemma],
    lemmas_b: list[Lemma],
    expected: Verdict,
) -> None:
    result = compute_verdict(lemmas_a, lemmas_b)
    assert result.verdict == expected
