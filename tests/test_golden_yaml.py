from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

GOLDEN_PATH = Path(__file__).resolve().parent / "golden" / "queries.yaml"


def _load_cases() -> list[dict]:
    raw = yaml.safe_load(GOLDEN_PATH.read_text(encoding="utf-8"))
    assert isinstance(raw, list)
    return raw


def test_golden_queries_file_shape() -> None:
    cases = _load_cases()
    assert 10 <= len(cases) <= 40
    for c in cases:
        assert "query" in c
        assert "must_contain_substring" in c
        assert "must_match_source_regex" in c
        assert isinstance(c["query"], str) and c["query"].strip()


@pytest.mark.integration
def test_golden_queries_against_index() -> None:
    import os

    from dnd_agent_rag.retrieve import retrieve

    if not (os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY")):
        pytest.skip("OPENROUTER_API_KEY or OPENAI_API_KEY not set")

    cases = _load_cases()
    for c in cases:
        hits = retrieve(c["query"], k=4)
        assert hits, f"no hits for query={c['query']!r}"
        texts = " ".join(h.text.lower() for h in hits)
        assert c["must_contain_substring"].lower() in texts
        sources = [h.metadata.get("source", "") for h in hits]
        rx = re.compile(c["must_match_source_regex"])
        assert any(rx.search(str(s)) for s in sources), (c["query"], sources)
