from __future__ import annotations

import re

from llm_logic.extraction.schema import Lemma


def lemma_key(lemma: Lemma) -> tuple[str, str]:
    return (lemma.subject, lemma.predicate)


def lemma_value_key(lemma: Lemma) -> tuple[str, str, str] | None:
    if lemma.object is None:
        return None
    return (lemma.subject, lemma.predicate, lemma.object)


def atom_name(lemma: Lemma) -> str:
    return atom_name_from_parts(lemma.predicate, lemma.subject, lemma.object)


def atom_name_from_parts(predicate: str, subject: str, object_value: str | None = None) -> str:
    if object_value:
        raw = f"{predicate}__{subject}__{object_value}"
    else:
        raw = f"{predicate}__{subject}"
    sanitized = re.sub(r"[^a-zA-Z0-9_]", "_", raw)
    if sanitized and sanitized[0].isdigit():
        sanitized = f"a_{sanitized}"
    return sanitized
