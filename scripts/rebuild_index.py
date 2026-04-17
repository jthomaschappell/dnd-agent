#!/usr/bin/env python3
"""Thin wrapper so `python scripts/rebuild_index.py` works after `pip install -e .`."""

from dnd_agent_rag.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["rebuild"]))
