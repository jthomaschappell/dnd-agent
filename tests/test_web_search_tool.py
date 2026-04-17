from __future__ import annotations

import json
from typing import Any

import pytest
import tavily.errors as tavily_errors
from langchain_core.tools import ToolException

from dnd_agent_tools.web_search import WebSearchConfig, create_web_search_tool, normalize_results


def test_normalize_results_maps_snippet_from_content() -> None:
    raw = {
        "results": [
            {"title": " T ", "url": " https://ex ", "content": " snippet body "},
        ]
    }
    rows = normalize_results(raw)
    assert rows == [{"title": "T", "url": "https://ex", "snippet": "snippet body"}]


def test_normalize_results_prefers_content_over_raw() -> None:
    raw = {
        "results": [
            {
                "title": "x",
                "url": "u",
                "content": "from content",
                "raw_content": "from raw",
            }
        ]
    }
    assert normalize_results(raw)[0]["snippet"] == "from content"


def test_normalize_results_falls_back_to_raw_content() -> None:
    raw = {"results": [{"title": "x", "url": "u", "raw_content": "  raw only  "}]}
    assert normalize_results(raw)[0]["snippet"] == "raw only"


def test_web_search_tool_happy_path() -> None:
    class FakeClient:
        def search(self, **kwargs: Any) -> dict[str, Any]:
            assert kwargs.get("max_results") == 5
            return {"results": [{"title": "A", "url": "https://a", "content": "body"}]}

    tool = create_web_search_tool(client=FakeClient())
    out = tool.invoke({"query": "  hello  "})
    data = json.loads(out)
    assert data["query"] == "hello"
    assert data["results"] == [{"title": "A", "url": "https://a", "snippet": "body"}]


def test_web_search_empty_query() -> None:
    class FC:
        def search(self, **kwargs: Any) -> dict[str, Any]:
            return {"results": []}

    tool = create_web_search_tool(client=FC())
    with pytest.raises(ToolException, match="Empty"):
        tool.invoke({"query": "  "})


def test_web_search_invalid_api_key() -> None:
    class Bad:
        def search(self, **kwargs: Any) -> None:
            raise tavily_errors.InvalidAPIKeyError("nope")

    tool = create_web_search_tool(client=Bad())
    with pytest.raises(ToolException, match="invalid"):
        tool.invoke({"query": "q"})


def test_web_search_missing_key_no_client(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    tool = create_web_search_tool()
    with pytest.raises(ToolException, match="missing"):
        tool.invoke({"query": "anything"})


def test_web_search_timeout_retries_then_success() -> None:
    class Flaky:
        def __init__(self) -> None:
            self.calls = 0

        def search(self, **kwargs: Any) -> dict[str, Any]:
            self.calls += 1
            if self.calls < 2:
                raise tavily_errors.TimeoutError(1)
            return {"results": []}

    fc = Flaky()
    tool = create_web_search_tool(client=fc, config=WebSearchConfig(max_retries=2, retry_backoff_sec=0.01))
    out = tool.invoke({"query": "x"})
    assert json.loads(out)["results"] == []
    assert fc.calls == 2


def test_web_search_non_dict_response() -> None:
    class Weird:
        def search(self, **kwargs: Any) -> str:
            return "not a dict"

    tool = create_web_search_tool(client=Weird())
    with pytest.raises(ToolException, match="unexpected"):
        tool.invoke({"query": "q"})
