"use client";

import type { ActiveToolRun } from "@/hooks/useLedgerChat";

function formatToolLabel(name: string): string {
  const s = name.replace(/_/g, " ").trim();
  if (!s) return name;
  return s.charAt(0).toUpperCase() + s.slice(1);
}

type Props = {
  activeToolRuns: ActiveToolRun[];
};

export function LedgerBusyIndicator({ activeToolRuns }: Props) {
  const toolLine =
    activeToolRuns.length > 0
      ? activeToolRuns
          .map((r) => {
            const label = formatToolLabel(r.name);
            return r.detail ? `${label} (${r.detail})` : label;
          })
          .join(" · ")
      : null;

  return (
    <div
      className="flex items-start gap-3 rounded-md py-2"
      role="status"
      aria-live="polite"
      aria-busy="true"
    >
      <div className="relative mt-0.5 h-9 w-9 shrink-0" aria-hidden>
        <div className="absolute inset-0 rounded-full border-2 border-[color-mix(in_srgb,var(--color-tertiary)_28%,transparent)]" />
        <div className="ledger-spin absolute inset-0 rounded-full border-2 border-transparent border-t-[var(--color-tertiary)] border-r-[var(--color-primary-soft)] shadow-[0_0_12px_rgba(204,167,48,0.2)]" />
        <div className="absolute inset-[5px] rounded-full bg-[color-mix(in_srgb,var(--color-surface-container-high)_70%,transparent)] ring-1 ring-[var(--color-outline-variant)]" />
      </div>
      <div className="min-w-0 pt-0.5">
        <p className="text-[0.65rem] font-semibold uppercase tracking-[0.15em] text-[var(--color-tertiary)]">
          {toolLine ? "Working a rite" : "The quill moves"}
        </p>
        <p className="mt-1 font-[family-name:var(--font-display)] text-sm italic text-[var(--color-muted)]">
          {toolLine ? (
            <>
              <span className="text-[var(--color-on-surface)]">{toolLine}</span>
              <span> — the ledger waits on unseen workings.</span>
            </>
          ) : (
            "The Dungeon Master gathers the next passage…"
          )}
        </p>
      </div>
    </div>
  );
}
