from llm_logic.explanation.prompt import build_human_explanation_prompt


def test_build_human_explanation_prompt_includes_original_texts() -> None:
    prompt = build_human_explanation_prompt(
        text_a="John lives in Paris",
        text_b="John lives in Berlin",
        verdict="non_compatible",
        technical_explanation="Conflicting relations: live_in__john.",
        shared_relations=["has__john", "live_in__john"],
        conflicting_relations=["live_in__john"],
        lemmas_a=[{"subject": "john", "predicate": "live_in", "object": "paris", "polarity": True}],
        lemmas_b=[{"subject": "john", "predicate": "live_in", "object": "berlin", "polarity": True}],
    )
    assert "John lives in Paris" in prompt
    assert "John lives in Berlin" in prompt
    assert "non_compatible" in prompt
    assert "live_in__john" in prompt
