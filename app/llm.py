"""Minimal OpenAI-compatible streaming client (httpx only). Works against vLLM, a hosted API, or the mock server."""
import json
from typing import AsyncIterator, Dict, List, Optional

import httpx

from . import config


class Backend:
    def __init__(self, base_url: str, api_key: str, model: str):
        self.base_url, self.api_key, self.model = base_url.rstrip("/"), api_key, model

    async def stream(self, client: httpx.AsyncClient, messages: List[Dict], max_tokens: int) -> AsyncIterator[str]:
        body = {"model": self.model, "messages": messages, "max_tokens": max_tokens,
                "temperature": 0.1, "stream": True}
        headers = {"Authorization": f"Bearer {self.api_key}"}
        async with client.stream("POST", f"{self.base_url}/chat/completions", json=body, headers=headers,
                                 timeout=httpx.Timeout(config.LLM_TIMEOUT_S, connect=5.0)) as r:
            if r.status_code != 200:
                raise httpx.HTTPStatusError(f"{r.status_code}", request=r.request, response=r)
            async for line in r.aiter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    return
                try:
                    delta = json.loads(data)["choices"][0]["delta"].get("content")
                except (KeyError, IndexError, json.JSONDecodeError):
                    continue
                if delta:
                    yield delta


primary = Backend(config.LLM_BASE_URL, config.LLM_API_KEY, config.LLM_MODEL)
fallback: Optional[Backend] = (
    Backend(config.FALLBACK_BASE_URL, config.FALLBACK_API_KEY, config.FALLBACK_MODEL or config.LLM_MODEL)
    if config.FALLBACK_BASE_URL else None
)
