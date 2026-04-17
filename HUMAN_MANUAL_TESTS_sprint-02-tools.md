# Human manual tests — Sprint 2 (calculator + Tavily tools)

Run these after setup in [HUMAN_SETUP_sprint-02-tools.md](HUMAN_SETUP_sprint-02-tools.md). The AI expects them to pass if the Sprint 2 implementation is intact.

## 1. Unit tests (no network)

From the repo root, with the venv activated:

```bash
pip install -e ".[dev]"
pytest tests/test_calculator_tool.py tests/test_web_search_tool.py -q
```

**Expect:** all tests passed (no hangs; Tavily is mocked).

Optional full suite:

```bash
pytest tests/ -q
```

**Expect:** all non-skipped tests passed (integration tests may skip without API keys/index).

## 2. Calculator (LangChain tool)

```bash
python -c "from dnd_agent_tools.calc_tool import calculator; print(calculator.invoke({'expression': '(2 + 3) * 4'}))"
```

**Expect:** printed JSON includes `"result": 20` (numeric `20` in JSON).

```bash
python -c "from dnd_agent_tools.calc_tool import calculator; print(calculator.invoke({'expression': '10 / 2'}))"
```

**Expect:** `"result": 5` (or equivalent numeric five).

```bash
python -c "from langchain_core.tools import ToolException; from dnd_agent_tools.calc_tool import calculator
try:
    calculator.invoke({'expression': '__import__(\"os\")'})
except ToolException as e:
    print('ok:', e)"
```

**Expect:** `ToolException` (message indicates invalid expression or similar); no silent numeric answer.

## 3. LangChain-free smoke (no Tavily unless enabled)

```bash
python -m dnd_agent_tools.smoke
```

**Expect:** calculator line shows `{"result": 20}`; web search line says it was skipped unless `RUN_TAVILY_LIVE=1`.

## 4. Example script

```bash
python scripts/tools_example.py
```

**Expect:** calculator JSON printed; message that live web search is skipped unless `RUN_TAVILY_LIVE=1`.

## 5. Live Tavily (optional; requires `TAVILY_API_KEY` and network)

In `.env`:

- Set **`TAVILY_API_KEY`** to a valid key.
- Set **`RUN_TAVILY_LIVE=1`**.

Then:

```bash
python -m dnd_agent_tools.smoke
```

**Expect:** for the default query path, each printed result row has a non-empty **title** and **url**; snippet text should be present when Tavily returns content.

Alternatively:

```bash
python scripts/tools_example.py
```

**Expect:** parsed `web_search` output includes `query` and `results`; first results have `title`, `url`, and `snippet` fields (snippet may be short but should exist when the API returns snippets).

## 6. Invalid Tavily key (error path)

Temporarily set **`TAVILY_API_KEY`** in `.env` to an invalid placeholder (e.g. `tvly-invalid-test`), keep **`RUN_TAVILY_LIVE=1`**, run:

```bash
python -m dnd_agent_tools.smoke
```

**Expect:** a **clear error** (no empty success JSON); message should indicate an invalid or rejected API key, not a stack trace dumped to the model-facing channel beyond what the tool surfaces as `ToolException`.

Restore your real key afterward.
