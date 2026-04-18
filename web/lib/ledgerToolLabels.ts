/**
 * Ledger-facing names for LangGraph tool runs — voice aligned with
 * “The Alchemist’s Ledger” (ai-docs-public/DESIGN.md): rites, archives,
 * reckoning, grimoire — not generic “Tool” product copy.
 */

export type LedgerToolTone = "active" | "complete";

const ACTIVE: Record<string, string> = {
  query_rules: "Consulting bound lore",
  calculator: "Reckoning figures",
  web_search: "Seeking word beyond the table",
  get_game_state: "Reading the living tally",
  update_game_state: "Inscribing the ledger",
  roll_dice: "Casting the bones",
  lookup_spell: "Unsealing a grimoire line",
};

const COMPLETE: Record<string, string> = {
  query_rules: "Consulted bound lore",
  calculator: "Reckoned figures",
  web_search: "Sought word beyond the table",
  get_game_state: "Read the living tally",
  update_game_state: "Inscribed the ledger",
  roll_dice: "Cast the bones",
  lookup_spell: "Unsealed a grimoire line",
};

/** Small-caps tag on tool chips (matches “Working a rite” in the busy state). */
export const LEDGER_TOOL_KIND_LABEL = "Rite";

function humanizeToolName(name: string): string {
  const s = name.replace(/_/g, " ").trim();
  if (!s) return name;
  return s
    .split(/\s+/)
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase())
    .join(" ");
}

export function ledgerToolLineLabel(name: string, tone: LedgerToolTone): string {
  const table = tone === "active" ? ACTIVE : COMPLETE;
  if (table[name]) return table[name];
  return tone === "active"
    ? `Channeling ${humanizeToolName(name)}`
    : `Recorded ${humanizeToolName(name)}`;
}

export function ledgerToolAriaLabel(name: string, count: number): string {
  const line = ledgerToolLineLabel(name, "complete");
  if (count > 1) return `Ledger rite: ${line}, ${count} times`;
  return `Ledger rite: ${line}`;
}
