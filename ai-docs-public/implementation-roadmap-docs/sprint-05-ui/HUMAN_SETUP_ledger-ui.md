# Human setup: Ledger UI (Next.js + local API)

## Prerequisites

- Python 3.11+ (`python3` on your PATH).
- Node.js 20+ and npm (for the `web/` app).

## Environment

- Keep using the repo root [`.env`](../../../.env) as for `dm-chat` (e.g. `OPENROUTER_API_KEY` or `OPENAI_API_KEY` for the DM model, plus any RAG keys you already use).
- Optional: `DM_WEB_PORT` (default `8765`), `DM_WEB_HOST` (default `127.0.0.1`), `DM_WEB_CORS_ORIGINS` (comma-separated; defaults include `http://localhost:3000` and `http://127.0.0.1:3000`).

## Install

1. From the repo root, create a virtualenv (if you do not already use one), then install the package with dev + web extras:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python3 -m pip install -U pip
   python3 -m pip install -e ".[dev,web]"
   ```

   If the venv is already active, you can omit the `source` line next time.

2. Install frontend deps:

   ```bash
   cd web && npm install
   ```

## Run locally (two processes)

1. **DM API (FastAPI + SSE)** — in the repo root, with the venv activated (or using the venv’s interpreter):

   ```bash
   dm-web
   ```

   Equivalent without relying on the script on `PATH`:

   ```bash
   python3 -m dnd_agent_agent.dm_web
   ```

   Health check: `http://127.0.0.1:8765/v1/health`

2. **Ledger UI (Next.js)** — in another terminal:

   ```bash
   cd web && npm run dev
   ```

   Open `http://localhost:3000`.

## Port already in use (`[Errno 48] ... address already in use`)

Something else is already bound to the default host/port (usually `127.0.0.1:8765`), often another `dm-web` you started earlier.

- See what is listening: `lsof -nP -iTCP:8765 -sTCP:LISTEN`
- Stop that process if you no longer need it (replace `PID` with the number from `lsof`): `kill PID`
- Or run on another port and point the UI at it:

  ```bash
  DM_WEB_PORT=8766 dm-web
  ```

  Then set `NEXT_PUBLIC_DM_API_URL=http://127.0.0.1:8766` in `web/.env.local`.

## Point the browser at a different API URL

If the Python server is not on `http://127.0.0.1:8765`, create `web/.env.local`:

```bash
NEXT_PUBLIC_DM_API_URL=http://127.0.0.1:8765
```

Adjust the URL to match your `dm-web` host and port.
