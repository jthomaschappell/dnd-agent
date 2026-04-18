# Human setup: Ledger UI (Next.js + local API)

## Prerequisites

- Python 3.11+ with [`uv`](https://docs.astral.sh/uv/) (or another way to run the project venv).
- Node.js 20+ and npm (for the `web/` app).

## Environment

- Keep using the repo root [`.env`](.env) as for `dm-chat` (e.g. `OPENROUTER_API_KEY` or `OPENAI_API_KEY` for the DM model, plus any RAG keys you already use).
- Optional: `DM_WEB_PORT` (default `8765`), `DM_WEB_HOST` (default `127.0.0.1`), `DM_WEB_CORS_ORIGINS` (comma-separated; defaults include `http://localhost:3000` and `http://127.0.0.1:3000`).

## Install

1. From the repo root, install Python deps including the web extra:

   ```bash
   uv sync --extra dev --extra web
   ```

2. Install frontend deps:

   ```bash
   cd web && npm install
   ```

## Run locally (two processes)

1. **DM API (FastAPI + SSE)** — in the repo root:

   ```bash
   uv run dm-web
   ```

   Health check: `http://127.0.0.1:8765/v1/health`

2. **Ledger UI (Next.js)** — in another terminal:

   ```bash
   cd web && npm run dev
   ```

   Open `http://localhost:3000`.

## Point the browser at a different API URL

If the Python server is not on `http://127.0.0.1:8765`, create `web/.env.local`:

```bash
NEXT_PUBLIC_DM_API_URL=http://127.0.0.1:8765
```

Adjust the URL to match your `dm-web` host and port.
