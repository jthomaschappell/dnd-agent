"""Local FastAPI server: SSE chat stream + game state JSON (Ledger UI)."""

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
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage, ToolMessage
from pydantic import BaseModel, Field

from dnd_agent_rag.paths import repo_root
from dnd_agent_agent.agent_factory import build_agent
from dnd_agent_agent.game_state import GameStateStore
from dnd_agent_agent.turn_input import build_turn_input

log = logging.getLogger(__name__)


def _preview(text: str, max_chars: int = 200) -> str:
    t = text.replace("\n", "\\n")
    if len(t) <= max_chars:
        return t
    return t[: max_chars - 3] + "..."


def _raw_chunk_hint(raw: Any) -> str:
    if not isinstance(raw, tuple) or not raw:
        return repr(type(raw).__name__)
    kind = raw[1] if len(raw) > 1 else "?"
    ns = raw[0]
    ns_s = repr(ns) if len(repr(ns)) <= 120 else repr(ns)[:117] + "..."
    return f"tuple len={len(raw)} [0]={ns_s} [1]={kind!r}"

_DEFAULT_ORIGINS = (
    "http://127.0.0.1:3000",
    "http://localhost:3000",
)


def _cors_origins() -> list[str]:
    raw = os.environ.get("DM_WEB_CORS_ORIGINS", "")
    if raw.strip():
        return [o.strip() for o in raw.split(",") if o.strip()]
    return list(_DEFAULT_ORIGINS)


def _message_text_delta(msg: BaseMessage) -> str:
    content = getattr(msg, "content", None)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                if block.get("type") == "text" and isinstance(block.get("text"), str):
                    parts.append(block["text"])
        return "".join(parts)
    return ""


def _final_assistant_text(messages: list[BaseMessage]) -> str:
    for m in reversed(messages):
        if not isinstance(m, AIMessage):
            continue
        if getattr(m, "tool_calls", None):
            continue
        t = _message_text_delta(m)
        if t.strip():
            return t
    return ""


def _tool_call_starts_from_ai(msg: AIMessage | AIMessageChunk) -> list[tuple[str, str]]:
    """Return ``(call_id, tool_name)`` pairs to announce as tool runs start."""
    tcs = getattr(msg, "tool_calls", None) or []
    out: list[tuple[str, str]] = []
    for tc in tcs:
        if isinstance(tc, dict):
            name = tc.get("name")
            tid = tc.get("id")
        else:
            name = getattr(tc, "name", None)
            tid = getattr(tc, "id", None)
        if not name or not isinstance(name, str):
            continue
        cid = tid if isinstance(tid, str) and tid.strip() else f"unnamed:{name}"
        out.append((cid, name))
    return out


def _iter_stream_chunks(agent: Any, inp: dict[str, Any], cfg: dict[str, Any]) -> Iterator[Any]:
    yield from agent.stream(inp, cfg, stream_mode="messages")


def _normalize_stream_event(chunk: Any) -> BaseMessage | None:
    """LangGraph ``stream_mode='messages'`` yields ``(ns, 'messages', (msg, meta))``."""
    if not isinstance(chunk, tuple) or len(chunk) < 3:
        return None
    if chunk[1] != "messages":
        return None
    payload = chunk[2]
    if not isinstance(payload, tuple) or not payload:
        return None
    msg = payload[0]
    return msg if isinstance(msg, BaseMessage) else None


def sse_line(obj: dict[str, Any]) -> str:
    return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n"


def iter_chat_sse_events(
    agent: Any,
    inp: dict[str, Any],
    cfg: dict[str, Any],
) -> Iterator[str]:
    emitted_any = False
    announced_tool_ids: set[str] = set()
    tid = ""
    if isinstance(cfg.get("configurable"), dict):
        tid = str(cfg["configurable"].get("thread_id") or "")
    log.info("chat_sse stream_begin thread_id=%r", tid)
    try:
        for raw in _iter_stream_chunks(agent, inp, cfg):
            msg = _normalize_stream_event(raw)
            if msg is None:
                log.debug("chat_sse skip_chunk %s", _raw_chunk_hint(raw))
                continue
            if isinstance(msg, ToolMessage):
                name = getattr(msg, "name", None) or "tool"
                tcid = getattr(msg, "tool_call_id", "") or ""
                body = str(getattr(msg, "content", "") or "")
                log.info(
                    "chat_sse tool_end name=%s tool_call_id=%s return_chars=%d preview=%r",
                    name,
                    tcid,
                    len(body),
                    _preview(body, 240),
                )
                yield sse_line(
                    {"type": "tool", "phase": "end", "name": str(name), "tool_call_id": tcid}
                )
                continue
            if isinstance(msg, (AIMessage, AIMessageChunk)):
                for call_id, tool_name in _tool_call_starts_from_ai(msg):
                    if call_id in announced_tool_ids:
                        continue
                    announced_tool_ids.add(call_id)
                    log.info("chat_sse tool_start name=%s tool_call_id=%s", tool_name, call_id)
                    yield sse_line(
                        {
                            "type": "tool",
                            "phase": "start",
                            "name": tool_name,
                            "tool_call_id": call_id,
                        }
                    )
                delta = _message_text_delta(msg)
                if delta:
                    emitted_any = True
                    log.info(
                        "chat_sse token_chars=%d preview=%r",
                        len(delta),
                        _preview(delta, 220),
                    )
                    yield sse_line({"type": "token", "text": delta})
    except Exception as e:
        log.exception("chat stream failed")
        yield sse_line({"type": "error", "message": str(e)})
        return

    if not emitted_any:
        log.info("chat_sse no_stream_tokens invoking_agent_fallback thread_id=%r", tid)
        try:
            out = agent.invoke(inp, cfg)
            msgs = out.get("messages", [])
            tail = _final_assistant_text(msgs)
            if tail:
                log.info(
                    "chat_sse fallback_token_chars=%d preview=%r",
                    len(tail),
                    _preview(tail, 220),
                )
                yield sse_line({"type": "token", "text": tail})
        except Exception as e:
            log.exception("chat invoke fallback failed")
            yield sse_line({"type": "error", "message": str(e)})
            return

    log.info("chat_sse stream_done thread_id=%r emitted_stream_tokens=%s", tid, emitted_any)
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
            "POST /v1/chat/stream thread_id=%r message_chars=%d inject_state_slice=%s",
            tid,
            len(msg),
            body.inject_state_slice,
        )
        inp, cfg = build_turn_input(
            msg,
            thread_id=tid,
            inject_state_slice=body.inject_state_slice,
            state_store=store,
        )
        a = get_agent()

        def gen() -> Iterator[str]:
            yield from iter_chat_sse_events(a, inp, cfg)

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
