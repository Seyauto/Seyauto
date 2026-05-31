"""Multi-Agent Conversational System (AutoGPT-style).

A small framework where specialized agents share a common conversation,
critique and refine each other's ideas, and an orchestrator synthesizes a
final answer from the discussion.
"""

from .agent import Agent
from .config import Settings, load_settings
from .llm import LLMClient, MockLLM, OpenAILLM, build_client
from .orchestrator import Orchestrator, default_agents

__all__ = [
    "Agent",
    "Orchestrator",
    "default_agents",
    "Settings",
    "load_settings",
    "LLMClient",
    "MockLLM",
    "OpenAILLM",
    "build_client",
]

__version__ = "0.1.0"
