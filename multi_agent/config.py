"""Configuration loaded from environment variables.

Nothing here is secret-bearing on its own; the API key is read from the
environment and never written to disk or logs.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

try:  # python-dotenv is optional at runtime.
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - exercised only without the dep.
    def load_dotenv(*_args, **_kwargs):  # type: ignore[misc]
        return False


@dataclass(frozen=True)
class Settings:
    """Resolved runtime settings."""

    api_key: str | None
    model: str
    temperature: float
    backend: str  # "openai" or "mock"

    @property
    def use_mock(self) -> bool:
        """True when we should not hit the network."""
        return self.backend == "mock" or not self.api_key


def _get_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def load_settings() -> Settings:
    """Read settings from the environment (and a local .env if present)."""
    load_dotenv()

    api_key = os.getenv("OPENAI_API_KEY") or None
    model = os.getenv("MAS_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"
    temperature = _get_float("MAS_TEMPERATURE", 0.7)

    backend = os.getenv("MAS_BACKEND", "openai").strip().lower() or "openai"
    if backend not in {"openai", "mock"}:
        backend = "openai"
    # Without a key there is nothing to talk to, so fall back to mock.
    if backend == "openai" and not api_key:
        backend = "mock"

    return Settings(
        api_key=api_key,
        model=model,
        temperature=temperature,
        backend=backend,
    )
