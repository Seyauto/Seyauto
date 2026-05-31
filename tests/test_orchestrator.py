"""Tests for the multi-agent system using the offline mock backend."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from multi_agent import Agent, MockLLM, Orchestrator, default_agents  # noqa: E402
from multi_agent.config import Settings, load_settings  # noqa: E402


def _mock_client() -> MockLLM:
    return MockLLM(Settings(api_key=None, model="test", temperature=0.7, backend="mock"))


def test_agent_records_memory():
    agent = Agent("Tester", "You test things.")
    client = _mock_client()
    out = agent.respond("INITIAL TASK:\ndo a thing", client)
    assert out
    assert len(agent.memory) == 1
    assert agent.memory[0].startswith("Tester:")


def test_agent_reset_clears_memory():
    agent = Agent("Tester", "You test things.")
    agent.respond("hello", _mock_client())
    agent.reset()
    assert agent.memory == []


def test_default_panel_has_five_agents():
    names = [a.name for a in default_agents()]
    assert names == [
        "StrategicAgent",
        "SystemAnalyst",
        "SolutionGenerator",
        "CriticAgent",
        "OptimizerAgent",
    ]


def test_orchestrator_runs_and_synthesizes():
    orch = Orchestrator(_mock_client())
    result = orch.run("Build something useful.", rounds=2)

    assert result.rounds == 2
    # 5 agents * 2 rounds = 10 turns.
    assert len(result.turns) == 10
    assert result.final
    assert "INITIAL TASK" in result.transcript


def test_orchestrator_rejects_zero_rounds():
    orch = Orchestrator(_mock_client())
    try:
        orch.run("x", rounds=0)
    except ValueError:
        return
    raise AssertionError("expected ValueError for rounds=0")


def test_reporter_receives_events():
    events: list[str] = []
    orch = Orchestrator(
        _mock_client(),
        reporter=lambda event, _payload: events.append(event),
    )
    orch.run("task", rounds=1)
    assert "round_start" in events
    assert "agent_done" in events
    assert "synthesis_done" in events


def test_settings_fall_back_to_mock_without_key(monkeypatch=None):
    # Ensure no key in the environment for this check.
    for var in ("OPENAI_API_KEY", "MAS_BACKEND"):
        os.environ.pop(var, None)
    settings = load_settings()
    assert settings.use_mock is True


if __name__ == "__main__":
    # Tiny runner so the suite works without pytest installed.
    import traceback

    funcs = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failures = 0
    for fn in funcs:
        try:
            fn()
            print(f"PASS {fn.__name__}")
        except Exception:  # noqa: BLE001
            failures += 1
            print(f"FAIL {fn.__name__}")
            traceback.print_exc()
    print(f"\n{len(funcs) - failures}/{len(funcs)} passed")
    raise SystemExit(1 if failures else 0)
