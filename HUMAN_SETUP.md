# Human setup (secrets, accounts, and optional hosting)

Cursor and automation **cannot** log into vendor dashboards or create a real `.env` for you. Complete these steps on your machine once (or configure your CI provider’s secret store for automated runs).

## 1. Python environment

1. Install **Python 3.11+**.
2. From the repository root, create a virtual environment and install the package in editable mode:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## 2. OpenRouter API key (embeddings; required for ingest + retrieval)

This project calls **OpenAI-compatible `/v1/embeddings`** through **OpenRouter** by default (`https://openrouter.ai/api/v1`), using the embedding model `openai/text-embedding-3-small` (1536 dimensions). Chat models such as GPT-5.4 are **not** used on the RAG path.

1. Sign in to [OpenRouter](https://openrouter.ai/) in your browser and create an API key (billing / limits are **human** steps on their side).
2. Copy `.env.example` to `.env` in the repository root (this file is gitignored):

```bash
cp .env.example .env
```

3. Edit `.env` and set at minimum:

```bash
OPENROUTER_API_KEY=sk-or-v1-...your-real-key...
```

4. Optional OpenRouter headers (recommended by OpenRouter for attribution in their dashboard):

```bash
OPENROUTER_HTTP_REFERER=https://github.com/yourusername/dnd-agent
OPENROUTER_APP_TITLE=dnd-agent-rag
```

5. Never commit `.env` or paste secrets into issues, PRs, or chat logs.

### Overrides (advanced)

- **`EMBEDDING_API_BASE`**: Override the embeddings base URL (default when using `OPENROUTER_API_KEY` is `https://openrouter.ai/api/v1`).
- **`EMBEDDING_MODEL`**: Override the embedding model id (defaults to `openai/text-embedding-3-small` when using OpenRouter).
- **Direct OpenAI embeddings** (no OpenRouter): set `OPENAI_API_KEY` and **do not** set `OPENROUTER_API_KEY`. Leave `EMBEDDING_API_BASE` unset so the OpenAI client uses the default `https://api.openai.com/v1`. The default model id becomes `text-embedding-3-small`.

If you change embedding provider, model, dimensions, or base URL, **delete `data/index/chroma/` and rebuild** so vectors stay in one consistent embedding space.

**CI (optional):** If you run `pytest` with `-m integration` in GitHub Actions (or similar), add `OPENROUTER_API_KEY` as a repository secret and load it into the job environment. This repository does not assume CI has network access or spend enabled.

## 3. SRD corpus provenance (already vendored)

This repo vendors markdown under `corpus/srd/` (sourced from a public SRD markdown mirror during development). If you need to **refresh** or **replace** it:

1. Obtain markdown that complies with Wizards of the Coast’s current SRD license terms.
2. Replace the contents of `corpus/srd/` while keeping paths stable, or update loaders if your layout differs.
3. Re-run the index rebuild (see `RAG.md`).

See `corpus/LICENSE-SRD.md` for licensing notes.

## 4. First index build

After `.env` is configured, follow `RAG.md` to rebuild the Chroma index and run a quick retrieval smoke check.
