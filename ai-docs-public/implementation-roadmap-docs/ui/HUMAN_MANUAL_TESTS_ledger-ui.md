# Manual tests: Ledger UI + streaming API

Run setup from [ai-docs-public/implementation-roadmap-docs/ui/HUMAN_SETUP_ledger-ui.md](ai-docs-public/implementation-roadmap-docs/ui/HUMAN_SETUP_ledger-ui.md) first (`dm-web` + `npm run dev` in `web/`). Corpus-only browsing is covered in [HUMAN_MANUAL_TESTS_corpus-browser.md](HUMAN_MANUAL_TESTS_corpus-browser.md).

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

## 4. Ledger page (layout and chrome)

- Open `http://localhost:3000` with both servers running.
- **Expect:** Dark themed shell, left sidebar title **The Ledger**, subtitle “Shadow Over Phandalin”, faint hero background behind the main column, **Current location** label and **Phandalin Fields** heading, glass-style main panel with empty-state italic DM copy and “Whisper your next move below…” hint.
- Resize the window above and below the `md` breakpoint (~768px).
- **Expect:** On **Narration**, the top row shows **Narration** and **Corpus** on wide viewports; on narrow widths those links hide from the header but remain in the sidebar. On **Corpus**, the header stays usable (search + nav) on narrow widths as well.

## 5. Sidebar and navigation (visual only)

- Click the sidebar items **Narration** and **Corpus** in turn.
- **Expect:** Active item shows stronger background and a vertical accent bar on the right; `aria-current="page"` applies to the active button.
- On a wide viewport, click the same labels in the **header** nav (when on **Narration**, use the compact header; **Corpus** shows nav in the second header row).
- **Expect:** Sidebar and header stay in sync for the selected primary tab.

## 6. Composer behavior

- With the page loaded and `dm-web` up, confirm the textarea placeholder **Whisper your next move…** and that **Send** (arrow) is disabled when the field is empty.
- Type text, then press **Shift+Enter**.
- **Expect:** A new line is inserted; the message is **not** sent.
- Press **Enter** alone (no Shift) with non-empty text.
- **Expect:** Message sends (same as clicking Send).

## 7. End-to-end chat in the UI

- Type a short message and send (button or Enter).
- **Expect:** Your line appears as Valerius (right bubble); assistant text streams into the DM block; no permanent error banner on success.
- Ask for a reply that uses markdown (for example: *Give me a short bulleted list with **bold** labels*).
- **Expect:** `**bold**` renders as bold (not literal asterisks); bullets render as a list when the model puts each item on its own line; the whole DM bubble is not forced italic unless the model uses emphasis.

## 8. Streaming, busy indicator, and disabled state

- Send a message that will produce a longer reply (or any message while the model is slow).
- **Expect:** While the stream is in progress, a **gold-and-ember spinning ring** appears below the transcript with copy such as **The quill moves** / **The Dungeon Master gathers the next passage…**; the assistant bubble may stay empty until the first token; textarea and Send stay disabled until the stream finishes; then you can send again.
- Send something that triggers tools (for example: *Roll 1d20+3 for me using the dice tool* or a question that needs **query_rules** / **web_search**).
- **Expect:** The same busy row switches to **Working a rite** and lists the tool name(s) while tools run, then returns to narration when the model answers.

## 9. Session thread

- Send two messages in a row.
- **Expect:** Conversation continues in the same session (checkpointer thread id stored in `sessionStorage` under `ledger-thread-id`).

## 10. Error handling

- Stop `dm-web`, try to send from the UI.
- **Expect:** A readable error message near the composer (`role="alert"`) describing the failure (network / HTTP).

## 11. Decorative controls (no backend yet)

- **Quick Notes** in the sidebar is present for layout only.
- **Expect:** Clicking it does not break the page; chat still works afterward.

## 12. Reset conversation

- Send at least one message so the transcript is non-empty. Click **Reset** at the top-right of the glass chat panel.
- **Expect:** A modal asks for confirmation; **Cancel** closes it with no change.
- Open again, choose **Reset**.
- **Expect:** Transcript returns to the empty-state DM copy; `sessionStorage` key `ledger-thread-id` holds a new UUID; the next message behaves like a brand-new thread (no prior in-thread memory on the server).
