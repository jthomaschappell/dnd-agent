from __future__ import annotations

import hashlib
import logging
import os
import uuid
from pathlib import Path
from typing import Any

from dnd_agent_rag import chroma_store, constants
from dnd_agent_rag.loaders import chunk_documents, corpus_input_fingerprint, load_markdown_documents
from dnd_agent_rag.manifest import write_build_manifest
from dnd_agent_rag.paths import default_chroma_path, default_corpus_root, default_manifest_path, repo_root

logger = logging.getLogger(__name__)


def stable_chunk_id(source: str, start_index: int, chunk_index: int, content: str) -> str:
    # chunk_index disambiguates rare collisions where (source, start_index, content) repeats
    # (duplicate corpus paths, splitter edge cases, identical spans in different splits).
    payload = f"{source}\n{start_index}\n{chunk_index}\n{content}".encode("utf-8")
    return f"chunk_{hashlib.sha256(payload).hexdigest()}"


def _flatten_metadata(meta: dict[str, Any]) -> dict[str, str | int | float | bool]:
    out: dict[str, str | int | float | bool] = {}
    for k, v in meta.items():
        if k.startswith("_"):
            continue
        if isinstance(v, (str, int, float, bool)) or v is None:
            out[k] = v if v is not None else ""
        else:
            out[k] = str(v)
    return out


def ingest_corpus(
    *,
    corpus_root: Path | None = None,
    chroma_path: Path | None = None,
    manifest_path: Path | None = None,
    batch_size: int = 96,
) -> dict[str, Any]:
    if not chroma_store.embedding_credentials_configured():
        msg = "OPENROUTER_API_KEY (recommended) or OPENAI_API_KEY must be set. See HUMAN_SETUP.md"
        raise RuntimeError(msg)

    root = repo_root()
    corpus_root = corpus_root or default_corpus_root()
    chroma_path = chroma_path or default_chroma_path()
    manifest_path = manifest_path or default_manifest_path()

    fingerprint = corpus_input_fingerprint(corpus_root)
    docs = load_markdown_documents(corpus_root, project_root=root)
    chunks = chunk_documents(docs, constants.CHUNK_SIZE, constants.CHUNK_OVERLAP)
    if not chunks:
        msg = f"No chunks produced from corpus at {corpus_root}. Add markdown under corpus/srd, corpus/house-rules, or corpus/architecture."
        raise RuntimeError(msg)

    logger.info(
        "ingest.stats corpus_files=%s chunks=%s corpus_fingerprint_sha256=%s",
        len(docs),
        len(chunks),
        fingerprint,
    )
    print(f"Ingest: corpus_files={len(docs)} chunks={len(chunks)} corpus_hash={fingerprint}")

    build_id = str(uuid.uuid4())
    client = chroma_store.chroma_client(chroma_path)
    collection = chroma_store.reset_collection(client, build_id=build_id)

    ids: list[str] = []
    documents: list[str] = []
    metadatas: list[dict[str, str | int | float | bool]] = []
    for ch in chunks:
        start = int(ch.metadata.get("start_index", 0))
        chunk_index = int(ch.metadata.get("chunk_index", 0))
        source = str(ch.metadata.get("source", ""))
        cid = stable_chunk_id(source, start, chunk_index, ch.page_content)
        ids.append(cid)
        documents.append(ch.page_content)
        meta = _flatten_metadata(dict(ch.metadata))
        meta.setdefault("source", source)
        meta.setdefault("section", "")
        metadatas.append(meta)

    for i in range(0, len(ids), batch_size):
        collection.add(
            ids=ids[i : i + batch_size],
            documents=documents[i : i + batch_size],
            metadatas=metadatas[i : i + batch_size],
        )

    api_base = chroma_store.resolve_embedding_api_base()
    return write_build_manifest(
        manifest_path=manifest_path,
        repo_root=root,
        corpus_fingerprint=fingerprint,
        embedding_model=chroma_store.resolve_embedding_model(),
        embedding_dimensions=constants.EMBEDDING_DIMENSIONS,
        chunk_size=constants.CHUNK_SIZE,
        chunk_overlap=constants.CHUNK_OVERLAP,
        chunk_count=len(chunks),
        build_id=build_id,
        embedding_api_base=api_base,
    )
