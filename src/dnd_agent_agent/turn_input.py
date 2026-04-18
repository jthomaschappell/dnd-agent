"""Shared construction of per-turn agent input (CLI and HTTP API)."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from dnd_agent_agent.game_state import GameStateStore, compact_state_slice


def build_turn_input(
    text: str,
    *,
    thread_id: str,
    inject_state_slice: bool,
    state_store: GameStateStore,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return ``(graph_input, runnable_config)`` for one user message."""
    cfg: dict[str, Any] = {"configurable": {"thread_id": thread_id}}
    messages: list[BaseMessage] = []
    if inject_state_slice:
        line = compact_state_slice(state_store.get_or_create(thread_id))
        messages.append(SystemMessage(content=line))
    messages.append(HumanMessage(content=text))
    return {"messages": messages}, cfg
