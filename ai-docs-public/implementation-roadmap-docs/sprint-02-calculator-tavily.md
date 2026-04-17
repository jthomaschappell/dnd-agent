# Sprint 2 — Calculator and Tavily tools (implementation roadmap)

**PRD:** [Section 12 — Sprint 2](../ai-docs-public/prd.md), [Sections 4.6–4.7, 5](../ai-docs-public/prd.md)  
**Objective:** LangChain-compatible **calculator** and **Tavily web_search** tools, each testable **without** the agent and **without** game state or RAG index.

**Context7 library IDs consulted:** `/tavily-ai/tavily-python`, `/websites/langchain_oss_python_langchain`.

---

## 1. Calculator tool

### 1.1 Requirements

- Safe arithmetic only: **no** arbitrary code execution.
- Allowed grammar: numbers, `+ - * /`, parentheses, decimals (align with PRD).
- Map to LangChain tool surface: `@tool` decorator or `StructuredTool` with explicit args schema (LangChain OSS pattern: `from langchain.tools import tool`).

### 1.2 Implementation plan

- Parser: use a restricted AST evaluator or a small grammar parser (e.g. `ast` with whitelist of nodes only, or `simpleeval`-style library). Enforce **max expression length** to reduce prompt-injection surface.
- Return: numeric result as string or float; on illegal input raise a **tool error** with a short message (never silent wrong answer).
- Unit tests: matrix of valid expressions; division by zero; overflow / very large inputs; rejected tokens (`__import__`, strings, function calls).

### 1.3 LangChain wiring (Context7)

- Define: `@tool def calculator(expression: str) -> str: ...`
- For model binding later: `model.bind_tools([calculator, ...])` — tools are invoked with structured `tool_calls` and results returned as `ToolMessage` with matching `tool_call_id`.

---

## 2. Tavily `web_search(query)` tool

### 2.1 Requirements (PRD Section 4.6)

- Structured payload for narration citations: **title, url, snippet** (map from Tavily `content` / `raw_content` fields).
- Configurable: max results, timeout, optional domain allow/deny lists.
- Failures = explicit tool errors, not empty strings.

### 2.2 Tavily Python API (Context7 — `/tavily-ai/tavily-python`)

```python
from tavily import TavilyClient
from tavily.errors import (
    MissingAPIKeyError,
    InvalidAPIKeyError,
    UsageLimitExceededError,
    BadRequestError,
    ForbiddenError,
    TimeoutError,
)

tavily_client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
response = tavily_client.search(
    query=...,
    search_depth="basic",  # or "advanced", "fast", "ultra-fast"
    max_results=5,
    timeout=30,
    include_domains=[...],  # optional
    exclude_domains=[...],  # optional
)
# response: query, answer (optional), results[{title, url, content, score, ...}], usage, ...
```

- Normalize each `results[]` entry to your **stable JSON/markdown** shape agreed for Sprint 3 (cross-cutting PRD note).
- Map exceptions to tool-return errors with retry guidance internally (optional backoff); surface **one** clean error string to the model.

### 2.3 Testing strategy

- **CI:** mock HTTP or Tavily client stub; assert shape and error paths.
- **Manual smoke:** env flag `RUN_TAVILY_LIVE=1` documented for one real query.

---

## 3. Cross-cutting (Sprint 2 → 3 handoff)

- Agree **one** tool result serialization (markdown table vs JSON string) for agent consumption.
- Document rate limits and env vars (`TAVILY_API_KEY`); never commit secrets.
- Optional: minimal harness `python -m tools_smoke` that invokes each tool without LangChain; or one-line `bind_tools` smoke per team preference (PRD acceptance).

---

## 4. Deliverables checklist

- [ ] `calculator` tool module + tests
- [ ] `web_search` tool module + mocked tests + documented live smoke
- [ ] Example script: “query X → Y-shaped structure”

---

## 5. Acceptance criteria

1. Calculator numerically correct on documented matrix; fails closed on illegal input.
2. Tavily tool returns stable structured results; API failures are explicit errors.
3. Neither tool depends on RAG index or game state to run full CI test suite.
4. Each tool invocable from LangChain-free harness **or** documented `bind_tools` smoke.

---

## 6. Risks and mitigations

| Risk | Mitigation |
|------|------------|
| Tavily timeouts / flakiness | Retries with backoff; configurable `timeout` |
| Calculator injection via `expression` | Strict parser, length limits, no namespaced calls |

---

## 7. Manual QA (Sprint 2)

1. `calculator`: evaluate `(2 + 3) * 4` and `10 / 2`; confirm results; pass garbage `import os` and confirm tool error.
2. `web_search` (live): query `"5e errata opportunity attack"` with `max_results=3`; confirm each result has non-empty `title`, `url`, and snippet-like `content`.
3. Temporarily set invalid `TAVILY_API_KEY`; confirm tool returns readable error (catch `InvalidAPIKeyError` per Tavily docs).
4. Run full unit suite with network disabled (CI mode); confirm no hanging or skipped assertions without mocks.
