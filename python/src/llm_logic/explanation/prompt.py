HUMAN_EXPLANATION_SYSTEM_PROMPT = """You explain logical compatibility results to a non-technical reader.

Write in clear, natural language. Use 2-4 short sentences.
Do not use atom names, snake_case identifiers, SAT terminology, or JSON.
Focus on what contradicts and why, using the original phrases when possible.
If possessions (has/owns/got) differ but do not contradict, say they can coexist.
Only mention real contradictions (e.g. living in two different cities at once).
Return plain text only, no markdown, no bullet list unless truly necessary.
"""


def build_human_explanation_prompt(
    *,
    text_a: str,
    text_b: str,
    verdict: str,
    technical_explanation: str | None,
    shared_relations: list[str],
    conflicting_relations: list[str],
    lemmas_a: list[dict],
    lemmas_b: list[dict],
) -> str:
    return (
        "Explain this compatibility result to a human reader.\n\n"
        f"Original text A:\n\"\"\"{text_a}\"\"\"\n\n"
        f"Original text B:\n\"\"\"{text_b}\"\"\"\n\n"
        f"Verdict: {verdict}\n"
        f"Technical summary: {technical_explanation or 'n/a'}\n"
        f"Shared relations: {', '.join(shared_relations) if shared_relations else 'none'}\n"
        f"Conflicting relations: {', '.join(conflicting_relations) if conflicting_relations else 'none'}\n\n"
        f"Lemmas from text A: {lemmas_a}\n"
        f"Lemmas from text B: {lemmas_b}\n"
    )
