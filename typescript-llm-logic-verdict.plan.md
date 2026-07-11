---
name: LLM Logic Verdict
overview: Scaffold a TypeScript library + CLI that uses a provider-agnostic LLM to decompose two texts into normalized factual lemmas, then applies a deterministic Z3 SAT pipeline to return `compatible`, `non_compatible`, or `non_related`.
todos:
  - id: scaffold
    content: Scaffold package.json, tsconfig, vitest, .gitignore, .env.example
    status: pending
  - id: types-schema
    content: Define Lemma/Verdict types and Zod schemas in src/types.ts and src/extraction/schema.ts
    status: pending
  - id: logic-core
    content: Implement atoms, relatedness, Z3 solver, and verdict orchestration with unit tests
    status: pending
  - id: llm-layer
    content: Implement provider-agnostic LLM interface, factory, and decomposition prompt/parser
    status: pending
  - id: public-api
    content: Export compareTexts and lower-level functions from src/index.ts
    status: pending
  - id: cli
    content: Add commander-based CLI with text/file input and JSON output mode
    status: pending
isProject: false
---

# LLM Logic Compatibility Checker (TypeScript)

## Goal

Build a greenfield TypeScript project in [`typescript/`](typescript/) inside [`/home/luhhujbb/src/luhhujbb/llm-logic-llm`](/home/luhhujbb/src/luhhujbb/llm-logic-llm) that:

1. Decomposes a long text (A) into **lemmas of fact** via LLM
2. Decomposes a shorter text (B) the same way
3. Runs **formal boolean reasoning** (Z3 SAT) to return one of:
   - `compatible` — B's facts are about the same topic as A and do not contradict A
   - `non_compatible` — B's facts relate to A but contradict at least one asserted fact
   - `non_related` — B's facts share no meaningful overlap with A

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

## Core data model

Define a strict JSON schema (validated with **Zod**) for LLM output:

```typescript
type Lemma = {
  subject: string; // canonical entity, e.g. "john"
  predicate: string; // canonical property/relation, e.g. "is_tall"
  polarity: boolean; // true = affirmed, false = negated
  raw?: string; // original surface phrase (debug/audit)
};

type LemmaSet = {
  lemmas: Lemma[];
  entities?: string[]; // optional LLM-provided entity list for relatedness
};
```

Each lemma maps to one boolean atom: `atom = "${predicate}__${subject}"` (sanitized identifier).

Example:

- A: `"John is tall"` → `{ subject: "john", predicate: "is_tall", polarity: true }`
- B: `"John isn't tall"` → same atom, `polarity: false` → **non_compatible**

## Verdict logic (formal, deterministic)

### Step 1 — Relatedness (pre-SAT gate)

Before SAT, check whether B is about the same world as A:

- Build overlap keys from both sets: `(subject, predicate)` pairs
- Also count shared `subject` when predicates are in the same family (initially: exact subject match + at least one shared predicate **or** shared subject with lemmas on both sides)
- If overlap is empty → return `non_related` immediately

This keeps "stock market fell" vs "John is tall" out of the SAT solver.

### Step 2 — SAT compatibility

Use **`z3-solver`** (WASM, full TypeScript types, extensible to SMT later):

1. Create one `Bool` variable per unique atom across A ∪ B
2. Add A's lemmas as unit constraints (`atom === polarity`)
3. Add B's lemmas as unit constraints
4. `solver.check()`:
   - `sat` → `compatible`
   - `unsat` → `non_compatible`

Optional refinement (phase 2, not required for v1): use `solver.check(...assumptions)` to identify **which** B lemmas cause UNSAT for explainability.

## LLM layer (provider-agnostic)

Introduce a small port interface in [`typescript/src/llm/provider.ts`](typescript/src/llm/provider.ts):

```typescript
interface LLMProvider {
  completeJson<T>(prompt: string, schema: z.ZodSchema<T>): Promise<T>;
}
```

Factory reads env/config and instantiates one of:

| Provider          | Env vars                                                              |
| ----------------- | --------------------------------------------------------------------- |
| OpenAI            | `LLM_PROVIDER=openai`, `OPENAI_API_KEY`, `LLM_MODEL`                  |
| Anthropic         | `LLM_PROVIDER=anthropic`, `ANTHROPIC_API_KEY`, `LLM_MODEL`            |
| OpenAI-compatible | `LLM_PROVIDER=compatible`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` |
| LM Studio         | Alias for `compatible` with LM Studio defaults (see below)            |

Implementations use the official SDKs where available; the compatible provider uses the OpenAI client with a custom `baseURL` (works for LM Studio, Ollama, vLLM, LiteLLM, etc.).

### Local testing with LM Studio

LM Studio exposes an **OpenAI-compatible** API at `http://localhost:1234/v1`. Use the `compatible` provider (or the `lmstudio` alias) — no cloud API key required.

**Prerequisites:**

1. Load a model in LM Studio
2. Start the local server (Developer / Local Server tab, default port `1234`)
3. Copy the model identifier shown in LM Studio (or list models via `GET http://localhost:1234/v1/models`)

**`.env.lmstudio.example`** (copy to `typescript/.env` for local testing):

```bash
LLM_PROVIDER=lmstudio
LLM_BASE_URL=http://localhost:1234/v1
LLM_API_KEY=lm-studio
LLM_MODEL=your-loaded-model-id
```

The factory treats `lmstudio` as `compatible` with the defaults above when `LLM_BASE_URL` / `LLM_API_KEY` are unset.

**CLI override:**

```bash
cd typescript
npx llm-logic compare \
  --provider lmstudio \
  --base-url http://localhost:1234/v1 \
  --model your-loaded-model-id \
  --text-a "John is a tall doctor." \
  --text-b "He isn't tall."
```

**Implementation notes for [`compatible.ts`](typescript/src/llm/compatible.ts):**

- Use the `openai` SDK with `baseURL: "http://localhost:1234/v1"`
- `apiKey` can be any non-empty string (LM Studio ignores it unless auth is enabled)
- Prefer `response_format: { type: "json_object" }` when supported; fall back to prompt-only JSON + Zod parse
- Set a generous request timeout for slow local inference
- On connection errors, surface: "Is LM Studio running on http://localhost:1234?"

**Model tips:** prefer instruction-tuned models for JSON output; smaller models may rely on the retry loop more often.

### Decomposition prompt strategy

[`typescript/src/extraction/decompose.ts`](typescript/src/extraction/decompose.ts) will:

- Ask the LLM to return **only JSON** matching `LemmaSet`
- Require **canonicalized** `subject` / `predicate` (lowercase snake_case, coreference resolved: "he" → `john`)
- Split compound sentences into multiple atomic lemmas
- Preserve negation explicitly in `polarity`
- Reject/repair invalid JSON via Zod + one retry with the validation error

## Public library API

[`typescript/src/index.ts`](typescript/src/index.ts) exports:

```typescript
type Verdict = "compatible" | "non_compatible" | "non_related";

interface CompareResult {
  verdict: Verdict;
  lemmasA: Lemma[];
  lemmasB: Lemma[];
  overlappingAtoms: string[];
  explanation?: string; // human-readable summary
}

async function compareTexts(
  textA: string,
  textB: string,
  options?: { provider?: LLMProvider },
): Promise<CompareResult>;
```

Also export lower-level pieces (`decomposeText`, `computeVerdict`) so tests can bypass the LLM.

## CLI

Thin wrapper in [`typescript/src/cli.ts`](typescript/src/cli.ts) using **commander**:

```bash
npx llm-logic compare \
  --text-a "John is a doctor who works at the hospital." \
  --text-b "He treats patients every day."
```

Options:

- `--file-a`, `--file-b` for file input
- `--json` for machine-readable output
- `--provider`, `--model`, `--base-url` overrides

Exit codes: `0` compatible, `1` non_compatible, `2` non_related (or always 0 with verdict in JSON — document clearly).

## Project scaffold

```
llm-logic-llm/
  typescript/
    package.json          # name: llm-logic-llm, bin: llm-logic
    tsconfig.json         # strict, ESM, outDir dist
    vitest.config.ts
    .env.example
    .env.lmstudio.example
    src/
      index.ts
      cli.ts
      types.ts
      llm/
        provider.ts
        factory.ts
        openai.ts
        anthropic.ts
        compatible.ts
      extraction/
        decompose.ts
        prompt.ts
        schema.ts
      logic/
        atoms.ts          # lemma → Z3 Bool vars
        relatedness.ts
        solver.ts         # Z3 init + check
        verdict.ts        # orchestrates relatedness + SAT
    tests/
      logic/
        relatedness.test.ts
        verdict.test.ts   # mocked lemmas, no network
      extraction/
        schema.test.ts
```

### Key dependencies

- **Runtime**: `zod`, `z3-solver`, `commander`, `dotenv`
- **LLM SDKs** (optional peer or direct deps): `openai`, `@anthropic-ai/sdk`
- **Dev**: `typescript`, `tsx`, `vitest`, `@types/node`

Build: `tsc` → `dist/`; CLI entry via `bin` field.

## Test strategy

Focus tests on the deterministic core (no flaky LLM calls):

| Case                 | lemmas A                    | lemmas B                  | Expected         |
| -------------------- | --------------------------- | ------------------------- | ---------------- |
| Consistent extension | `is_tall(john)=T`           | `is_doctor(john)=T`       | `compatible`     |
| Direct contradiction | `is_tall(john)=T`           | `is_tall(john)=F`         | `non_compatible` |
| Unrelated domain     | `is_tall(john)=T`           | `market_fell(sp500)=T`    | `non_related`    |
| Shared subject only  | `works_at(john,hospital)=T` | `treats_patients(john)=T` | `compatible`     |

Add 1–2 golden JSON fixtures for decomposition schema validation.

Manual integration test (LM Studio): copy `.env.lmstudio.example` → `.env`, start LM Studio server, run CLI on real sentences.

Manual integration test (cloud): set `LLM_PROVIDER` + API key in `.env`, run CLI on real sentences.

## Example end-to-end behavior

**Input A:** `"John is a tall doctor who works at the city hospital."`

**Input B:** `"He isn't tall."`

**Pipeline:**

1. LLM → A lemmas: `is_tall(john)=T`, `is_doctor(john)=T`, `works_at(john,city_hospital)=T`
2. LLM → B lemmas: `is_tall(john)=F`
3. Relatedness: overlap on `(john, is_tall)` → proceed
4. Z3: cannot satisfy `is_tall__john=true` AND `is_tall__john=false` → **non_compatible**

## Risks and mitigations

| Risk                                     | Mitigation                                                                              |
| ---------------------------------------- | --------------------------------------------------------------------------------------- |
| LLM inconsistent normalization           | Strict prompt + Zod validation + retry; deterministic atom builder                      |
| Coreference errors ("he" → wrong entity) | Prompt requires explicit subject resolution; expose raw lemmas in output for inspection |
| Z3 WASM init cost (~32MB)                | Initialize solver once per `compareTexts` call; acceptable for CLI/library v1           |
| Over-broad relatedness                   | Start with `(subject,predicate)` overlap; tune with tests before adding fuzzy matching  |

## Implementation order

1. Scaffold TS project + types + Zod schema
2. Implement logic layer (`relatedness`, `atoms`, `solver`, `verdict`) with unit tests
3. Implement LLM provider interface + factory + one provider (OpenAI-compatible as default dev path)
4. Implement decomposition prompt + `decomposeText`
5. Wire `compareTexts` + CLI
6. Add `.env.example` and minimal README usage section

## Relationship to Python plan

The Python plan lives alongside this file as [`python-llm-logic-verdict.plan.md`](python-llm-logic-verdict.plan.md). If both are implemented:

- TypeScript → `typescript/` subfolder (this plan)
- Python → `python/` subfolder
- Shared concept: same `Lemma` schema, same verdict semantics, same CLI flags
