from __future__ import annotations

import argparse
import copy
import json
import logging
import sys
import uuid
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage

from dnd_agent_rag.paths import repo_root
from dnd_agent_agent.agent_factory import build_agent
from dnd_agent_agent.game_state import GameStateStore
from dnd_agent_agent.turn_input import build_turn_input


def _configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(level=level, format="%(message)s", stream=sys.stderr)


def _log_tools_from_messages(messages: list[BaseMessage]) -> None:
    """Log tool runs for the latest user turn only (avoid re-logging prior turns)."""
    log = logging.getLogger("dnd_agent_agent.trace")
    last_human_idx = -1
    for i, m in enumerate(messages):
        if isinstance(m, HumanMessage):
            last_human_idx = i
    if last_human_idx < 0:
        return
    for m in messages[last_human_idx + 1 :]:
        if isinstance(m, ToolMessage) and getattr(m, "name", None):
            log.info("%s", json.dumps({"event": "agent.tool", "tool": m.name}, ensure_ascii=False))


def assistant_reply_text(messages: list[BaseMessage]) -> str:
    """Final assistant text for the latest turn (same selection rules as CLI stdout)."""
    for m in reversed(messages):
        if not isinstance(m, AIMessage):
            continue
        if m.tool_calls:
            continue
        if isinstance(m.content, str) and m.content.strip():
            return m.content.strip()
        if m.content:
            return str(m.content).strip()
    return "(No assistant text in last turn.)"


def tool_names_from_last_turn(messages: list[BaseMessage]) -> list[str]:
    """ToolMessage names after the last HumanMessage (matches trace logging scope)."""
    return [str(x["name"]) for x in tool_invocations_from_last_turn(messages)]


def _normalize_tool_call_args(raw: Any) -> dict[str, Any]:
    if raw is None:
        return {}
    if isinstance(raw, dict):
        return dict(raw)
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
            return dict(parsed) if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


def tool_invocations_from_last_turn(messages: list[BaseMessage]) -> list[dict[str, Any]]:
    """One entry per ``ToolMessage`` after the last ``HumanMessage``, with paired call args."""
    last_human_idx = -1
    for i, m in enumerate(messages):
        if isinstance(m, HumanMessage):
            last_human_idx = i
    if last_human_idx < 0:
        return []

    id_to_meta: dict[str, dict[str, Any]] = {}
    out: list[dict[str, Any]] = []

    for m in messages[last_human_idx + 1 :]:
        if isinstance(m, AIMessage) and getattr(m, "tool_calls", None):
            for tc in m.tool_calls or []:
                if not isinstance(tc, dict):
                    continue
                tid = tc.get("id")
                if not tid:
                    continue
                name = str(tc.get("name") or "tool")
                raw_args = tc.get("args")
                if raw_args is None:
                    raw_args = tc.get("arguments")
                id_to_meta[str(tid)] = {"name": name, "args": _normalize_tool_call_args(raw_args)}
        elif isinstance(m, ToolMessage):
            tid = str(m.tool_call_id)
            meta = id_to_meta.get(tid)
            name = str(getattr(m, "name", None) or (meta or {}).get("name") or "tool")
            args = (meta or {}).get("args") if isinstance(meta, dict) else {}
            if not isinstance(args, dict):
                args = {}
            out.append({"name": name, "args": args})
    return out


def run_turn(
    agent: Any,
    text: str,
    *,
    thread_id: str,
    verbose: bool,
    inject_state_slice: bool,
    state_store: GameStateStore,
) -> tuple[str, list[dict[str, Any]]]:
    """Run one DM turn (same as ``dm-chat``). Returns assistant text and tool invocations (name + args)."""
    inp, cfg = build_turn_input(
        text,
        thread_id=thread_id,
        inject_state_slice=inject_state_slice,
        state_store=state_store,
    )
    log = logging.getLogger("dnd_agent_agent.trace")

    if verbose:
        for chunk in agent.stream(inp, cfg, stream_mode="updates"):
            log.debug("%s", chunk)

    out = agent.invoke(inp, cfg)
    msgs = out.get("messages", [])
    _log_tools_from_messages(msgs)
    reply = assistant_reply_text(msgs)
    invocations = tool_invocations_from_last_turn(msgs)
    return reply, invocations


def _write_export(path: Path, state_store: GameStateStore, thread_id: str) -> None:
    payload = state_store.export_payload(thread_id)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    load_dotenv(repo_root() / ".env")

    parser = argparse.ArgumentParser(prog="dm-chat", description="D&D 5e DM agent (LangChain).")
    parser.add_argument("--message", "-m", default=None, help="Single user message then exit.")
    parser.add_argument(
        "--thread-id",
        default=None,
        help="Conversation thread id for memory (default: random per process, or from --import-state).",
    )
    parser.add_argument("--verbose", "-v", action="store_true", help="Debug stream logging.")
    parser.add_argument(
        "--import-state",
        metavar="FILE",
        default=None,
        help="Load game state JSON (thread_id + state) exported by --export-state.",
    )
    parser.add_argument(
        "--export-state",
        metavar="FILE",
        default=None,
        help="After the session (or the single --message), write game state JSON for manual resume.",
    )
    parser.add_argument(
        "--inject-state-slice",
        action="store_true",
        help="Prepend a one-line combat summary as a system message each turn (redundancy with get_game_state).",
    )
    args = parser.parse_args(argv)

    _configure_logging(bool(args.verbose))

    state_store = GameStateStore()
    thread_id = args.thread_id

    if args.import_state:
        raw = Path(args.import_state).read_text(encoding="utf-8")
        data = json.loads(raw)
        imported_tid = state_store.import_payload(data)
        if thread_id is None:
            thread_id = imported_tid
        elif thread_id != imported_tid:
            state_store.replace(thread_id, copy.deepcopy(state_store.get_or_create(imported_tid)))
    if thread_id is None:
        thread_id = str(uuid.uuid4())

    agent = build_agent(state_store=state_store)

    if args.message:
        reply, _inv = run_turn(
            agent,
            args.message,
            thread_id=thread_id,
            verbose=bool(args.verbose),
            inject_state_slice=bool(args.inject_state_slice),
            state_store=state_store,
        )
        print(reply)
        if args.export_state:
            _write_export(Path(args.export_state), state_store, thread_id)
        return 0

    print("dm-chat — type a message (empty line to quit). thread_id=", thread_id, file=sys.stderr)
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print(file=sys.stderr)
            if args.export_state:
                _write_export(Path(args.export_state), state_store, thread_id)
            return 0
        if not line:
            if args.export_state:
                _write_export(Path(args.export_state), state_store, thread_id)
            return 0
        reply, _inv = run_turn(
            agent,
            line,
            thread_id=thread_id,
            verbose=bool(args.verbose),
            inject_state_slice=bool(args.inject_state_slice),
            state_store=state_store,
        )
        print(reply)


if __name__ == "__main__":
    raise SystemExit(main())
