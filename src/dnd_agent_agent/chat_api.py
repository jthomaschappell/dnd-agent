"""Local FastAPI server: SSE chat stream + game state JSON (Ledger UI).

Chat uses the same ``run_turn`` path as the ``dm-chat`` CLI (single ``invoke``
per message), then streams the result to the web client as SSE for the
existing Ledger UI.
"""

from __future__ import annotations

import json
import logging
import os
from collections.abc import Iterator
from typing import Annotated, Any

from dotenv import load_dotenv
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from dnd_agent_rag.paths import repo_root
from dnd_agent_agent.agent_factory import build_agent
from dnd_agent_agent.cli import run_turn
from dnd_agent_agent.game_state import GameStateStore

log = logging.getLogger(__name__)

_DEFAULT_ORIGINS = (
    "http://127.0.0.1:3000",
    "http://localhost:3000",
)


def _cors_origins() -> list[str]:
    raw = os.environ.get("DM_WEB_CORS_ORIGINS", "")
    if raw.strip():
        return [o.strip() for o in raw.split(",") if o.strip()]
    return list(_DEFAULT_ORIGINS)


def sse_line(obj: dict[str, Any]) -> str:
    return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n"


def iter_dm_chat_sse_events(reply: str, invocations: list[dict[str, Any]]) -> Iterator[str]:
    """SSE sequence matching what ``useLedgerChat`` expects (tool phases + token + done)."""
    for i, inv in enumerate(invocations):
        name = str(inv.get("name") or "tool")
        tcid = f"dm-chat:{i}:{name}"
        args = inv.get("args")
        start: dict[str, Any] = {
            "type": "tool",
            "phase": "start",
            "name": name,
            "tool_call_id": tcid,
        }
        end: dict[str, Any] = {
            "type": "tool",
            "phase": "end",
            "name": name,
            "tool_call_id": tcid,
        }
        if isinstance(args, dict) and args:
            start["args"] = args
            end["args"] = args
        yield sse_line(start)
        yield sse_line(end)
    if reply:
        yield sse_line({"type": "token", "text": reply})
    yield sse_line({"type": "done"})


class ChatStreamBody(BaseModel):
    thread_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)
    inject_state_slice: bool = False


def create_app(*, state_store: GameStateStore | None = None) -> FastAPI:
    load_dotenv(repo_root() / ".env")
    store = state_store if state_store is not None else GameStateStore()
    agent: Any = None

    def get_agent() -> Any:
        nonlocal agent
        if agent is None:
            agent = build_agent(state_store=store)
        return agent

    app = FastAPI(title="dnd-agent Ledger API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/v1/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/v1/state")
    def get_state(thread_id: Annotated[str, Query(min_length=1)]) -> dict[str, Any]:
        return store.export_payload(thread_id)

    @app.post("/v1/chat/stream")
    def chat_stream(body: ChatStreamBody) -> StreamingResponse:
        msg = body.message.strip()
        tid = body.thread_id.strip()
        log.info(
            "POST /v1/chat/stream thread_id=%r message_chars=%d inject_state_slice=%s (dm-chat path)",
            tid,
            len(msg),
            body.inject_state_slice,
        )

        def gen() -> Iterator[str]:
            try:
                reply, invocations = run_turn(
                    get_agent(),
                    msg,
                    thread_id=tid,
                    verbose=False,
                    inject_state_slice=body.inject_state_slice,
                    state_store=store,
                )
                yield from iter_dm_chat_sse_events(reply, invocations)
            except Exception as e:
                log.exception("chat turn failed")
                yield sse_line({"type": "error", "message": str(e)})

        return StreamingResponse(
            gen(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    return app


app = create_app()
