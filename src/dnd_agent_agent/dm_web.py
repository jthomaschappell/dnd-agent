"""Run local Ledger API (uvicorn)."""

from __future__ import annotations

import logging
import os

import uvicorn

from dnd_agent_agent.chat_api import app


def _configure_runtime_logging() -> str:
    """Parse ``DM_WEB_LOG_LEVEL`` (default ``info``) for stdlib loggers + uvicorn."""
    raw = os.environ.get("DM_WEB_LOG_LEVEL", "info").strip().upper()
    level = getattr(logging, raw, None)
    if not isinstance(level, int):
        level = logging.INFO
    fmt = "%(asctime)s %(levelname)s %(name)s: %(message)s"
    root = logging.getLogger()
    if not root.handlers:
        logging.basicConfig(level=level, format=fmt)
    else:
        root.setLevel(level)
    for name in ("dnd_agent_agent", "dnd_agent_tools", "dnd_agent_rag"):
        logging.getLogger(name).setLevel(level)
    return logging.getLevelName(level).lower()


def main() -> None:
    host = os.environ.get("DM_WEB_HOST", "127.0.0.1")
    port = int(os.environ.get("DM_WEB_PORT", "8765"))
    uv_level = _configure_runtime_logging()
    uvicorn.run(app, host=host, port=port, log_level=uv_level)


if __name__ == "__main__":
    main()
