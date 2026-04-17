# Sprint 1 — RAG pipeline (implementation roadmap)

**PRD:** [Section 12 — Sprint 1](../ai-docs-public/prd.md), [Section 6 — RAG Architecture](../ai-docs-public/prd.md), [Section 4.5](../ai-docs-public/prd.md)  
**Objective:** Document ingestion → embedding → vector store → query → ranked chunks, **without** a LangChain agent on the critical path. Retrieval must be deterministic enough to debug (fixed chunking, logged queries, reproducible top-k).

---

## 1. Dependencies and stack choices

| PRD requirement | Implementation direction |
|-----------------|-------------------------|
| FAISS or Chroma | Prefer **Chroma** for v1 persistence and metadata filters; **FAISS** optional for fully file-backed indexes. LangChain docs show both: `langchain_chroma.Chroma` with `persist_directory`, or `langchain_community.vectorstores.FAISS` with `faiss.IndexFlatL2` + `InMemoryDocstore`. |
| Embeddings | OpenAI-compatible embeddings; PRD cites `text-embedding-ada-002` — Chroma’s `OpenAIEmbeddingFunction` examples use `text-embedding-3-small`; pin **model name + dimension** in index metadata for regression visibility. |
| Chunking | 512 tokens, 64 overlap — use **tokenizer-aware** splitting where possible; LangChain’s `RecursiveCharacterTextSplitter` supports `chunk_size` / `chunk_overlap` (tune to approximate token budget or use a token-based splitter if you standardize on tiktoken). |

**Context7 library IDs consulted:** `/chroma-core/chroma`, `/websites/langchain_oss_python_langchain` (MCP server: `plugin-context7-plugin-context7`).

**Context7 references (verified patterns):**

- Chroma: `chromadb.Client()`, `create_collection` / `get_or_create_collection`, `collection.add(documents=..., metadatas=..., ids=...)`, `collection.query(query_texts=..., n_results=k, where=..., include=[...])`. Use `OpenAIEmbeddingFunction(api_key=..., model_name=...)` when you want Chroma to embed on add/query.
- LangChain document prep: `RecursiveCharacterTextSplitter(chunk_size=..., chunk_overlap=..., add_start_index=True)` then `split_documents(docs)`.

---

## 2. Workstreams and tasks

### 2.1 Corpus and contracts

- Freeze v1 document set: SRD (subset or full per licensing), house rules / lore markdown, architecture/spec doc.
- Define **metadata schema**: `source`, `section` or heading id, optional `page`; required for citations and golden-set assertions.

### 2.2 Ingestion

- Loaders: markdown (and PDF if needed) → normalized plain text.
- Chunk with fixed policy; log chunk count and hash of corpus inputs per build.
- Handle SRD noise (headers, tables): preserve row boundaries or split tables intentionally.

### 2.3 Embeddings and index

- Batch embed; write to Chroma or FAISS.
- Emit **build manifest**: `build_id`, embedding model, chunk params, corpus git hash or file hash.

### 2.4 Retrieval API

- Single module function, e.g. `retrieve(query: str, k: int = 4) -> list[RetrievedChunk]`:
  - Chroma: `collection.query(query_texts=[query], n_results=k, include=["documents", "metadatas", "distances"])`.
  - Map distances to a stable “score” representation in your DTO for logging.
- **No agent** — importable from tests and notebooks only.

### 2.5 Quality gates

- Golden set (10–30 queries): spells, conditions, combat actions, one house-rule query.
- Assertions: phrase or heading “must appear in top-k” for fixed queries; guards empty index / wrong embedding space.

### 2.6 Observability

- Structured logs: query text, latency, source ids from metadata, top-k ids.
- Optional: export retrieval traces for demo (PRD Section 10 / demo script).

---

## 3. Deliverables checklist

- [ ] Versioned vector index artifact + rebuild script
- [ ] Ingestion CLI or module
- [ ] `retrieve()` + unit tests + golden fixtures
- [ ] Short “how to rebuild the index” note in repo (outside this folder is fine)

---

## 4. Acceptance criteria (maps to PRD Sprint 1)

1. Cold start: from clean checkout, developer can rebuild index and run `retrieve()` against a documented corpus path.
2. Default top-k = **4**, configurable (PRD Section 6.2).
3. Automated test: known SRD phrase/heading appears in top-k for a fixed query.
4. Core `retrieve()` callable from a future LangChain **tool** without refactor (stable return type: text + metadata + score).

---

## 5. Risks and mitigations

| Risk | Mitigation |
|------|------------|
| SRD format noise | Header-aware preprocessing; dedicated table handling |
| Embedding cost | Small dev corpus for CI; cache embeddings in test fixtures where possible |
| Chunk splits mid-table | Row-preserving splits or smaller chunks for tabular sections |

---

## 6. Sprint boundaries

- **In scope:** RAG path only.  
- **Out of scope:** LangChain agent, calculator, Tavily, game state (later sprints).

---

## 7. Manual QA (Sprint 1)

1. Delete local index directory, run rebuild script, confirm exit code 0 and non-zero chunk count in logs.
2. Run `retrieve("grappling 5e conditions", k=4)` and confirm at least one result metadata `source` contains expected SRD path or label.
3. Repeat same query twice; confirm same top result ids (deterministic index + no randomness in retrieval).
4. Run one golden-set query from CI locally and confirm expected substring appears in any returned chunk text.
