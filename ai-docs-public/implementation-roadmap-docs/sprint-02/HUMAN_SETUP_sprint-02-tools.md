# Human setup — Sprint 2 (calculator + Tavily tools)

Automation cannot sign in to third-party dashboards or create your local `.env`. Complete these steps once per machine (or configure CI secrets for automated jobs that call Tavily).

## 1. Python environment

If you have not already:

```bash
cd /path/to/dnd-agent
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## 2. Tavily API key (required for live `web_search`)

1. Create or sign in to a [Tavily](https://tavily.com/) account (or use your team’s Tavily workspace, if applicable).
2. In the Tavily dashboard, create an API key.
3. In the repository root, copy the example env file if you do not have `.env` yet:
  ```bash
   cp .env.example .env
  ```
4. Edit `**.env**` (never commit this file) and set:

  | Variable             | Role                                                                        |
  | -------------------- | --------------------------------------------------------------------------- |
  | `**TAVILY_API_KEY**` | **Required for real web search.** Tavily bearer key used by `TavilyClient`. |

5. Optional — to run **live** Tavily smoke paths (not required for unit tests; CI uses mocks):

  | Variable              | Role                                                                                                                                                           |
  | --------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
  | `**RUN_TAVILY_LIVE`** | Set to `**1**` to enable live queries in `python -m dnd_agent_tools.smoke` and `scripts/tools_example.py`. Omit or set to anything else to skip network calls. |


## 3. What you do not need for Sprint 2 tools alone

- **No** Chroma index or RAG corpus build is required to develop or test the calculator and Tavily tools.
- **No** OpenRouter/OpenAI embedding keys are required **only** for exercising `calculator` and mocked `web_search` tests.

If you run optional live Tavily checks, only `**TAVILY_API_KEY`** (and optionally `**RUN_TAVILY_LIVE=1**`) matter for those commands.

## 4. CI / shared environments

Store `**TAVILY_API_KEY**` in your CI secret store only if you add jobs that call Tavily over the network. The default unit suite does **not** call Tavily and does not need this variable.