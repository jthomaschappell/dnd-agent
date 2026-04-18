from __future__ import annotations

from pathlib import Path

import pytest

from dnd_agent_rag.models import RetrievedChunk


def test_query_rules_formats_labeled_chunks(monkeypatch: pytest.MonkeyPatch) -> None:
    import dnd_agent_agent.query_rules_tool as qr

    def fake_retrieve(
        query: str,
        k: int = 4,
        *,
        chroma_path: Path | None = None,
        where: dict | None = None,
    ) -> list[RetrievedChunk]:
        _ = (query, k, chroma_path, where)
        return [
            RetrievedChunk(id="c1", text="First passage.", metadata={"source": "corpus/a.md"}, score=0.9),
            RetrievedChunk(id="c2", text="Second passage.", metadata={"source": "corpus/b.md"}, score=0.4),
        ]

    monkeypatch.setattr(qr, "retrieve", fake_retrieve)
    out = qr.query_rules.invoke({"question": "test question"})
    assert "corpus/a.md" in out
    assert "First passage." in out
    assert "c1" in out
