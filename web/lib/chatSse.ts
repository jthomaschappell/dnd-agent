export type StreamEvent =
  | { type: "token"; text: string }
  | { type: "done" }
  | { type: "error"; message: string }
  | {
      type: "tool";
      phase: "start" | "end";
      name: string;
      tool_call_id?: string;
      args?: Record<string, unknown>;
    };

/** Split buffered SSE blocks on blank line delimiter. */
export function splitSseBlocks(buffer: string): { blocks: string[]; rest: string } {
  const parts = buffer.split("\n\n");
  const rest = parts.pop() ?? "";
  return { blocks: parts, rest };
}

export function parseSseDataLine(block: string): StreamEvent | null {
  const lines = block.split("\n");
  for (const line of lines) {
    if (!line.startsWith("data:")) continue;
    const payload = line.slice(5).trim();
    if (!payload) continue;
    try {
      return JSON.parse(payload) as StreamEvent;
    } catch {
      return { type: "error", message: "Invalid SSE JSON" };
    }
  }
  return null;
}

export async function streamChat(
  apiBase: string,
  body: { thread_id: string; message: string; inject_state_slice?: boolean },
  onEvent: (e: StreamEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const url = `${apiBase.replace(/\/$/, "")}/v1/chat/stream`;
  const res = await fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
    },
    body: JSON.stringify({
      thread_id: body.thread_id,
      message: body.message,
      inject_state_slice: body.inject_state_slice ?? false,
    }),
    signal,
  });
  if (!res.ok) {
    const t = await res.text().catch(() => "");
    throw new Error(t || `HTTP ${res.status}`);
  }
  const reader = res.body?.getReader();
  if (!reader) throw new Error("No response body");
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const { blocks, rest } = splitSseBlocks(buffer);
    buffer = rest;
    for (const block of blocks) {
      const ev = parseSseDataLine(block);
      if (ev) onEvent(ev);
    }
  }
  const tail = buffer.trim();
  if (tail) {
    const { blocks } = splitSseBlocks(tail + "\n\n");
    for (const block of blocks) {
      const ev = parseSseDataLine(block);
      if (ev) onEvent(ev);
    }
  }
}
