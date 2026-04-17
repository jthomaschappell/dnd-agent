from __future__ import annotations

import os
from pathlib import Path

import pytest

from dnd_agent_rag.paths import default_chroma_path
from dnd_agent_rag.retrieve import retrieve


def _index_dir_populated() -> bool:
    p = default_chroma_path()
    if not p.is_dir():
        return False
    return any(p.iterdir())


@pytest.mark.integration
def test_known_srd_heading_phrase_in_top_k() -> None:
    if not (os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY")):
        pytest.skip("OPENROUTER_API_KEY or OPENAI_API_KEY not set (see HUMAN_SETUP.md)")
    if not _index_dir_populated():
        pytest.skip("Chroma index not built yet; run: python -m dnd_agent_rag.cli rebuild")

    hits = retrieve("grappling 5e conditions", k=4)
    assert hits
    texts = "\n".join(h.text for h in hits)
    assert "grappled" in texts.lower()
    sources = [str(h.metadata.get("source", "")) for h in hits]
    assert any("corpus/srd" in s for s in sources)


@pytest.mark.integration
def test_retrieve_is_deterministic_for_fixed_index() -> None:
    if not (os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY")):
        pytest.skip("OPENROUTER_API_KEY or OPENAI_API_KEY not set")
    if not _index_dir_populated():
        pytest.skip("Chroma index not built yet")

    q = "blinded creature sight checks"
    a = retrieve(q, k=4)
    b = retrieve(q, k=4)
    assert [h.id for h in a] == [h.id for h in b]
