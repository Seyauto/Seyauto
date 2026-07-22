"""Thin wrapper around the Anthropic Claude API used by every agent.

Runs in "mock mode" (no network calls) when no ANTHROPIC_API_KEY is
configured, or when ATIP_MOCK_LLM=true. Every call site supplies a
``mock_response`` so behaviour stays deterministic and testable without
network access or an API key.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass

from app.core.config import get_settings


@dataclass
class LLMResult:
    text: str
    mocked: bool


class LLMClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.model = settings.anthropic_model
        self.use_mock = settings.mock_llm or not settings.anthropic_api_key
        self._client = None
        if not self.use_mock:
            import anthropic

            self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    def complete(
        self,
        *,
        system: str,
        user: str,
        mock_response: str,
        max_tokens: int = 4096,
        temperature: float = 0.3,
    ) -> LLMResult:
        if self.use_mock:
            return LLMResult(text=mock_response, mocked=True)

        response = self._client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(block.text for block in response.content if getattr(block, "type", None) == "text")
        return LLMResult(text=text, mocked=False)


_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def parse_json_response(text: str) -> dict:
    """Extract a JSON object from an LLM response, tolerating markdown fences."""
    match = _JSON_FENCE_RE.search(text)
    candidate = match.group(1) if match else text
    candidate = candidate.strip()
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        start = candidate.find("{")
        end = candidate.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(candidate[start : end + 1])
        raise


_client: LLMClient | None = None


def get_llm_client() -> LLMClient:
    global _client
    if _client is None:
        _client = LLMClient()
    return _client
