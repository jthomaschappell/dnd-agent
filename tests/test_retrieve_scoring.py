from __future__ import annotations

import pytest

from dnd_agent_rag.retrieve import distance_to_score


@pytest.mark.parametrize(
    ("distance", "expected"),
    [
        (None, 0.0),
        (0.0, 1.0),
        (1.0, 0.5),
        (3.0, 0.25),
    ],
)
def test_distance_to_score(distance: float | None, expected: float) -> None:
    assert abs(distance_to_score(distance) - expected) < 1e-9
