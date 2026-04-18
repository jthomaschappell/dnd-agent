# Manual tests: Corpus browser

Complete [HUMAN_SETUP_corpus-browser.md](HUMAN_SETUP_corpus-browser.md) first. Run `npm run dev` in `web/`.

## 1. Navigation and header (Corpus mode)

- Open [http://localhost:3000](http://localhost:3000) and select **Corpus** in the sidebar.
- **Expect:** Main area shows a **Browse** column, a glass **reader** panel, and on wide viewports (`lg`+) a **Quick reference** rail. Header shows **Library** (on `md`+), a **Search the library…** field, **Narration | Corpus** links, and the existing chrome icons.
- Select **Narration** again.
- **Expect:** **Current location** / **Phandalin Mountains** and the chat composer return; corpus search field is not shown.

## 2. Browse and open files

- On **Corpus**, open the **`srd`** folder, then **Monsters** (or any folder that lists `.md` files).
- Click a markdown file (for example **Goblin**).
- **Expect:** Breadcrumb updates; reader shows a title derived from the filename; markdown body renders (headings, lists, tables when present).

## 3. Search filter (current folder only)

- Stay in a folder with several files. Type part of a filename into **Search the library…**.
- **Expect:** Folder and file rows filter case-insensitively; clearing the search shows the full list again.

## 4. Last viewed

- Open two different `.md` files in sequence.
- **Expect:** **Last viewed** appears at the bottom of the Browse column with recent titles; clicking an entry reloads that document.

## 5. Quick reference and small screens

- With a document open, confirm the right rail shows **Alchemist’s tip** and a short **From this page** excerpt on `lg`+.
- Resize below `lg`.
- **Expect:** Quick reference moves into a collapsible **Quick reference** `<details>` block above the reader.

## 6. API safety (optional)

```bash
curl -s -o /dev/null -w "%{http_code}" "http://localhost:3000/api/corpus/file?path=../package.json"
```

- **Expect:** HTTP **400** (rejected path).

## 7. Refresh

- Click **Refresh** in the Browse column header.
- **Expect:** Directory listing reloads without a full page refresh.
