# Human manual tests — Sprint 4 (game state + combat)

Run after `pip install -e ".[dev]"` and a configured `.env`.

## 1. Initiative and dice

Start `dm-chat` with a seeded idea (e.g. “PC fighter vs goblin, begin combat”). Ask for initiative. In stderr trace logs (`--verbose` or your trace logger), confirm **`roll_dice`** and **`calculator`** run for totals, and **`update_game_state`** sets `initiative_order` and `combat_active`.

## 2. Five attack rounds

During combat, after each hit, call or inspect **`get_game_state`** (via the agent’s tool trace) and confirm enemy (or player) **HP** matches the previous HP minus damage computed from **`roll_dice`** + **`calculator`** (not invented numbers).

## 3. No fabricated rolls

Replay a scenario where the model might narrate a d20 result **without** calling **`roll_dice`**. Review logs: any attack resolution should show **`roll_dice`** for raw dice; reject/fail the scenario if numbers appear without a matching tool output.

## 4. Export / import resume

1. Mid-combat, exit `dm-chat` with **`--export-state /tmp/dnd-state.json`** (or use the single-message mode with export).
2. Start a **new** process: **`dm-chat --import-state /tmp/dnd-state.json`** (optionally **`--thread-id`** to remap; see CLI help).
3. Ask **`get_game_state`** (or narrate “what’s the fight status?”) and confirm HP and **`current_turn`** match the export.

## 5. Spell lookup

Ask the agent to cast a named SRD spell (e.g. **Magic Missile**). Confirm trace shows **`lookup_spell`** before applying damage/effects, and the reply aligns with returned passages.

## 6. Automated regression

```bash
pytest -q
```

All tests should pass, including game state and ten-step combat chain tests.
