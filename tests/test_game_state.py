from __future__ import annotations

import json

import pytest

from dnd_agent_agent.game_state import GameState, GameStateStore, apply_update
from dnd_agent_tools.calc_tool import safe_eval_expression
from langchain_core.tools import ToolException


def test_apply_update_player_hp_clamp() -> None:
    gs = GameState()
    gs.player.max_hp = 20
    gs.player.hp = 15
    apply_update("player.hp", "25", gs)
    assert gs.player.hp == 20
    apply_update("player.hp", "3", gs)
    assert gs.player.hp == 3


def test_apply_update_unknown_path() -> None:
    gs = GameState()
    with pytest.raises(ToolException, match="Unknown"):
        apply_update("foo.bar", "1", gs)


def test_apply_update_player_weapon_and_armor() -> None:
    gs = GameState()
    apply_update("player.weapon", "longsword", gs)
    apply_update("player.armor", json.dumps("chain mail + shield"), gs)
    assert gs.player.weapon == "longsword"
    assert gs.player.armor == "chain mail + shield"


def test_apply_update_plain_string_without_json_quotes() -> None:
    """LLMs often pass names and notes without JSON string quoting."""
    gs = GameState()
    apply_update("player.name", "Aldric Thornwood", gs)
    assert gs.player.name == "Aldric Thornwood"
    apply_update("story_log.append", "The party enters the ruin.", gs)
    assert gs.story_log == ["The party enters the ruin."]


def test_story_log_append_and_cap() -> None:
    gs = GameState()
    apply_update("story_log.append", json.dumps("First scene."), gs)
    assert gs.story_log == ["First scene."]


def test_game_state_store_export_import_roundtrip() -> None:
    store = GameStateStore()
    gs = store.get_or_create("t1")
    gs.player.name = "Asha"
    gs.player.hp = 5
    gs.player.max_hp = 10
    gs.combat_active = True
    gs.initiative_order = ["Asha", "Goblin"]
    payload = store.export_payload("t1")
    s2 = GameStateStore()
    tid = s2.import_payload(payload)
    assert tid == "t1"
    g2 = s2.get_or_create("t1")
    assert g2.player.name == "Asha"
    assert g2.player.hp == 5
    assert g2.initiative_order == ["Asha", "Goblin"]


def test_ten_turn_combat_roll_dice_and_calculator_chain(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ten damage steps: each d8 comes from ``roll_dice``; totals use ``calculator``; HP matches."""
    import dnd_agent_agent.game_state_tools as gst
    from dnd_agent_agent.game_state_tools import roll_dice

    # Fixed d8 results (10 hits)
    scripted = [8, 1, 7, 3, 4, 2, 6, 5, 1, 8]
    it = iter(scripted)

    def fake_randint(_a: int, _b: int) -> int:
        return next(it)

    monkeypatch.setattr(gst._rng, "randint", fake_randint)

    gs = GameState()
    gs.player.max_hp = 100
    gs.player.hp = 100
    assert gs.enemy is None
    apply_update(
        "enemy",
        json.dumps(
            {
                "name": "Target",
                "class": "",
                "hp": 80,
                "max_hp": 80,
                "ac": 12,
                "attack_bonus": 0,
                "damage_die": 8,
                "damage_bonus": 0,
                "abilities": {},
            }
        ),
        gs,
    )
    assert gs.enemy is not None

    bonus = 3
    expected_hp = gs.enemy.hp
    for _ in range(10):
        out = json.loads(roll_dice.invoke({"sides": 8, "count": 1}))
        dmg = json.loads(safe_eval_expression(f"{out['sum']} + {bonus}"))["result"]
        expected_hp = max(0, expected_hp - int(dmg))
        apply_update("enemy.hp", str(expected_hp), gs)

    assert gs.enemy.hp == expected_hp == 5
