# Human setup — Sprint 3 (LangChain DM agent)

Complete these steps once so `dm-chat` and integration checks can run. The agent reuses the same API keys as Sprint 1–2 where possible.

## 1. Python environment

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## 2. Environment variables (`.env`)

Copy `.env.example` to `.env` if you have not already:

```bash
cp .env.example .env
```

### Chat model (required for `dm-chat`)

The agent uses **`OPENROUTER_API_KEY`** (recommended) or **`OPENAI_API_KEY`** as the Bearer token for `langchain_openai.ChatOpenAI`.

- **OpenRouter:** Sign in at [openrouter.ai](https://openrouter.ai/), create an API key, set `OPENROUTER_API_KEY` in `.env`. Optionally set `OPENROUTER_HTTP_REFERER` and `OPENROUTER_APP_TITLE` for dashboard attribution.
- **OpenAI only:** Unset `OPENROUTER_API_KEY` and set `OPENAI_API_KEY` for the official OpenAI API.

Optional chat overrides (see `.env.example`):

- **`DM_AGENT_MODEL`** — Model id (default on OpenRouter: `openai/gpt-4o-mini`; default on OpenAI: `gpt-4o-mini`).
- **`DM_AGENT_API_BASE`** — Override API base URL (normally inferred from keys).
- **`DM_AGENT_TEMPERATURE`** — Float, default `0.2`.

### Tavily (for live `web_search` in the agent)

Set **`TAVILY_API_KEY`** in `.env`. Create or rotate a key in your [Tavily](https://www.tavily.com/) account if needed (same as Sprint 2).

### RAG index (for real `query_rules` against your corpus)

Build the Chroma index so retrieval is non-empty:

```bash
python -m dnd_agent_rag.cli rebuild
```

Requires embedding credentials (`OPENROUTER_API_KEY` or `OPENAI_API_KEY`) per [HUMAN_SETUP.md](ai-docs-public/implementation-roadmap-docs/sprint-01/HUMAN_SETUP.md).

## 3. Tool failures (player-facing vs logs)

If a tool raises, the model should answer **in character** with a limitation—not paste stack traces. Full exceptions are for **server logs** only. See [HUMAN_MANUAL_TESTS_sprint-03-langchain-agent.md](HUMAN_MANUAL_TESTS_sprint-03-langchain-agent.md) §Failure modes.
