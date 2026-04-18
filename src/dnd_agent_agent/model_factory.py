from __future__ import annotations

import os
from typing import Any

from langchain_openai import ChatOpenAI

from dnd_agent_rag.constants import OPENROUTER_EMBEDDINGS_BASE


def _openrouter_headers_for_base(base_url: str | None) -> dict[str, str] | None:
    if not base_url or "openrouter.ai" not in base_url.lower():
        return None
    headers: dict[str, str] = {}
    referer = os.environ.get("OPENROUTER_HTTP_REFERER", "").strip()
    title = os.environ.get("OPENROUTER_APP_TITLE", "").strip()
    if referer:
        headers["HTTP-Referer"] = referer
    if title:
        headers["X-Title"] = title
    return headers or None


def resolve_chat_api_key() -> str:
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if key:
        return key
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if key:
        return key
    msg = "Set OPENROUTER_API_KEY (recommended) or OPENAI_API_KEY for the DM chat model."
    raise RuntimeError(msg)


def resolve_chat_base_url() -> str | None:
    """OpenRouter-compatible base URL when using OpenRouter key; else None (official OpenAI)."""
    if os.environ.get("OPENROUTER_API_KEY", "").strip():
        return os.environ.get("DM_AGENT_API_BASE", "").strip() or OPENROUTER_EMBEDDINGS_BASE
    return os.environ.get("DM_AGENT_API_BASE", "").strip() or None


def resolve_dm_model() -> str:
    explicit = os.environ.get("DM_AGENT_MODEL", "").strip()
    if explicit:
        return explicit
    if os.environ.get("OPENROUTER_API_KEY", "").strip():
        return "openai/gpt-4o-mini"
    return "gpt-4o-mini"


def build_chat_model(**kwargs: Any) -> ChatOpenAI:
    """Chat model for `create_agent`, using OpenRouter when `OPENROUTER_API_KEY` is set."""
    api_key = resolve_chat_api_key()
    base_url = resolve_chat_base_url()
    model = resolve_dm_model()
    headers = _openrouter_headers_for_base(base_url)
    kw: dict[str, Any] = {
        "model": model,
        "api_key": api_key,
        "temperature": float(os.environ.get("DM_AGENT_TEMPERATURE", "0.4")), # 0.2 less creative, 0.4 compromise
    }
    if base_url:
        kw["base_url"] = base_url
    if headers:
        kw["default_headers"] = headers
    kw.update(kwargs)
    return ChatOpenAI(**kw)
