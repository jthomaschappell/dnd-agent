# Human setup: Corpus browser (Next.js)

The corpus browser is part of the Ledger UI in [`web/`](web/). It lists and reads markdown files from the repository [`corpus/`](corpus/) directory through Next.js route handlers.

## Prerequisites

- Node.js 20+ and npm (same as the Ledger UI).
- A checkout of this repo that includes the `corpus/` tree (not gitignored).

## Install

From the repo root:

```bash
cd web && npm install
```

## Corpus path (`CORPUS_ROOT`)

By default the API resolves the corpus directory as **`../corpus`** relative to the Next.js process working directory (normally `web/` when you run `npm run dev` from `web/`).

If your layout differs (monorepo sub-app, Docker, or a deploy where `corpus/` is not adjacent to `web/`), set an absolute path:

```bash
export CORPUS_ROOT=/absolute/path/to/dnd-agent/corpus
```

Then start the dev server from the same shell, or add `CORPUS_ROOT` to `web/.env.local` (Next.js loads env files for the server).

## Run

```bash
cd web && npm run dev
```

Open [http://localhost:3000](http://localhost:3000), choose **Corpus** in the sidebar or header. You do **not** need `dm-web` running to browse the corpus (only for Narration chat).

## Optional checks (CLI)

With the dev server running:

```bash
curl -s "http://localhost:3000/api/corpus" | head -c 400
curl -s "http://localhost:3000/api/corpus/file?path=srd/Changelog.md" | head -c 400
```

**Expect:** JSON with `dirs` / `files` for the list route, and `path` / `content` for the file route.
