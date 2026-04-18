from __future__ import annotations

from typing import Any

from langchain.agents import create_agent
from langchain_core.language_models.chat_models import BaseChatModel
from langgraph.checkpoint.memory import InMemorySaver

from dnd_agent_agent.conversation_middleware import ToolCallConversationMiddleware
from dnd_agent_agent.game_state import GameStateStore
from dnd_agent_agent.game_state_tools import build_game_state_tools, lookup_spell, roll_dice
from dnd_agent_agent.model_factory import build_chat_model
from dnd_agent_agent.prompts_loader import load_system_prompt
from dnd_agent_agent.query_rules_tool import query_rules
from dnd_agent_tools.calc_tool import calculator
from dnd_agent_tools.web_search import create_web_search_tool

_DEFAULT_GAME_STATE_STORE = GameStateStore()

AGENT_TOOL_NAMES: tuple[str, ...] = (
    "query_rules",
    "calculator",
    "web_search",
    "get_game_state",
    "update_game_state",
    "roll_dice",
    "lookup_spell",
)


def default_game_state_store() -> GameStateStore:
    """Shared in-memory store used by ``build_tools`` / ``build_agent`` unless overridden."""
    return _DEFAULT_GAME_STATE_STORE


def build_tools(state_store: GameStateStore | None = None) -> list[Any]:
    store = state_store if state_store is not None else _DEFAULT_GAME_STATE_STORE
    return [
        query_rules,
        calculator,
        create_web_search_tool(),
        *build_game_state_tools(store),
        roll_dice,
        lookup_spell,
    ]


def build_agent(
    *,
    model: BaseChatModel | None = None,
    tools: list[Any] | None = None,
    system_prompt: str | None = None,
    checkpointer: InMemorySaver | None = None,
    state_store: GameStateStore | None = None,
) -> Any:
    """Compiled LangGraph agent with DM tools and conversation memory."""
    m = model or build_chat_model()
    t = tools if tools is not None else build_tools(state_store=state_store)
    prompt = system_prompt if system_prompt is not None else load_system_prompt()
    cp = checkpointer if checkpointer is not None else InMemorySaver()
    return create_agent(
        m,
        tools=t,
        system_prompt=prompt,
        checkpointer=cp,
        middleware=(ToolCallConversationMiddleware(),),
    )
