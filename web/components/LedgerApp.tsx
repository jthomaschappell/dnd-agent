"use client";

import { useEffect, useRef, useState } from "react";

import { LedgerAssistantMarkdown } from "@/components/LedgerAssistantMarkdown";
import { LedgerBusyIndicator } from "@/components/LedgerBusyIndicator";
import { LedgerCorpusBrowser } from "@/components/LedgerCorpusBrowser";
import { useLedgerChat } from "@/hooks/useLedgerChat";

function formatToolLabel(name: string): string {
  const s = name.replace(/_/g, " ").trim();
  if (!s) return name;
  return s.charAt(0).toUpperCase() + s.slice(1);
}

const NAV = [
  { id: "narration", label: "Narration" },
  { id: "corpus", label: "Corpus" },
] as const;

const QUICK_NOTES_STORAGE_KEY = "ledger-quick-notes";

export default function LedgerApp() {
  const { threadId, messages, streaming, activeToolRuns, error, send, reset } = useLedgerChat();
  const [draft, setDraft] = useState("");
  const [activeNav, setActiveNav] = useState<string>("narration");
  const [corpusHubSearch, setCorpusHubSearch] = useState("");
  const [resetConfirmOpen, setResetConfirmOpen] = useState(false);
  const [quickNotesOpen, setQuickNotesOpen] = useState(false);
  const [quickNotes, setQuickNotes] = useState("");
  const [quickNotesHydrated, setQuickNotesHydrated] = useState(false);
  const transcriptRef = useRef<HTMLDivElement>(null);
  const quickNotesTextareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const el = transcriptRef.current;
    if (!el || messages.length === 0) return;

    const last = messages[messages.length - 1];
    const aiActive =
      streaming || last?.role === "assistant" || last?.role === "tool";
    if (!aiActive) return;

    el.scrollTop = el.scrollHeight;
  }, [messages, streaming, activeToolRuns]);

  useEffect(() => {
    try {
      const raw = localStorage.getItem(QUICK_NOTES_STORAGE_KEY);
      if (raw !== null) setQuickNotes(raw);
    } catch {
      /* ignore */
    }
    setQuickNotesHydrated(true);
  }, []);

  useEffect(() => {
    if (!quickNotesHydrated) return;
    try {
      localStorage.setItem(QUICK_NOTES_STORAGE_KEY, quickNotes);
    } catch {
      /* ignore */
    }
  }, [quickNotes, quickNotesHydrated]);

  useEffect(() => {
    if (!quickNotesOpen) return;
    const id = window.requestAnimationFrame(() => {
      quickNotesTextareaRef.current?.focus();
    });
    return () => window.cancelAnimationFrame(id);
  }, [quickNotesOpen]);

  useEffect(() => {
    if (!resetConfirmOpen && !quickNotesOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      if (resetConfirmOpen) setResetConfirmOpen(false);
      else setQuickNotesOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [resetConfirmOpen, quickNotesOpen]);

  const submit = () => {
    if (!draft.trim() || streaming || !threadId) return;
    const t = draft;
    setDraft("");
    void send(t);
  };

  const onKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <div className="flex h-svh min-h-0 overflow-hidden bg-[var(--color-surface-lowest)] text-[var(--color-on-surface)]">
      <aside className="flex w-[220px] shrink-0 flex-col bg-[var(--color-surface-container-low)] px-4 py-6">
        <h1 className="font-[family-name:var(--font-display)] text-xl font-semibold tracking-tight text-[var(--color-on-surface)]">
          Mythica
        </h1>
        <p className="mt-2 text-sm text-[var(--color-tertiary)]">Shadow Over Phandalin</p>
        <p className="text-xs text-[var(--color-muted)]">Session 24: The Ritual</p>

        <nav className="mt-8 flex flex-col gap-1" aria-label="Primary">
          {NAV.map((item) => {
            const active = activeNav === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setActiveNav(item.id)}
                className={`relative flex items-center gap-2 rounded-md px-3 py-2.5 text-left text-sm transition-colors ${
                  active
                    ? "bg-[var(--color-surface-container-high)] text-[var(--color-primary-soft)]"
                    : "text-[var(--color-muted)] hover:bg-[var(--color-surface-container)] hover:text-[var(--color-on-surface)]"
                }`}
                aria-current={active ? "page" : undefined}
              >
                {active && (
                  <span
                    className="absolute right-0 top-1 bottom-1 w-1 rounded-l bg-[var(--color-primary)]"
                    aria-hidden
                  />
                )}
                <span className="font-medium">{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="mt-auto space-y-4 pt-8">
          <button
            type="button"
            onClick={() => setQuickNotesOpen(true)}
            className={`flex w-full items-center gap-2 rounded-md px-2 py-2 text-left text-xs transition-colors ${
              quickNotesOpen
                ? "bg-[var(--color-surface-container-high)] text-[var(--color-primary-soft)]"
                : "text-[var(--color-muted)] hover:bg-[var(--color-surface-container)] hover:text-[var(--color-on-surface)]"
            }`}
            aria-expanded={quickNotesOpen}
            aria-controls="ledger-quick-notes-panel"
          >
            <span aria-hidden>≡</span>
            Quick Notes
          </button>
        </div>
      </aside>

      <div className="relative flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden bg-[var(--color-surface-lowest)]">
        {activeNav === "narration" ? (
          <div className="pointer-events-none absolute inset-0 z-0 overflow-hidden" aria-hidden>
            <div className="absolute inset-0 scale-[1.08] bg-[url('/ledger-chat-backdrop.jpg')] bg-cover bg-center opacity-[0.38] saturate-[0.82] contrast-[1.06]" />
            <div className="absolute inset-0 bg-[color-mix(in_srgb,var(--color-surface-lowest)_62%,transparent)]" />
            <div className="absolute inset-0 bg-[radial-gradient(ellipse_90%_75%_at_50%_32%,transparent_0%,color-mix(in_srgb,var(--color-surface-lowest)_32%,transparent)_100%)]" />
          </div>
        ) : null}
        {activeNav === "corpus" ? (
          <header className="relative z-10 flex min-w-0 shrink-0 flex-col gap-3 px-6 py-4 md:flex-row md:items-center md:gap-4 md:px-8">
            <div className="flex min-w-0 w-full items-center gap-3 md:flex-1 md:justify-center">
              <span className="hidden shrink-0 font-[family-name:var(--font-display)] text-sm font-medium text-[var(--color-primary-soft)] md:inline">
                Library
              </span>
              <input
                type="search"
                className="input-ledger min-w-0 flex-1 px-4 py-2.5 text-sm md:max-w-xl"
                placeholder="Search the library…"
                value={corpusHubSearch}
                onChange={(e) => setCorpusHubSearch(e.target.value)}
                aria-label="Filter documents in the current folder"
              />
            </div>
            <div className="flex items-center justify-between gap-4 md:shrink-0">
              <nav className="flex items-center gap-4" aria-label="Top">
                {NAV.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => {
                      setActiveNav(item.id);
                      if (item.id !== "corpus") setCorpusHubSearch("");
                    }}
                    className={`text-sm font-medium ${
                      activeNav === item.id
                        ? "text-[var(--color-primary-soft)]"
                        : "text-[var(--color-muted)] hover:text-[var(--color-on-surface)]"
                    }`}
                  >
                    {item.label}
                  </button>
                ))}
              </nav>
              <div className="flex shrink-0 items-center gap-3 text-[var(--color-muted)]">
                <span className="text-lg" aria-hidden>
                  ⧉
                </span>
                <span className="text-lg" aria-hidden>
                  ⚙
                </span>
                <span
                  className="flex h-9 w-9 items-center justify-center rounded-full bg-[var(--color-surface-container-high)] text-xs"
                  aria-label="Profile"
                >
                  VC
                </span>
              </div>
            </div>
          </header>
        ) : (
          <header className="relative z-10 flex shrink-0 items-center justify-end gap-6 px-8 py-4">
            <nav className="hidden items-center gap-4 md:flex" aria-label="Top">
              {NAV.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    setActiveNav(item.id);
                    if (item.id !== "corpus") setCorpusHubSearch("");
                  }}
                  className={`text-sm font-medium ${
                    activeNav === item.id
                      ? "text-[var(--color-primary-soft)]"
                      : "text-[var(--color-muted)] hover:text-[var(--color-on-surface)]"
                  }`}
                >
                  {item.label}
                </button>
              ))}
            </nav>
            <div className="flex items-center gap-3 text-[var(--color-muted)]">
              <span className="text-lg" aria-hidden>
                ⧉
              </span>
              <span className="text-lg" aria-hidden>
                ⚙
              </span>
              <span
                className="flex h-9 w-9 items-center justify-center rounded-full bg-[var(--color-surface-container-high)] text-xs"
                aria-label="Profile"
              >
                VC
              </span>
            </div>
          </header>
        )}

        <main className="relative z-10 flex min-h-0 flex-1 flex-col overflow-hidden px-6 pb-8 md:px-10">
          {activeNav === "narration" ? (
            <>
              <div className="mb-6 shrink-0">
                <p className="text-[0.65rem] font-semibold uppercase tracking-[0.2em] text-[var(--color-tertiary)]">
                  Current location
                </p>
                <h2 className="mt-1 max-w-3xl font-[family-name:var(--font-display)] text-3xl font-semibold tracking-tight md:text-4xl">
                  Phandalin Mountains
                </h2>
              </div>

              <div className="glass-ledger flex min-h-0 flex-1 flex-col overflow-hidden rounded-lg bg-[color-mix(in_srgb,var(--color-surface-container-high)_88%,transparent)] p-4 md:p-6">
                <div className="mb-3 flex shrink-0 items-center justify-end">
                  <button
                    type="button"
                    onClick={() => setResetConfirmOpen(true)}
                    className="rounded-md px-2.5 py-1.5 text-xs font-medium text-[var(--color-muted)] transition-colors hover:bg-[color-mix(in_srgb,var(--color-surface-container)_70%,transparent)] hover:text-[var(--color-on-surface)]"
                    aria-haspopup="dialog"
                  >
                    Reset
                  </button>
                </div>
                <div
                  ref={transcriptRef}
                  className="ledger-scroll min-h-0 flex-1 space-y-6 overflow-y-auto pr-1"
                >
                  {messages.length === 0 ? (
                    <div className="space-y-3">
                      <p className="text-[0.65rem] font-semibold uppercase tracking-[0.15em] text-[var(--color-tertiary)]">
                        Dungeon Master
                      </p>
                      <p className="max-w-3xl font-[family-name:var(--font-display)] text-base italic leading-relaxed text-[var(--color-muted)]">
                        You are at the edge of the wilds — open ground, weather on the air, and
                        the story waiting for you to step in. I&apos;m your Dungeon Master: I
                        will describe the world and what happens when you tell me what you try to
                        do.
                      </p>
                      <p className="text-sm text-[var(--color-muted)]">
                        Enter your player stats to begin!
                      </p>
                    </div>
                  ) : (
                    messages.map((m) =>
                      m.role === "user" ? (
                        <div key={m.id} className="flex justify-end">
                          <div className="max-w-[min(100%,36rem)] rounded-lg bg-[var(--color-primary-container)] px-4 py-3 text-[var(--color-on-primary-container)] shadow-[0_12px_32px_rgba(142,22,22,0.1)]">
                            <p className="text-[0.65rem] font-semibold uppercase tracking-[0.15em] text-[var(--color-tertiary-soft)]">
                              Aldric
                            </p>
                            <p className="mt-1 text-sm leading-relaxed">{m.text}</p>
                          </div>
                        </div>
                      ) : m.role === "tool" ? (
                        <div
                          key={m.id}
                          className="flex justify-start py-0.5"
                          role="log"
                          aria-label={
                            m.count > 1
                              ? `Tool used: ${m.toolName}${m.detail ? `, ${m.detail}` : ""}, ${m.count} times`
                              : `Tool used: ${m.toolName}${m.detail ? `, ${m.detail}` : ""}`
                          }
                        >
                          <div className="inline-flex max-w-full items-center gap-2 rounded-md border border-[color-mix(in_srgb,var(--color-outline-variant)_80%,transparent)] bg-[color-mix(in_srgb,var(--color-surface-container)_55%,transparent)] px-2.5 py-1 shadow-[inset_0_1px_0_rgba(255,255,255,0.04)]">
                            <span className="shrink-0 text-[0.6rem] font-semibold uppercase tracking-[0.14em] text-[var(--color-tertiary)]">
                              Tool
                            </span>
                            <span className="min-w-0 truncate text-[0.75rem] text-[var(--color-on-surface)]">
                              {formatToolLabel(m.toolName)}
                              {m.detail ? (
                                <span className="text-[var(--color-muted)]"> · {m.detail}</span>
                              ) : null}
                            </span>
                            {m.count > 1 ? (
                              <span
                                className="shrink-0 rounded bg-[color-mix(in_srgb,var(--color-tertiary)_18%,transparent)] px-1.5 py-0.5 text-[0.65rem] font-semibold tabular-nums text-[var(--color-tertiary)]"
                                aria-hidden
                              >
                                ×{m.count}
                              </span>
                            ) : null}
                          </div>
                        </div>
                      ) : (
                        <div key={m.id} className="space-y-2">
                          <p className="text-[0.65rem] font-semibold uppercase tracking-[0.15em] text-[var(--color-tertiary)]">
                            Dungeon Master
                          </p>
                          <LedgerAssistantMarkdown text={m.text} />
                        </div>
                      ),
                    )
                  )}
                  {streaming ? <LedgerBusyIndicator activeToolRuns={activeToolRuns} /> : null}
                </div>

                {error ? (
                  <p className="mt-3 shrink-0 text-sm text-[var(--color-primary-soft)]" role="alert">
                    {error}
                  </p>
                ) : null}

                <div className="mt-6 flex shrink-0 items-end gap-2 rounded-md">
                  <textarea
                    className="input-ledger min-h-[52px] flex-1 resize-none px-4 py-3 text-sm leading-relaxed placeholder:text-[var(--color-muted)]"
                    placeholder="Whisper your next move..."
                    rows={2}
                    value={draft}
                    onChange={(e) => setDraft(e.target.value)}
                    onKeyDown={onKeyDown}
                    disabled={streaming || !threadId}
                    aria-label="Message to the Dungeon Master"
                  />
                  <button
                    type="button"
                    onClick={() => submit()}
                    disabled={streaming || !draft.trim() || !threadId}
                    className="btn-primary-ledger flex h-12 w-12 shrink-0 items-center justify-center rounded-md disabled:cursor-not-allowed disabled:opacity-40"
                    aria-label="Send"
                  >
                    <span className="text-lg" aria-hidden>
                      →
                    </span>
                  </button>
                </div>
              </div>
            </>
          ) : (
            <div className="flex min-h-0 flex-1 flex-col pt-1">
              <LedgerCorpusBrowser hubFilter={corpusHubSearch} />
            </div>
          )}
        </main>

        {quickNotesOpen ? (
          <div className="fixed inset-0 z-40" role="presentation">
            <button
              type="button"
              className="absolute inset-0 bg-black/45 backdrop-blur-[2px]"
              aria-label="Close quick notes"
              onClick={() => setQuickNotesOpen(false)}
            />
            <div
              id="ledger-quick-notes-panel"
              role="dialog"
              aria-modal="true"
              aria-labelledby="ledger-quick-notes-title"
              className="glass-ledger absolute left-[220px] top-0 flex h-svh w-[min(20rem,calc(100vw-220px))] min-w-0 flex-col border-r border-[color-mix(in_srgb,var(--color-outline-variant)_70%,transparent)] bg-[color-mix(in_srgb,var(--color-surface-container-high)_92%,transparent)] p-5 shadow-[12px_0_48px_rgba(0,0,0,0.28)]"
            >
              <div className="mb-4 flex shrink-0 items-start justify-between gap-3">
                <h2
                  id="ledger-quick-notes-title"
                  className="font-[family-name:var(--font-display)] text-lg font-semibold text-[var(--color-on-surface)]"
                >
                  Quick Notes
                </h2>
                <button
                  type="button"
                  onClick={() => setQuickNotesOpen(false)}
                  className="rounded-md px-2 py-1 text-sm text-[var(--color-muted)] transition-colors hover:bg-[color-mix(in_srgb,var(--color-surface-container)_80%,transparent)] hover:text-[var(--color-on-surface)]"
                  aria-label="Close"
                >
                  ✕
                </button>
              </div>
              <textarea
                ref={quickNotesTextareaRef}
                className="input-ledger ledger-scroll min-h-0 flex-1 resize-none rounded-md px-3 py-3 text-sm leading-relaxed placeholder:text-[var(--color-muted)]"
                placeholder="Scratch initiative, loot, NPC names…"
                value={quickNotes}
                onChange={(e) => setQuickNotes(e.target.value)}
                aria-label="Quick notes scratch pad"
              />
              <p className="mt-3 shrink-0 text-[0.65rem] text-[var(--color-muted)]">
                Saved in this browser only.
              </p>
            </div>
          </div>
        ) : null}

        {resetConfirmOpen ? (
          <div
            className="fixed inset-0 z-50 flex items-center justify-center p-4"
            role="presentation"
          >
            <button
              type="button"
              className="absolute inset-0 bg-black/55 backdrop-blur-[2px]"
              aria-label="Dismiss"
              onClick={() => setResetConfirmOpen(false)}
            />
            <div
              role="dialog"
              aria-modal="true"
              aria-labelledby="ledger-reset-title"
              className="relative z-10 w-full max-w-md rounded-lg border border-[color-mix(in_srgb,var(--color-outline-variant)_70%,transparent)] bg-[var(--color-surface-container-high)] p-6 shadow-[0_24px_64px_rgba(0,0,0,0.35)]"
            >
              <h2
                id="ledger-reset-title"
                className="font-[family-name:var(--font-display)] text-lg font-semibold text-[var(--color-on-surface)]"
              >
                Reset conversation?
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-[var(--color-muted)]">
                Are you sure you want to reset? This clears the transcript and starts a new session
                thread. The Dungeon Master will not remember earlier messages in this tab.
              </p>
              <div className="mt-6 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setResetConfirmOpen(false)}
                  className="rounded-md px-4 py-2 text-sm font-medium text-[var(--color-muted)] transition-colors hover:bg-[color-mix(in_srgb,var(--color-surface-container)_80%,transparent)] hover:text-[var(--color-on-surface)]"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={() => {
                    reset();
                    setResetConfirmOpen(false);
                  }}
                  className="rounded-md bg-[var(--color-primary)] px-4 py-2 text-sm font-medium text-[var(--color-on-primary-container)] transition-opacity hover:opacity-90"
                >
                  Reset
                </button>
              </div>
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
}
