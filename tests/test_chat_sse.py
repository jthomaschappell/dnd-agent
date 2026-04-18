from __future__ import annotations

from langchain_core.messages import AIMessageChunk, ToolMessage

from dnd_agent_agent.chat_api import iter_chat_sse_events, sse_line


def test_sse_line_format() -> None:
    s = sse_line({"type": "token", "text": "a"})
    assert s.startswith("data: ")
    assert s.endswith("\n\n")
    assert '"type": "token"' in s


def test_iter_chat_sse_events_from_mock_stream() -> None:
    class MockAgent:
        def stream(self, inp, cfg, stream_mode):  # noqa: ANN001
            assert stream_mode == "messages"
            meta: dict = {}
            ns = ("",)
            yield (ns, "messages", (AIMessageChunk(content="Hi"), meta))

        def invoke(self, inp, cfg):  # noqa: ANN001
            raise AssertionError("invoke should not run when stream emitted tokens")

    events = list(iter_chat_sse_events(MockAgent(), {"messages": []}, {}))
    assert any('"type": "token"' in e and "Hi" in e for e in events)
    assert events[-1].startswith("data: ") and '"type": "done"' in events[-1]


def test_iter_chat_sse_events_emits_tool_phases() -> None:
    class MockAgent:
        def stream(self, inp, cfg, stream_mode):  # noqa: ANN001
            assert stream_mode == "messages"
            meta: dict = {}
            ns = ("",)
            yield (
                ns,
                "messages",
                (
                    AIMessageChunk(
                        content="",
                        tool_calls=[
                            {
                                "name": "calculator",
                                "id": "call_calc",
                                "args": {},
                                "type": "tool_call",
                            },
                        ],
                    ),
                    meta,
                ),
            )
            yield (
                ns,
                "messages",
                (ToolMessage(content="2", tool_call_id="call_calc", name="calculator"), meta),
            )
            yield (ns, "messages", (AIMessageChunk(content="Answer: 2"), meta))

        def invoke(self, inp, cfg):  # noqa: ANN001
            raise AssertionError("invoke should not run when stream emitted tokens")

    events = list(iter_chat_sse_events(MockAgent(), {"messages": []}, {}))
    joined = "".join(events)
    assert '"type": "tool"' in joined and '"phase": "start"' in joined
    assert "calculator" in joined
    assert '"phase": "end"' in joined
    assert "Answer: 2" in joined
    assert '"type": "done"' in events[-1]


def test_iter_chat_sse_events_fallback_invoke() -> None:
    from langchain_core.messages import AIMessage, HumanMessage

    class MockAgent:
        def stream(self, inp, cfg, stream_mode):  # noqa: ANN001
            if False:
                yield None

        def invoke(self, inp, cfg):  # noqa: ANN001
            return {"messages": [HumanMessage(content="x"), AIMessage(content="Full")]}

    events = list(iter_chat_sse_events(MockAgent(), {"messages": []}, {}))
    assert any("Full" in e for e in events)
    assert '"type": "done"' in events[-1]
