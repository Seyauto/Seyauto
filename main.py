"""Command-line entry point for the multi-agent conversational system.

Examples
--------
Run the default panel on a built-in demo task::

    python main.py

Run on your own task for three rounds::

    python main.py --rounds 3 "Design a viral AI platform for youth leadership."

The system runs offline (mock backend) unless ``OPENAI_API_KEY`` is set.
"""

from __future__ import annotations

import argparse
import sys

from multi_agent import Orchestrator, build_client, load_settings

DEMO_TASK = "Design a viral AI platform for youth leadership and global communication."


def _make_reporter(verbose: bool):
    def report(event: str, payload: dict) -> None:
        if not verbose:
            return
        if event == "round_start":
            print(f"\n🔁 ROUND {payload['round']}/{payload['total']}\n")
        elif event == "agent_start":
            print(f"🧠 {payload['agent']} thinking...")
        elif event == "agent_done":
            print(f"{payload['agent']}:\n{payload['text']}\n")
        elif event == "synthesis_start":
            print("\n🧩 FINAL SYNTHESIS...\n")

    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run a multi-agent (AutoGPT-style) discussion on a task."
    )
    parser.add_argument(
        "task",
        nargs="?",
        default=DEMO_TASK,
        help="The task/prompt for the agents (defaults to a demo task).",
    )
    parser.add_argument(
        "--rounds",
        type=int,
        default=2,
        help="Number of discussion rounds (default: 2).",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Only print the final synthesized result.",
    )
    args = parser.parse_args(argv)

    settings = load_settings()
    client = build_client(settings)

    if settings.use_mock:
        print(
            "ℹ️  Running in MOCK mode (no OPENAI_API_KEY set). "
            "Responses are deterministic placeholders.\n",
            file=sys.stderr,
        )

    orchestrator = Orchestrator(client, reporter=_make_reporter(not args.quiet))
    result = orchestrator.run(args.task, rounds=args.rounds)

    print("\n================ FINAL RESULT ================\n")
    print(result.final)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
