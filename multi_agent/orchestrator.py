"""The orchestrator: drives the dialogue and synthesizes the final answer."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable

from .agent import Agent
from .llm import LLMClient

# Type of an optional progress callback: (event, payload) -> None
Reporter = Callable[[str, dict], None]


def default_agents() -> list[Agent]:
    """The standard panel described by the system design."""
    return [
        Agent(
            "StrategicAgent",
            "You are a strategic thinker who defines goals and hidden intent.",
        ),
        Agent(
            "SystemAnalyst",
            "You break problems into structured systems and components.",
        ),
        Agent(
            "SolutionGenerator",
            "You create multiple solutions: conservative, optimal, "
            "innovative, and disruptive.",
        ),
        Agent(
            "CriticAgent",
            "You critically analyze weaknesses, risks, and contradictions.",
        ),
        Agent(
            "OptimizerAgent",
            "You refine and improve ideas based on the critique offered.",
        ),
    ]


_SYNTH_SYSTEM = (
    "You are a master synthesizer that produces the final, optimized answer "
    "from a multi-agent discussion. Be decisive and concrete."
)

_SYNTH_USER = """\
Based on this multi-agent discussion, produce the final optimized solution.
Resolve contradictions, keep the strongest ideas, and present a clear result.

DISCUSSION TRANSCRIPT:
{conversation}
"""


@dataclass
class RunResult:
    """Everything produced by a single :meth:`Orchestrator.run`."""

    task: str
    rounds: int
    transcript: str
    final: str
    turns: list[tuple[str, str]] = field(default_factory=list)  # (agent, text)


class Orchestrator:
    """Coordinates a panel of agents through a shared-memory dialogue."""

    def __init__(
        self,
        client: LLMClient,
        agents: Iterable[Agent] | None = None,
        *,
        reporter: Reporter | None = None,
    ) -> None:
        self.client = client
        self.agents: list[Agent] = list(agents) if agents is not None else default_agents()
        self._report = reporter or (lambda _event, _payload: None)

    def run(self, task: str, rounds: int = 2) -> RunResult:
        """Run ``rounds`` of discussion, then synthesize a final answer."""
        if rounds < 1:
            raise ValueError("rounds must be >= 1")
        for agent in self.agents:
            agent.reset()

        conversation = f"INITIAL TASK:\n{task}\n"
        turns: list[tuple[str, str]] = []

        for r in range(rounds):
            self._report("round_start", {"round": r + 1, "total": rounds})
            for agent in self.agents:
                self._report("agent_start", {"agent": agent.name, "round": r + 1})
                response = agent.respond(conversation, self.client)
                conversation += f"\n{agent.name}: {response}\n"
                turns.append((agent.name, response))
                self._report(
                    "agent_done",
                    {"agent": agent.name, "round": r + 1, "text": response},
                )

        self._report("synthesis_start", {})
        final = self._synthesize(conversation)
        self._report("synthesis_done", {"text": final})

        return RunResult(
            task=task,
            rounds=rounds,
            transcript=conversation,
            final=final,
            turns=turns,
        )

    def _synthesize(self, conversation: str) -> str:
        user_prompt = _SYNTH_USER.format(conversation=conversation)
        return self.client.complete(
            _SYNTH_SYSTEM, user_prompt, temperature=0.5
        ).strip()
