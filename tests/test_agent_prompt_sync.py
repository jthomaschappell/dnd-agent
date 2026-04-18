from __future__ import annotations

from dnd_agent_agent.agent_factory import AGENT_TOOL_NAMES
from dnd_agent_agent.prompts_loader import load_system_prompt


def test_system_prompt_mentions_each_bound_tool() -> None:
    text = load_system_prompt()
    for name in AGENT_TOOL_NAMES:
        assert name in text, f"system prompt must mention tool {name!r} (keep prompt in sync with agent_factory)"
