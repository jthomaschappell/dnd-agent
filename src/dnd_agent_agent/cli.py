from __future__ import annotations

import argparse
import json
import logging
import sys
import uuid
from typing import Any

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage

from dnd_agent_rag.paths import repo_root
from dnd_agent_agent.agent_factory import build_agent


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


def _print_ai_reply(messages: list[BaseMessage]) -> None:
    for m in reversed(messages):
        if not isinstance(m, AIMessage):
            continue
        if m.tool_calls:
            continue
        if isinstance(m.content, str) and m.content.strip():
            print(m.content.strip())
            return
        if m.content:
            print(str(m.content).strip())
            return
    print("(No assistant text in last turn.)")


def run_turn(agent: Any, text: str, *, thread_id: str, verbose: bool) -> None:
    cfg = {"configurable": {"thread_id": thread_id}}
    inp = {"messages": [HumanMessage(content=text)]}
    log = logging.getLogger("dnd_agent_agent.trace")

    if verbose:
        for chunk in agent.stream(inp, cfg, stream_mode="updates"):
            log.debug("%s", chunk)

    out = agent.invoke(inp, cfg)
    msgs = out.get("messages", [])
    _log_tools_from_messages(msgs)
    _print_ai_reply(msgs)


def main(argv: list[str] | None = None) -> int:
    load_dotenv(repo_root() / ".env")

    parser = argparse.ArgumentParser(prog="dm-chat", description="D&D 5e DM agent (LangChain).")
    parser.add_argument("--message", "-m", default=None, help="Single user message then exit.")
    parser.add_argument(
        "--thread-id",
        default=None,
        help="Conversation thread id for memory (default: random per process).",
    )
    parser.add_argument("--verbose", "-v", action="store_true", help="Debug stream logging.")
    args = parser.parse_args(argv)

    _configure_logging(bool(args.verbose))
    thread_id = args.thread_id or str(uuid.uuid4())
    agent = build_agent()

    if args.message:
        run_turn(agent, args.message, thread_id=thread_id, verbose=bool(args.verbose))
        return 0

    print("dm-chat — type a message (empty line to quit). thread_id=", thread_id, file=sys.stderr)
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print(file=sys.stderr)
            return 0
        if not line:
            return 0
        run_turn(agent, line, thread_id=thread_id, verbose=bool(args.verbose))


if __name__ == "__main__":
    raise SystemExit(main())
