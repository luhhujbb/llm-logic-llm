from __future__ import annotations

import re

NEGATED_PREDICATE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"^is_not_(.+)$"), r"is_\1"),
    (re.compile(r"^isnt_(.+)$"), r"is_\1"),
    (re.compile(r"^is_non_(.+)$"), r"is_\1"),
    (re.compile(r"^is_no_(.+)$"), r"is_\1"),
    (re.compile(r"^not_(.+)$"), r"is_\1"),
    (re.compile(r"^non_(.+)$"), r"is_\1"),
    (re.compile(r"^without_(.+)$"), r"has_\1"),
    (re.compile(r"^lacks_(.+)$"), r"has_\1"),
)

UNRESOLVED_PRONOUNS = {
    "he",
    "she",
    "it",
    "they",
    "we",
    "i",
    "you",
    "him",
    "her",
    "them",
    "his",
    "hers",
    "their",
}

IS_PREDICATES_ALLOWING_OBJECT = frozenset({
    "is_a",
    "is_an",
    "is_citizen_of",
    "is_member_of",
    "is_part_of",
    "is_native_of",
})


def unary_is_predicate_with_object(predicate: str, object_value: str | None) -> bool:
    return (
        object_value is not None
        and predicate.startswith("is_")
        and predicate not in IS_PREDICATES_ALLOWING_OBJECT
    )


PREDICATE_ALIASES = {
    "got": "has",
    "own": "has",
    "owns": "has",
    "possess": "has",
    "possesses": "has",
    "lives_in": "live_in",
    "resides_in": "live_in",
    "reside_in": "live_in",
}


def normalize_predicate_alias(predicate: str) -> str:
    return PREDICATE_ALIASES.get(predicate, predicate)


def normalize_negated_predicate(predicate: str, polarity: bool) -> tuple[str, bool]:
    """Map predicates like is_not_tall -> is_tall with polarity false."""
    for pattern, replacement in NEGATED_PREDICATE_PATTERNS:
        match = pattern.match(predicate)
        if not match:
            continue

        positive = pattern.sub(replacement, predicate)
        if positive == predicate:
            continue

        if not re.match(r"^(is|has|works|lives|treats)_", positive):
            positive = f"is_{positive}"

        # A negated predicate name always means the positive fact is denied.
        return positive, False

    return predicate, polarity
