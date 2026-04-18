# Human manual tests — Sprint 3 (LangChain DM agent)

Run after [HUMAN_SETUP_sprint-03-langchain-agent.md](HUMAN_SETUP_sprint-03-langchain-agent.md). Activate the venv and ensure `.env` is loaded (the CLI calls `load_dotenv` on the repo root `.env`).

## Unit tests (no live LLM)

```bash
pytest tests/test_agent_scenarios.py tests/test_agent_prompt_sync.py tests/test_query_rules_tool.py -q
```

**Expect:** all passed.

Optional full suite (integration tests may skip without keys/index):

```bash
pytest tests/ -q
```

## Failure modes (Sprint 3 §5)

When a tool fails, the DM should describe the limit **in character** (sage cannot reach the tomes, etc.). **Do not** show raw tracebacks to the player. Operators should inspect **stderr / logs** for full exception detail.

## Manual checks (Sprint 3 §10)

Use the installed console script (after `pip install -e ".[dev]"`):

```bash
dm-chat --thread-id manual-qa-1
```

Or one-shot:

```bash
dm-chat --thread-id manual-qa-1 --message "Your question here"
```

**Tool traces:** Each completed turn logs JSON lines on **stderr** like `{"event": "agent.tool", "tool": "query_rules"}` for every tool that ran. Confirm the tool name matches the scenario.

### 1. Rules question (SRD / index)

Ask: **“What is the Blinded condition?”**

**Expect:** stderr shows `query_rules` at least once; the printed answer describes blinded mechanics in natural language (grounded in your indexed corpus when the index is built).

### 2. Arithmetic

Ask: **“What is 17 + 5 + 3?”**

**Expect:** stderr shows `calculator`; the answer states **25** (or “twenty-five”) consistently with the tool result.

### 3. Off-corpus / Sage Advice style

Ask something unlikely to live only in your SRD-only corpus, e.g. a **niche designer ruling or errata** phrasing so the model reaches for the web.

**Expect:** stderr shows `web_search` after or instead of a thin `query_rules` pass; the reply includes an **“According to …”** style citation (site name and/or URL) drawn from Tavily results.

### 4. Two-turn continuity

In the same `--thread-id` session:

1. Establish a ruling (e.g. movement through difficult terrain).
2. Ask: **“Does that still apply?”**

**Expect:** The second answer respects the first turn without contradicting it without reason.

## Brief QA — new feature sanity

- Run `dm-chat --message "Say hello in one sentence as the DM."` and confirm you get one short in-character reply (uses your configured model and spend).
- Run with `--verbose` once and confirm extra debug appears on stderr.
