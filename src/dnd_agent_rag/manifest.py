from __future__ import annotations

import json
import subprocess
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _try_git_commit(root: Path) -> str | None:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            check=False,
            capture_output=True,
            text=True,
        )
        if out.returncode == 0:
            return out.stdout.strip()
    except OSError:
        return None
    return None


def write_build_manifest(
    *,
    manifest_path: Path,
    repo_root: Path,
    corpus_fingerprint: str,
    embedding_model: str,
    embedding_dimensions: int,
    chunk_size: int,
    chunk_overlap: int,
    chunk_count: int,
    build_id: str | None = None,
    embedding_api_base: str | None = None,
) -> dict[str, Any]:
    build_id = build_id or str(uuid.uuid4())
    payload: dict[str, Any] = {
        "build_id": build_id,
        "built_at_utc": datetime.now(tz=UTC).isoformat(),
        "corpus_fingerprint_sha256": corpus_fingerprint,
        "git_commit": _try_git_commit(repo_root),
        "embedding_model": embedding_model,
        "embedding_dimensions": embedding_dimensions,
        "chunk_size": chunk_size,
        "chunk_overlap": chunk_overlap,
        "chunk_count": chunk_count,
    }
    if embedding_api_base:
        payload["embedding_api_base"] = embedding_api_base
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload
