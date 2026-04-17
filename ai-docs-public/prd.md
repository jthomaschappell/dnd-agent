# Product Requirements Document: D&D Dungeon Master Agent

**Version:** 0.1  
**Status:** Draft  
**Last Updated:** April 2026

---

## 1. Overview

### 1.1 Product Summary

The D&D Dungeon Master Agent is a conversational AI agent that acts as a fully functional Dungeon Master for one or more players. It maintains game state, narrates scenes, enforces D&D 5e rules, and uses tool calling to handle structured game logic — dice rolls, rule lookups, and live calculations — with accuracy and consistency.

### 1.2 Problem Statement

Running a D&D game solo or with friends requires a human DM who must be available, knowledgeable, and improvisational. Existing AI chatbots can approximate narration but hallucinate dice rolls, forget HP values after a few turns, and have no reliable mechanism for rules enforcement. The result is a fun but unreliable experience.

### 1.3 Goal

Build a LangChain-based agent that can run a complete D&D 5e session with one or more players — with accurate dice mechanics, persistent game state, rules-grounded responses via RAG, and real-time web lookup for edge-case rulings — such that a player cannot catch the DM making up numbers.

---

## 2. Non-Negotiables

The following constraints are fixed and not subject to scope negotiation:

| Constraint | Description |
|---|---|
| Framework | LangChain agent (chat-conversational-react-description or equivalent) |
| Tool: Calculator | Used for combat math — damage totals, modifier sums, spell DCs |
| Tool: Web Search (Tavily) | Used for live D&D rules lookup and edge-case resolution |
| Tool: Additional (custom) | At minimum one additional tool beyond calculator and web search (see Section 5) |
| RAG | Agent must query a document store for rules, lore, and game state context |

---

## 3. Users

**Primary User:** A single player or small group (2–4 people) who want to play a D&D 5e session without a human DM.

---

## 4. Functional Requirements

### 4.1 Game State Management

The agent must maintain a live game state dictionary throughout the session:

- Player stats: name, class, HP, max HP, AC, attack bonus, damage die, damage bonus, ability modifiers
- Enemy stats: same schema, nullable when no combat is active
- Combat flags: `combat_active` (bool), `initiative_order` (list), `current_turn` (string)
- Story log: append-only list of scene summaries for context injection

State must persist across all turns within a session. The agent must never guess at HP or AC values — it must always read from state before resolving any action.

### 4.2 Narration

The agent must narrate in second person ("you see," "you hear"), with vivid sensory detail. Narration tone must remain consistent with a high-fantasy DM persona throughout the session. The agent must not break character to explain its tool calls or reasoning.

### 4.3 Dice Rolling

All dice rolls must be executed via the `roll_dice` tool. The agent is strictly prohibited from inventing roll results. This includes:

- Attack rolls (d20 + attack bonus vs. AC)
- Damage rolls (damage die + damage bonus)
- Initiative rolls (d20 + DEX modifier for both player and enemy)
- Saving throws
- Skill checks

The agent must narrate the result *after* calling the tool, incorporating the number into the story.

### 4.4 Combat Loop

When combat begins, the agent must:

1. Call `roll_dice` for initiative for both sides
2. Determine turn order
3. On each turn, resolve actions using tools (get state → roll attack → roll damage → update state)
4. Narrate outcome
5. Check win/loss condition and end combat when appropriate

### 4.5 Rules Enforcement (RAG)

The agent must query a RAG document store to answer rules questions and resolve edge cases. The document store must be seeded with:

- D&D 5e Systems Reference Document (SRD) — core rules, spells, conditions
- Custom game lore documents (campaign setting, house rules)
- The architecture specification document (from initial planning phase)

RAG queries must be triggered automatically when the agent detects a rules question, an unfamiliar spell or ability, or a player attempting an action outside the base combat loop.

### 4.6 Web Search (Tavily)

The agent must use Tavily web search for:

- Rules questions not resolved by RAG (edge cases, errata, Sage Advice rulings)
- Looking up monster stat blocks not in the RAG corpus
- Any query where the player explicitly cites an external ruling

Web search results must be cited in the agent's narration or ruling — e.g., "According to the 5e errata..."

### 4.7 Calculator Tool

The agent must use the calculator tool for any arithmetic used in game resolution:

- Final attack roll (raw roll + attack bonus)
- Final damage (raw roll + damage bonus)
- Spell save DCs
- Experience point totals
- Any multi-step arithmetic the agent would otherwise perform in its head

This enforces auditability: every number is traceable to a tool call.

### 4.8 Additional Tool: Spell Lookup

A `lookup_spell(name)` tool must be implemented as the required third tool. It queries the RAG document store or a structured spell data file and returns:

- Spell level and school
- Casting time, range, components, duration
- Full description text
- Higher-level casting effects (if applicable)

This tool fires when a player attempts to cast any spell, ensuring the agent applies the correct rules rather than approximating from memory.

---

## 5. Tool Summary

| Tool | Type | Trigger |
|---|---|---|
| `roll_dice(sides, count)` | Custom | Any dice roll in the game |
| `get_game_state()` | Custom | Before any combat action |
| `update_game_state(path, value)` | Custom | After any HP/state change |
| `calculator(expression)` | LangChain built-in | Any arithmetic |
| `web_search(query)` | Tavily | Edge-case rules, monster stats |
| `lookup_spell(name)` | Custom (RAG-backed) | Any spellcasting action |

---

## 6. RAG Architecture

### 6.1 Document Store

- **Backend:** FAISS or Chroma (local, no external dependency for v1)
- **Embeddings:** OpenAI `text-embedding-ada-002` or equivalent
- **Chunk size:** 512 tokens with 64-token overlap
- **Seeded with:** D&D 5e SRD, house rules doc, architecture spec

### 6.2 Retrieval

- Top-k = 4 retrieved chunks per query
- Retrieval triggered explicitly by the agent via a `query_rules(question)` tool, or automatically when LangChain detects the agent invoking the retriever
- Retrieved chunks injected into the agent's context before it composes a ruling

---

## 7. Memory

- **Within-session:** LangChain `ConversationBufferMemory` with `return_messages=True`
- **Cross-session (v2):** Not in scope for v1. Game state can be serialized to JSON for manual reload.

---

## 8. System Prompt Requirements

The system prompt must:

- Establish the DM persona (tone, style, second-person narration)
- List every tool and the exact condition under which it must be called
- Prohibit inventing any numeric result
- Instruct the agent to consult RAG before ruling on any spell, condition, or ability
- Instruct the agent to use Tavily when RAG returns no relevant result

---

## 9. Out of Scope (v1)

- Multiplayer (more than one player character at a time)
- Persistent world state across server restarts
- Character creation flow
- Visual map rendering
- Voice interface
- Non-5e rulesets

---

## 10. Success Criteria

The agent is considered production-ready for v1 when:

1. It completes a 10-turn combat encounter without inventing a single dice result
2. All HP updates are reflected accurately in game state after each hit
3. A spell lookup returns the correct description for at least 20 common spells
4. A web search is triggered and cited correctly when a player asks about a rule not in the SRD
5. The calculator is invoked for every multi-step arithmetic operation
6. The agent never breaks character to explain its own architecture

---

## 11. Open Questions

- Should Tavily results be shown to the player verbatim, or only surfaced in the DM's ruling?
- What is the fallback behavior when `roll_dice` returns an unexpected value type?

---

## 12. Delivery Plan — Four Sprints

This roadmap sequences work to reduce integration risk: **ground truth (RAG) before reasoning**, **tools proven in isolation before the agent**, **agent behavior locked with a strong contract (system prompt) before mutable session state**. Sprints are sized for roughly one iteration each; adjust cadence to team velocity.

### Cross-cutting principles

- **Definition of done** for any sprint includes runnable commands or scripts, minimal documentation of how to run them, and automated checks where practical (unit tests, smoke scripts, golden retrieval fixtures).
- **Traceability:** Each sprint’s acceptance criteria should map to Sections 4–6 and 10 (success criteria) so nothing ships untested against the PRD.
- **Tool inventory alignment:** By end of Sprint 3, the LangChain agent exposes at least **RAG-backed rules retrieval**, **calculator**, and **Tavily** as callable tools with a system prompt that matches Section 8. **`roll_dice`**, **`lookup_spell`** (if not already folded into RAG tools), and **game state tools** land when their dependencies are ready: `lookup_spell` may reuse the Sprint 1 retriever; **`get_game_state` / `update_game_state` and combat loop behavior** are explicitly Sprint 4 per this plan.

---

### Sprint 1 — RAG pipeline (docs load and retrieve in isolation)

**Objective:** Establish a **document ingestion → embedding → vector store → query → ranked chunks** path with **no LangChain agent** in the critical path. Retrieval must be deterministic enough to debug (fixed chunking, logged queries, reproducible top-k).

| Theme | Tasks |
|------|--------|
| **Corpus & contracts** | Freeze v1 document set: SRD subset or full SRD per legal/licensing choice, house rules / lore markdown, architecture/spec doc. Define metadata schema (source, section, page or heading id) for citation and filtering. |
| **Ingestion** | Build loader(s) for markdown/PDF as applicable; normalize text; implement chunking per Section 6.1 (512 tokens, 64 overlap) with tokenizer-aware splitting if using OpenAI embeddings. |
| **Embeddings & index** | Batch embed with chosen model (Section 6.1); write to FAISS or Chroma; version the index artifact (build id, embedding model name) so regressions are visible. |
| **Retrieval API** | Implement a single function or CLI: `retrieve(query, k=4)` returning chunks + scores + source metadata. No agent—callable from tests and notebooks. |
| **Quality gates** | Curate a **small golden set** (10–30 queries) covering spells, conditions, actions in combat, and one house-rule query; assert minimum recall@k or manual “must appear in top-4” checks. |
| **Observability** | Log query text, latency, and retrieved source ids; optional export of retrieval traces for demo (Section 10 / demo script). |

**Deliverables:** Versioned vector index; ingestion script; `retrieve()` module + tests; golden-set fixture; short “how to rebuild the index” note in repo (not necessarily this PRD).

**Acceptance criteria (Sprint 1):**

1. Cold start: from clean checkout, a developer can rebuild the index and run `retrieve()` against a documented corpus path.
2. Top-k behavior matches Section 6.2 (k configurable; default 4).
3. At least one automated test proves that a known SRD phrase or heading appears in the top-k results for a fixed query (guards against empty index / wrong embedding space).
4. RAG layer is usable by a future LangChain **tool** without refactoring the core retrieval function.

**Risks / mitigations:** SRD format noise → preprocess headers; embedding cost → cache small dev subset; chunk boundary splits tables → tune splitters or preserve table rows.

---

### Sprint 2 — Calculator and Tavily tools (independent verification)

**Objective:** Ship **LangChain-compatible tool definitions** for **calculator** and **Tavily web search**, each **testable without the agent and without game state**—prove inputs/outputs, error handling, and security boundaries before orchestration complexity.

| Tool | Tasks |
|------|--------|
| **`calculator(expression)`** | Wrap safe arithmetic evaluation (library or sandboxed eval—**no** arbitrary code execution). Define allowed grammar (numbers, `+ - * /`, parentheses, decimals). Map to LangChain `StructuredTool` or equivalent with clear arg schema. Unit tests: well-formed expressions, edge cases (division by zero, overflow), rejected inputs. |
| **`web_search(query)` (Tavily)** | Integrate Tavily API per product env; configurable max results, timeout, and domain allow/deny lists if desired. Return structured payload: title, url, snippet (for citation in narration per Section 4.6). Integration test with **recorded/mocked HTTP** in CI; optional live smoke test behind env flag. |
| **Cross-cutting** | Shared tool-result formatting (markdown vs JSON) agreed for Sprint 3 agent consumption; document rate limits and API keys (never commit secrets). |

**Deliverables:** Two tools registered in code; unit tests for calculator; Tavily tests (mocked + documented manual smoke); example standalone script: “given query X, Tavily returns Y-shaped structure.”

**Acceptance criteria (Sprint 2):**

1. Calculator tool returns numerically correct results for a documented test matrix and fails closed on illegal input.
2. Tavily tool returns stable structured results; failures surface as tool errors, not silent empty strings.
3. Neither tool depends on RAG index or game state to run tests (optional: can accept dummy context for future wiring).
4. Each tool can be invoked from a minimal LangChain-free harness **or** a one-line `bind_tools` smoke (team preference)—the point is **independent** correctness proof.

**Risks / mitigations:** Tavily flakiness/timeouts → retries with backoff; calculator prompt injection via “expression” → strict parser and length limits.

---

### Sprint 3 — LangChain agent + system prompt (wire RAG, calculator, Tavily)

**Objective:** Compose a **single conversational agent** that can **choose tools** under a **strict system prompt** (Section 8). Include **conversation memory** per Section 7 for multi-turn coherence. This sprint validates **orchestration**: tool selection, ordering, and prompt adherence—not full combat/state (Sprint 4).

| Theme | Tasks |
|------|--------|
| **Retriever as tool** | Expose Sprint 1 `retrieve()` as a LangChain tool (e.g. `query_rules(question)`) returning concatenated chunks + sources for the model to cite internally. |
| **Tool registration** | Bind `query_rules`, `calculator`, `web_search` to the agent; verify parallel vs sequential calling behavior matches chosen agent type (ReAct / create_react_agent / equivalent per Section 2). |
| **System prompt** | Author v1 prompt covering: DM persona and second-person narration (4.2); **enumerated tool list with trigger conditions** (8); prohibition on inventing numeric results (3, 4.3—where applicable use calculator); “consult RAG before ruling on spells/conditions/abilities”; “use Tavily when RAG is insufficient” (4.5–4.6). Add explicit **silencing** of tool-chain narration (4.2, 10.6). |
| **Memory** | Wire `ConversationBufferMemory` (or current LangChain equivalent) with `return_messages=True`; define max token strategy if needed (truncate or summarize later—v1 can be naive buffer). |
| **E2E scenarios** | Scripted dialogs: (a) rules question → RAG only; (b) arithmetic → calculator; (c) “Sage Advice / errata style” → Tavily after RAG miss or low score; (d) multi-turn follow-up referencing prior ruling. |
| **Optional in-sprint** | If low effort: add **`lookup_spell(name)`** as thin wrapper over the same retriever with spell-focused query template (5, 4.8). Add **`roll_dice`** as a dumb RNG tool to prepare Sprint 4—**without** requiring `get_game_state` yet. |

**Deliverables:** Runnable agent entrypoint (CLI or API); system prompt in versioned file; 3+ scenario tests or eval transcripts; failure-mode behavior documented (tool error → DM apologizes in character vs. raw stack trace).

**Acceptance criteria (Sprint 3):**

1. In trace logs, the agent invokes **calculator** for non-trivial arithmetic in test scenarios (aligns with 10.5 for orchestration—not yet full combat).
2. Rules questions in the golden set trigger **query_rules** and answers ground in retrieved text.
3. At least one scenario forces **Tavily** after RAG insufficiency; response includes a **citation-style** reference (4.6).
4. System prompt is treated as **versioned config**; changing tools requires updating the prompt checklist (8).
5. Agent does not narrate raw tool JSON as the primary player-facing content (4.2).

**Risks / mitigations:** Tool over-call → prompt budget + “call only when needed”; context overflow → trim RAG snippets; wrong tool order → few-shot examples in prompt.

---

### Sprint 4 — Game state management (session truth + combat loop)

**Objective:** Implement **authoritative in-session state** (Section 4.1) and the **tools that read/write it** (Section 5), then close the **combat loop** (Section 4.4) so HP, AC, initiative, and story log cannot drift.

| Theme | Tasks |
|------|--------|
| **State model** | Define typed schema for player/enemy stats, combat flags, `initiative_order`, `current_turn`, `story_log` (append-only summaries). Single source of truth in memory for v1 (Section 9: no durable DB). |
| **Tools** | Implement `get_game_state()`, `update_game_state(path, value)` with validation (paths, types, bounds); ensure agent **must** read state before resolving combat actions (4.1). |
| **Dice integration** | Ensure `roll_dice(sides, count)` is the **only** source of random outcomes (4.3); wire post-roll narration pattern. |
| **Combat loop** | End-to-end: initiative → turns → attack/damage pipeline using calculator + rolls + state reads/writes; win/loss branch (4.4). |
| **RAG / memory interplay** | Inject **relevant state slices** (and optional recent `story_log`) into agent context or tool descriptions so narration stays consistent with numbers. |
| **QA** | Long-run test: 10-turn combat (Success criterion 10.1–10.2); spell cast uses `lookup_spell` + state for slots/resources if in scope, else document v1 limitation. |

**Deliverables:** State module; state tools; combat scenario test or script; serialization to JSON for manual session resume (7, 9).

**Acceptance criteria (Sprint 4):**

1. Success criteria **10.1–10.2** pass: 10-turn combat without invented dice results; HP updates match tool-grounded math.
2. Agent does not guess HP/AC when state is available (4.1).
3. `story_log` grows monotonically and can be summarized or truncated by a documented policy.
4. State + tools integrate with the Sprint 3 agent without rewriting RAG/calculator/Tavily contracts.

**Risks / mitigations:** Agent skips `get_game_state` → prompt enforcement + evals; concurrent updates → single-threaded session assumption for v1.

---

### Sprint dependency diagram (conceptual)

```text
Sprint 1 (RAG core)
    │
    ├──────────────────────────────┐
    │                              │
    ▼                              │  (Sprint 3 consumes retriever as `query_rules`)
Sprint 2 (Calculator + Tavily)    │
    │                              │
    └──────────────┬───────────────┘
                   ▼
        Sprint 3 (LangChain agent + system prompt + memory)
                   │
                   ▼
        Sprint 4 (Game state + dice + combat loop)
```

**Note:** If calendar pressure forces overlap, the only safe overlap is **Sprint 2 parallel with late Sprint 1** (tools while golden-set tuning continues)—avoid starting Sprint 4 before Sprint 3’s agent shell is stable.
