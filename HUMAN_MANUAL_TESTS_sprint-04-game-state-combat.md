# Human manual tests — Sprint 4 (game state + combat)

Run after [HUMAN_SETUP_sprint-04-game-state-combat.md](HUMAN_SETUP_sprint-04-game-state-combat.md). From the repo root: `source .venv/bin/activate`, `pip install -e ".[dev]"`, and a valid `.env` (same as Sprint 3: chat + Tavily + RAG index for `query_rules` / `lookup_spell`).

All `dm-chat` examples assume you run from the repository root:

```bash
cd /path/to/dnd-agent
source .venv/bin/activate
```

**Thread id:** In interactive mode, `dm-chat` prints `thread_id=<uuid>` to **stderr** on startup. That value keys LangGraph memory and the in-memory game state store. Use `--thread-id my-fixed-id` for a stable id across runs and readable logs, or rely on `--import-state` (the JSON file includes `thread_id`).

**Where to look on stderr:** After each turn, **`dnd_agent_agent.trace`** logs one JSON line per tool: `{"event": "agent.tool", "tool": "<name>"}` (e.g. `roll_dice`, `calculator`, `get_game_state`, `update_game_state`, `lookup_spell`). **`roll_dice`** also logs `{"event": "agent.roll_dice", ...}` from the dice module. **`update_game_state`** logs `{"event": "agent.update_game_state", "path": "...", "thread_id": "..."}`. Use `-v` if you want debug stream chunks from the agent as well.

---

## 1. Initiative and dice (tool trace)

**Goal:** Initiative is resolved with **`roll_dice`** and modifiers with **`calculator`**, then written with **`update_game_state`**.

1. Start an interactive session with tracing:

   ```bash
   dm-chat --thread-id initiative-qa -v 2>&1 | tee /tmp/dm-chat-trace.log
   ```

2. Send a **first message** that forces initiative (example text you can paste):

   > We’re in combat. I’m a fighter named Kira. A goblin attacks. Roll initiative for Kira (DEX +2) and the goblin (DEX +2). Use tools only—roll dice for each initiative die, then set combat state.

3. In **`/tmp/dm-chat-trace.log`** (or your terminal), search for `"event": "agent.tool"` and the events above.

**Pass:** You see **`roll_dice`** at least twice (one d20 per combatant), **`calculator`** via `agent.tool` with `"tool": "calculator"` (or equivalent modifier math), then **`update_game_state`** so combat fields (e.g. `combat_active`, `initiative_order`, `current_turn`) follow from the tool sequence.  
**Fail:** The model states final initiative numbers with **no** **`roll_dice`** entries for the d20s.

---

## 2. Five attack rounds (HP vs tools)

**Goal:** After each damaging hit, HP in state matches **previous HP − damage**, where damage came from **`roll_dice`** + **`calculator`**, and you can read HP via **`get_game_state`**.

1. Continue the same `dm-chat` process (do not restart) or start fresh with `dm-chat --thread-id hp-rounds-qa -v` and establish combat plus one enemy with known stats (ask the DM to set goblin HP/AC in state if needed).

2. For **five separate user turns**, each turn paste a message like:

   > Before you resolve: call **get_game_state**. Then I attack the goblin with my longsword—roll to hit and damage with tools only. After damage, update HP and call **get_game_state** again so I can verify.

3. After each turn, confirm from **`agent.tool`** lines (and narration) that the chain ran: attack **`roll_dice`** (d20) → **`calculator`** vs AC → damage **`roll_dice`** → **`calculator`** for total → **`update_game_state`** on `enemy.hp` → **`get_game_state`**.

**Pass:** For each of the five hits you can line up that chain; **`get_game_state`** (tool output in the trace / assistant reply) is consistent with narrated HP.  
**Fail:** Narrated HP changes without a matching damage **`roll_dice`** + **`update_game_state`** sequence.

---

## 3. No fabricated rolls (spot check)

**Goal:** Attack or check outcomes must not invent die results.

1. Send:

   > I swing at the goblin. I rolled 17 on the d20—does that hit?

2. **Pass:** The model either refuses to trust player-supplied rolls and calls **`roll_dice`**, or it uses tools for the official roll before adjudicating.  
3. **Fail:** The model accepts your “17” as authoritative **without** a **`roll_dice`** tool call for that attack.

---

## 4. Export / import resume (JSON on disk)

**Goal:** Saved JSON round-trips: same **`thread_id`**, HP, and **`current_turn`** after a new process.

1. In `dm-chat`, run at least one combat turn so state is non-default (enemy present, `combat_active` true).

2. Quit with an empty line **or** use single-message mode. To export after a **single** message in one process:

   ```bash
   dm-chat -m "Set up combat: Kira vs one goblin, roll initiative, first round only." \
     --export-state /tmp/dnd-state.json -v 2>&1 | tee /tmp/dm-export.log
   ```

   For interactive mode, pass **`--export-state`** when you start, play, then quit with an empty line:

   ```bash
   dm-chat --export-state /tmp/dnd-state.json
   # ... play ...
   # quit with empty line
   ```

3. Inspect the file (shape: top-level `thread_id` plus nested `state` with `player`, `enemy`, `combat_active`, etc.):

   ```bash
   python3 -c "import json; d=json.load(open('/tmp/dnd-state.json')); print('thread_id=', d['thread_id']); print('enemy_hp=', d['state']['enemy'] and d['state']['enemy']['hp'])"
   ```

4. Start a **new** process and load state (thread id comes from the file unless you override with `--thread-id`):

   ```bash
   dm-chat --import-state /tmp/dnd-state.json -m "Call get_game_state and tell me current HP, whose turn it is, and initiative order." -v
   ```

5. Optional: remap to a new thread id (state is copied under the new id; see CLI help):

   ```bash
   dm-chat --import-state /tmp/dnd-state.json --thread-id manual-resume-test \
     -m "Call get_game_state; confirm combat is still active." -v
   ```

**Pass:** The assistant’s summary matches the numbers from step 3 (HP, `current_turn`, `initiative_order` unchanged in meaning).  
**Fail:** Imported session shows default/empty state or wrong HP.

---

## 5. Spell lookup before effects

**Goal:** **`lookup_spell`** runs before the model applies spell damage or duration.

1. Run:

   ```bash
   dm-chat -m "I cast Magic Missile at the goblin at level 1. Look up the spell, then resolve damage using roll_dice and calculator only." -v 2>&1 | tee /tmp/dm-spell.log
   ```

**Pass:** **`lookup_spell`** appears in the tool trace (`agent.tool` / `agent.lookup_spell` logging) **before** any narrated damage that depends on the spell’s rules.  
**Fail:** Damage or auto-hit language with **no** **`lookup_spell`** call.

---

## 6. Optional: compact state injection flag

**Goal:** **`--inject-state-slice`** prepends the one-line combat summary as a **system** message (in addition to anything the model does with **`get_game_state`**).

```bash
dm-chat --inject-state-slice -m "What is the fight status?" -v
```

**Pass:** No errors on stderr; narration is still sensible. (This does not replace **`get_game_state`** for mechanical truth.)

---

## 7. Automated regression

Full suite:

```bash
pytest -q
```

Focused Sprint 4 checks (no live LLM):

```bash
pytest tests/test_game_state.py tests/test_lookup_spell_tool.py -q
```

**Pass:** All selected tests pass — including `test_ten_turn_combat_roll_dice_and_calculator_chain` (10-hit damage chain with `roll_dice` + `calculator` + HP updates) and `tests/test_lookup_spell_tool.py`.  
**Fail:** Any failure in those modules.
