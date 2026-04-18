/** Short human-readable summary of a tool call for the Ledger transcript. */

const MAX_SNIP = 72;

function snip(s: string, max = MAX_SNIP): string {
  const t = s.trim();
  if (!t) return "";
  return t.length <= max ? t : `${t.slice(0, max - 1)}…`;
}

export function formatToolInvocationDetail(
  toolName: string,
  args?: Record<string, unknown>,
): string {
  if (!args || Object.keys(args).length === 0) return "";

  switch (toolName) {
    case "calculator": {
      const ex = args.expression;
      return typeof ex === "string" ? snip(ex) : "";
    }
    case "roll_dice": {
      const count = args.count;
      const sides = args.sides;
      if (typeof count === "number" && typeof sides === "number") {
        return `${count}d${sides}`;
      }
      return "";
    }
    case "lookup_spell": {
      const n = args.name;
      return typeof n === "string" ? snip(n) : "";
    }
    case "query_rules": {
      const q = args.question;
      return typeof q === "string" ? snip(q) : "";
    }
    case "web_search": {
      const q = args.query;
      return typeof q === "string" ? snip(q) : "";
    }
    case "get_game_state":
      return "";
    case "update_game_state": {
      const path = args.path;
      const value = args.value;
      const p = typeof path === "string" ? path.trim() : "";
      const v =
        typeof value === "string"
          ? snip(value.replace(/\s+/g, " "), 48)
          : value != null
            ? snip(String(value), 48)
            : "";
      if (p && v) return `${p} ← ${v}`;
      if (p) return p;
      return v;
    }
    default:
      return "";
  }
}
