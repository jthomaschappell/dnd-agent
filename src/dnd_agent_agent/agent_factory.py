from __future__ import annotations

from typing import Any

from langchain.agents import create_agent
from langchain_core.language_models.chat_models import BaseChatModel
from langgraph.checkpoint.memory import InMemorySaver

from dnd_agent_agent.model_factory import build_chat_model
from dnd_agent_agent.prompts_loader import load_system_prompt
from dnd_agent_agent.query_rules_tool import query_rules
from dnd_agent_tools.calc_tool import calculator
from dnd_agent_tools.web_search import create_web_search_tool

AGENT_TOOL_NAMES: tuple[str, ...] = ("query_rules", "calculator", "web_search")


def build_tools() -> list[Any]:
    return [query_rules, calculator, create_web_search_tool()]


def build_agent(
    *,
    model: BaseChatModel | None = None,
    tools: list[Any] | None = None,
    system_prompt: str | None = None,
    checkpointer: InMemorySaver | None = None,
) -> Any:
    """Compiled LangGraph agent with DM tools and conversation memory."""
    m = model or build_chat_model()
    t = tools if tools is not None else build_tools()
    prompt = system_prompt if system_prompt is not None else load_system_prompt()
    cp = checkpointer if checkpointer is not None else InMemorySaver()
    return create_agent(
        m,
        tools=t,
        system_prompt=prompt,
        checkpointer=cp,
    )
