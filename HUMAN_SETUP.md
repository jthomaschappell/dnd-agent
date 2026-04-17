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

## 2. OpenAI API key (required for ingest + retrieval)

1. Sign in to the OpenAI platform in your browser (account creation and billing are **human** steps).
2. Create an API key in the OpenAI dashboard.
3. Copy `.env.example` to `.env` in the repository root (this file is gitignored):

```bash
cp .env.example .env
```

4. Edit `.env` and set:

```bash
OPENAI_API_KEY=sk-...your-real-key...
```

5. Never commit `.env` or paste secrets into issues, PRs, or chat logs.

**CI (optional):** If you run `pytest` with `-m integration` in GitHub Actions (or similar), add `OPENAI_API_KEY` as a repository secret and load it into the job environment. This repository does not assume CI has network access or spend enabled.

## 3. SRD corpus provenance (already vendored)

This repo vendors markdown under `corpus/srd/` (sourced from a public SRD markdown mirror during development). If you need to **refresh** or **replace** it:

1. Obtain markdown that complies with Wizards of the Coast’s current SRD license terms.
2. Replace the contents of `corpus/srd/` while keeping paths stable, or update loaders if your layout differs.
3. Re-run the index rebuild (see `RAG.md`).

See `corpus/LICENSE-SRD.md` for licensing notes.

## 4. First index build

After `.env` is configured, follow `RAG.md` to rebuild the Chroma index and run a quick retrieval smoke check.
