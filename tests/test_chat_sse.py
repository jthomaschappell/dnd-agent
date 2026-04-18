from __future__ import annotations

from dnd_agent_agent.chat_api import iter_dm_chat_sse_events, sse_line


def test_sse_line_format() -> None:
    s = sse_line({"type": "token", "text": "a"})
    assert s.startswith("data: ")
    assert s.endswith("\n\n")
    assert '"type": "token"' in s


def test_iter_dm_chat_sse_events_reply_only() -> None:
    events = list(iter_dm_chat_sse_events("Hello", []))
    assert any("Hello" in e for e in events)
    assert events[-1].startswith("data: ") and '"type": "done"' in events[-1]


def test_iter_dm_chat_sse_events_tools_and_reply() -> None:
    events = list(iter_dm_chat_sse_events("Answer: 2", ["calculator", "roll_dice"]))
    joined = "".join(events)
    assert '"type": "tool"' in joined and '"phase": "start"' in joined
    assert "calculator" in joined and "roll_dice" in joined
    assert '"phase": "end"' in joined
    assert "Answer: 2" in joined
    assert '"type": "done"' in events[-1]
