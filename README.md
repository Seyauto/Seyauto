# Multi-Agent Conversational System (AutoGPT-style)

A small Python framework where specialized agents **share one conversation**,
critique and refine each other's ideas, and an **orchestrator** synthesizes a
final answer from the discussion.

Instead of a fixed pipeline (`A → B → C → D → Result`), the agents reason
together:

```
StrategicAgent ↔ SystemAnalyst ↔ SolutionGenerator ↔ CriticAgent ↔ OptimizerAgent
                        ↘________ Orchestrator ________↗
```

Each agent sees what the others have said (shared memory), adds its own
contribution, and the orchestrator produces the optimized result.

## Highlights

- **No hardcoded secrets** — the API key is read from the environment.
- **Runs offline** — a deterministic `MockLLM` backend lets the whole system
  run and be tested without an API key or network access.
- **Pluggable backend** — agents never import `openai` directly; swap in any
  client implementing the tiny `LLMClient` protocol.
- **Tested** — the panel, memory, and orchestration loop have unit tests.

## Install

```bash
pip install -r requirements.txt
```

## Configure

Copy the example env file and fill in your key (optional — without it the
system runs in mock mode):

```bash
cp .env.example .env
# edit .env and set OPENAI_API_KEY=...
```

| Variable          | Default        | Purpose                                   |
| ----------------- | -------------- | ----------------------------------------- |
| `OPENAI_API_KEY`  | _(empty)_      | API key. Empty → mock mode.               |
| `MAS_MODEL`       | `gpt-4o-mini`  | Model used by agents and the synthesizer. |
| `MAS_TEMPERATURE` | `0.7`          | Sampling temperature for agent turns.     |
| `MAS_BACKEND`     | `openai`       | `openai` or `mock` (force offline).       |

## Run

```bash
# Built-in demo task, 2 rounds:
python main.py

# Your own task, 3 rounds:
python main.py --rounds 3 "Design a viral AI platform for youth leadership."

# Only print the final synthesized answer:
python main.py --quiet "Plan a go-to-market strategy for an EdTech app."
```

## Use as a library

```python
from multi_agent import Orchestrator, build_client, load_settings

client = build_client(load_settings())
result = Orchestrator(client).run("Design a resilient supply chain.", rounds=2)

print(result.final)        # synthesized answer
for name, text in result.turns:
    print(name, "->", text)
```

### Custom panel

```python
from multi_agent import Agent, Orchestrator, build_client, load_settings

agents = [
    Agent("Researcher", "You gather and weigh evidence."),
    Agent("Engineer",   "You design concrete, buildable solutions."),
    Agent("Skeptic",    "You stress-test every claim for failure modes."),
]
orch = Orchestrator(build_client(load_settings()), agents=agents)
print(orch.run("Should we migrate to event sourcing?").final)
```

## Test

```bash
# With pytest:
pytest -q

# Or without any extra dependency:
python tests/test_orchestrator.py
```

## Project layout

```
multi_agent/
  __init__.py      # public API
  config.py        # env-based settings
  llm.py           # LLMClient protocol + OpenAI and Mock backends
  agent.py         # Agent: persona + short-term memory
  orchestrator.py  # discussion loop + final synthesis
main.py            # CLI
tests/             # unit tests (run offline via MockLLM)
```

## Roadmap

Natural extensions to take this toward a full AutoGPT-style platform:

- Long-term memory via a vector store (FAISS / Chroma).
- Agent **voting** to select the strongest proposal by consensus.
- **Tool agents**: web search, code execution, data analysis.
- **Async** parallel agent turns (`asyncio.gather`).
- Self-evaluation loop that scores and improves prior runs.
