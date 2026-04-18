"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

import { LedgerAssistantMarkdown } from "@/components/LedgerAssistantMarkdown";

import type { CorpusListResponse } from "@/lib/corpusTypes";

const LAST_VIEWED_KEY = "ledgerCorpusLastViewed";

function dirnamePosix(p: string): string {
  if (!p) return "";
  const t = p.replace(/\/+$/, "");
  const i = t.lastIndexOf("/");
  return i === -1 ? "" : t.slice(0, i);
}

function basenamePosix(p: string): string {
  const t = p.replace(/\/+$/, "");
  const i = t.lastIndexOf("/");
  return i === -1 ? t : t.slice(i + 1);
}

function titleFromPath(path: string): string {
  const base = basenamePosix(path);
  return base.replace(/\.md$/i, "").replace(/_/g, " ");
}

function excerptFromMarkdown(raw: string): string {
  const lines = raw.split(/\r?\n/).filter((l) => {
    const t = l.trim();
    if (!t) return false;
    if (t.startsWith("#")) return false;
    if (t.startsWith("```")) return false;
    return true;
  });
  const joined = lines.slice(0, 4).join(" ").replace(/\s+/g, " ").trim();
  return joined.length > 240 ? `${joined.slice(0, 237)}…` : joined || "—";
}

function readLastViewed(): string[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.sessionStorage.getItem(LAST_VIEWED_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as unknown;
    return Array.isArray(parsed) ? parsed.filter((x): x is string => typeof x === "string") : [];
  } catch {
    return [];
  }
}

function writeLastViewed(paths: string[]) {
  try {
    window.sessionStorage.setItem(LAST_VIEWED_KEY, JSON.stringify(paths));
  } catch {
    /* ignore */
  }
}

function pushLastViewed(path: string) {
  const prev = readLastViewed();
  const next = [path, ...prev.filter((p) => p !== path)].slice(0, 5);
  writeLastViewed(next);
  return next;
}

type Props = {
  /** Filters folder and file names in the current directory (case-insensitive). */
  hubFilter: string;
};

export function LedgerCorpusBrowser({ hubFilter }: Props) {
  const [currentDir, setCurrentDir] = useState("");
  const [selectedPath, setSelectedPath] = useState<string | null>(null);
  const [list, setList] = useState<CorpusListResponse | null>(null);
  const [content, setContent] = useState("");
  const [listLoading, setListLoading] = useState(true);
  const [fileLoading, setFileLoading] = useState(false);
  const [listError, setListError] = useState<string | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [lastViewed, setLastViewed] = useState<string[]>([]);

  const filterLower = hubFilter.trim().toLowerCase();

  const filteredDirs = useMemo(() => {
    if (!list) return [];
    if (!filterLower) return list.dirs;
    return list.dirs.filter((d) => d.toLowerCase().includes(filterLower));
  }, [list, filterLower]);

  const filteredFiles = useMemo(() => {
    if (!list) return [];
    if (!filterLower) return list.files;
    return list.files.filter((f) => f.name.toLowerCase().includes(filterLower));
  }, [list, filterLower]);

  const loadList = useCallback(async () => {
    setListLoading(true);
    setListError(null);
    try {
      const q = currentDir ? `?dir=${encodeURIComponent(currentDir)}` : "";
      const res = await fetch(`/api/corpus${q}`);
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(typeof err?.error === "string" ? err.error : res.statusText);
      }
      const data = (await res.json()) as CorpusListResponse;
      setList(data);
    } catch (e) {
      setList(null);
      setListError(e instanceof Error ? e.message : "Failed to load directory");
    } finally {
      setListLoading(false);
    }
  }, [currentDir]);

  useEffect(() => {
    void loadList();
  }, [loadList]);

  const loadFile = useCallback(async (path: string) => {
    setFileLoading(true);
    setFileError(null);
    try {
      const res = await fetch(`/api/corpus/file?path=${encodeURIComponent(path)}`);
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(typeof err?.error === "string" ? err.error : res.statusText);
      }
      const data = (await res.json()) as { path: string; content: string };
      setContent(data.content);
      setSelectedPath(data.path);
      const lv = pushLastViewed(data.path);
      setLastViewed(lv);
    } catch (e) {
      setContent("");
      setFileError(e instanceof Error ? e.message : "Failed to load file");
    } finally {
      setFileLoading(false);
    }
  }, []);

  useEffect(() => {
    setLastViewed(readLastViewed());
  }, []);

  const onOpenFile = (path: string) => {
    void loadFile(path);
  };

  const onEnterDir = (name: string) => {
    const next = currentDir ? `${currentDir}/${name}` : name;
    setCurrentDir(next);
    setSelectedPath(null);
    setContent("");
    setFileError(null);
  };

  const onGoUp = () => {
    setCurrentDir(dirnamePosix(currentDir));
    setSelectedPath(null);
    setContent("");
    setFileError(null);
  };

  const breadcrumbParts = useMemo(() => {
    const parts: string[] = ["CORPUS"];
    if (currentDir) {
      parts.push(...currentDir.split("/").filter(Boolean));
    }
    if (selectedPath) {
      parts.push(basenamePosix(selectedPath));
    }
    return parts;
  }, [currentDir, selectedPath]);

  const rowBase =
    "w-full rounded-md px-3 py-2.5 text-left text-sm transition-colors text-[var(--color-on-surface)]";
  const rowInactive = "hover:bg-[color-mix(in_srgb,var(--color-surface-container)_65%,transparent)]";
  const rowActive =
    "bg-[color-mix(in_srgb,var(--color-primary-container)_55%,transparent)] text-[var(--color-primary-soft)] shadow-[inset_0_0_0_1px_color-mix(in_srgb,var(--color-primary)_28%,transparent)]";

  return (
    <div className="flex min-h-0 flex-1 flex-col gap-3 lg:flex-row lg:gap-4">
      {/* Navigation hub */}
      <div className="flex min-h-[12rem] w-full shrink-0 flex-col rounded-lg bg-[var(--color-surface-container-low)] p-3 md:min-h-0 lg:w-[min(100%,260px)] lg:max-w-[280px]">
        <div className="mb-2 flex items-center justify-between gap-2">
          <p className="text-[0.65rem] font-semibold uppercase tracking-[0.18em] text-[var(--color-tertiary)]">
            Browse
          </p>
          <button
            type="button"
            onClick={() => void loadList()}
            className="rounded-md px-2 py-1 text-xs font-medium text-[var(--color-muted)] transition-colors hover:bg-[color-mix(in_srgb,var(--color-surface-container)_70%,transparent)] hover:text-[var(--color-on-surface)]"
          >
            Refresh
          </button>
        </div>
        {currentDir ? (
          <button
            type="button"
            onClick={onGoUp}
            className={`${rowBase} ${rowInactive} mb-1 text-[var(--color-muted)]`}
          >
            ↑ {dirnamePosix(currentDir) ? basenamePosix(dirnamePosix(currentDir)) || "…" : "Corpus root"}
          </button>
        ) : null}

        <div className="ledger-scroll min-h-0 flex-1 space-y-1 overflow-y-auto pr-0.5">
          {listLoading ? (
            <p className="px-3 py-2 text-sm text-[var(--color-muted)]">Loading…</p>
          ) : listError ? (
            <p className="px-3 py-2 text-sm text-[var(--color-primary-soft)]" role="alert">
              {listError}
            </p>
          ) : (
            <>
              {filteredDirs.map((d) => (
                <button key={d} type="button" onClick={() => onEnterDir(d)} className={`${rowBase} ${rowInactive}`}>
                  <span className="font-medium">{d}</span>
                  <span className="ml-1 text-[var(--color-muted)]">/</span>
                </button>
              ))}
              {filteredFiles.map((f) => {
                const active = selectedPath === f.path;
                return (
                  <button
                    key={f.path}
                    type="button"
                    onClick={() => onOpenFile(f.path)}
                    className={`${rowBase} ${active ? rowActive : rowInactive}`}
                    aria-current={active ? "true" : undefined}
                  >
                    <span className="font-medium">{f.name.replace(/\.md$/i, "")}</span>
                  </button>
                );
              })}
              {!filteredDirs.length && !filteredFiles.length ? (
                <p className="px-3 py-2 text-sm text-[var(--color-muted)]">No matching entries.</p>
              ) : null}
            </>
          )}
        </div>

        {lastViewed.length > 0 ? (
          <div className="mt-3 shrink-0 rounded-md bg-[color-mix(in_srgb,var(--color-surface-container)_40%,transparent)] px-1 py-2">
            <p className="mb-2 px-1 text-[0.65rem] font-semibold uppercase tracking-[0.14em] text-[var(--color-muted)]">
              Last viewed
            </p>
            <div className="space-y-1">
              {lastViewed.map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => void loadFile(p)}
                  className={`${rowBase} ${rowInactive} truncate text-xs text-[var(--color-muted)] hover:text-[var(--color-on-surface)]`}
                  title={p}
                >
                  {titleFromPath(p)}
                </button>
              ))}
            </div>
          </div>
        ) : null}
      </div>

      {/* Reader + mobile quick ref */}
      <div className="flex min-h-0 min-w-0 flex-1 flex-col gap-3">
        <details className="rounded-lg bg-[var(--color-surface-container-low)] px-3 py-2 lg:hidden">
          <summary className="cursor-pointer text-xs font-medium text-[var(--color-muted)]">
            Quick reference
          </summary>
          <div className="mt-2 space-y-2 text-xs leading-relaxed text-[var(--color-muted)]">
            <TipPanel excerpt={selectedPath && content ? excerptFromMarkdown(content) : null} path={selectedPath} />
          </div>
        </details>

        <div className="glass-ledger flex min-h-0 flex-1 flex-col overflow-hidden rounded-lg bg-[color-mix(in_srgb,var(--color-surface-container-high)_88%,transparent)] p-4 md:p-6">
          <nav
            className="mb-3 shrink-0 text-[0.6rem] font-semibold uppercase tracking-[0.16em] text-[var(--color-tertiary)]"
            aria-label="Breadcrumb"
          >
            {breadcrumbParts.map((part, i) => (
              <span key={`${part}-${i}`}>
                {i > 0 ? <span className="mx-1.5 text-[var(--color-muted)]">/</span> : null}
                <span className={i === breadcrumbParts.length - 1 ? "text-[var(--color-primary-soft)]" : ""}>
                  {part}
                </span>
              </span>
            ))}
          </nav>

          {selectedPath ? (
            <h2 className="mb-4 shrink-0 font-[family-name:var(--font-display)] text-2xl font-semibold tracking-tight text-[var(--color-on-surface)] md:text-3xl">
              {titleFromPath(selectedPath)}
            </h2>
          ) : (
            <h2 className="mb-4 shrink-0 font-[family-name:var(--font-display)] text-xl font-semibold text-[var(--color-muted)]">
              Select a document
            </h2>
          )}

          <div className="ledger-scroll min-h-0 flex-1 overflow-y-auto pr-1">
            {fileLoading ? (
              <p className="text-sm text-[var(--color-muted)]">Opening…</p>
            ) : fileError ? (
              <p className="text-sm text-[var(--color-primary-soft)]" role="alert">
                {fileError}
              </p>
            ) : selectedPath && content ? (
              <LedgerAssistantMarkdown text={content} variant="corpus" />
            ) : (
              <p className="max-w-prose text-sm leading-relaxed text-[var(--color-muted)]">
                Choose a markdown file from the library. Folders group SRD material by topic.
              </p>
            )}
          </div>
        </div>
      </div>

      {/* Quick reference rail (large screens) */}
      <aside className="hidden w-[220px] shrink-0 flex-col gap-3 lg:flex">
        <div className="rounded-lg bg-[var(--color-surface-container-low)] p-4">
          <p className="text-[0.65rem] font-semibold uppercase tracking-[0.16em] text-[var(--color-tertiary)]">
            Quick reference
          </p>
          <TipPanel excerpt={selectedPath && content ? excerptFromMarkdown(content) : null} path={selectedPath} />
        </div>
      </aside>
    </div>
  );
}

function TipPanel({ excerpt, path }: { excerpt: string | null; path: string | null }) {
  return (
    <div className="mt-3 space-y-3">
      <div
        className="rounded-md bg-[color-mix(in_srgb,var(--color-primary-container)_45%,transparent)] px-3 py-2.5 text-xs leading-relaxed text-[var(--color-primary-soft)] shadow-[0_8px_24px_rgba(142,22,22,0.08)]"
        role="note"
      >
        <p className="font-semibold text-[var(--color-on-primary-container)]">Alchemist&apos;s tip</p>
        <p className="mt-1 text-[color-mix(in_srgb,var(--color-primary-soft)_92%,var(--color-on-surface))]">
          Use the hub to drill into <span className="text-[var(--color-tertiary-soft)]">srd</span>, then pick a
          topic. Search filters the current folder only.
        </p>
      </div>
      {path && excerpt ? (
        <div className="rounded-md bg-[color-mix(in_srgb,var(--color-surface-container)_55%,transparent)] px-3 py-2 text-xs leading-relaxed text-[var(--color-muted)]">
          <p className="text-[0.6rem] font-semibold uppercase tracking-[0.12em] text-[var(--color-tertiary)]">
            From this page
          </p>
          <p className="mt-1">{excerpt}</p>
        </div>
      ) : null}
    </div>
  );
}
