#!/usr/bin/env python3
"""Example: calculator + optional Tavily web_search → JSON-shaped tool outputs."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

# Repo root on PYTHONPATH when run as `python scripts/tools_example.py`
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

from dotenv import load_dotenv

from dnd_agent_tools.calc_tool import calculator
from dnd_agent_tools.web_search import WebSearchConfig, create_web_search_tool


def main() -> None:
    load_dotenv(_ROOT / ".env")

    calc_out = calculator.invoke({"expression": "(2 + 3) * 4"})
    print("calculator query →", calc_out)
    print("  parsed:", json.loads(calc_out))

    if os.environ.get("RUN_TAVILY_LIVE") == "1":
        ws = create_web_search_tool(config=WebSearchConfig(max_results=3))
        q = "5e errata opportunity attack"
        raw = ws.invoke({"query": q})
        print("web_search query →", raw)
        print("  parsed keys:", list(json.loads(raw).keys()))
    else:
        print("web_search: set RUN_TAVILY_LIVE=1 and TAVILY_API_KEY to run a live query.")


if __name__ == "__main__":
    main()
