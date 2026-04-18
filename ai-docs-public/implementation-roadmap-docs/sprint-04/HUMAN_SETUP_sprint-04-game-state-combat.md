# Human setup — Sprint 4 (game state + combat tools)

Complete these steps so `dm-chat`, state import/export, and tests work.

## 1. Python environment

From the repository root (you may already use a virtualenv):

```bash
source .venv/bin/activate
pip install -e ".[dev]"
```

## 2. Environment variables (`.env`)

Sprint 4 adds **no new required keys**. Reuse the same `.env` as Sprint 3:

- **Chat model:** `OPENROUTER_API_KEY` (recommended) or `OPENAI_API_KEY`
- **Tavily (web search):** `TAVILY_API_KEY`
- **Embeddings / Chroma (query_rules + lookup_spell):** the same variables used to build the Sprint 1 index (see Sprint 1 docs). If the index is missing, `query_rules` / `lookup_spell` may return empty hits until you ingest.

Copy from `.env.example` if needed:

```bash
cp .env.example .env
```

## 3. Optional: state JSON files

No server setup. For manual resume, use files you create with `dm-chat --export-state` (see manual tests doc).
