import fs from "fs";
import { NextResponse } from "next/server";

import {
  getCorpusRoot,
  parseRelativeCorpusPath,
  resolveUnderCorpusRoot,
} from "@/lib/corpusRoot";
import type { CorpusFileResponse } from "@/lib/corpusTypes";

export const dynamic = "force-dynamic";

export async function GET(req: Request) {
  let corpusRoot: string;
  try {
    corpusRoot = getCorpusRoot();
  } catch {
    return NextResponse.json({ error: "Corpus root misconfigured" }, { status: 500 });
  }

  const url = new URL(req.url);
  const pathParam = url.searchParams.get("path") ?? "";

  let segments: string[];
  try {
    segments = parseRelativeCorpusPath(pathParam);
  } catch {
    return NextResponse.json({ error: "Invalid path" }, { status: 400 });
  }

  const base = segments[segments.length - 1] ?? "";
  if (!base.toLowerCase().endsWith(".md")) {
    return NextResponse.json({ error: "Only .md files are allowed" }, { status: 400 });
  }

  let absFile: string;
  try {
    absFile = resolveUnderCorpusRoot(corpusRoot, segments);
  } catch {
    return NextResponse.json({ error: "Invalid path" }, { status: 400 });
  }

  if (!fs.existsSync(absFile) || !fs.statSync(absFile).isFile()) {
    return NextResponse.json({ error: "Not found" }, { status: 404 });
  }

  const posixPath = segments.join("/");
  const content = fs.readFileSync(absFile, "utf8");
  const body: CorpusFileResponse = { path: posixPath, content };
  return NextResponse.json(body);
}
