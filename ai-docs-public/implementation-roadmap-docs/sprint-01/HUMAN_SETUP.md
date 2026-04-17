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

## 2. Embeddings API credentials (pick **one** path)

The RAG pipeline only calls **`/v1/embeddings`** (vector embeddings). It does **not** call chat/completions APIs here—no GPT models on this path.

Use **either** the OpenRouter path **or** the direct OpenAI path. For predictable behavior, set variables for **only** that path (see precedence below).

### Path A — OpenRouter (recommended)

| Variable | Role |
|----------|------|
| **`OPENROUTER_API_KEY`** | **Required.** Your [OpenRouter](https://openrouter.ai/) API key. Sent as the Bearer token to the embeddings endpoint. |
| **`OPENROUTER_HTTP_REFERER`** | Optional. OpenRouter suggests setting this for attribution in their dashboard (any stable URL you control). |
| **`OPENROUTER_APP_TITLE`** | Optional. Short app name sent to OpenRouter with requests. |

**Defaults when `OPENROUTER_API_KEY` is set (and you do not override them):**

- **Base URL:** `https://openrouter.ai/api/v1` (OpenRouter’s OpenAI-compatible API). You do **not** set `OPENAI_API_KEY` for this path.
- **Embedding model id:** `openai/text-embedding-3-small` (OpenRouter’s namespaced id for that embedding model).

**OpenRouter-only optional overrides:**

| Variable | Role |
|----------|------|
| **`EMBEDDING_API_BASE`** | Optional. Overrides the embeddings base URL. Default with OpenRouter key is `https://openrouter.ai/api/v1`. |
| **`EMBEDDING_MODEL`** | Optional. Overrides the embedding model id (still must be a model OpenRouter exposes on `/v1/embeddings`). |

**Setup steps (OpenRouter):**

1. Sign in to OpenRouter, create an API key.
2. `cp .env.example .env` and set **`OPENROUTER_API_KEY`**.
3. Optionally set **`OPENROUTER_HTTP_REFERER`** and **`OPENROUTER_APP_TITLE`**.
4. Never commit `.env`.

### Path B — OpenAI API directly (no OpenRouter)

| Variable | Role |
|----------|------|
| **`OPENAI_API_KEY`** | **Required for this path.** Your [OpenAI](https://platform.openai.com/) API key for the official API. |
| **`EMBEDDING_API_BASE`** | Normally **unset** so the client uses OpenAI’s default base (`https://api.openai.com/v1`). Only set this if you use a custom OpenAI-compatible endpoint (e.g. Azure)—then follow that provider’s docs. |

**Defaults when only `OPENAI_API_KEY` is set (no `OPENROUTER_API_KEY`, no `EMBEDDING_MODEL` override):**

- **Base URL:** OpenAI SDK default (`https://api.openai.com/v1`).
- **Embedding model id:** `text-embedding-3-small` (plain OpenAI model name).

**OpenAI-path optional override:**

| Variable | Role |
|----------|------|
| **`EMBEDDING_MODEL`** | Optional. Another OpenAI embedding model id your account can call. |

Do **not** set **`OPENROUTER_API_KEY`** if you intend to use only OpenAI’s servers for embeddings (otherwise the app treats you as OpenRouter—see precedence).

### If both keys are set (precedence)

The code checks **`OPENROUTER_API_KEY` first**, then **`OPENAI_API_KEY`**. If both are non-empty, **the OpenRouter key is used** as the Bearer token and, unless **`EMBEDDING_API_BASE`** is set explicitly, the base URL defaults to **OpenRouter**. To avoid surprises, keep only the key for the path you want.

### Changing provider or model

If you change provider, base URL, or embedding model, **delete `data/index/chroma/` and rebuild** the index so all vectors live in one consistent embedding space.

### CI (optional)

- **OpenRouter path:** add **`OPENROUTER_API_KEY`** as a secret and inject it into the job environment.
- **OpenAI path:** add **`OPENAI_API_KEY`** instead.

This repository does not assume CI has network access or spend enabled.

## 3. SRD corpus provenance (already vendored)

This repo vendors markdown under `corpus/srd/` (sourced from a public SRD markdown mirror during development). If you need to **refresh** or **replace** it:

1. Obtain markdown that complies with Wizards of the Coast’s current SRD license terms.
2. Replace the contents of `corpus/srd/` while keeping paths stable, or update loaders if your layout differs.
3. Re-run the index rebuild (see `RAG.md`).

See `corpus/LICENSE-SRD.md` for licensing notes.

## 4. First index build

After `.env` is configured, follow `RAG.md` to rebuild the Chroma index and run a quick retrieval smoke check.
