# RAG index (Sprint 1)

This document is the **Sprint 1 RAG** guide: install, index rebuild, querying, automated checks, and **handoff QA** for completing [sprint-01-rag-pipeline.md](./sprint-01-rag-pipeline.md). It aligns with the PRD’s Sprint 1 acceptance criteria ([PRD Section 12 — Sprint 1](../../prd.md), [Section 6 — RAG Architecture](../../prd.md), [Section 4.5 — Rules Enforcement (RAG)](../../prd.md)).

Complete **[HUMAN_SETUP.md](HUMAN_SETUP.md)** first (**OpenRouter** key + local `.env`).

## Install

From the repository root:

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

## Automated verification

Run from the repository root with the dev environment active (`pip install -e ".[dev]"`).

| Area | Command / artifact | What it proves |
|------|-------------------|----------------|
| Embedding resolution | `pytest tests/test_embedding_resolve.py -q` | Default model / API base / key resolution and env overrides behave as intended. |
| Golden YAML (fast path) | `pytest tests/test_golden_yaml.py -q` | Fixture-backed expectations; integration paths skip when prerequisites are missing (see test file docstrings / markers). |
| Integration retrieval | `pytest tests/test_integration_retrieval.py -q` | End-to-end retrieval against a built index when not skipped. |
| Full fast suite | `pytest -q` | No regressions in default CI-style run (no network / no index where tests are written that way). |
| Integration marker | `pytest -q -m integration` | Optional local pass with `OPENROUTER_API_KEY` or `OPENAI_API_KEY` and a built index. |

**CI recommendation:** run the default `pytest -q` job without secrets; keep `-m integration` for manual pre-release checks unless you configure `OPENROUTER_API_KEY` (or `OPENAI_API_KEY` for direct OpenAI) in CI.

## Operational note (embedding space)

If you previously built the index against `api.openai.com` and switch to **OpenRouter** (or change embedding model / base URL), delete the persisted Chroma directory so queries and documents stay in a **single embedding space**:

```bash
rm -rf data/index/chroma/
python -m dnd_agent_rag.cli rebuild
```

Then re-run deterministic retrieval checks in the manual QA section below.

## Manual QA — required

Complete these in order after any embedding provider or model change.

1. **OpenRouter env**  
   Put `OPENROUTER_API_KEY` in `.env` (see [HUMAN_SETUP.md](HUMAN_SETUP.md)). Run:

   ```bash
   python -m dnd_agent_rag.cli rebuild
   ```

   Confirm **exit code 0** and that a **non-zero chunk count** is printed.

2. **Build manifest**  
   Open `data/index/build-manifest.json` and confirm:

   - `embedding_api_base` is `https://openrouter.ai/api/v1` (or your documented override).
   - `embedding_model` is `openai/text-embedding-3-small` unless intentionally overridden.

3. **Deterministic top-k**  
   Run `retrieve("grappling 5e conditions", k=4)` **twice** (same process or fresh REPL is fine; same persisted index). Confirm **identical top-level chunk `id` order** both times.  
   Aligns with [sprint-01-rag-pipeline.md §7](./sprint-01-rag-pipeline.md) and PRD emphasis on reproducible retrieval for debugging.

4. **Source metadata**  
   For the same query, confirm at least one result’s `metadata` includes a `source` that points at the expected corpus (e.g. SRD under `corpus/srd/…`).

5. **Default top-k (PRD §6.2)**  
   Call `retrieve("grappling 5e conditions")` with **no `k`**. Confirm you get **4** chunks when the index has sufficient candidates (default `k` matches PRD top-k = 4).

6. **Integration tests (release gate)**  
   With secrets and a built index, run `pytest -q -m integration` and confirm the golden query checks pass.

## Manual QA — recommended (Sprint 1 scope)

These map to the sprint roadmap **acceptance criteria**, **golden set**, and **observability** themes without duplicating every CI assertion.

7. **Cold start**  
   From a clean index state (`data/index/chroma/` removed), rebuild and run a short Python snippet importing `retrieve` from `dnd_agent_rag` and executing one query. Confirms PRD Sprint 1 cold-start criterion ([PRD §12](../../prd.md)).

8. **Golden-style query**  
   Pick one query from the golden set used in tests (or documented in test fixtures) and run `retrieve(..., k=4)` locally. Confirm an **expected phrase or heading** appears in the **text** of at least one of the top-k chunks (guards empty index / wrong embedding space).

9. **Configurable k**  
   Run the same query with `k=2` and `k=6`; confirm result counts match `k` (capped by collection size) and that ordering of the first `min(k1, k2)` ids is consistent when comparing overlapping ranks.

10. **Return shape for future LangChain tool**  
    Inspect returned objects: each chunk should expose **text**, **metadata** (including `source`), **score**, and stable **id** — matching the sprint deliverable that `retrieve()` remain callable without refactor ([sprint-01 §2.4](./sprint-01-rag-pipeline.md), PRD Sprint 1 item 4).

11. **Optional corpus path**  
    Run `python -m dnd_agent_rag.cli rebuild --corpus /path/to/corpus` with the repo’s default corpus path from docs; confirm rebuild still succeeds and manifest reflects the build.

12. **Structured logging (observability)**  
    If logging is enabled for your harness, issue a `retrieve` call and confirm logs include **query text**, **latency**, and **top-k ids** (or equivalent fields) per [sprint-01 §2.6](./sprint-01-rag-pipeline.md).

13. **Spell / condition variety**  
    Run one **spell**-oriented and one **combat action** query (in addition to conditions / grappling). Confirm top results remain SRD-grounded via `source` metadata — coverage aligned with the sprint **golden set** themes ([sprint-01 §2.5](./sprint-01-rag-pipeline.md)).

## Definition of done (cross-check)

Use this list against [sprint-01 §3 Deliverables](./sprint-01-rag-pipeline.md) and [sprint-01 §4 Acceptance criteria](./sprint-01-rag-pipeline.md):

- [ ] Versioned index artifact + rebuild entrypoint (`python -m dnd_agent_rag.cli rebuild` or documented equivalent).
- [ ] Ingestion path documented (this file, [HUMAN_SETUP.md](HUMAN_SETUP.md)).
- [ ] `retrieve()` + unit tests + golden / integration coverage as in [Automated verification](#automated-verification).
- [ ] Manual QA section above completed for the intended shipping configuration (OpenRouter defaults unless the team standardizes otherwise).

## Out of scope reminder

Per the sprint boundary: **no LangChain agent**, calculator, Tavily, or game state on the critical path for this sprint ([sprint-01 §6](./sprint-01-rag-pipeline.md)).
