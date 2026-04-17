from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any, Mapping

from dnd_agent_rag.chroma_store import chroma_client, embedding_function
from dnd_agent_rag.constants import COLLECTION_NAME, DEFAULT_TOP_K
from dnd_agent_rag.models import RetrievedChunk
from dnd_agent_rag.paths import default_chroma_path

logger = logging.getLogger(__name__)


def distance_to_score(distance: float | None) -> float:
    if distance is None:
        return 0.0
    d = float(distance)
    if d < 0:
        return 0.0
    return 1.0 / (1.0 + d)


def retrieve(
    query: str,
    k: int = DEFAULT_TOP_K,
    *,
    chroma_path: Path | None = None,
    where: Mapping[str, Any] | None = None,
) -> list[RetrievedChunk]:
    """Query the persisted Chroma index. Deterministic given a fixed persisted index."""
    chroma_path = chroma_path or default_chroma_path()
    t0 = time.perf_counter()

    client = chroma_client(chroma_path)
    collection = client.get_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_function(),
    )

    q_kwargs: dict[str, Any] = {
        "query_texts": [query],
        "n_results": int(k),
        "include": ["documents", "metadatas", "distances"],
    }
    if where is not None:
        q_kwargs["where"] = dict(where)

    raw = collection.query(**q_kwargs)
    ids_batch = raw.get("ids") or []
    docs_batch = raw.get("documents") or []
    meta_batch = raw.get("metadatas") or []
    dist_batch = raw.get("distances") or []

    out: list[RetrievedChunk] = []
    if not ids_batch:
        _log_retrieve(query=query, latency_ms=_ms(t0), top_ids=[], sources=[])
        return out

    ids = ids_batch[0] or []
    documents = (docs_batch[0] if docs_batch else []) or []
    metadatas = (meta_batch[0] if meta_batch else []) or []
    distances = (dist_batch[0] if dist_batch else []) or []

    for i, cid in enumerate(ids):
        text = documents[i] if i < len(documents) else ""
        meta = metadatas[i] if i < len(metadatas) else {}
        dist = distances[i] if i < len(distances) else None
        score = distance_to_score(dist if isinstance(dist, (int, float)) else None)
        out.append(
            RetrievedChunk(
                id=str(cid),
                text=str(text),
                metadata=dict(meta or {}),
                score=float(score),
            )
        )

    top_ids = [c.id for c in out]
    sources = [str(c.metadata.get("source", "")) for c in out]
    _log_retrieve(query=query, latency_ms=_ms(t0), top_ids=top_ids, sources=sources)
    return out


def _ms(t0: float) -> float:
    return round((time.perf_counter() - t0) * 1000.0, 3)


def _log_retrieve(
    *,
    query: str,
    latency_ms: float,
    top_ids: list[str],
    sources: list[str],
) -> None:
    payload = {
        "event": "rag.retrieve",
        "query": query[:500],
        "latency_ms": latency_ms,
        "top_ids": top_ids,
        "sources": sources,
        "top_k": len(top_ids),
    }
    logger.info("%s", json.dumps(payload, ensure_ascii=False))
