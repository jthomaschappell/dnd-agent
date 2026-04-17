from __future__ import annotations

from pathlib import Path


def repo_root() -> Path:
    """Project root (directory containing pyproject.toml)."""
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "pyproject.toml").is_file():
            return parent
    msg = "Could not locate repo root (pyproject.toml)."
    raise RuntimeError(msg)


def default_corpus_root() -> Path:
    return repo_root() / "corpus"


def default_chroma_path() -> Path:
    return repo_root() / "data" / "index" / "chroma"


def default_manifest_path() -> Path:
    return repo_root() / "data" / "index" / "build-manifest.json"
