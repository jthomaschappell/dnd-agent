# D&D Dungeon Master Agent

A **D&D 5e** conversational DM: narration stays in the model, while dice, math, rules lookup, and session state go through **LangChain tools** so rolls and numbers are verifiable instead of invented. Rules are grounded with **RAG** over the SRD (and related corpus); **Tavily** fills gaps for edge cases and external rulings. The **Ledger** UI follows the *Alchemist’s Ledger* design system (dark editorial fantasy, obsidian and gold).

Public planning and onboarding docs live in [`ai-docs-public/`](ai-docs-public/).

## What’s in the box

- **Game state** — Player and enemy stats, combat flags, initiative, story log (read/update via tools).
- **Dice & calculator** — All resolution math goes through tools for an audit trail.
- **RAG** — Chroma-backed retrieval over ingested rules/corpus.
- **Web search** — Optional live lookup when RAG is not enough (`TAVILY_API_KEY`).
- **Interfaces** — `dm-chat` (terminal), `dm-web` (local API for the Ledger), and a **Next.js** app under `web/`.

## Repository layout

| Path | Purpose |
|------|---------|
| `src/dnd_agent_agent/` | Agent, CLI, HTTP API, game state |
| `src/dnd_agent_rag/` | Ingestion, Chroma paths, `retrieve()` |
| `src/dnd_agent_tools/` | Calculator, dice, Tavily, spell lookup, etc. |
| `corpus/` | SRD and other documents for indexing |
| `web/` | Ledger UI (Next.js) |
| `ai-docs-public/` | PRD, design system, demo script, sprint docs, human setup & QA checklists |
| `tests/` | Pytest suite |

## Quick start

**Requirements:** Python **3.11+**, Node.js for the web app (see `web/package.json`).

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

cp .env.example .env
# Fill in API keys — see ai-docs-public/implementation-roadmap-docs/sprint-01/HUMAN_SETUP.md
```

**Terminal DM:**

```bash
dm-chat
```

**Ledger API** (FastAPI + uvicorn; default `http://127.0.0.1:8765`):

```bash
dm-web
```

If you installed only `pip install -e .` without extras, add **`pip install -e ".[web]"`** (or `.[dev]`, which already pulls in the API stack).

**Ledger web app:**

```bash
cd web && npm install && npm run dev
```

Open the URL Next prints (typically `http://localhost:3000`). For full UI flows, follow the setup notes in [`ai-docs-public/implementation-roadmap-docs/sprint-05-ui/HUMAN_SETUP_ledger-ui.md`](ai-docs-public/implementation-roadmap-docs/sprint-05-ui/HUMAN_SETUP_ledger-ui.md).

**Tests:**

```bash
pytest
```

Integration-style tests may need embedding/API keys; see markers in `pyproject.toml` and sprint docs.

## Documentation (start here)

| Doc | Contents |
|-----|----------|
| [`ai-docs-public/context.md`](ai-docs-public/context.md) | Index of the public doc set |
| [`ai-docs-public/prd.md`](ai-docs-public/prd.md) | Product requirements and non-negotiables |
| [`ai-docs-public/DESIGN.md`](ai-docs-public/DESIGN.md) | *Alchemist’s Ledger* UI design system |
| [`ai-docs-public/demo.md`](ai-docs-public/demo.md) | ~8–10 minute live demo script with example tool traces |
| [`ai-docs-public/implementation-roadmap-docs/sprint-01/HUMAN_SETUP.md`](ai-docs-public/implementation-roadmap-docs/sprint-01/HUMAN_SETUP.md) | Secrets, embeddings, indexing, environment precedence |

Sprint-specific **HUMAN_SETUP** and **HUMAN_MANUAL_TESTS** files under `ai-docs-public/implementation-roadmap-docs/` cover tools, agent, combat/state, Ledger UI, and corpus browser.

## License / naming

The Python package metadata name is `dnd-agent-rag` (see `pyproject.toml`); this repository is the full DM agent, RAG stack, and web Ledger.
