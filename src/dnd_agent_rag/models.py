from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    """Stable return shape for future LangChain tool wiring."""

    id: str
    text: str
    metadata: Mapping[str, Any]
    score: float
