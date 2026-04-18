"""In-session game state (v1: in-memory, keyed by conversation thread)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Final

from langchain_core.tools import ToolException

# Append-only story log: trim oldest entries when exceeded (policy for Sprint 4).
MAX_STORY_LOG_ENTRIES: Final[int] = 80
MAX_STORY_ENTRY_CHARS: Final[int] = 1200

# Dice tool caps (abuse prevention)
MAX_DICE_SIDES: Final[int] = 100
MAX_DICE_COUNT: Final[int] = 100

_ABILITY_KEYS: Final[frozenset[str]] = frozenset(
    {"str", "dex", "con", "int", "wis", "cha"}
)


@dataclass
class Combatant:
    """Shared stat block for PC and monsters."""

    name: str = ""
    character_class: str = ""
    armor: str = ""
    weapon: str = ""
    hp: int = 0
    max_hp: int = 0
    ac: int = 10
    attack_bonus: int = 0
    damage_die: int = 6
    damage_bonus: int = 0
    abilities: dict[str, int] = field(default_factory=dict)


@dataclass
class GameState:
    """Authoritative table state for one session thread."""

    player: Combatant = field(default_factory=Combatant)
    enemy: Combatant | None = None
    combat_active: bool = False
    initiative_order: list[str] = field(default_factory=list)
    current_turn: str | None = None
    story_log: list[str] = field(default_factory=list)


class GameStateStore:
    """Thread-keyed in-memory store (single-process; v1 assumption)."""

    def __init__(self) -> None:
        self._by_thread: dict[str, GameState] = {}

    def get_or_create(self, thread_id: str) -> GameState:
        tid = thread_id.strip() or "default"
        if tid not in self._by_thread:
            self._by_thread[tid] = GameState()
        return self._by_thread[tid]

    def replace(self, thread_id: str, state: GameState) -> None:
        tid = thread_id.strip() or "default"
        self._by_thread[tid] = state

    def export_payload(self, thread_id: str) -> dict[str, Any]:
        """Serializable dict for JSON file export."""
        st = self.get_or_create(thread_id)
        return {
            "thread_id": thread_id.strip() or "default",
            "state": game_state_to_jsonable(st),
        }

    def import_payload(self, data: dict[str, Any]) -> str:
        """Load state from export format; returns thread_id."""
        tid = str(data.get("thread_id") or "default").strip() or "default"
        raw = data.get("state")
        if not isinstance(raw, dict):
            raise ValueError("Missing or invalid 'state' object.")
        self._by_thread[tid] = jsonable_to_game_state(raw)
        return tid


def game_state_to_jsonable(gs: GameState) -> dict[str, Any]:
    """JSON-serializable dict with stable key order for tests."""
    out: dict[str, Any] = {
        "player": _combatant_to_jsonable(gs.player),
        "enemy": None if gs.enemy is None else _combatant_to_jsonable(gs.enemy),
        "combat_active": gs.combat_active,
        "initiative_order": list(gs.initiative_order),
        "current_turn": gs.current_turn,
        "story_log": list(gs.story_log),
    }
    return out


def _combatant_to_jsonable(c: Combatant) -> dict[str, Any]:
    return {
        "name": c.name,
        "class": c.character_class,
        "armor": c.armor,
        "weapon": c.weapon,
        "hp": c.hp,
        "max_hp": c.max_hp,
        "ac": c.ac,
        "attack_bonus": c.attack_bonus,
        "damage_die": c.damage_die,
        "damage_bonus": c.damage_bonus,
        "abilities": dict(sorted(c.abilities.items())),
    }


def jsonable_to_game_state(d: dict[str, Any]) -> GameState:
    p = d.get("player") if isinstance(d.get("player"), dict) else {}
    e = d.get("enemy")
    return GameState(
        player=_jsonable_to_combatant(p),
        enemy=None if e is None else _jsonable_to_combatant(e) if isinstance(e, dict) else None,
        combat_active=bool(d.get("combat_active", False)),
        initiative_order=[str(x) for x in (d.get("initiative_order") or []) if isinstance(x, (str, int, float))],
        current_turn=(None if d.get("current_turn") in (None, "") else str(d.get("current_turn"))),
        story_log=[str(x) for x in (d.get("story_log") or [])],
    )


def _jsonable_to_combatant(d: dict[str, Any]) -> Combatant:
    ab = d.get("abilities") or {}
    abilities: dict[str, int] = {}
    if isinstance(ab, dict):
        for k, v in ab.items():
            key = str(k).lower()
            if key in _ABILITY_KEYS and isinstance(v, (int, float)):
                abilities[key] = int(v)
    return Combatant(
        name=str(d.get("name", "") or ""),
        character_class=str(d.get("class", d.get("character_class", "")) or ""),
        armor=str(d.get("armor", "") or ""),
        weapon=str(d.get("weapon", "") or ""),
        hp=_int_clamp_non_neg(d.get("hp"), 0),
        max_hp=_int_clamp_non_neg(d.get("max_hp"), 0),
        ac=int(d.get("ac", 10)) if isinstance(d.get("ac"), (int, float)) else 10,
        attack_bonus=int(d.get("attack_bonus", 0)) if isinstance(d.get("attack_bonus"), (int, float)) else 0,
        damage_die=int(d.get("damage_die", 6)) if isinstance(d.get("damage_die"), (int, float)) else 6,
        damage_bonus=int(d.get("damage_bonus", 0)) if isinstance(d.get("damage_bonus"), (int, float)) else 0,
        abilities=abilities,
    )


def _int_clamp_non_neg(v: Any, default: int = 0) -> int:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return default
    return max(0, int(v))


def serialize_game_state(gs: GameState) -> str:
    """Stable JSON string for get_game_state / export."""
    return json.dumps(game_state_to_jsonable(gs), ensure_ascii=False, sort_keys=True, indent=2)


def compact_state_slice(gs: GameState) -> str:
    """One-line summary for optional injection alongside the user message."""
    en = gs.enemy
    en_bit = "none"
    if en is not None:
        en_bit = f"{en.name} hp={en.hp}/{en.max_hp} ac={en.ac}"
    pl = gs.player
    return (
        f"[state] combat={gs.combat_active} turn={gs.current_turn!r} "
        f"init={gs.initiative_order} "
        f"player={pl.name} hp={pl.hp}/{pl.max_hp} ac={pl.ac} | enemy={en_bit}"
    )


def _parse_value(raw: str) -> Any:
    s = raw.strip() if isinstance(raw, str) else ""
    if not s:
        raise ToolException("value must be a non-empty string (JSON for non-scalars).")
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        # Models often pass human-readable scalars without JSON quoting (e.g. names, notes).
        return s


def apply_update(path: str, value_raw: str, gs: GameState) -> None:
    """Apply a validated update; mutates gs in place."""
    p = path.strip()
    if not p:
        raise ToolException("path must be non-empty.")
    val = _parse_value(value_raw)

    if p == "story_log.append":
        if not isinstance(val, str):
            raise ToolException("For story_log.append, JSON value must be a string.")
        line = val.strip()
        if not line:
            raise ToolException("story_log.append text must be non-empty.")
        if len(line) > MAX_STORY_ENTRY_CHARS:
            raise ToolException(f"story_log line exceeds {MAX_STORY_ENTRY_CHARS} characters.")
        gs.story_log.append(line)
        while len(gs.story_log) > MAX_STORY_LOG_ENTRIES:
            gs.story_log.pop(0)
        return

    parts = p.split(".")
    head = parts[0]

    if head == "player":
        _apply_combatant_path(gs.player, parts[1:], val, entity_label="player")
        return
    if head == "enemy":
        _apply_enemy_path(gs, parts[1:], val)
        return
    if p == "combat_active":
        if not isinstance(val, bool):
            raise ToolException("combat_active must be a JSON boolean.")
        gs.combat_active = val
        return
    if p == "initiative_order":
        if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
            raise ToolException("initiative_order must be a JSON array of strings.")
        gs.initiative_order = list(val)
        return
    if p == "current_turn":
        if val is None:
            gs.current_turn = None
        elif isinstance(val, str):
            gs.current_turn = val
        else:
            raise ToolException("current_turn must be a JSON string or null.")
        return

    raise ToolException(
        f"Unknown or disallowed path {path!r}. "
        "Allowed: player.*, enemy, enemy.*, combat_active, initiative_order, "
        "current_turn, story_log.append."
    )


def _apply_enemy_path(gs: GameState, parts: list[str], val: Any) -> None:
    if not parts:
        if val is None:
            gs.enemy = None
            return
        if not isinstance(val, dict):
            raise ToolException("enemy root value must be null or a JSON object.")
        gs.enemy = _jsonable_to_combatant(val)
        _clamp_hp(gs.enemy)
        return
    if gs.enemy is None:
        gs.enemy = Combatant()
    _apply_combatant_path(gs.enemy, parts, val, entity_label="enemy")


def _apply_combatant_path(c: Combatant, parts: list[str], val: Any, *, entity_label: str) -> None:
    if not parts:
        raise ToolException(f"{entity_label}: use a concrete path (e.g. {entity_label}.hp).")
    key = parts[0]
    if key == "abilities":
        if len(parts) == 1:
            if not isinstance(val, dict):
                raise ToolException("abilities must be a JSON object of string keys to integer modifiers.")
            for k in val:
                if str(k).lower() not in _ABILITY_KEYS:
                    raise ToolException(f"Unknown ability key {k!r}; use str/dex/con/int/wis/cha.")
            c.abilities = {str(k).lower(): int(v) for k, v in val.items() if isinstance(v, (int, float))}
            return
        if len(parts) == 2:
            ak = parts[1].lower()
            if ak not in _ABILITY_KEYS:
                raise ToolException(f"Unknown ability {parts[1]!r}.")
            if not isinstance(val, (int, float)):
                raise ToolException("ability modifier must be a JSON number.")
            c.abilities[ak] = int(val)
            return
        raise ToolException("abilities path too deep.")

    if len(parts) != 1:
        raise ToolException(f"Unsupported nested path for {entity_label}.")

    field_map = {
        "name": ("name", str),
        "character_class": ("character_class", str),
        "class": ("character_class", str),
        "armor": ("armor", str),
        "weapon": ("weapon", str),
        "hp": ("hp", int),
        "max_hp": ("max_hp", int),
        "ac": ("ac", int),
        "attack_bonus": ("attack_bonus", int),
        "damage_die": ("damage_die", int),
        "damage_bonus": ("damage_bonus", int),
    }
    if key not in field_map:
        raise ToolException(f"Unknown field {key!r} for {entity_label}.")

    attr, typ = field_map[key]
    if typ is int:
        if not isinstance(val, (int, float)) or isinstance(val, bool):
            raise ToolException(f"{entity_label}.{key} must be a JSON number.")
        setattr(c, attr, int(val))
    else:
        if not isinstance(val, str):
            raise ToolException(f"{entity_label}.{key} must be a JSON string.")
        setattr(c, attr, val)

    if attr in ("hp", "max_hp"):
        _clamp_hp(c)


def _clamp_hp(c: Combatant) -> None:
    if c.max_hp < 0:
        c.max_hp = 0
    if c.hp < 0:
        c.hp = 0
    if c.hp > c.max_hp:
        c.hp = c.max_hp
