---
name: Sprint 3 LangChain agent
overview: Add a new `dnd_agent_agent` package that wires `create_agent` + `InMemorySaver` to existing `retrieve()`, `calculator`, and `create_web_search_tool()`, with a versioned system prompt, OpenRouter-ready chat model config, structured trace logging, CLI entrypoint, deterministic unit tests using `GenericFakeChatModel`, and mandatory human docs under ai-docs-public/implementation-roadmap-docs/sprint-03/ (HUMAN_SETUP_sprint-03-langchain-agent.md + HUMAN_MANUAL_TESTS_sprint-03-langchain-agent.md; feature slug per user rule).
todos:
  - id: deps-agents
    content: Add langchain, langchain-openai, langgraph to pyproject.toml; reconcile langchain-core pins after pip resolution
    status: completed
  - id: query-rules-tool
    content: Implement dnd_agent_agent.query_rules_tool wrapping retrieve() with labeled snippets + size cap + ToolException handling
    status: completed
  - id: model-openrouter
    content: Implement ChatOpenAI factory (OpenRouter vs OpenAI, headers, DM_AGENT_MODEL)
    status: completed
  - id: agent-factory
    content: Implement create_agent + InMemorySaver + wire calculator, web_search, query_rules; load prompts/dm_system_v1.md
    status: completed
  - id: system-prompt
    content: Author prompts/dm_system_v1.md per sprint §2 / PRD (tools, tone, RAG/Tavily, no raw JSON narration)
    status: completed
  - id: cli-traces
    content: Add dm-chat CLI with thread_id, structured tool-invocation logging
    status: completed
  - id: tests-fake-llm
    content: Add tests/test_agent_scenarios.py (GenericFakeChatModel) for scenarios a–d + tests/test_agent_prompt_sync.py
    status: completed
  - id: human-docs
    content: "Mandatory: HUMAN_SETUP_sprint-03-langchain-agent.md + HUMAN_MANUAL_TESTS_sprint-03-langchain-agent.md under ai-docs-public/implementation-roadmap-docs/sprint-03/; include tool-failure / sprint §5 in setup or manual doc"
    status: completed
isProject: false
---

# Sprint 3 — LangChain agent implementation

## Current baseline

- **RAG:** [`src/dnd_agent_rag/retrieve.py`](src/dnd_agent_rag/retrieve.py) exposes deterministic `retrieve(query, k=..., where=...)`.
- **Tools:** [`src/dnd_agent_tools/calc_tool.py`](src/dnd_agent_tools/calc_tool.py) (`calculator`, `invoke({"expression": ...})`) and [`src/dnd_agent_tools/web_search.py`](src/dnd_agent_tools/web_search.py) (`create_web_search_tool()`, `invoke({"query": ...})`), both `langchain_core.tools`.
- **Deps:** [`pyproject.toml`](pyproject.toml) pins `langchain-core` + `langchain-text-splitters` only — **no** `langchain`, `langchain-openai`, or `langgraph` yet.

**Context7 confirmation** (library `/websites/langchain_oss_python_langchain`): production path is `from langchain.agents import create_agent` with optional `checkpointer=InMemorySaver()` from `langgraph.checkpoint.memory`, and `invoke(..., {"configurable": {"thread_id": "..."}})` for multi-turn memory. Unit tests can use `GenericFakeChatModel` from `langchain_core.language_models.fake_chat_models` to script `AIMessage` + `tool_calls` without a live API.

## Architecture (target)

```mermaid
flowchart LR
  CLI[dm_chat_CLI] --> build[build_agent]
  build --> agent[create_agent]
  agent --> llm[ChatOpenAI]
  agent --> cp[InMemorySaver]
  agent --> t1[query_rules]
  agent --> t2[calculator]
  agent --> t3[web_search]
  t1 --> retrieve[retrieve]
```

- **Single orchestration choice:** Lock on **`create_agent`** (not a hand-rolled `bind_tools` loop) so Sprint 4 state tools plug in the same way.
- **Memory:** `InMemorySaver` + fixed `thread_id` per CLI session (or flag) so scenario **d** and manual QA **4** work.

## Human-facing documentation (required for every planned feature)

**Convention:** `{feature}` for this work is **`sprint-03-langchain-agent`**. Both files live under **`ai-docs-public/implementation-roadmap-docs/sprint-03/`** (same pattern as [`HUMAN_MANUAL_TESTS_sprint-02-tools.md`](../../ai-docs-public/implementation-roadmap-docs/sprint-02/HUMAN_MANUAL_TESTS_sprint-02-tools.md)).

### [`HUMAN_SETUP_sprint-03-langchain-agent.md`](../../ai-docs-public/implementation-roadmap-docs/sprint-03/HUMAN_SETUP_sprint-03-langchain-agent.md)

Must document everything a human must do that the AI cannot do for them:

- Copy or update **`.env`** from `.env.example`; set **`OPENROUTER_API_KEY`** (recommended) or **`OPENAI_API_KEY`** for the chat model path; set **`TAVILY_API_KEY`** for live web search; optional **`OPENROUTER_HTTP_REFERER`** / **`OPENROUTER_APP_TITLE`**; new **`DM_AGENT_MODEL`** (document default).
- **Tavily:** point to creating or copying an API key from the Tavily account/dashboard if not already done from Sprint 2.
- **Chroma index:** run rebuild/ingest so `query_rules` has data (reference existing `dnd_agent_rag` CLI / docs).
- **`pip install -e ".[dev]"`** after dependency changes.
- Any **OpenRouter** account navigation steps if a reader has no key yet (high level: sign in, create key, paste into `.env`).
- Link to sprint tool-failure expectation (in-character errors): can be a subsection here or cross-link to the manual tests doc.

### [`HUMAN_MANUAL_TESTS_sprint-03-langchain-agent.md`](../../ai-docs-public/implementation-roadmap-docs/sprint-03/HUMAN_MANUAL_TESTS_sprint-03-langchain-agent.md)

Must list **manual** checks the human runs that the implementation is expected to pass:

- All **four** checks from [sprint-03 §10](../../ai-docs-public/implementation-roadmap-docs/sprint-03/sprint-03-langchain-agent.md) (Blinded + `query_rules` in logs, arithmetic + `calculator`, off-corpus + `web_search` + citation style, two-turn continuity).
- How to run **`dm-chat`** (or chosen script name) and where to look for **tool trace logs**.
- **Unit test** command for agent tests (no live API): `pytest tests/test_agent_scenarios.py tests/test_agent_prompt_sync.py -q` (adjust paths to match implementation).
- Optional **`@pytest.mark.integration`** block: same env + index assumptions as other integration tests.

**Sprint §5 / checklist §6 (failure modes):** Include a short subsection here (or a linked sprint-03 note) stating that tool failures should surface as in-character DM limitations in player-facing text while full exceptions are logged server-side only.

## 1) Dependencies and version alignment

Add to [`pyproject.toml`](pyproject.toml) (exact compatible ranges settled at implementation time after `pip` resolution):

- `langchain` — provides `create_agent`.
- `langchain-openai` — `ChatOpenAI` for OpenAI-compatible endpoints.
- `langgraph` — `InMemorySaver` checkpointer.

**Risk:** `langchain` may require a newer `langchain-core` than today’s pin; reconcile `langchain-core` / `langchain` / `langgraph` versions in one pass so imports (`langchain.agents`, `langchain_core`, `langgraph`) stay consistent.

## 2) New package `dnd_agent_agent`

Suggested layout under `src/dnd_agent_agent/`:

| Module | Responsibility |
|--------|----------------|
| `query_rules_tool.py` | `@tool` wrapping `retrieve(question)` (arg name `question` per sprint doc): format top-k chunks with **source labels** (from chunk `metadata["source"]`), cap total characters (mitigate context overflow per sprint §8), return a single string for the model. |
| `model_factory.py` | Build `ChatOpenAI`: resolve API key with same precedence as embeddings (**`OPENROUTER_API_KEY` first**, else `OPENAI_API_KEY`), set `base_url` to OpenRouter when using OpenRouter key (mirror logic in [`src/dnd_agent_rag/chroma_store.py`](src/dnd_agent_rag/chroma_store.py): `https://openrouter.ai/api/v1`), optional `OPENROUTER_HTTP_REFERER` / `OPENROUTER_APP_TITLE` as default headers. Model id via new env e.g. `DM_AGENT_MODEL` (default something small/cheap on OpenRouter, documented). |
| `agent_factory.py` | Load system prompt text; assemble tools list `[query_rules, calculator, web_search_tool]`; `create_agent(model, tools=..., system_prompt=..., checkpointer=InMemorySaver())`. Export a small `run_turn(messages, thread_id, log_tools=True)` helper if it keeps CLI/tests thin. |
| `cli.py` | Runnable entrypoint: `load_dotenv`, basic REPL or one-shot `--message`, JSON **trace logging** to stderr (or structured `logging`) listing tool names invoked each turn (acceptance criteria 1–2, manual QA). |
| `prompts.py` or inline | Resolve path to repo-root [`prompts/dm_system_v1.md`](prompts/dm_system_v1.md) (new file; content per sprint §2 + PRD cross-refs: DM voice, enumerated tools + triggers, no invented math, RAG-before-ruling, Tavily when RAG thin, **no narrating raw tool JSON**, instruction to cite web results “According to …”). |

**Tool errors (sprint §5):** Rely on existing `ToolException` messages from Sprint 2 tools; add the same pattern inside `query_rules` if `retrieve` raises (log full exception at ERROR; tool returns a short in-character limitation string, not a stack trace). Optionally wrap tool bodies — only if the agent surface does not already surface tracebacks (verify with one failing test).

**Optional tools** from sprint §3 (`lookup_spell`, `roll_dice`): **defer** unless time permits — corpus metadata today is `source` / `section` only ([`src/dnd_agent_rag/ingest.py`](src/dnd_agent_rag/ingest.py)), so metadata-filter spell lookup is not wired without ingest changes.

## 3) Versioned system prompt + sync test

- Add **[`prompts/dm_system_v1.md`](prompts/dm_system_v1.md)** (markdown body only; version in filename).
- Add **`tests/test_agent_prompt_sync.py`** (or similar): single source of truth list of tool names bound in `agent_factory` must each appear as a substring in the loaded prompt file (acceptance criterion **4**). Keeps “changing tools requires updating the prompt” enforceable in CI.

## 4) Tests (3+ scenarios, tool assertions)

Per sprint §4 and §6, without requiring live LLM in default CI:

- **`tests/test_agent_scenarios.py`** using `GenericFakeChatModel` with an iterator of `AIMessage`s:
  - **a)** First response: `tool_calls` → `query_rules`; second: plain text (assert final message content + that agent ran without error).
  - **b)** Force `calculator` tool call sequence.
  - **c)** Sequence `query_rules` then `web_search` (two tool rounds + final text).
  - **d)** Two `invoke` calls with same `thread_id` and a fake model sequence that expects prior context (minimal assertion: second invoke receives expanded message history length or fake model captures prior user text — whatever `create_agent` exposes reliably).

Capture/assert **tool names** from trace callback or by inspecting final message list if the test API allows.

**Integration (optional, marked `@pytest.mark.integration`):** one scenario with real keys + built index mirroring manual QA — skip without env, same pattern as [`tests/test_integration_retrieval.py`](tests/test_integration_retrieval.py).

## 5) Console script + docs

- Add **`[project.scripts]`** in [`pyproject.toml`](pyproject.toml), e.g. `dm-chat = "dnd_agent_agent.cli:main"`.
- **Human docs** are specified in full in the section **Human-facing documentation (required for every planned feature)** above; implementation must **create** both markdown files at repo root (not only mention them in this plan).
- Optional extra: a short sprint-local note under [`ai-docs-public/implementation-roadmap-docs/sprint-03/`](../../ai-docs-public/implementation-roadmap-docs/sprint-03/) only if duplicating failure-mode text would clutter the manual tests file — preference is to keep failure-mode guidance in **`HUMAN_MANUAL_TESTS_sprint-03-langchain-agent.md`** or **`HUMAN_SETUP_sprint-03-langchain-agent.md`** so humans have one place to look.

## 6) Non-goals (this sprint)

- No HTTP server unless you explicitly expand scope later.
- No `lookup_spell` / `roll_dice` unless added as a fast follow-up.
- No token summarization for long history (document as post-v1 per sprint §1.4).
