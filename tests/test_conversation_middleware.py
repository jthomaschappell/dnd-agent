from __future__ import annotations

from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool

from dnd_agent_agent.agent_factory import build_agent
from dnd_agent_agent.conversation_middleware import repair_messages_for_pending_tool_responses
from test_agent_scenarios import ScriptedAgentChatModel


def test_repair_inserts_missing_tool_messages_before_next_turn() -> None:
    msgs: list[Any] = [
        HumanMessage("first"),
        AIMessage(
            content="",
            tool_calls=[
                {"name": "lookup_spell", "args": {"name": "x"}, "id": "call_orphan", "type": "tool_call"}
            ],
        ),
        HumanMessage("second message without tool row — invalid for OpenAI"),
    ]
    repaired = repair_messages_for_pending_tool_responses(msgs)
    assert isinstance(repaired[2], ToolMessage)
    assert repaired[2].tool_call_id == "call_orphan"
    assert isinstance(repaired[3], HumanMessage)


def test_repair_fills_only_missing_ids_when_partial_tool_rows_exist() -> None:
    msgs: list[Any] = [
        AIMessage(
            content="",
            tool_calls=[
                {"name": "a", "args": {}, "id": "id_a", "type": "tool_call"},
                {"name": "b", "args": {}, "id": "id_b", "type": "tool_call"},
            ],
        ),
        ToolMessage(content="ok", tool_call_id="id_a", name="a"),
        HumanMessage("continue"),
    ]
    repaired = repair_messages_for_pending_tool_responses(msgs)
    assert isinstance(repaired[1], ToolMessage) and repaired[1].tool_call_id == "id_a"
    assert isinstance(repaired[2], ToolMessage) and repaired[2].tool_call_id == "id_b"
    assert isinstance(repaired[3], HumanMessage)


@tool
def _always_fails() -> str:
    """Test tool that always errors."""
    raise RuntimeError("simulated tool failure")


def test_runtime_tool_error_still_emits_tool_message_and_finishes_turn() -> None:
    model = ScriptedAgentChatModel(
        scripted=[
            AIMessage(
                content="",
                tool_calls=[
                    {"name": "_always_fails", "args": {}, "id": "call_fail", "type": "tool_call"},
                ],
            ),
            AIMessage(content="Continuing after the failed tool."),
        ],
    )
    agent = build_agent(model=model, tools=[_always_fails])
    out = agent.invoke(
        {"messages": [HumanMessage("Run the flaky tool.")]},
        {"configurable": {"thread_id": "t-tool-fail"}},
    )
    tms = [m for m in out["messages"] if isinstance(m, ToolMessage) and m.tool_call_id == "call_fail"]
    assert len(tms) == 1
    assert tms[0].status == "error"
    assert "simulated tool failure" in str(tms[0].content)
    assert any(
        isinstance(m, AIMessage) and isinstance(m.content, str) and "Continuing after" in m.content
        for m in out["messages"]
    )
