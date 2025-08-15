from __future__ import annotations

import os
import re
from typing import List, Optional
import fastapi_poe as fp


DEFAULT_WEB_MODEL = "Gemini-2.5-Flash-Lite-Preview"


def _extract_urls(text: str, limit: int) -> List[str]:
    url_pattern = re.compile(r"https?://[\w\-._~:/?#\[\]@!$&'()*+,;=%]+", re.IGNORECASE)
    seen = set()
    urls: List[str] = []
    for match in url_pattern.findall(text):
        if match not in seen:
            seen.add(match)
            urls.append(match)
        if len(urls) >= limit:
            break
    return urls


def _search_with_poe(query: str, max_results: int, model_name: str, api_key: Optional[str], base_url: Optional[str]) -> List[str]:
    api = (api_key or os.getenv("POE_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()
    base = base_url or os.getenv("POE_BASE_URL") or os.getenv("OPENAI_BASE_URL") or "https://api.poe.com/v1"
    if not api:
        return []

    sys_msg = fp.ProtocolMessage(
        role="system",
        content=(
            "You can reference the public internet. When asked to search, output only authoritative URLs."
        ),
    )
    user_msg = fp.ProtocolMessage(
        role="user",
        content=(
            "Search the web for this query and return only the top relevant URLs, one per line, no extra text.\n\n"
            f"Query: {query}"
        ),
    )

    collected = ""
    try:
        for part in fp.get_bot_response_sync(
            messages=[sys_msg, user_msg],
            bot_name=model_name or DEFAULT_WEB_MODEL,
            api_key=api,
        ):
            if part.text:
                collected += part.text
    except Exception:
        return []

    return _extract_urls(collected, max_results)


def web_search(
    query: str,
    max_results: int = 5,
    *,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
) -> List[str]:
    links = _search_with_poe(query, max_results, model or DEFAULT_WEB_MODEL, api_key, base_url)
    return links[:max_results]
