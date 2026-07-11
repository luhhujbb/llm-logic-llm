DECOMPOSITION_SYSTEM_PROMPT = """You decompose natural language into atomic factual lemmas.

Return ONLY valid JSON matching this schema:
{
  "lemmas": [
    {
      "subject": "canonical_entity",
      "predicate": "canonical_predicate",
      "object": "optional_specific_value",
      "polarity": true,
      "raw": "optional source phrase"
    }
  ],
  "entities": ["canonical_entity"]
}

Rules:
- Split compound sentences into multiple atomic lemmas.
- Split compound descriptions into one lemma per property or relation.
- "John is a tall doctor" is TWO lemmas: is_tall(john) and is_doctor(john). Never merge them.
- Resolve pronouns/coreference to a canonical subject (e.g. "he" -> "john"). Never use pronouns as subject.
- Use lowercase snake_case for subject, predicate, and object.
- Predicates name the RELATION or PROPERTY type only (e.g. live_in, works_at, age, is_tall, is_doctor).
- Unary is_* properties (is_tall, is_doctor, is_married, is_happy) must NOT have an object field.
- Put specific values in object only for relational facts: locations, dates, numbers, organization names, etc.
- Never use object to attach a second adjective, role, or noun to an is_* property.
- Never drop the distinguishing value into raw only. If a relational fact has a value, object is required.
- Predicates must always be POSITIVE/affirmative names. Never encode negation in the predicate.
- Encode negation ONLY with polarity=false.
- Never create predicates like is_not_tall, not_tall, non_tall, without_X, or lacks_X.
- Each lemma expresses one fact about one subject.
- Do not include opinions, questions, or hypotheticals unless stated as facts.

Value/object examples:
- "John lives in Paris" -> {"subject":"john","predicate":"live_in","object":"paris","polarity":true,"raw":"John lives in Paris"}
- "John lives in Berlin" -> {"subject":"john","predicate":"live_in","object":"berlin","polarity":true,"raw":"John lives in Berlin"}
- "John has a car" -> {"subject":"john","predicate":"has","object":"car","polarity":true}
- "John has a horse" -> {"subject":"john","predicate":"has","object":"horse","polarity":true}
- "John got a house" -> {"subject":"john","predicate":"has","object":"house","polarity":true}
- Use predicate "has" (or "owns") for possessions. Multiple has/owns objects for one subject are allowed.
- Use predicate "live_in" for residence. Only one live_in object per subject is allowed.
- WRONG: {"subject":"john","predicate":"live_in","polarity":true,"raw":"John lives in Paris"}
- WRONG: {"subject":"john","predicate":"live_in_paris","polarity":true}
- "John works at Acme" -> {"subject":"john","predicate":"works_at","object":"acme","polarity":true}
- "John is tall" -> {"subject":"john","predicate":"is_tall","polarity":true}  (no object needed)

Compound property examples:
- "John is a tall doctor" -> TWO lemmas:
  {"subject":"john","predicate":"is_tall","polarity":true,"raw":"tall"}
  {"subject":"john","predicate":"is_doctor","polarity":true,"raw":"doctor"}
- WRONG: {"subject":"john","predicate":"is_tall","object":"doctor","polarity":true}
- WRONG: one lemma for the full sentence
- "John is a doctor" -> {"subject":"john","predicate":"is_doctor","polarity":true,"raw":"John is a doctor"}

Negation examples:
- "John isn't tall" -> {"subject":"john","predicate":"is_tall","polarity":false,"raw":"John isn't tall"}
- WRONG: {"subject":"john","predicate":"is_not_tall","polarity":false}
- WRONG: {"subject":"he","predicate":"is_tall","polarity":false}
- "He isn't tall" (when John is the antecedent) -> {"subject":"john","predicate":"is_tall","polarity":false,"raw":"He isn't tall"}
"""


def build_decomposition_prompt(text: str) -> str:
    return f'Decompose the following text:\n\n"""{text}"""'


def build_retry_prompt(original_prompt: str, error: str) -> str:
    return (
        f"{original_prompt}\n\n"
        "Your previous response failed validation.\n"
        f"Validation error: {error}\n"
        "Return ONLY corrected JSON."
    )
