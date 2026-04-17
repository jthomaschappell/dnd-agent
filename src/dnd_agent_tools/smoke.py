"""LangChain-free smoke: calculator + optional live Tavily (RUN_TAVILY_LIVE=1)."""

from __future__ import annotations

import json
import os
import sys

from dotenv import load_dotenv

from dnd_agent_tools.calc_tool import calculator
from dnd_agent_tools.web_search import WebSearchConfig, create_web_search_tool


def main() -> int:
    load_dotenv()

    print("calculator:", calculator.invoke({"expression": "(2 + 3) * 4"}))

    if os.environ.get("RUN_TAVILY_LIVE") == "1":
        tool = create_web_search_tool(
            config=WebSearchConfig(max_results=3, timeout=30.0),
        )
        out = tool.invoke({"query": "5e errata opportunity attack"})
        data = json.loads(out)
        print("web_search keys:", list(data.keys()))
        for i, r in enumerate(data.get("results") or [], 1):
            print(f"  [{i}] title={r.get('title', '')[:60]!r} url={r.get('url', '')!r}")
    else:
        print("web_search: skipped (set RUN_TAVILY_LIVE=1 and TAVILY_API_KEY for live Tavily).")

    return 0


if __name__ == "__main__":
    sys.exit(main())
