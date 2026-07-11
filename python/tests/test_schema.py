import pytest
from pydantic import ValidationError

from llm_logic.extraction.normalize import normalize_negated_predicate
from llm_logic.extraction.schema import Lemma


@pytest.mark.parametrize(
    ("predicate", "polarity", "expected_predicate", "expected_polarity"),
    [
        ("is_not_tall", True, "is_tall", False),
        ("is_not_tall", False, "is_tall", False),
        ("not_tall", True, "is_tall", False),
        ("is_tall", False, "is_tall", False),
        ("is_tall", True, "is_tall", True),
        ("is_doctor", True, "is_doctor", True),
    ],
)
def test_normalize_negated_predicate(
    predicate: str,
    polarity: bool,
    expected_predicate: str,
    expected_polarity: bool,
) -> None:
    result_predicate, result_polarity = normalize_negated_predicate(predicate, polarity)
    assert result_predicate == expected_predicate
    assert result_polarity == expected_polarity


def test_lemma_parses_object_field() -> None:
    lemma = Lemma(
        subject="john",
        predicate="live_in",
        object="Paris",
        polarity=True,
        raw="John lives in Paris",
    )
    assert lemma.object == "paris"
    assert lemma.predicate == "live_in"


def test_lemma_normalizes_embedded_negation() -> None:
    lemma = Lemma(subject="john", predicate="is_not_tall", polarity=False, raw="he isn't tall")
    assert lemma.predicate == "is_tall"
    assert lemma.polarity is False


def test_lemma_normalizes_got_to_has() -> None:
    lemma = Lemma(subject="john", predicate="got", object="house", polarity=True)
    assert lemma.predicate == "has"


def test_lemma_rejects_merged_compound_property() -> None:
    with pytest.raises(ValidationError):
        Lemma(
            subject="john",
            predicate="is_tall",
            object="doctor",
            polarity=True,
            raw="John is a tall doctor",
        )


def test_lemma_rejects_pronoun_subject() -> None:
    with pytest.raises(ValidationError):
        Lemma(subject="he", predicate="is_tall", polarity=False, raw="he isn't tall")
