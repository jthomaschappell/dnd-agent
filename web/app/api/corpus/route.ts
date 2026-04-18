import fs from "fs";
import { NextResponse } from "next/server";

import {
  assertCorpusDirExists,
  getCorpusRoot,
  parseRelativeCorpusPath,
  resolveUnderCorpusRoot,
} from "@/lib/corpusRoot";
import type { CorpusListFile, CorpusListResponse } from "@/lib/corpusTypes";

export const dynamic = "force-dynamic";

function toPosixPath(relativeSegments: string[], name: string): string {
  return [...relativeSegments, name].join("/");
}

export async function GET(req: Request) {
  let corpusRoot: string;
  try {
    corpusRoot = getCorpusRoot();
  } catch {
    return NextResponse.json({ error: "Corpus root misconfigured" }, { status: 500 });
  }

  const url = new URL(req.url);
  const dirParam = url.searchParams.get("dir") ?? "";

  let segments: string[];
  try {
    segments = parseRelativeCorpusPath(dirParam);
  } catch {
    return NextResponse.json({ error: "Invalid dir" }, { status: 400 });
  }

  let absDir: string;
  try {
    absDir = resolveUnderCorpusRoot(corpusRoot, segments);
  } catch {
    return NextResponse.json({ error: "Invalid dir" }, { status: 400 });
  }

  try {
    assertCorpusDirExists(absDir);
  } catch {
    return NextResponse.json({ error: "Not found" }, { status: 404 });
  }

  const entries = fs.readdirSync(absDir, { withFileTypes: true });
  const dirs: string[] = [];
  const files: CorpusListFile[] = [];

  for (const ent of entries) {
    if (ent.name.startsWith(".")) continue;
    if (ent.isDirectory()) {
      dirs.push(ent.name);
    } else if (ent.isFile() && ent.name.toLowerCase().endsWith(".md")) {
      files.push({
        name: ent.name,
        path: toPosixPath(segments, ent.name),
      });
    }
  }

  dirs.sort((a, b) => a.localeCompare(b));
  files.sort((a, b) => a.name.localeCompare(b.name));

  const body: CorpusListResponse = { dirs, files };
  return NextResponse.json(body);
}
