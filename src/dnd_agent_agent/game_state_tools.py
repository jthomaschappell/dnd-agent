"""LangChain tools: game state, dice (sole RNG), spell lookup via RAG."""

from __future__ import annotations

import json
import logging
import secrets
from typing import Any

from langchain.tools import ToolRuntime, tool

from dnd_agent_agent.game_state import (
    MAX_DICE_COUNT,
    MAX_DICE_SIDES,
    GameStateStore,
    apply_update,
    serialize_game_state,
)
from dnd_agent_agent.query_rules_tool import _format_retrieved
from dnd_agent_rag.constants import DEFAULT_TOP_K
from dnd_agent_rag.retrieve import retrieve
from langchain_core.tools import ToolException

logger = logging.getLogger(__name__)

LOOKUP_SPELL_MAX_CHARS = 6000
_rng = secrets.SystemRandom()


def thread_id_from_runtime(runtime: ToolRuntime) -> str:
    """Resolve conversation thread id for state isolation."""
    ei = runtime.execution_info
    if ei is not None and ei.thread_id:
        return str(ei.thread_id)
    cfg = runtime.config
    if isinstance(cfg, dict):
        conf = cfg.get("configurable")
        if isinstance(conf, dict):
            tid = conf.get("thread_id")
            if tid is not None and str(tid).strip():
                return str(tid).strip()
    return "default"


def build_game_state_tools(store: GameStateStore) -> list[Any]:
    """Tools that read/write ``GameStateStore`` for the current thread."""

    @tool
    def get_game_state(runtime: ToolRuntime) -> str:
        """Return the full game state as JSON (player, enemy, combat flags, story log).

        Call this before resolving attacks, damage, HP changes, or turn order so you
        never guess HP, AC, or initiative. During combat, after a player action resolves,
        read state again and resolve NPC turns (same assistant message) before prompting
        the player for their next action.
        """
        tid = thread_id_from_runtime(runtime)
        gs = store.get_or_create(tid)
        payload = serialize_game_state(gs)
        logger.info(
            "%s",
            json.dumps(
                {"event": "agent.get_game_state", "thread_id": tid, "return_chars": len(payload)},
                ensure_ascii=False,
            ),
        )
        return payload

    @tool
    def update_game_state(path: str, value: str, runtime: ToolRuntime) -> str:
        """Update game state at a validated path. ``value`` is JSON when possible; if parsing fails, it is treated as a plain string.

        Allowed paths include: player.name, player.hp, player.max_hp, player.ac, player.armor, player.weapon,
        player.attack_bonus, player.damage_die, player.damage_bonus, player.character_class,
        player.abilities (object or player.abilities.dex etc.),
        enemy (object or null), enemy.hp, …, combat_active, initiative_order, current_turn,
        story_log.append (value is a JSON string line to append).

        initiative_order: value must be a JSON array of strings only—names matching
        player.name and enemy.name from get_game_state, highest initiative first, e.g.
        ["Robber", "Aldric Thornwood"]. No numbers or objects in the array.

        HP is clamped to 0..max_hp for the relevant combatant.
        """
        tid = thread_id_from_runtime(runtime)
        gs = store.get_or_create(tid)
        apply_update(path, value, gs)
        logger.info(
            "%s",
            json.dumps({"event": "agent.update_game_state", "path": path, "thread_id": tid}, ensure_ascii=False),
        )
        return json.dumps({"ok": True, "path": path})

    return [get_game_state, update_game_state]


@tool
def roll_dice(sides: int, count: int) -> str:
    """Roll dice — the only sanctioned randomness. Returns JSON with ``rolls`` and ``sum``.

    Use for attacks (e.g. d20), damage, initiative, saves, and checks. Combine with
    ``calculator`` for modifiers and totals. Narrate only after this tool returns.
    """
    if not isinstance(sides, int) or isinstance(sides, bool):
        raise ToolException("sides must be an integer.")
    if not isinstance(count, int) or isinstance(count, bool):
        raise ToolException("count must be an integer.")
    if sides < 2 or sides > MAX_DICE_SIDES:
        raise ToolException(f"sides must be between 2 and {MAX_DICE_SIDES}.")
    if count < 1 or count > MAX_DICE_COUNT:
        raise ToolException(f"count must be between 1 and {MAX_DICE_COUNT}.")

    rolls = [_rng.randint(1, sides) for _ in range(count)]
    total = sum(rolls)
    out = {"rolls": rolls, "sum": total, "sides": sides, "count": count}
    logger.info(
        "%s",
        json.dumps(
            {"event": "agent.roll_dice", "sides": sides, "count": count, "sum": total},
            ensure_ascii=False,
        ),
    )
    return json.dumps(out)


def _lookup_spell_impl(name: str) -> str:
    """Retrieve SRD spell passages for the given spell name (RAG-backed)."""
    raw = name.strip() if isinstance(name, str) else ""
    if not raw:
        raise ToolException("Spell name must be a non-empty string.")
    question = f"D&D 5e SRD spell: {raw}"
    try:
        chunks = retrieve(question, k=DEFAULT_TOP_K)
    except Exception:
        logger.exception("lookup_spell.retrieve_failed")
        raise ToolException(
            "The spell archives fail you for the moment—try again or narrow the spell name."
        ) from None

    text = _format_retrieved(chunks=chunks, max_chars=LOOKUP_SPELL_MAX_CHARS)
    logger.info(
        "%s",
        json.dumps(
            {
                "event": "agent.lookup_spell",
                "name": raw[:200],
                "hits": len(chunks),
                "return_chars": len(text),
            },
            ensure_ascii=False,
        ),
    )
    return text


lookup_spell = tool("lookup_spell", _lookup_spell_impl)
