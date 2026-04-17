---
name: Sprint 2 Tools
overview: Add a new `dnd_agent_tools` package with LangChain `@tool`-wrapped safe calculator and Tavily-backed `web_search`, fully unit-testable with mocks, plus a small example/smoke entrypoint and env documentation—without touching RAG ingest/retrieve logic.
todos:
  - id: deps-env
    content: Add tavily-python to pyproject.toml; extend .env.example with TAVILY_API_KEY and RUN_TAVILY_LIVE
    status: completed
  - id: calculator-module
    content: Implement dnd_agent_tools/calculator.py (AST whitelist, limits, ToolException) + @tool wrapper
    status: completed
  - id: web-search-module
    content: Implement dnd_agent_tools/web_search.py (factory, normalize JSON, exception mapping, optional retries)
    status: completed
  - id: tests
    content: Add tests/test_calculator_tool.py and tests/test_web_search_tool.py (mocked Tavily, no network)
    status: completed
  - id: smoke-example
    content: Add scripts/tools_example.py and dnd_agent_tools/smoke __main__ for LangChain-free harness + live flag
    status: completed
isProject: false
---

# Sprint 2 — Calculator and Tavily tools

## Current state

- Python package layout: [`pyproject.toml`](pyproject.toml) defines **`dnd-agent-rag`** with [`langchain-core`](pyproject.toml) / `langchain-text-splitters` only (no full `langchain` meta-package).
- No tools package yet; only [`src/dnd_agent_rag/`](src/dnd_agent_rag/) exists.
- Sprint spec: [`ai-docs-public/implementation-roadmap-docs/sprint-02/sprint-02-calculator-tavily.md`](ai-docs-public/implementation-roadmap-docs/sprint-02/sprint-02-calculator-tavily.md).

## Dependency and import decisions

- Add **`tavily-python`** to `project.dependencies` in [`pyproject.toml`](pyproject.toml) (PyPI name for `from tavily import TavilyClient`).
- Use **`from langchain_core.tools import tool, ToolException`** (not `langchain.tools`) so tools match existing pins and avoid adding the full LangChain distribution.
- During implementation, use **Context7** (library IDs from the sprint: `/tavily-ai/tavily-python`, `/websites/langchain_oss_python_langchain`) to confirm current **`TavilyClient.search`** kwargs (e.g. `search_depth` values) and **exception class names** if they differ slightly from the sprint snippet—map all relevant SDK errors to a single user/model-facing string via `ToolException` or equivalent LangChain pattern.

## Package layout (new)

Create **`src/dnd_agent_tools/`** (auto-discovered by existing `where = ["src"]`):

| Module | Responsibility |
|--------|----------------|
| [`src/dnd_agent_tools/calculator.py`](src/dnd_agent_tools/calculator.py) | Pure `safe_eval_expression(expr: str) -> str` (or float→string) + `@tool def calculator(expression: str) -> str` delegating to it. |
| [`src/dnd_agent_tools/web_search.py`](src/dnd_agent_tools/web_search.py) | Config dataclass or kwargs (max_results, timeout, search_depth, include_domains, exclude_domains), `normalize_results(response) -> list[dict]`, factory `create_web_search_tool(...)` returning `@tool` or `StructuredTool` with `query: str`. |
| [`src/dnd_agent_tools/__init__.py`](src/dnd_agent_tools/__init__.py) | Export `calculator`, `create_web_search_tool` (and types if useful). |
| Optional [`src/dnd_agent_tools/smoke.py`](src/dnd_agent_tools/smoke.py) | `python -m dnd_agent_tools.smoke`: invokes calculator + optional live Tavily when `RUN_TAVILY_LIVE=1`. |

**Sprint 3 handoff (serialization):** Return **one JSON string** from both tools (e.g. calculator: `{"result": "20"}` or plain numeric string per preference; web_search: `{"results":[{"title","url","snippet"},...]}`). JSON is easier for later agent parsing than markdown tables.

## Calculator (safe arithmetic)

- **`ast.parse(..., mode="eval")`** then recursive validation: allow only nodes needed for `+ - * /`, parentheses, decimals, and unary `+`/`-` on numbers: e.g. `Expression`, `BinOp` with `Add|Sub|Mult|Div`, `UnaryOp` with `UAdd|USub`, `Constant` (int/float), **no** `Name`, `Call`, `Attribute`, `Subscript`, `Lambda`, `**`, etc.
- Enforce **`MAX_EXPRESSION_LEN`** (e.g. 256–512) before parse.
- **Division by zero:** catch `ZeroDivisionError` → `ToolException` with a short message.
- **Overflow / huge values:** catch `OverflowError` (and optionally reject absurd literals) → `ToolException`.
- **Illegal tokens / tree:** `ToolException` with a short, non-leaky message (never return a wrong numeric answer).

## Tavily `web_search`

- Read API key from **`os.environ["TAVILY_API_KEY"]`** inside the factory or per-invoke (document in [`.env.example`](.env.example); do not commit secrets).
- Call `TavilyClient.search` with configurable **max_results**, **timeout**, **include_domains** / **exclude_domains**, **search_depth** (default e.g. `"basic"` unless Context7 recommends a safer default).
- Map each `results[]` item to **`title`, `url`, `snippet`** where `snippet` comes from `content` or `raw_content` (first non-empty), trimmed.
- On SDK/network failures: catch the Tavily exception types listed in the sprint (plus a generic fallback) and raise **`ToolException`** with **one** clear string (no empty success body).
- Optional **retry with backoff** for `TimeoutError`-class failures only—keep bounded (e.g. 2 retries) so CI never hangs; default timeouts conservative.

## Tests (no RAG, no game state, no network in CI)

- [`tests/test_calculator_tool.py`](tests/test_calculator_tool.py): matrix of valid expressions; div-by-zero; overflow-ish case; rejected inputs (`__import__`, strings, calls, `**`, names).
- [`tests/test_web_search_tool.py`](tests/test_web_search_tool.py): **mock** `TavilyClient.search` (or inject a fake client) to assert JSON shape, snippet mapping, and that representative exceptions become `ToolException` with readable messages.
- Follow existing pytest style ([`tests/test_embedding_resolve.py`](tests/test_embedding_resolve.py): fixtures, `monkeypatch` for env).

## Example / smoke deliverable

- Add [`scripts/tools_example.py`](scripts/tools_example.py) (or align name with repo’s `scripts/` convention): `load_dotenv()`, print calculator sample + **optional** web search when `RUN_TAVILY_LIVE=1`, demonstrating **query → Y-shaped JSON** as in sprint §4 checklist.
- Implement **`python -m dnd_agent_tools.smoke`** as the LangChain-free harness to satisfy acceptance #4 without pulling chat-model deps.

## Documentation touchpoints (minimal)

- Update [`.env.example`](.env.example) with **`TAVILY_API_KEY`** and **`RUN_TAVILY_LIVE`** comments only (no new markdown files unless you explicitly want HUMAN_SETUP extended later).

## Manual QA (from sprint §7)

After implementation: run calculator on `(2 + 3) * 4`, `10 / 2`; garbage like `import os` must error; live Tavily with `RUN_TAVILY_LIVE=1` on `"5e errata opportunity attack"`; invalid key path; full `pytest` with mocks (no network).

```mermaid
flowchart LR
  subgraph ci [CI_unit_tests]
    MockTavily[Mock_TavilyClient]
    CalcAST[AST_whitelist_eval]
  end
  subgraph live [Optional_live_smoke]
    EnvKey[TAVILY_API_KEY]
    TavilyAPI[TavilyClient.search]
  end
  CalcAST --> calculatorTool[calculator_LangChain_tool]
  MockTavily --> webSearchTool[web_search_LangChain_tool]
  EnvKey --> TavilyAPI --> webSearchTool
```
