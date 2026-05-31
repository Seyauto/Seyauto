"""A single participant in the multi-agent discussion."""

from __future__ import annotations

from dataclasses import dataclass, field

from .llm import LLMClient

_TURN_TEMPLATE = """\
You are participating in a multi-agent reasoning system.

Your name: {name}
Your role: {role}

Shared conversation so far:
{context}

New message directed to the group:
{message}

Respond with your own concise contribution to the discussion. Build on,
challenge, or refine what others have said — do not merely repeat it.\
"""


@dataclass
class Agent:
    """A named agent with a system persona and short-term memory.

    Parameters
    ----------
    name:
        Stable identifier used in the transcript (e.g. ``"CriticAgent"``).
    system_prompt:
        Persona / instructions defining how the agent thinks.
    memory_window:
        How many of the agent's own recent turns to keep as context.
    """

    name: str
    system_prompt: str
    memory_window: int = 5
    memory: list[str] = field(default_factory=list)

    def respond(self, message: str, client: LLMClient) -> str:
        """Produce this agent's contribution to ``message``.

        The agent sees its own recent turns (short-term memory) plus the
        incoming ``message`` (which the orchestrator fills with the shared
        conversation).
        """
        context = "\n".join(self.memory[-self.memory_window :]) or "(no prior turns)"
        user_prompt = _TURN_TEMPLATE.format(
            name=self.name,
            role=self.system_prompt,
            context=context,
            message=message,
        )
        output = client.complete(self.system_prompt, user_prompt).strip()
        self.memory.append(f"{self.name}: {output}")
        return output

    def reset(self) -> None:
        """Clear short-term memory between independent runs."""
        self.memory.clear()
