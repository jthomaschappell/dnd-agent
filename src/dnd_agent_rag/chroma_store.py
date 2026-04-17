from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import chromadb
from chromadb.api import ClientAPI
from chromadb.api.models.Collection import Collection
from chromadb.utils.embedding_functions import OpenAIEmbeddingFunction

from dnd_agent_rag.constants import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    COLLECTION_NAME,
    EMBEDDING_DIMENSIONS,
    EMBEDDING_MODEL_OPENAI,
    EMBEDDING_MODEL_OPENROUTER,
    OPENROUTER_EMBEDDINGS_BASE,
)


def embedding_credentials_configured() -> bool:
    return bool(os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY"))


def resolve_embedding_api_key() -> str:
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if key:
        return key
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if key:
        return key
    msg = "Set OPENROUTER_API_KEY (recommended) or OPENAI_API_KEY for embeddings. See HUMAN_SETUP.md"
    raise RuntimeError(msg)


def resolve_embedding_api_base() -> str | None:
    base = os.environ.get("EMBEDDING_API_BASE", "").strip()
    if base:
        return base
    if os.environ.get("OPENROUTER_API_KEY", "").strip():
        return OPENROUTER_EMBEDDINGS_BASE
    return None


def resolve_embedding_model() -> str:
    model = os.environ.get("EMBEDDING_MODEL", "").strip()
    if model:
        return model
    base = os.environ.get("EMBEDDING_API_BASE", "").strip()
    if "openrouter.ai" in base.lower():
        return EMBEDDING_MODEL_OPENROUTER
    if os.environ.get("OPENROUTER_API_KEY", "").strip():
        return EMBEDDING_MODEL_OPENROUTER
    return EMBEDDING_MODEL_OPENAI


def _openrouter_headers() -> Mapping[str, str] | None:
    base = resolve_embedding_api_base()
    if not base or "openrouter.ai" not in base.lower():
        return None
    headers: dict[str, str] = {}
    referer = os.environ.get("OPENROUTER_HTTP_REFERER", "").strip()
    title = os.environ.get("OPENROUTER_APP_TITLE", "").strip()
    if referer:
        headers["HTTP-Referer"] = referer
    if title:
        headers["X-Title"] = title
    return headers or None


def embedding_function() -> OpenAIEmbeddingFunction:
    api_key = resolve_embedding_api_key()
    api_base = resolve_embedding_api_base()
    model_name = resolve_embedding_model()
    extra_headers = _openrouter_headers()
    kwargs: dict[str, Any] = {
        "api_key": api_key,
        "model_name": model_name,
    }
    if api_base is not None:
        kwargs["api_base"] = api_base
    if extra_headers is not None:
        kwargs["default_headers"] = extra_headers
    if "text-embedding-3" in model_name:
        kwargs["dimensions"] = EMBEDDING_DIMENSIONS
    return OpenAIEmbeddingFunction(**kwargs)


def chroma_client(persist_directory: Path) -> ClientAPI:
    persist_directory.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(persist_directory))


def get_or_create_rules_collection(
    client: ClientAPI,
    *,
    build_id: str,
) -> Collection:
    ef = embedding_function()
    model_name = resolve_embedding_model()
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=ef,
        metadata={
            "embedding_model": model_name,
            "embedding_dimensions": str(EMBEDDING_DIMENSIONS),
            "chunk_size": str(CHUNK_SIZE),
            "chunk_overlap": str(CHUNK_OVERLAP),
            "build_id": build_id,
        },
    )


def reset_collection(client: ClientAPI, *, build_id: str) -> Collection:
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass
    return get_or_create_rules_collection(client, build_id=build_id)
