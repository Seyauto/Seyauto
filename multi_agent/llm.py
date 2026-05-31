"""LLM client abstraction.

Two backends are provided:

* :class:`OpenAILLM` — talks to the OpenAI Chat Completions API.
* :class:`MockLLM`   — deterministic, offline responses so the whole system
  runs (and can be tested) without an API key or network access.

Both implement the same tiny :class:`LLMClient` protocol, so the rest of the
codebase never imports ``openai`` directly.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from .config import Settings


@runtime_checkable
class LLMClient(Protocol):
    """Minimal chat interface used by agents and the orchestrator."""

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float | None = None,
    ) -> str:
        """Return the assistant's reply for a single (system, user) turn."""
        ...


class OpenAILLM:
    """Chat Completions backend."""

    def __init__(self, settings: Settings) -> None:
        if not settings.api_key:
            raise ValueError("OpenAILLM requires an API key.")
        # Imported lazily so the package works in mock mode without the dep.
        from openai import OpenAI

        self._client = OpenAI(api_key=settings.api_key)
        self._model = settings.model
        self._temperature = settings.temperature

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float | None = None,
    ) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=self._temperature if temperature is None else temperature,
        )
        return (response.choices[0].message.content or "").strip()


class MockLLM:
    """Deterministic offline backend.

    It echoes a compact, role-aware response so multi-agent flows are visible
    and assertions in tests are stable. It performs no network calls.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self._model = settings.model if settings else "mock"

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float | None = None,
    ) -> str:
        role = _summarize(system_prompt, 80)
        focus = _last_task_line(user_prompt)
        return (
            f"[mock:{self._model}] Acting as: {role} "
            f"| Contribution on: {focus}"
        )


def _summarize(text: str, limit: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _last_task_line(user_prompt: str) -> str:
    lines = [ln.strip() for ln in user_prompt.splitlines() if ln.strip()]
    # Prefer the line right after an "INITIAL TASK:" marker if present.
    for i, line in enumerate(lines):
        if line.upper().startswith("INITIAL TASK:") and i + 1 < len(lines):
            return _summarize(lines[i + 1], 120)
    return _summarize(lines[-1], 120) if lines else "(empty)"


def build_client(settings: Settings) -> LLMClient:
    """Construct the appropriate backend for the given settings."""
    if settings.use_mock:
        return MockLLM(settings)
    return OpenAILLM(settings)
