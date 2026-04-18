"""Keep agent + provider message history valid around tool failures.

OpenAI rejects requests when an ``AIMessage`` lists ``tool_calls`` but the
checkpoint has no matching ``ToolMessage`` rows (for example after a tool
raised mid-execution). We (1) catch runtime tool errors and return an error
``ToolMessage``, and (2) before each model call, insert synthetic tool rows
for any still-missing ids so older broken threads can continue.
"""

from __future__ import annotations

from typing import Any, Callable

from langchain.agents.middleware.types import (
    AgentMiddleware,
    AgentState,
    ModelRequest,
    ModelResponse,
    ToolCallRequest,
)
from langchain_core.messages import AIMessage, AnyMessage, BaseMessage, ToolMessage
from langgraph.errors import GraphBubbleUp
from langgraph.types import Command


def _tool_call_entries(msg: AIMessage) -> list[dict[str, Any]]:
    raw = getattr(msg, "tool_calls", None) or []
    out: list[dict[str, Any]] = []
    for tc in raw:
        if isinstance(tc, dict):
            out.append(tc)
        else:
            tid = getattr(tc, "id", None) or getattr(tc, "tool_call_id", None)
            name = getattr(tc, "name", None)
            out.append({"id": tid, "name": name, "type": "tool_call"})
    return out


def repair_messages_for_pending_tool_responses(messages: list[AnyMessage]) -> list[AnyMessage]:
    """Return a copy of ``messages`` with missing tool responses inserted.

    Inserts one ``ToolMessage`` per ``tool_call`` id immediately after the
    consecutive ``ToolMessage`` block that follows each ``AIMessage`` with
    ``tool_calls``, before the next non-tool message.
    """
    out: list[AnyMessage] = []
    i = 0
    while i < len(messages):
        m = messages[i]
        if isinstance(m, AIMessage) and getattr(m, "tool_calls", None):
            out.append(m)
            entries = _tool_call_entries(m)
            needed: list[tuple[str, str]] = []
            for tc in entries:
                tid = tc.get("id")
                if not tid:
                    continue
                name = str(tc.get("name") or "tool")
                needed.append((str(tid), name))
            i += 1
            got: set[str] = set()
            while i < len(messages) and isinstance(messages[i], ToolMessage):
                tm = messages[i]
                out.append(tm)
                got.add(str(tm.tool_call_id))
                i += 1
            for tcid, name in needed:
                if tcid not in got:
                    out.append(
                        ToolMessage(
                            content=(
                                "Tool result was not recorded (conversation repair). "
                                "Continue without this tool output or retry if needed."
                            ),
                            name=name,
                            tool_call_id=tcid,
                            status="error",
                        )
                    )
            continue
        out.append(m)
        i += 1
    return out


class ToolCallConversationMiddleware(AgentMiddleware):
    """Catch tool exceptions and repair incomplete tool-call sequences."""

    state_schema = AgentState
    name = "tool_call_conversation"

    def wrap_model_call(
        self,
        request: ModelRequest[Any],
        handler: Callable[[ModelRequest[Any]], ModelResponse[Any] | BaseMessage],
    ) -> ModelResponse[Any] | BaseMessage:
        fixed = repair_messages_for_pending_tool_responses(list(request.messages))
        return handler(request.override(messages=fixed))

    async def awrap_model_call(
        self,
        request: ModelRequest[Any],
        handler: Callable[[ModelRequest[Any]], Any],
    ) -> Any:
        fixed = repair_messages_for_pending_tool_responses(list(request.messages))
        return await handler(request.override(messages=fixed))

    def wrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], ToolMessage | Command[Any]],
    ) -> ToolMessage | Command[Any]:
        try:
            return handler(request)
        except GraphBubbleUp:
            raise
        except Exception as exc:  # noqa: BLE001 — deliberate: keep agent thread usable
            call = request.tool_call
            return ToolMessage(
                content=(
                    "Tool execution failed; you may continue the scene or retry. "
                    f"Details: {exc!r}"
                ),
                name=str(call.get("name") or "tool"),
                tool_call_id=str(call["id"]),
                status="error",
            )

    async def awrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], Any],
    ) -> Any:
        try:
            return await handler(request)
        except GraphBubbleUp:
            raise
        except Exception as exc:  # noqa: BLE001
            call = request.tool_call
            return ToolMessage(
                content=(
                    "Tool execution failed; you may continue the scene or retry. "
                    f"Details: {exc!r}"
                ),
                name=str(call.get("name") or "tool"),
                tool_call_id=str(call["id"]),
                status="error",
            )
