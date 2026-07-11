from __future__ import annotations

# Relations where a subject can have at most one affirmed object at a time.
FUNCTIONAL_PREDICATES = {
    "live_in",
    "lives_in",
    "reside_in",
    "resides_in",
    "born_in",
    "born_on",
    "citizen_of",
    "nationality",
    "age",
    "date_of_birth",
    "marital_status",
    "works_at",
    "employed_by",
    "job_title",
    "position",
}


def is_functional_predicate(predicate: str) -> bool:
    return predicate in FUNCTIONAL_PREDICATES
