from __future__ import annotations

from pathlib import Path

from dnd_agent_rag.paths import repo_root


def default_system_prompt_path() -> Path:
    return repo_root() / "prompts" / "dm_system_v1.md"


def load_system_prompt(path: Path | None = None) -> str:
    p = path or default_system_prompt_path()
    return p.read_text(encoding="utf-8")
