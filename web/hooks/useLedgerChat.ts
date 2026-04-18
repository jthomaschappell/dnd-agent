"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { streamChat } from "@/lib/chatSse";
import { getOrCreateThreadId } from "@/lib/threadId";

export type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  text: string;
};

function apiBase(): string {
  return (
    process.env.NEXT_PUBLIC_DM_API_URL?.replace(/\/$/, "") ||
    "http://127.0.0.1:8765"
  );
}

export function useLedgerChat() {
  const [threadId, setThreadId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [streaming, setStreaming] = useState(false);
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
                  next[idx] = { ...next[idx], text: next[idx].text + ev.text };
                }
                return next;
              });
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
      }
    },
    [threadId, streaming],
  );

  return { threadId, messages, streaming, error, send };
}
