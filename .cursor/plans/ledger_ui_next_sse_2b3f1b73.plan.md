---
name: Ledger UI Next SSE
overview: Add a Next.js + React “Alchemist’s Ledger” shell in a `web/` app, backed by a small local Python streaming HTTP API that reuses the existing LangChain agent and `GameStateStore`, with the client consuming Server-Sent Events over a POST streaming response (fetch + ReadableStream, not EventSource).
todos:
  - id: deps-fastapi
    content: Add optional `web` extra (fastapi, uvicorn), `dm-web` entrypoint, FastAPI app + POST `/v1/chat/stream` + optional GET state + CORS
    status: completed
  - id: extract-stream
    content: Implement agent streaming to SSE JSON events (token/done/error); share message construction with CLI patterns from cli.py
    status: completed
  - id: scaffold-next
    content: Create `web/` Next.js app with Tailwind, globals.css design tokens, fonts, main Ledger layout + mock data fallbacks
    status: completed
  - id: stream-client
    content: Add fetch+ReadableStream SSE client hook and wire composer to Python API (env-based base URL)
    status: completed
  - id: human-docs
    content: Add HUMAN_SETUP_ledger-ui.md and HUMAN_MANUAL_TESTS_ledger-ui.md under ai-docs-public/implementation-roadmap-docs/ui/; copy background asset to web/public if used
    status: completed
isProject: false
---

# Ledger UI (Next.js) + local streaming API

## Context

- The DM agent is built in Python via [`src/dnd_agent_agent/agent_factory.py`](src/dnd_agent_agent/agent_factory.py) (`create_agent` + `InMemorySaver`) and invoked like [`src/dnd_agent_agent/cli.py`](src/dnd_agent_agent/cli.py) (`run_turn`: `HumanMessage` + optional `SystemMessage` from `compact_state_slice`, `configurable.thread_id`).
- There is **no** frontend today; [`pyproject.toml`](pyproject.toml) has no HTTP stack. A **Python sidecar** is required to run LangChain/LangGraph; Next.js owns the UI and talks to it over HTTP on localhost.

## Architecture

```mermaid
flowchart LR
  subgraph next [Next.js dev localhost]
    UI[Ledger UI React]
    Proxy[optional rewrite or env base URL]
  end
  subgraph py [Python uvicorn localhost]
    API[FastAPI streaming route]
    Agent[build_agent + GameStateStore]
  end
  UI -->|POST stream SSE| API
  API --> Agent
```

**Streaming transport:** Native `EventSource` is **GET-only**, so sending a user message in the body needs **`fetch()` with `Accept: text/event-stream`** (or `text/plain`) and parsing `data:` frames from the response body. The server still emits **standard SSE** (`data: ...\n\n`) for easy debugging in curl and a single implementation path.

**State:** Match the CLI: one `GameStateStore` instance per Python process, keyed by `thread_id`. The UI generates a `thread_id` (UUID) once (e.g. `sessionStorage`) and sends it on each request. Optional **GET** `GET /v1/state?thread_id=...` returning JSON (using existing `export_payload` / compact slice) lets the header and action cards reflect combat later without parsing the transcript.

## Repo layout

| Area | Purpose |
|------|---------|
| [`web/`](web/) | Next.js App Router app: layout, design tokens, ledger page, streaming client hook |
| New module under [`src/dnd_agent_agent/`](src/dnd_agent_agent/) (e.g. `chat_api.py`) | FastAPI app factory + streaming route; thin orchestration only |
| [`pyproject.toml`](pyproject.toml) | Optional extra e.g. `web = ["fastapi", "uvicorn"]`; script e.g. `dm-web` to run uvicorn |

Keep **shared turn logic** out of duplication: extract a small function from CLI patterns (build `messages` list, `inp`, `cfg`, call `agent.astream` / `astream_events`) used by both CLI (optional follow-up) and the API, **or** have the API inline the same 5–10 lines initially to avoid a large refactor—prefer minimal diff unless the duplication hurts.

## Python API (local-only)

- **CORS:** `CORSMiddleware` allowing `http://localhost:3000` (and the Next dev port if configurable) for browser `fetch` from the Next dev server.
- **POST `/v1/chat/stream`** (name flexible): JSON body `{ "thread_id": "...", "message": "...", "inject_state_slice": false }`.
- **Streaming implementation:** Use async iteration if available (`agent.astream` / LangGraph patterns); otherwise run sync `agent.stream` in `anyio.to_thread.run_sync` and push chunks to an async queue consumed by `StreamingResponse`. Emit **small JSON payloads** per event, e.g. `{ "type": "token" \| "update" \| "done" \| "error", ... }` so the React client can render partial assistant text and optional tool/update traces (start with **token + done + error**; expand later).
- **Lifecycle:** Single global `GameStateStore` + lazily built `agent` (or build once at startup) consistent with one long-running `dm-web` process.
- **Port:** Default `8765` (document in human setup); Next reads `NEXT_PUBLIC_DM_API_URL` or server-side `DM_API_URL` for the fetch URL.

## Next.js app (`web/`)

- **Next.js 15** App Router, TypeScript, **Tailwind** for utility layout; **design tokens** as CSS variables in `web/app/globals.css` (Obsidian / Pulse / Divine Gold, surface-container tiers, no 1px section borders—use backgrounds per spec).
- **Fonts:** `next/font/google` for **Noto Serif** (display / DM voice) and **Manrope** (UI + long body); add **Inter** only if needed for dense stat UI later (spec allows deferring to reduce font weight).
- **Pages:** Start with one **Narration** view: left rail + main ledger surface + composer + placeholder action cards/FAB matching the mock’s structure (static labels OK initially).
- **Client hook:** `useChatStream()` calling `fetch` to `${DM_API_BASE}/v1/chat/stream`, incremental parse of SSE frames, append assistant text to React state; disable send while streaming; show basic error state.

**Local DX:** Document running **two terminals**: `dm-web` (or `python3 -m dnd_agent_agent.dm_web` / `uvicorn ...`) and `cd web && npm run dev`. Optional [`web/next.config.ts`](web/next.config.ts) `rewrites()` to proxy `/api/dm/*` → Python so the browser can use same-origin `/api/dm/...` and avoid CORS; if you skip rewrites, CORS on Python is enough.

## Design fidelity (first milestone)

- Implement **surface hierarchy**, typography roles, primary CTA styling (inner highlight via pseudo-element / gradient), player bubble vs DM block, composer **ghost border + focus glow**—aligned with your spec, not pixel-perfect Figma.
- Background: use the provided asset from the workspace copy path (e.g. under `web/public/ledger-bg.png` copied from the saved mock asset) with **subtle blur/dim overlay** so text stays readable.

## Testing and docs (required deliverables)

- **Automated:** A few **unit tests** for the SSE frame parser in TS (if extracted) or Python JSON line serialization; optional **pytest** for a stub agent stream if wiring a fake iterator is cheap.
- **Human docs (per your Plan Mode rule):**
  - [`HUMAN_SETUP_ledger-ui.md`](../../ai-docs-public/implementation-roadmap-docs/ui/HUMAN_SETUP_ledger-ui.md) — install Node deps, `python3 -m pip install -e ".[dev,web]"`, `.env` expectations (same keys as existing agent), ports, two-process startup, optional `NEXT_PUBLIC_DM_API_URL`.
  - [`HUMAN_MANUAL_TESTS_ledger-ui.md`](../../ai-docs-public/implementation-roadmap-docs/ui/HUMAN_MANUAL_TESTS_ledger-ui.md) — short manual QA: load page, send message, see streamed reply, refresh thread behavior, optional state endpoint smoke.

## Out of scope (explicit)

- Production hosting, auth, multi-user rooms.
- Wiring every tool event to rich UI cards (can follow once `update` events are stable).
- Replacing `dm-chat` CLI with the web UI.

## Risk notes

- **Streaming API surface** for `create_agent` / LangGraph may differ by minor version; first implementation should verify `astream` / `stream_mode` options against your pinned [`langgraph`](pyproject.toml) / `langchain` versions and adjust event mapping once.
- **SSE over fetch:** document that browsers use `fetch` streaming, not `EventSource`, for this chat endpoint.
