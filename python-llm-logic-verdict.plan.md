---
name: Python LLM Logic
overview: "Scaffold a Python package under python/ in the llm-logic-llm repo: provider-agnostic LLM lemma extraction with Pydantic validation, native Z3 SAT reasoning, a public library API, and a Typer CLI — coexisting alongside the separate TypeScript plan."
todos:
  - id: py-scaffold
    content: Scaffold python/pyproject.toml, src/llm_logic package, .env.example, .env.lmstudio.example, and root .gitignore Python entries
    status: pending
  - id: py-types
    content: Define Pydantic Lemma/LemmaSet models and Verdict/CompareResult types
    status: pending
  - id: py-logic
    content: Implement atoms, relatedness, native Z3 solver, and verdict orchestration with pytest
    status: pending
  - id: py-llm
    content: Implement LLM provider protocol, factory, and decomposition prompt/parser with retry
    status: pending
  - id: py-api
    content: Export compare_texts, decompose_text, compute_verdict from llm_logic package
    status: pending
  - id: py-cli
    content: Add Typer CLI (llm-logic compare) with text/file input and --json output
    status: pending
isProject: false
---

# Python LLM Logic Compatibility Checker

## Goal

Implement the same system as the TypeScript plan, but in **Python**, living under [`python/`](python/) inside [`/home/luhhujbb/src/luhhujbb/llm-logic-llm`](/home/luhhujbb/src/luhhujbb/llm-logic-llm). The TypeScript plan lives alongside this file as [`typescript-llm-logic-verdict.plan.md`](typescript-llm-logic-verdict.plan.md).

**Inputs:** long text A, shorter text B  
**Output:** one of `compatible`, `non_compatible`, `non_related`

## Architecture

```mermaid
flowchart TD
    textA[TextA] --> decomposeA[LLM_decompose]
    textB[TextB] --> decomposeB[LLM_decompose]
    decomposeA --> lemmasA[LemmaSetA]
    decomposeB --> lemmasB[LemmaSetB]
    lemmasA --> relatedness[RelatednessCheck]
    lemmasB --> relatedness
    relatedness -->|no_overlap| verdictNR[non_related]
    relatedness -->|overlap| encoder[AtomEncoder]
    encoder --> z3[Z3_SAT_check]
    z3 -->|sat| verdictC[compatible]
    z3 -->|unsat| verdictNC[non_compatible]
```

Same verdict semantics as the TS plan:

| Verdict          | Meaning                                                                            |
| ---------------- | ---------------------------------------------------------------------------------- |
| `compatible`     | B overlaps with A's subject/predicate space and all lemmas are jointly satisfiable |
| `non_compatible` | B overlaps with A but A ∪ B is UNSAT (contradiction)                               |
| `non_related`    | B shares no meaningful `(subject, predicate)` overlap with A                       |

## Repo layout (coexists with future TS)

```
llm-logic-llm/
  python/
    pyproject.toml
    README.md
    .env.example
    .env.lmstudio.example
    src/
      llm_logic/
        __init__.py          # public API exports
        types.py             # Verdict enum, CompareResult
        cli.py               # Typer entrypoint
        llm/
          provider.py        # Protocol + factory
          openai_provider.py
          anthropic_provider.py
          compatible_provider.py
        extraction/
          schema.py          # Pydantic Lemma / LemmaSet
          prompt.py
          decompose.py
        logic/
          atoms.py
          relatedness.py
          solver.py          # native Z3
          verdict.py
    tests/
      test_relatedness.py
      test_verdict.py
      test_schema.py
```

Root-level [`.gitignore`](.gitignore) should cover Python artifacts (`__pycache__`, `.venv`, `dist/`, `.pytest_cache`).

## Core data model (Pydantic)

[`python/src/llm_logic/extraction/schema.py`](python/src/llm_logic/extraction/schema.py):

```python
class Lemma(BaseModel):
    subject: str       # canonical entity, e.g. "john"
    predicate: str     # canonical property, e.g. "is_tall"
    polarity: bool     # True = affirmed, False = negated
    raw: str | None = None

class LemmaSet(BaseModel):
    lemmas: list[Lemma]
    entities: list[str] = []
```

Atom key: `f"{predicate}__{subject}"` with sanitization to safe Z3 symbol names.

## Verdict logic (native Z3)

Use **`z3-solver`** (pip package wrapping native Z3 — no WASM overhead, full Python API).

### Step 1 — Relatedness gate

[`python/src/llm_logic/logic/relatedness.py`](python/src/llm_logic/logic/relatedness.py):

- Build `(subject, predicate)` key sets from A and B
- If intersection is empty → `non_related`
- Return overlapping keys for explainability

### Step 2 — SAT check

[`python/src/llm_logic/logic/solver.py`](python/src/llm_logic/logic/solver.py):

```python
from z3 import Bool, Solver, Not, sat, unsat

# For each lemma: assert atom == polarity
# solver.check() == sat  → compatible
# solver.check() == unsat → non_compatible
```

v1 encoding: unit literals only (one bool per `(subject, predicate)`). This handles direct affirm/deny contradictions cleanly.

**v1.1 enhancement (optional, post-MVP):** use Z3 `unsat_core` or assumption-based checking to identify which B lemmas caused the conflict and include them in `CompareResult.explanation`.

## LLM layer (provider-agnostic)

[`python/src/llm_logic/llm/provider.py`](python/src/llm_logic/llm/provider.py) defines a `Protocol`:

```python
class LLMProvider(Protocol):
    async def complete_json(self, prompt: str, schema: type[T]) -> T: ...
```

Factory reads env vars:

| Provider     | Config                                                                |
| ------------ | --------------------------------------------------------------------- |
| `openai`     | `LLM_PROVIDER=openai`, `OPENAI_API_KEY`, `LLM_MODEL`                  |
| `anthropic`  | `LLM_PROVIDER=anthropic`, `ANTHROPIC_API_KEY`, `LLM_MODEL`            |
| `compatible` | `LLM_PROVIDER=compatible`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` |
| `lmstudio`   | Alias for `compatible` with LM Studio defaults (see below)            |

### Local testing with LM Studio

LM Studio exposes an **OpenAI-compatible** API at `http://localhost:1234/v1`. Use the `compatible` provider (or the `lmstudio` alias) — no cloud API key required.

**Prerequisites:**

1. Load a model in LM Studio
2. Start the local server (Developer / Local Server tab, default port `1234`)
3. Copy the model identifier shown in LM Studio (or list models via `GET http://localhost:1234/v1/models`)

**`.env.lmstudio.example`** (copy to `python/.env` for local testing):

```bash
LLM_PROVIDER=lmstudio
LLM_BASE_URL=http://localhost:1234/v1
LLM_API_KEY=lm-studio
LLM_MODEL=your-loaded-model-id
```

The factory treats `lmstudio` as `compatible` with the defaults above when `LLM_BASE_URL` / `LLM_API_KEY` are unset.

**CLI override:**

```bash
cd python
uv run llm-logic compare \
  --provider lmstudio \
  --base-url http://localhost:1234/v1 \
  --model your-loaded-model-id \
  --text-a "John is a tall doctor." \
  --text-b "He isn't tall."
```

**Implementation notes for [`compatible_provider.py`](python/src/llm_logic/llm/compatible_provider.py):**

- Use the `openai` Python SDK with `base_url` pointing at LM Studio
- `api_key` can be any non-empty string (LM Studio ignores it unless auth is enabled in server settings)
- Prefer `response_format={"type": "json_object"}` when the model supports it; fall back to prompt-only JSON + Pydantic parse
- Set a generous `timeout` (local inference can be slow on first token)
- On connection errors, surface a clear message: "Is LM Studio running on http://localhost:1234?"

**Model tips for lemma extraction:**

- Prefer instruction-tuned models (e.g. Llama 3.x, Qwen, Mistral) — JSON adherence varies by model size
- Smaller models may need the one-retry validation loop more often; logic-layer tests remain LLM-free

### Structured output strategy

Preferred approach: **Pydantic parse + one retry** (keeps dependencies minimal).

Optional upgrade: add **`instructor`** for provider-native structured output if parsing proves flaky in practice.

[`python/src/llm_logic/extraction/decompose.py`](python/src/llm_logic/extraction/decompose.py):

1. Send decomposition prompt (see below)
2. Parse JSON → `LemmaSet.model_validate(...)`
3. On validation failure, retry once with the error message appended

### Decomposition prompt requirements

- Split compound sentences into atomic lemmas
- Resolve coreference ("he" → canonical `subject`)
- Normalize to lowercase snake_case identifiers
- Encode negation in `polarity`, not in predicate name
- Return JSON only, no prose

## Public library API

[`python/src/llm_logic/__init__.py`](python/src/llm_logic/__init__.py):

```python
class Verdict(StrEnum):
    COMPATIBLE = "compatible"
    NON_COMPATIBLE = "non_compatible"
    NON_RELATED = "non_related"

@dataclass
class CompareResult:
    verdict: Verdict
    lemmas_a: list[Lemma]
    lemmas_b: list[Lemma]
    overlapping_atoms: list[str]
    explanation: str | None = None

async def compare_texts(
    text_a: str,
    text_b: str,
    *,
    provider: LLMProvider | None = None,
) -> CompareResult: ...

def compute_verdict(lemmas_a: list[Lemma], lemmas_b: list[Lemma]) -> CompareResult: ...
async def decompose_text(text: str, *, provider: LLMProvider | None = None) -> list[Lemma]: ...
```

`compute_verdict` is synchronous and testable without network calls.

## CLI (Typer)

Entry point in [`pyproject.toml`](python/pyproject.toml):

```toml
[project.scripts]
llm-logic = "llm_logic.cli:app"
```

Usage:

```bash
cd python
uv run llm-logic compare \
  --text-a "John is a tall doctor who works at the city hospital." \
  --text-b "He isn't tall."
```

Flags:

- `--file-a`, `--file-b`
- `--json` (machine-readable `CompareResult`)
- `--provider`, `--model`, `--base-url` overrides

Exit codes: `0` = compatible, `1` = non_compatible, `2` = non_related (document in README; or always `0` with `--json` — pick one and stay consistent).

## Tooling & dependencies

[`python/pyproject.toml`](python/pyproject.toml) with **uv** (or pip-compatible):

| Package         | Role                              |
| --------------- | --------------------------------- |
| `pydantic`      | Schema validation                 |
| `z3-solver`     | Native SAT reasoning              |
| `typer[all]`    | CLI                               |
| `python-dotenv` | Env loading                       |
| `openai`        | OpenAI + compatible providers     |
| `anthropic`     | Anthropic provider                |
| `httpx`         | Async HTTP (transitive / utility) |

**Dev:** `pytest`, `pytest-asyncio`, `ruff`, `mypy` (optional strict typing on `src/`)

```bash
cd python
uv sync
uv run pytest
uv run llm-logic compare --text-a "..." --text-b "..."
```

## Test strategy

Unit tests on the deterministic core (no LLM network):

| Case                     | lemmas A                    | lemmas B                  | Expected         |
| ------------------------ | --------------------------- | ------------------------- | ---------------- |
| Consistent extension     | `is_tall(john)=T`           | `is_doctor(john)=T`       | `compatible`     |
| Direct contradiction     | `is_tall(john)=T`           | `is_tall(john)=F`         | `non_compatible` |
| Unrelated domain         | `is_tall(john)=T`           | `market_fell(sp500)=T`    | `non_related`    |
| Shared subject, new fact | `works_at(john,hospital)=T` | `treats_patients(john)=T` | `compatible`     |

Add golden JSON fixtures under [`python/tests/fixtures/`](python/tests/fixtures/) for `LemmaSet` parsing.

Manual integration test (LM Studio): copy `.env.lmstudio.example` → `.env`, start LM Studio server, run CLI on real sentences.

Manual integration test (cloud): set provider + API key in `.env`, run CLI on real sentences.

## Example end-to-end

**A:** `"John is a tall doctor who works at the city hospital."`  
**B:** `"He isn't tall."`

1. LLM → A: `is_tall(john)=T`, `is_doctor(john)=T`, `works_at(john,city_hospital)=T`
2. LLM → B: `is_tall(john)=F`
3. Relatedness: overlap on `(john, is_tall)`
4. Z3: `is_tall__john=True` AND `is_tall__john=False` → **non_compatible**

## Python-specific advantages over TS plan

- Native Z3 bindings (faster init, smaller footprint than 32MB WASM, richer API for unsat cores)
- Pydantic is the natural fit for LLM JSON validation
- Easier future extension to notebooks, spaCy/transformers, or PySAT alternatives
- `uv` gives reproducible envs with minimal friction

## Implementation order

1. Scaffold `python/pyproject.toml`, package layout, `.env.example`, `.env.lmstudio.example`, root `.gitignore` entries
2. Pydantic schemas + `Verdict` / `CompareResult` types
3. Logic layer: `atoms`, `relatedness`, `solver`, `verdict` + pytest
4. LLM provider protocol, factory, decomposition prompt/parser
5. `compare_texts` / `decompose_text` public API
6. Typer CLI + README with install/run examples

## Relationship to TypeScript plan

The TypeScript plan lives alongside this file as [`typescript-llm-logic-verdict.plan.md`](typescript-llm-logic-verdict.plan.md). If both are implemented later:

- TypeScript → `typescript/` subfolder
- Python → `python/` subfolder (this plan)
- Shared concept: same `Lemma` schema, same verdict semantics, same CLI flags
