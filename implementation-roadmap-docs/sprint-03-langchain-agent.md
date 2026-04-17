# Sprint 3 — LangChain agent + system prompt (implementation roadmap)

**PRD:** [Section 12 — Sprint 3](../ai-docs-public/prd.md), [Sections 2, 4.2, 4.5–4.6, 7–8, 10](../ai-docs-public/prd.md)  
**Objective:** One conversational agent that **chooses tools** under a **strict system prompt**, with **conversation memory** for multi-turn coherence. Validates orchestration—not full combat/state (Sprint 4).

**Context7 library IDs consulted:** `/websites/langchain_oss_python_langchain`, `/chroma-core/chroma` (retriever / vector store integration patterns).

---

## 1. LangChain OSS patterns (Context7 — `/websites/langchain_oss_python_langchain`)

### 1.1 Tools and model binding

- Define tools with `@tool` and docstrings the model reads for when to call:

```python
from langchain.tools import tool

@tool
def query_rules(question: str) -> str:
    """Retrieve D&D 5e rules and lore chunks for the question."""
    ...
```

- Bind to the chat model: `model_with_tools = model.bind_tools([query_rules, calculator, web_search])`.
- **Tool loop:** model returns `tool_calls`; execute each with `.invoke(tool_call)`; append `ToolMessage` results; invoke again for final natural-language reply (documented loop in LangChain models docs).

### 1.2 Agent composition

- PRD allows “ReAct / create_react_agent / equivalent.” Current OSS docs emphasize **`create_agent`** with `model`, `tools`, and message-based `invoke({"messages": [...]})`.
- **Decision point for implementation:** pick one agent factory (`create_agent` vs manual tool loop) and lock it for Sprint 4 so state tools drop in without rewriting orchestration.

### 1.3 RAG as a tool

- Implement `query_rules(question)` as a thin wrapper over Sprint 1 `retrieve()`:
  - Concatenate top-k chunks with **source labels** so the model can cite internally.
  - Optionally expose `vector_store.as_retriever(search_kwargs={"k": 4})` if you ingest via LangChain `Chroma` + `OpenAIEmbeddings` (see LangChain RAG docs: `langchain_chroma.Chroma`, `persist_directory`).

### 1.4 Memory (PRD Section 7)

- Wire **conversation history** with message list semantics (`return_messages=True` equivalent: store `HumanMessage` / `AIMessage` / `ToolMessage` in state).
- v1 may use naive full buffer; document max-token follow-up (truncate/summarize) as post-v1 if context overflows.

---

## 2. System prompt (PRD Section 8)

Versioned file (e.g. `prompts/dm_system_v1.md` or YAML) must include:

- DM persona: second-person narration, high fantasy tone (4.2).
- **Enumerated tools** with **exact trigger conditions** (8).
- Prohibition on inventing numeric results; point to **calculator** for non-trivial arithmetic (aligns with 10.5 orchestration).
- Consult RAG before ruling on spells, conditions, abilities; use Tavily when RAG insufficient (4.5–4.6).
- **Silence tool plumbing:** do not narrate raw tool JSON as primary player content (4.2, 10.6).
- Process note: changing tools **requires** updating the prompt checklist (acceptance criterion 4).

---

## 3. Tool registration

Bind, at minimum:

| Tool | Source sprint |
|------|----------------|
| `query_rules` | Sprint 1 `retrieve()` |
| `calculator` | Sprint 2 |
| `web_search` | Sprint 2 |

**Optional in-sprint (PRD):**

- `lookup_spell(name)` — thin wrapper: `retrieve(f"spell: {name}")` or metadata filter `where={"doc_type": "spell"}` if encoded at ingest.
- `roll_dice(sides, count)` — cryptographically fine to use `secrets` or `random` inside tool only; prepares Sprint 4 without `get_game_state`.

---

## 4. E2E scenarios (scripted dialogs)

Script or eval harness with trace logging:

| # | Scenario | Expected tool pattern |
|---|----------|------------------------|
| a | Rules question answerable from SRD | `query_rules` only |
| b | Multi-step arithmetic | `calculator` |
| c | Sage Advice / errata style | `query_rules` then `web_search`; narration cites source (4.6) |
| d | Multi-turn follow-up referencing prior ruling | memory carries prior `AIMessage` |

---

## 5. Failure modes

- Document: tool exception → DM responds **in character** with limitation vs raw stack trace.
- Log full exception server-side only.

---

## 6. Deliverables checklist

- [ ] Runnable agent entrypoint (CLI or HTTP)
- [ ] Versioned system prompt file
- [ ] 3+ scenario tests or golden transcripts with tool-call assertions
- [ ] Failure-mode doc for tool errors

---

## 7. Acceptance criteria

1. Trace logs show **calculator** for non-trivial arithmetic in test scenarios.
2. Golden rules questions invoke **query_rules**; answers grounded in retrieved text.
3. At least one scenario forces **Tavily** after RAG miss/low score; response includes citation-style reference.
4. System prompt is versioned config; tool list stays in sync with prompt.
5. Player-facing text is not raw tool JSON (4.2).

---

## 8. Risks and mitigations

| Risk | Mitigation |
|------|------------|
| Tool over-call | Prompt budget + “only when needed” |
| Context overflow | Trim RAG snippets; cap chunk chars in tool return |
| Wrong tool order | Few-shot examples in system prompt |

---

## 9. Dependency order

- **Hard depends on:** Sprint 1 `retrieve`, Sprint 2 tools.  
- **Do not start** heavy prompt tuning until `query_rules` returns stable snippets.

---

## 10. Manual QA (Sprint 3)

1. CLI: ask “What is the Blinded condition?” — verify in logs `query_rules` ran and answer mentions condition mechanics from retrieved text.
2. Ask “What is 17 + 5 + 3?” — verify `calculator` invocation in logs and correct sum in reply.
3. Ask a question unlikely in SRD-only corpus — verify `web_search` runs and reply includes “According to …” style citation with URL or site name.
4. Two-turn dialog: establish a ruling, then ask “does that still apply?” — verify continuity without contradicting first turn without reason.
