# llm-logic-llm

Compare two texts for **factual compatibility** using LLM-based decomposition and formal boolean reasoning.

Given a longer reference text **A** and a shorter text **B**, the system:

1. Uses an LLM to decompose each text into atomic factual **lemmas**
2. Checks whether B is related to A
3. Uses a **Z3 SAT solver** to detect logical contradictions

## Verdicts

| Verdict | Meaning |
|---------|---------|
| `compatible` | B refers to related facts and does not contradict A |
| `non_compatible` | B refers to related facts but contradicts A |
| `non_related` | B has no meaningful overlap with A |

## Example

**Text A:** John is a tall doctor who lives in Paris and has a flat and a car.

**Text B:** John lives in Berlin and got a house.

**Result:** `non_compatible` — Paris and Berlin conflict; having a flat, car, and house does not.

## Repository layout

```text
llm-logic-llm/
  README.md                              # this file
  python/                                # Python implementation (available today)
  python-llm-logic-verdict.plan.md       # Python design plan
  typescript-llm-logic-verdict.plan.md   # TypeScript design plan (not implemented yet)
```

## Quick start (Python)

```bash
cd python
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# LM Studio (local)
cp .env.lmstudio.example .env
# edit LLM_MODEL in .env

llm-logic --text-a "John lives in Paris." --text-b "John lives in Berlin."
```

Human-readable explanation only:

```bash
llm-logic --human-only --text-a "..." --text-b "..."
```

Full install, CLI, library, and LM Studio docs: **[python/README.md](python/README.md)**

## How it works

```text
Text A  --> LLM --> lemmas A --+
                                +--> relatedness check --> Z3 SAT --> verdict
Text B  --> LLM --> lemmas B --+
```

Each lemma is an atomic fact: `(subject, predicate, object?, polarity)`.

- **Relatedness:** shared subjects or relations between A and B
- **Contradictions:** opposite polarities on the same fact, or conflicting values on functional relations like `live_in`
- **Plural relations:** `has` / `owns` allow multiple objects (car + house is fine)

## LLM providers

Provider-agnostic via environment variables:

| Provider | Use case |
|----------|----------|
| `openai` | OpenAI API |
| `anthropic` | Anthropic API |
| `lmstudio` | Local [LM Studio](https://lmstudio.ai/) server (`http://localhost:1234/v1`) |
| `compatible` | Any OpenAI-compatible endpoint |

## Library usage

```python
from llm_logic import compare_texts_sync, compute_verdict, Lemma

result = compare_texts_sync("John lives in Paris.", "John lives in Berlin.")
print(result.verdict)  # non_compatible

# Logic only (no LLM)
result = compute_verdict(
    [Lemma(subject="john", predicate="live_in", object="paris", polarity=True)],
    [Lemma(subject="john", predicate="live_in", object="berlin", polarity=True)],
)
```

See [python/README.md](python/README.md) for async API, custom providers, and development setup.

## Development

```bash
cd python
source .venv/bin/activate
pytest
```

## Plans

- [Python implementation plan](python-llm-logic-verdict.plan.md)
- [TypeScript implementation plan](typescript-llm-logic-verdict.plan.md) — planned under `typescript/`, not started yet
