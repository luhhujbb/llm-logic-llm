# llm-logic (Python)

Compare two texts for factual compatibility using LLM-based lemma extraction and Z3 SAT reasoning.

Given a longer reference text **A** and a shorter text **B**, the library:

1. Decomposes each text into atomic factual **lemmas** via an LLM
2. Checks whether B relates to A at all
3. Uses a Z3 boolean solver to detect contradictions

Possible verdicts:

| Verdict | Meaning |
|---------|---------|
| `compatible` | B refers to related facts and does not contradict A |
| `non_compatible` | B refers to related facts but contradicts A |
| `non_related` | B has no meaningful overlap with A |

## Requirements

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip

For local testing with [LM Studio](https://lmstudio.ai/), load a model and start the local OpenAI-compatible server (default: `http://localhost:1234/v1`).

## Install

From the `python/` directory:

```bash
cd python
```

### Option A: uv (recommended)

```bash
uv sync --extra dev
```

### Option B: pip + venv

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

If `python3 -m venv` fails on Debian/Ubuntu, install the venv package first:

```bash
sudo apt install python3-venv python3-pip
```

## Configuration

Copy an environment template and edit it:

```bash
# Cloud provider (OpenAI example)
cp .env.example .env

# Local LM Studio testing
cp .env.lmstudio.example .env
```

### Environment variables

| Variable | Description |
|----------|-------------|
| `LLM_PROVIDER` | `openai`, `anthropic`, `compatible`, or `lmstudio` |
| `LLM_MODEL` | Model identifier (required) |
| `OPENAI_API_KEY` | Required when `LLM_PROVIDER=openai` |
| `ANTHROPIC_API_KEY` | Required when `LLM_PROVIDER=anthropic` |
| `LLM_BASE_URL` | Required for `compatible`; defaulted for `lmstudio` |
| `LLM_API_KEY` | Required for `compatible`; defaulted to `lm-studio` for `lmstudio` |

### LM Studio example

```bash
# .env
LLM_PROVIDER=lmstudio
LLM_BASE_URL=http://localhost:1234/v1
LLM_API_KEY=lm-studio
LLM_MODEL=your-loaded-model-id
```

List available models:

```bash
curl http://localhost:1234/v1/models
```

## CLI

Compare two texts directly:

```bash
# With uv
uv run llm-logic \
  --text-a "John is a tall doctor who works at the city hospital." \
  --text-b "He isn't tall."

# With pip/venv (after activate)
llm-logic \
  --text-a "John is a tall doctor who works at the city hospital." \
  --text-b "He isn't tall."
```

Read from files:

```bash
uv run llm-logic --file-a context.txt --file-b claim.txt
```

Machine-readable JSON output:

```bash
uv run llm-logic --text-a "..." --text-b "..." --json
```

Override provider settings without editing `.env`:

```bash
uv run llm-logic \
  --provider lmstudio \
  --base-url http://localhost:1234/v1 \
  --model your-loaded-model-id \
  --text-a "John is tall." \
  --text-b "John is short."
```

Human-readable explanation (extra LLM call for `non_compatible`):

```bash
llm-logic --human --text-a "John lives in Paris." --text-b "John lives in Berlin."
# or
llm-logic -h --text-a "..." --text-b "..."
```

With `--human`, the technical explanation and relation summary are replaced by plain-language text. Lemmas are still shown. With `--json --human`, the JSON includes a `human_explanation` field.

Human explanation only (no verdict, lemmas, or technical output):

```bash
llm-logic --human-only --text-a "John lives in Paris." --text-b "John lives in Berlin."
```

With `--json --human-only`, output is `{"human_explanation": "..."}` only. Exit codes are unchanged.

### Exit codes

| Code | Verdict |
|------|---------|
| `0` | `compatible` |
| `1` | `non_compatible` |
| `2` | `non_related` |

When using `--json`, the exit code still reflects the verdict.

Human-readable output lists each lemma with its canonical form and `raw` source phrase when the LLM provides it:

```text
lemmas_a (2):
  [1] is_tall(john) = true
      raw: John is tall
  [2] live_in(john, paris) = true
      raw: John lives in Paris
```

Facts with specific values (locations, dates, organizations, etc.) use the `object` field. Conflicting values for the same relation on the same subject (e.g. Paris vs Berlin) produce `non_compatible`.

## Library usage

### Full pipeline (LLM + logic)

```python
import asyncio

from llm_logic import compare_texts

async def main() -> None:
    result = await compare_texts(
        "John is a tall doctor who works at the city hospital.",
        "He isn't tall.",
    )
    print(result.verdict)       # non_compatible
    print(result.explanation)
    print(result.lemmas_a)
    print(result.lemmas_b)

asyncio.run(main())
```

Synchronous wrapper:

```python
from llm_logic import compare_texts_sync

result = compare_texts_sync("John is tall.", "John is a doctor.")
print(result.verdict)
```

### Logic only (no LLM)

Useful for testing or when you already have structured lemmas:

```python
from llm_logic import Lemma, compute_verdict

lemmas_a = [Lemma(subject="john", predicate="is_tall", polarity=True)]
lemmas_b = [Lemma(subject="john", predicate="is_tall", polarity=False)]

result = compute_verdict(lemmas_a, lemmas_b)
print(result.verdict)  # non_compatible
```

### Custom provider

```python
from llm_logic import compare_texts
from llm_logic.llm.factory import create_provider

provider = create_provider(provider="lmstudio", model="your-loaded-model-id")

result = await compare_texts("...", "...", provider=provider)
```

### Decompose a single text

```python
from llm_logic import decompose_text_sync

lemmas = decompose_text_sync("John is a tall doctor.")
for lemma in lemmas:
    print(lemma.subject, lemma.predicate, lemma.polarity)
```

## Development

Run tests (no network required for unit tests):

```bash
uv run pytest
```

Lint:

```bash
uv run ruff check src tests
```

## How it works

```text
Text A  --> LLM --> lemmas A --+
                                +--> relatedness check --> Z3 SAT --> verdict
Text B  --> LLM --> lemmas B --+
```

Each lemma is an atomic fact: `(subject, predicate, polarity)`.

- **Relatedness**: checks for shared subjects or shared `(subject, predicate)` pairs
- **SAT check**: encodes lemmas as boolean constraints; contradictions yield `non_compatible`

## Project layout

```text
python/
  src/llm_logic/
    extraction/   # LLM prompts and decomposition
    llm/          # Provider adapters (OpenAI, Anthropic, LM Studio)
    logic/        # Atoms, relatedness, Z3 solver, verdict
    cli.py        # Typer CLI
  tests/
  pyproject.toml
  README.md
```
