from __future__ import annotations

import json
import logging
from typing import Any

from langchain_core.tools import ToolException, tool

from dnd_agent_rag.constants import DEFAULT_TOP_K
from dnd_agent_rag.retrieve import retrieve

logger = logging.getLogger(__name__)

# Cap total tool return size to reduce context blow-up (sprint §8).
DEFAULT_MAX_CHARS = 6000


def _format_retrieved(
    *,
    chunks: list[Any],
    max_chars: int,
) -> str:
    if not chunks:
        return (
            "No matching passages were found in the indexed rules corpus for this "
            "question. If the topic is niche errata, designer commentary, or outside "
            "the SRD, use the web_search tool next and cite external sources in your reply."
        )

    parts: list[str] = []
    used = 0
    for c in chunks:
        src = str(c.metadata.get("source", "unknown"))
        score = getattr(c, "score", None)
        header = f"[chunk_id={c.id} source={src} score={score:.4f}]" if score is not None else f"[chunk_id={c.id} source={src}]"
        body = str(c.text).strip()
        block = f"{header}\n{body}\n"
        if used + len(block) > max_chars:
            remain = max_chars - used
            if remain <= 0:
                break
            block = block[:remain] + "\n[truncated]\n"
            parts.append(block)
            break
        parts.append(block)
        used += len(block)

    return "\n---\n".join(parts)


def _query_rules_impl(question: str) -> str:
    """Retrieve D&D 5e rules and lore chunks for the question (backed by Sprint 1 Chroma index)."""
    q = question.strip() if isinstance(question, str) else ""
    if not q:
        raise ToolException("Question must be a non-empty string.")

    try:
        chunks = retrieve(q, k=DEFAULT_TOP_K)
    except Exception:
        logger.exception("query_rules.retrieve_failed")
        raise ToolException(
            "The archives fail you for the moment—your sage cannot safely open the "
            "rule tomes. Offer a shorter query, or try again later."
        ) from None

    text = _format_retrieved(chunks=chunks, max_chars=DEFAULT_MAX_CHARS)
    logger.info(
        "%s",
        json.dumps(
            {
                "event": "agent.query_rules",
                "question": q[:500],
                "hits": len(chunks),
                "return_chars": len(text),
            },
            ensure_ascii=False,
        ),
    )
    return text


query_rules = tool("query_rules", _query_rules_impl)
