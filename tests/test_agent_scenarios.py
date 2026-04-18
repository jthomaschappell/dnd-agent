from __future__ import annotations

import json
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable
from langchain_core.tools import tool

from dnd_agent_agent.agent_factory import build_agent
from dnd_agent_tools.calc_tool import calculator


class ScriptedAgentChatModel(BaseChatModel):
    """Returns each ``AIMessage`` from ``scripted`` in order across model node invocations."""

    scripted: list[AIMessage]
    idx: int = 0

    @property
    def _llm_type(self) -> str:
        return "scripted-agent-chat"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        if self.idx >= len(self.scripted):
            msg = self.scripted[-1]
        else:
            msg = self.scripted[self.idx]
        self.idx += 1
        return ChatResult(generations=[ChatGeneration(message=msg)])

    def bind_tools(
        self,
        tools: list[Any] | None = None,
        *,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> Runnable[Any, AIMessage]:
        return self


def _tool_names(messages: list) -> list[str]:
    return [m.name for m in messages if isinstance(m, ToolMessage) and m.name]


def _stub_rules_impl(question: str) -> str:
    """Retrieve D&D 5e rules and lore chunks for the question."""
    _ = question
    return "[Source: srd/conditions.md]\nBlinded: A blinded creature can't see and automatically fails..."


def _stub_web_impl(query: str) -> str:
    """Search the web via Tavily."""
    return json.dumps({"query": query, "results": [{"title": "Sage Advice", "url": "https://example.com", "snippet": "..."}]})


stub_query_rules = tool("query_rules", _stub_rules_impl)
stub_web_search = tool("web_search", _stub_web_impl)


def test_scenario_a_rules_question_uses_query_rules_only() -> None:
    model = ScriptedAgentChatModel(
        scripted=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "query_rules",
                        "args": {"question": "Blinded condition"},
                        "id": "call_qr",
                        "type": "tool_call",
                    }
                ],
            ),
            AIMessage(
                content="You suffer the Blinded condition: you cannot see and automatically fail sight-based checks."
            ),
        ],
    )
    agent = build_agent(model=model, tools=[stub_query_rules, calculator, stub_web_search])
    out = agent.invoke(
        {"messages": [HumanMessage("What is the Blinded condition?")]},
        {"configurable": {"thread_id": "t-a"}},
    )
    names = _tool_names(out["messages"])
    assert names == ["query_rules"]


def test_scenario_b_arithmetic_uses_calculator() -> None:
    model = ScriptedAgentChatModel(
        scripted=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "calculator",
                        "args": {"expression": "17 + 5 + 3"},
                        "id": "call_calc",
                        "type": "tool_call",
                    }
                ],
            ),
            AIMessage(content="The total is twenty-five."),
        ],
    )
    agent = build_agent(model=model, tools=[stub_query_rules, calculator, stub_web_search])
    out = agent.invoke(
        {"messages": [HumanMessage("What is 17 + 5 + 3?")]},
        {"configurable": {"thread_id": "t-b"}},
    )
    names = _tool_names(out["messages"])
    assert "calculator" in names
    assert json.loads([m for m in out["messages"] if isinstance(m, ToolMessage) and m.name == "calculator"][-1].content)[
        "result"
    ] == 25


def test_scenario_c_rules_then_web_search() -> None:
    model = ScriptedAgentChatModel(
        scripted=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "query_rules",
                        "args": {"question": "opportunity attack edge case"},
                        "id": "c1",
                        "type": "tool_call",
                    }
                ],
            ),
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "web_search",
                        "args": {"query": "5e opportunity attack errata"},
                        "id": "c2",
                        "type": "tool_call",
                    }
                ],
            ),
            AIMessage(
                content="According to Sage Advice (https://example.com), the ruling aligns with the designer note you asked about."
            ),
        ],
    )
    agent = build_agent(model=model, tools=[stub_query_rules, calculator, stub_web_search])
    out = agent.invoke(
        {"messages": [HumanMessage("Sage Advice on opportunity attacks?")]},
        {"configurable": {"thread_id": "t-c"}},
    )
    assert _tool_names(out["messages"]) == ["query_rules", "web_search"]


def test_scenario_d_multi_turn_same_thread() -> None:
    model = ScriptedAgentChatModel(
        scripted=[
            AIMessage(content="You are squeezing through that tunnel; I ruled you have half speed while squeezing."),
            AIMessage(content="Yes—that ruling still stands for this passage unless the terrain changes."),
        ],
    )
    agent = build_agent(model=model, tools=[stub_query_rules, calculator, stub_web_search])
    cfg = {"configurable": {"thread_id": "t-d"}}
    agent.invoke({"messages": [HumanMessage("I squeeze into the tunnel—how fast can I move?")]}, cfg)
    out2 = agent.invoke({"messages": [HumanMessage("Does that still apply?")]}, cfg)
    texts = [m.content for m in out2["messages"] if isinstance(m, AIMessage) and isinstance(m.content, str) and m.content]
    assert any("still stands" in t.lower() for t in texts)
