"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { streamChat } from "@/lib/chatSse";
import { getOrCreateThreadId } from "@/lib/threadId";

export type ChatMessage =
  | { id: string; role: "user"; text: string }
  | { id: string; role: "assistant"; text: string }
  | { id: string; role: "tool"; toolName: string };

function apiBase(): string {
  return (
    process.env.NEXT_PUBLIC_DM_API_URL?.replace(/\/$/, "") ||
    "http://127.0.0.1:8765"
  );
}

/** Active tool runs keyed by ``tool_call_id`` from the stream (or synthetic id from the server). */
export type ActiveToolRun = { toolCallId: string; name: string };

export function useLedgerChat() {
  const [threadId, setThreadId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [streaming, setStreaming] = useState(false);
  const [activeToolRuns, setActiveToolRuns] = useState<ActiveToolRun[]>([]);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    setThreadId(getOrCreateThreadId());
  }, []);

  useEffect(() => {
    return () => abortRef.current?.abort();
  }, []);

  const send = useCallback(
    async (text: string) => {
      const trimmed = text.trim();
      if (!trimmed || !threadId || streaming) return;

      setError(null);
      setActiveToolRuns([]);
      if (abortRef.current) abortRef.current.abort();
      abortRef.current = new AbortController();

      const userId = crypto.randomUUID();
      const asstId = crypto.randomUUID();
      setMessages((m) => [
        ...m,
        { id: userId, role: "user", text: trimmed },
        { id: asstId, role: "assistant", text: "" },
      ]);
      setStreaming(true);

      try {
        await streamChat(
          apiBase(),
          { thread_id: threadId, message: trimmed, inject_state_slice: false },
          (ev) => {
            if (ev.type === "token") {
              setMessages((m) => {
                const next = [...m];
                const idx = next.findIndex((x) => x.id === asstId);
                if (idx >= 0) {
                  const cur = next[idx];
                  if (cur.role === "assistant") {
                    next[idx] = { ...cur, text: cur.text + ev.text };
                  }
                }
                return next;
              });
            } else if (ev.type === "tool") {
              const tcid = ev.tool_call_id || ev.name;
              if (ev.phase === "start") {
                setActiveToolRuns((runs) => {
                  if (runs.some((r) => r.toolCallId === tcid)) return runs;
                  return [...runs, { toolCallId: tcid, name: ev.name }];
                });
              } else {
                setActiveToolRuns((runs) => runs.filter((r) => r.toolCallId !== tcid));
                const toolRowId = `tool:${tcid}`;
                setMessages((m) => {
                  const asstIdx = m.findIndex((x) => x.id === asstId);
                  if (asstIdx < 0) return m;
                  if (m.some((x) => x.id === toolRowId)) return m;
                  const next = [...m];
                  next.splice(asstIdx, 0, {
                    id: toolRowId,
                    role: "tool",
                    toolName: ev.name,
                  });
                  return next;
                });
              }
            } else if (ev.type === "error") {
              setError(ev.message);
            }
          },
          abortRef.current.signal,
        );
      } catch (e) {
        setError(e instanceof Error ? e.message : "Request failed");
      } finally {
        setStreaming(false);
        setActiveToolRuns([]);
      }
    },
    [threadId, streaming],
  );

  return { threadId, messages, streaming, activeToolRuns, error, send };
}
