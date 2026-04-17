---
name: Sprint 1 RAG pipeline
overview: "Greenfield Python package: ingest vendored SRD markdown (plus slim house-rules/spec stubs), build a persisted Chroma index with pinned embedding model metadata, expose a deterministic `retrieve()` API with golden-set tests and rebuild CLI—no LangChain agent on the retrieval path."
todos:
  - id: scaffold-python
    content: Add pyproject.toml, package layout under src/, .gitignore entries for index + .env, dependency pins (chromadb, langchain-text-splitters, openai, pytest).
    status: completed
  - id: corpus-vendor
    content: Add corpus/srd (full SRD md), corpus/house-rules + corpus/architecture stubs, LICENSE/attribution doc for SRD.
    status: completed
  - id: ingest-cli
    content: Implement markdown load, heading-aware metadata, chunking, batched embed + Chroma persist, build manifest emission.
    status: completed
  - id: retrieve-api
    content: Implement retrieve(query, k=4) -> list[RetrievedChunk] with score mapping + structured logs.
    status: completed
  - id: tests-golden
    content: Add unit tests (mocked) + golden fixtures + one SRD substring-in-top-k test; document OPENAI_API_KEY integration test policy.
    status: completed
  - id: docs-qa
    content: Add RAG.md rebuild instructions + align manual QA steps with scripts/paths.
    status: completed
  - id: human-setup-md
    content: Add HUMAN_SETUP.md with step-by-step instructions for any steps Cursor cannot perform (see Human-only steps section).
    status: completed
isProject: false
---

# Sprint 1 — RAG pipeline (build plan)

## Context

The workspace today is **docs-only** (no `pyproject.toml`, no `src/`, no corpus). [sprint-01-rag-pipeline.md](ai-docs-public/implementation-roadmap-docs/sprint-01-rag-pipeline.md) defines ingestion → chunk → Chroma → `retrieve()` → tests/logging. **Your decisions:** full SRD vendored in-repo; **OpenAI** embeddings via `OPENAI_API_KEY` (e.g. `text-embedding-3-small`, dimensions **1536** — pinned in collection/index metadata per sprint doc).

## Architecture (target)

```mermaid
flowchart LR
  corpus[Corpus_md]
  ingest[Ingest_CLI]
  chunk[Chunk_and_metadata]
  embed[OpenAI_embeddings]
  chroma[Chroma_persist]
  retrieve[retrieve_fn]
  corpus --> ingest --> chunk --> embed --> chroma
  chroma --> retrieve
```

- **Out of scope** for this sprint: LangChain agent, Tavily, calculator, game state (per sprint Section 6).

## Human-only steps (automation boundary)

**Rule:** Anything the agent cannot safely do in this environment—**log into vendor accounts**, **complete interactive OAuth**, **paste secrets**, or **write `.env` files**—must not block the repo from being useful. Instead, ship a root-level **[HUMAN_SETUP.md](HUMAN_SETUP.md)** (name fixed for discoverability) with **numbered, copy-paste-friendly steps** for a human to complete once per machine or org.

**Minimum contents for Sprint 1:**

1. **OpenAI API key:** Create/find a key in the OpenAI dashboard; add `OPENAI_API_KEY=...` to a local `.env` (never committed—`.gitignore` must list `.env`); optional note on org billing / rate limits.
2. **Optional `.env` template:** Document required variable names in `HUMAN_SETUP.md` and optionally commit **`.env.example`** (placeholder values only, no secrets)—the agent may create `.env.example`; it must **not** create real `.env`.
3. **SRD acquisition (if needed):** If full SRD markdown cannot be committed by automation (licensing, download behind human action), steps to obtain the canonical text and place files under `corpus/srd/` as expected by the rebuild script.
4. **CI secrets (if applicable):** If integration tests run in CI, point humans to where to configure `OPENAI_API_KEY` in GitHub/GitLab/etc.—no assumption the agent can open those UIs.

**Cross-links:** [RAG.md](RAG.md) (or README) should say “complete [HUMAN_SETUP.md](HUMAN_SETUP.md) first” before first index rebuild.

## Corpus layout (in-repo)

- Add `corpus/srd/` with **full SRD markdown** (single or multi-file is fine if loaders recurse).
- Add `corpus/house-rules/` and `corpus/architecture/` with **minimal starter files** (or symlink-style pointers) so metadata `source` is consistent; you can replace contents later without code changes.
- Add `corpus/LICENSE-SRD.md` (or similar) with **Wizards SRD attribution + usage constraints** (required for “full SRD in repo”).

## Python project layout

- **Package manager:** `pyproject.toml` + lock-friendly workflow (`uv sync` or `pip install -e .` — pick one and document in a short root note as sprint checklist item 4 requests).
- **Suggested paths:**
  - `src/dnd_agent_rag/` (or `dnd_agent/rag/`) — `retrieve`, DTOs (`RetrievedChunk`), Chroma client factory, logging helpers.
  - `scripts/rebuild_index.py` (or `python -m dnd_agent_rag.cli`) — ingestion entrypoint.
  - `data/index/chroma/` — **gitignored** persisted index; **committed** `data/index/build-manifest.json` (or manifest next to index) emitted each build with `build_id`, embedding model + dim, chunk params, corpus file hashes / git commit if available.

## Implementation details (mapped to sprint sections)

| Sprint area | Approach |
|-------------|----------|
| **Loaders** | `pathlib` + read markdown as UTF-8; optional later PDF — not required if corpus is all `.md`. |
| **Metadata** | Per chunk: `source` (repo-relative path), `section` (nearest heading slug or first `#` line), optional `page` omitted for md unless frontmatter provides it. |
| **Chunking** | `langchain_text_splitters.RecursiveCharacterTextSplitter` with `chunk_size=512`, `chunk_overlap=64`, `add_start_index=True`; if token fidelity is required, add `tiktoken`-based length function in a follow-up (sprint allows approximation first). |
| **Vector store** | `chromadb` persistent client, `get_or_create_collection` with metadata: `embedding_model`, `embedding_dimensions`, `chunk_size`, `chunk_overlap`, `build_id`. Use Chroma `OpenAIEmbeddingFunction` **or** explicit `openai` embed batching then `collection.add(embeddings=..., ...)` — either is fine; key is **same model at query time**. |
| **`retrieve(query, k=4)`** | `collection.query(query_texts=[query], n_results=k, include=["documents","metadatas","distances"])` → map to `RetrievedChunk` with **stable score** (e.g. `1 / (1 + distance)` for L2) for logging. |
| **Quality gates** | `tests/golden/` YAML or JSON with 10–30 queries + required substring or `source` substring; **one** assertion tied to real SRD phrase/heading (acceptance criterion 3). |
| **CI / cost** | Golden tests mark `@pytest.mark.integration` requiring `OPENAI_API_KEY`, **or** small deterministic unit tests with mocked Chroma + one integration test optional in CI — document which. |
| **Observability** | `logging` JSON or key=value lines: query, latency ms, top-k ids + sources. |

## Deliverables checklist (sprint Section 3)

- Versioned **build manifest** + rebuild script; index directory gitignored.
- Ingestion CLI/module.
- `retrieve()` + unit tests + golden fixtures.
- Brief **“how to rebuild the index”** note at repo root (e.g. `RAG.md`) — outside `ai-docs-public/` per sprint.
- **[HUMAN_SETUP.md](HUMAN_SETUP.md)** — human-run steps the agent cannot perform (secrets, accounts, optional corpus download); see **Human-only steps** above.

## Acceptance criteria mapping

1. **Cold start:** README/RAG note: install deps, follow **HUMAN_SETUP.md** for keys/secrets, run rebuild, `python -c` or small script calling `retrieve()`.
2. **Default k=4**, overridable parameter.
3. **Automated test:** fixed query → substring in top-k chunk text.
4. **Stable return type** for future LangChain tool: `RetrievedChunk` dataclass/Pydantic model with `text`, `metadata`, `score`, `id`.

## Residual assumptions (no further input required unless you object)

- Python **3.11+**.
- House rules / architecture start as **thin placeholder markdown** alongside full SRD.
- **pytest** for tests.

## Manual QA (from sprint Section 7)

1. Delete `data/index/chroma/`, run rebuild, exit 0, non-zero chunk count in logs.
2. `retrieve("grappling 5e conditions", k=4)` → at least one result `source` matches expected SRD path pattern.
3. Same query twice → identical top result ids.
4. Run one golden query locally → expected substring present.
