# Manual tests: Ledger UI + streaming API

Run setup from [HUMAN_SETUP_ledger-ui.md](HUMAN_SETUP_ledger-ui.md) first (`dm-web` + `npm run dev` in `web/`).

## 1. API health

- With `dm-web` running, open or `curl` `http://127.0.0.1:8765/v1/health`.
- **Expect:** JSON `{"status":"ok"}`.

## 2. Game state endpoint

- `curl "http://127.0.0.1:8765/v1/state?thread_id=test-thread-1"`
- **Expect:** JSON with `thread_id` and a `state` object (defaults are fine for a new thread).

## 3. SSE stream (optional, CLI)

With a valid model API key in `.env`:

```bash
curl -N -X POST http://127.0.0.1:8765/v1/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"thread_id":"manual-curl-1","message":"Say hello in one short sentence."}'
```

- **Expect:** Lines starting with `data: `, including at least one `"type":"token"` payload and a final `"type":"done"`.

## 4. Ledger page

- Open `http://localhost:3000` with both servers running.
- **Expect:** Dark “Alchemist’s Ledger” shell, sidebar “The Ledger”, location header, hero background, empty-state DM copy, composer placeholder.

## 5. End-to-end chat in the UI

- Type a short message and send (button or Enter).
- **Expect:** Your line appears as Valerius (right bubble); assistant text streams into the DM block; no permanent error banner on success.

## 6. Session thread

- Send two messages in a row.
- **Expect:** Conversation continues in the same session (checkpointer thread id stored in `sessionStorage` under `ledger-thread-id`).

## 7. Error handling

- Stop `dm-web`, try to send from the UI.
- **Expect:** A readable error message near the composer (network / HTTP failure).
