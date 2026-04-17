from __future__ import annotations

import pytest

from dnd_agent_rag import chroma_store
from dnd_agent_rag.constants import (
    EMBEDDING_MODEL_OPENAI,
    EMBEDDING_MODEL_OPENROUTER,
    OPENROUTER_EMBEDDINGS_BASE,
)


@pytest.fixture(autouse=True)
def _clear_embedding_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for k in (
        "OPENROUTER_API_KEY",
        "OPENAI_API_KEY",
        "EMBEDDING_API_BASE",
        "EMBEDDING_MODEL",
        "OPENROUTER_HTTP_REFERER",
        "OPENROUTER_APP_TITLE",
    ):
        monkeypatch.delenv(k, raising=False)


def test_resolve_model_prefers_explicit_embedding_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "or-key")
    monkeypatch.setenv("EMBEDDING_MODEL", "custom/model")
    assert chroma_store.resolve_embedding_model() == "custom/model"


def test_resolve_model_openrouter_key_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "or-key")
    assert chroma_store.resolve_embedding_model() == EMBEDDING_MODEL_OPENROUTER


def test_resolve_model_openrouter_base_with_openai_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai")
    monkeypatch.setenv("EMBEDDING_API_BASE", OPENROUTER_EMBEDDINGS_BASE)
    assert chroma_store.resolve_embedding_model() == EMBEDDING_MODEL_OPENROUTER


def test_resolve_model_openai_direct_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai")
    assert chroma_store.resolve_embedding_model() == EMBEDDING_MODEL_OPENAI


def test_resolve_api_base_openrouter_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "or-key")
    assert chroma_store.resolve_embedding_api_base() == OPENROUTER_EMBEDDINGS_BASE


def test_resolve_api_base_explicit_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "or-key")
    monkeypatch.setenv("EMBEDDING_API_BASE", "https://example.invalid/v1")
    assert chroma_store.resolve_embedding_api_base() == "https://example.invalid/v1"


def test_resolve_api_base_openai_direct_none(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai")
    assert chroma_store.resolve_embedding_api_base() is None


def test_resolve_api_key_prefers_openrouter(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "or-key")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai")
    assert chroma_store.resolve_embedding_api_key() == "or-key"


def test_resolve_api_key_openai_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai")
    assert chroma_store.resolve_embedding_api_key() == "sk-openai"


def test_resolve_api_key_missing_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(RuntimeError, match="HUMAN_SETUP"):
        chroma_store.resolve_embedding_api_key()
