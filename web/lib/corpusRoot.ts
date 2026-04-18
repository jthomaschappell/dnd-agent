import fs from "fs";
import path from "path";

export function getCorpusRoot(): string {
  const raw = process.env.CORPUS_ROOT?.trim();
  if (raw) return path.resolve(raw);
  return path.resolve(process.cwd(), "..", "corpus");
}

/** Split a posix-style relative path into safe segments (no . or ..). */
export function parseRelativeCorpusPath(rel: string | null | undefined): string[] {
  if (rel == null || !String(rel).trim()) return [];
  const normalized = String(rel).replace(/\\/g, "/").replace(/^\/+|\/+$/g, "");
  if (!normalized) return [];
  const segments = normalized.split("/").filter(Boolean);
  if (segments.some((s) => s === "." || s === "..")) {
    throw new Error("Invalid path");
  }
  return segments;
}

export function resolveUnderCorpusRoot(corpusRoot: string, segments: string[]): string {
  const root = path.resolve(corpusRoot);
  const resolved = path.resolve(root, ...segments);
  const prefix = root.endsWith(path.sep) ? root : root + path.sep;
  if (resolved !== root && !resolved.startsWith(prefix)) {
    throw new Error("Path escapes corpus root");
  }
  return resolved;
}

export function assertCorpusDirExists(absDir: string): void {
  if (!fs.existsSync(absDir) || !fs.statSync(absDir).isDirectory()) {
    throw new Error("Not found");
  }
}
