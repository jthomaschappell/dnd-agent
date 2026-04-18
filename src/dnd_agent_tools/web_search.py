"""Tavily-backed web search tool with stable JSON results."""

from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass
from typing import Any, Sequence

import tavily.errors as tavily_errors
from langchain_core.tools import ToolException, tool
from tavily import TavilyClient

logger = logging.getLogger(__name__)

SearchDepth = str


@dataclass(frozen=True)
class WebSearchConfig:
    max_results: int = 5
    timeout: float = 30.0
    search_depth: SearchDepth = "basic"
    include_domains: Sequence[str] | None = None
    exclude_domains: Sequence[str] | None = None
    max_retries: int = 2
    retry_backoff_sec: float = 0.5


def normalize_results(response: dict[str, Any]) -> list[dict[str, str]]:
    """Map Tavily ``results[]`` to ``title``, ``url``, ``snippet``."""
    rows: list[dict[str, str]] = []
    for item in response.get("results") or []:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        url = str(item.get("url") or "").strip()
        content = item.get("content")
        raw_content = item.get("raw_content")
        snippet = ""
        if isinstance(content, str) and content.strip():
            snippet = content.strip()
        elif isinstance(raw_content, str) and raw_content.strip():
            snippet = raw_content.strip()
        rows.append({"title": title, "url": url, "snippet": snippet})
    return rows


def _tavily_message(exc: BaseException) -> str:
    if isinstance(exc, tavily_errors.MissingAPIKeyError):
        return "Tavily API key is missing (set TAVILY_API_KEY)."
    if isinstance(exc, tavily_errors.InvalidAPIKeyError):
        return "Tavily API key is invalid."
    if isinstance(exc, tavily_errors.UsageLimitExceededError):
        return "Tavily usage limit exceeded."
    if isinstance(exc, tavily_errors.BadRequestError):
        return f"Tavily bad request: {exc}"
    if isinstance(exc, tavily_errors.ForbiddenError):
        return "Tavily request forbidden."
    if isinstance(exc, tavily_errors.TimeoutError):
        return "Tavily request timed out."
    return f"Tavily error: {exc}"


def create_web_search_tool(
    *,
    client: Any | None = None,
    api_key: str | None = None,
    config: WebSearchConfig | None = None,
) -> Any:
    """Build a LangChain ``web_search`` tool. Tavily client is created lazily unless ``client`` is passed."""
    cfg = config or WebSearchConfig()
    holder: dict[str, Any | None] = {"client": client}

    def _resolve_client() -> Any:
        if holder["client"] is not None:
            return holder["client"]
        key = api_key if api_key is not None else os.environ.get("TAVILY_API_KEY")
        if not key:
            raise ToolException("Tavily API key is missing (set TAVILY_API_KEY).")
        holder["client"] = TavilyClient(api_key=key)
        return holder["client"]

    def _run_search(query: str) -> str:
        """Search the web via Tavily. Returns JSON with ``query`` and ``results`` (title, url, snippet)."""
        q = query.strip() if isinstance(query, str) else ""
        if not q:
            raise ToolException("Empty search query.")

        tc = _resolve_client()
        attempts = max(1, cfg.max_retries + 1)
        for attempt in range(attempts):
            try:
                raw = tc.search(
                    query=q,
                    search_depth=cfg.search_depth,  # type: ignore[arg-type]
                    max_results=cfg.max_results,
                    timeout=cfg.timeout,
                    include_domains=list(cfg.include_domains) if cfg.include_domains else None,
                    exclude_domains=list(cfg.exclude_domains) if cfg.exclude_domains else None,
                )
            except tavily_errors.TimeoutError as e:
                if attempt + 1 < attempts:
                    time.sleep(cfg.retry_backoff_sec * (attempt + 1))
                    continue
                raise ToolException(_tavily_message(e)) from None
            except (
                tavily_errors.InvalidAPIKeyError,
                tavily_errors.MissingAPIKeyError,
                tavily_errors.UsageLimitExceededError,
                tavily_errors.BadRequestError,
                tavily_errors.ForbiddenError,
            ) as e:
                raise ToolException(_tavily_message(e)) from None
            except ToolException:
                raise
            except Exception as e:
                raise ToolException(_tavily_message(e)) from None

            if not isinstance(raw, dict):
                raise ToolException("Tavily returned an unexpected response shape.")
            normalized = normalize_results(raw)
            payload = json.dumps({"query": q, "results": normalized})
            logger.info(
                "%s",
                json.dumps(
                    {
                        "event": "agent.web_search",
                        "query": q[:300],
                        "result_rows": len(normalized),
                        "return_chars": len(payload),
                    },
                    ensure_ascii=False,
                ),
            )
            return payload

    return tool("web_search", _run_search)
