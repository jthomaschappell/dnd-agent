"""Run local Ledger API (uvicorn)."""

from __future__ import annotations

import os

import uvicorn

from dnd_agent_agent.chat_api import app


def main() -> None:
    host = os.environ.get("DM_WEB_HOST", "127.0.0.1")
    port = int(os.environ.get("DM_WEB_PORT", "8765"))
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
