# Sprint 4 — Game state management + combat loop (implementation roadmap)

**PRD:** [Section 12 — Sprint 4](../ai-docs-public/prd.md), [Sections 4.1, 4.3–4.4, 5, 7, 9–10](../ai-docs-public/prd.md)  
**Objective:** Authoritative **in-session** state, read/write tools, **`roll_dice` as sole RNG**, and closed **combat loop** so HP, AC, initiative, and story log do not drift.

**Context7 library IDs consulted:** `/websites/langchain_oss_python_langchain` (tool definition and `bind_tools` execution loop).

---

## 1. State model (Section 4.1)

Single in-memory source of truth (v1: no durable DB per Section 9).

**Typed schema (suggested fields):**

- **Player:** `name`, `class`, `hp`, `max_hp`, `ac`, `attack_bonus`, `damage_die`, `damage_bonus`, ability modifiers (or `abilities` dict).
- **Enemy:** same fields, nullable when not in combat.
- **Combat:** `combat_active: bool`, `initiative_order: list[str]`, `current_turn: str | null`.
- **Story:** `story_log: list[str]` append-only scene summaries.

Serialize to **JSON** for manual session reload (Section 7 cross-session note).

---

## 2. Tools

### 2.1 `get_game_state() -> str`

- Returns a stable serialization (JSON or fixed markdown) of full or combat-relevant slice.
- System prompt + evals: agent must call before resolving combat actions (4.1).

### 2.2 `update_game_state(path, value)`

- JSON-pointer or dotted-path style with **validation**: allowed paths, types, bounds (HP 0..max_hp, etc.).
- Reject unknown paths with clear tool error.

### 2.3 `roll_dice(sides, count)` (Section 4.3)

- Only sanctioned randomness; return explicit rolls (e.g. list of ints + optional sum for damage).
- Agent narrates **after** tool returns; never invent totals—use **calculator** for modifiers (PRD 4.7, 10.5).

### 2.4 `lookup_spell(name)` (Section 4.8)

- If not already in Sprint 3: wire to RAG or structured spell file; on cast attempts, tool must run before applying effects.

**LangChain note (Context7):** same `@tool` + `bind_tools` pattern as Sprint 3; extend tool list and **update versioned system prompt** with triggers for state + dice tools.

---

## 3. Combat loop (Section 4.4)

Ordered pipeline per turn:

1. `get_game_state`
2. Player/enemy intent → if attack: `roll_dice(20, 1)` for attack; **calculator** for total vs AC
3. On hit: damage dice via `roll_dice`; **calculator** for damage + bonuses
4. `update_game_state` for HP deltas
5. Narrate outcome; advance `current_turn` / check end conditions

**Initiative:** `roll_dice` for each participant + DEX mod via calculator; build `initiative_order`; set `combat_active=True`.

---

## 4. RAG / memory interplay

- Inject **compact state slice** (current combatant HP, AC, turn) into system message each turn, **or** rely on mandatory `get_game_state` — prefer both for redundancy against skipped tool calls.
- Append short scene summary to `story_log` after significant beats (policy: max length / roll-up documented).

---

## 5. QA and success criteria (PRD Section 10.1–10.2)

- Automated or scripted **10-turn combat**: every d20/damage value traceable to `roll_dice` + `calculator`; HP matches chained updates.
- Spell cast path: `lookup_spell` + resource handling **or** documented v1 limitation if slots out of scope.

---

## 6. Deliverables checklist

- [ ] State module (typed dict / Pydantic model)
- [ ] `get_game_state`, `update_game_state`, `roll_dice` (+ `lookup_spell` if deferred)
- [ ] Combat scenario test or script
- [ ] JSON export/import for manual resume

---

## 7. Acceptance criteria

1. **10.1–10.2:** 10-turn combat without invented dice; HP matches tool-grounded math.
2. No guessing HP/AC when state is available (4.1).
3. `story_log` monotonic; truncation/summarization policy documented if needed.
4. Integrates with Sprint 3 agent **without** breaking RAG / calculator / Tavily contracts.

---

## 8. Risks and mitigations

| Risk | Mitigation |
|------|------------|
| Agent skips `get_game_state` | Prompt rules + eval failures + optional middleware injection of state |
| Concurrent updates | Single-threaded session assumption for v1 (PRD) |

---

## 9. Dependency order

```text
Sprint 3 agent shell stable
        ↓
Add state tools + roll_dice + prompt updates
        ↓
Combat evals + JSON serialization
```

PRD note: avoid starting Sprint 4 before Sprint 3 orchestration is stable.

---

## 10. Manual QA (Sprint 4)

1. Start session with seeded PC vs goblin; begin combat; verify initiative in `initiative_order` matches logged dice + DEX mods.
2. Run five attack rounds: after each hit, confirm `get_game_state` HP equals previous HP minus damage from calculator path.
3. Attempt narration without calling `roll_dice` (inspect logs): eval or human review should fail the scenario if any attack uses fabricated numbers.
4. Export state JSON mid-combat, restart process, import JSON, confirm resume matches exported HP and turn.
5. Cast one spell (if `lookup_spell` present): verify tool output matches expected SRD snippet for that spell name.
