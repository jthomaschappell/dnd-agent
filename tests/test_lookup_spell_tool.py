from __future__ import annotations

from types import SimpleNamespace

import pytest

from dnd_agent_agent.game_state_tools import _lookup_spell_impl


def test_lookup_spell_grounded_in_retrieve(monkeypatch: pytest.MonkeyPatch) -> None:
    chunk = SimpleNamespace(
        id="c1",
        text="**Magic Missile** creates three darts.",
        metadata={"source": "corpus/srd/Spells/Magic Missile.md"},
        score=0.91,
    )

    def fake_retrieve(query: str, k: int = 5, **kwargs: object):
        _ = k, kwargs
        assert "Magic Missile" in query or "spell" in query.lower()
        return [chunk]

    monkeypatch.setattr("dnd_agent_agent.game_state_tools.retrieve", fake_retrieve)
    text = _lookup_spell_impl("Magic Missile")
    assert "Magic Missile" in text
    assert "darts" in text.lower()
