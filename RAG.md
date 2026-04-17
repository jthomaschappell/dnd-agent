# RAG index (Sprint 1)

Complete **[HUMAN_SETUP.md](HUMAN_SETUP.md)** first (**OpenRouter** key + local `.env`).

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Rebuild the Chroma index

From the repository root (with `.venv` activated and `OPENROUTER_API_KEY` loaded from `.env`):

```bash
python -m dnd_agent_rag.cli rebuild
```

Equivalent:

```bash
python scripts/rebuild_index.py
```

Outputs:

- Persisted index: `data/index/chroma/` (gitignored)
- Build manifest: `data/index/build-manifest.json` (embedding model, dimensions, optional `embedding_api_base`, chunk params, corpus fingerprint, `build_id`)

Optional corpus override:

```bash
python -m dnd_agent_rag.cli rebuild --corpus /path/to/corpus
```

## Query from Python

```python
from dnd_agent_rag import retrieve

chunks = retrieve("grappling 5e conditions", k=4)
for c in chunks:
    print(c.score, c.metadata.get("source"), c.text[:120].replace("\n", " "), "...")
```

Default `k` is **4** (overridable).

## Tests

Fast tests (no network, no index required):

```bash
pytest -q
```

Integration tests (require `OPENROUTER_API_KEY` or `OPENAI_API_KEY`, plus a built index):

```bash
pytest -q -m integration
```

**CI recommendation:** run the default `pytest -q` job without secrets; keep `-m integration` for manual pre-release checks unless you configure `OPENROUTER_API_KEY` (or `OPENAI_API_KEY` for direct OpenAI) in CI.

## Manual QA (Sprint 1)

1. Delete `data/index/chroma/`, run `python -m dnd_agent_rag.cli rebuild`, confirm exit code `0` and non-zero chunk count printed.
2. Run `retrieve("grappling 5e conditions", k=4)` and confirm at least one `source` contains `corpus/srd`.
3. Run the same query twice; confirm identical `id` ordering in results.
4. Run `pytest -q -m integration` locally and confirm the golden query checks pass.
