"""CLI-first interface for running tasks, evaluating agents, and exporting trajectories."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .agents import OpenAICompatibleAgent, PlaybookAgent
from .dataset import export_preferences, export_sft
from .evaluation import evaluate
from .runner import DEFAULT_RUN_DIR, load_runs, run_task
from .tasks import TASKS, list_tasks


def _agent(args: argparse.Namespace):
    if args.agent == "baseline":
        return PlaybookAgent()
    return OpenAICompatibleAgent(model=args.model, base_url=args.base_url, api_key=os.getenv("SIMWORKBENCH_API_KEY"))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="simworkbench", description="Long-horizon enterprise-agent evaluation lab")
    parser.add_argument("--run-dir", type=Path, default=DEFAULT_RUN_DIR, help="Directory for JSON run artifacts")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("tasks", help="List available synthetic tasks")

    run_parser = sub.add_parser("run", help="Run one agent through one task")
    run_parser.add_argument("--task", choices=list(TASKS), required=True)
    run_parser.add_argument("--agent", choices=["baseline", "llm"], default="baseline")
    run_parser.add_argument("--model", default="gpt-4.1-mini")
    run_parser.add_argument("--base-url", default="https://api.openai.com/v1")
    run_parser.add_argument("--max-steps", type=int, default=12)

    eval_parser = sub.add_parser("eval", help="Evaluate an agent on the task suite")
    eval_parser.add_argument("--agent", choices=["baseline", "llm"], default="baseline")
    eval_parser.add_argument("--model", default="gpt-4.1-mini")
    eval_parser.add_argument("--base-url", default="https://api.openai.com/v1")
    eval_parser.add_argument("--task", choices=list(TASKS), action="append", help="Optional task filter; repeat for multiple tasks")

    data_parser = sub.add_parser("export", help="Export saved run artifacts to JSONL")
    data_parser.add_argument("--format", choices=["sft", "preferences"], default="sft")
    data_parser.add_argument("--output", type=Path, default=Path("artifacts/trajectories.jsonl"))
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "tasks":
            print(json.dumps(list_tasks(), indent=2, ensure_ascii=False))
            return 0
        if args.command == "run":
            agent = _agent(args)
            run = run_task(args.task, agent, max_steps=args.max_steps, persist=True, run_dir=args.run_dir)
            print(json.dumps(run.to_dict(), indent=2, ensure_ascii=False))
            return 0 if run.verification.passed else 2
        if args.command == "eval":
            factory = (lambda: PlaybookAgent()) if args.agent == "baseline" else (lambda: OpenAICompatibleAgent(args.model, args.base_url, os.getenv("SIMWORKBENCH_API_KEY")))
            report = evaluate(factory, args.task, persist=True, run_dir=args.run_dir)
            print(json.dumps(report, indent=2, ensure_ascii=False))
            return 0
        if args.command == "export":
            runs = load_runs(args.run_dir)
            for run in runs:
                run.pop("_path", None)
            count = export_sft(runs, args.output) if args.format == "sft" else export_preferences(runs, args.output)
            print(json.dumps({"records_written": count, "output": str(args.output), "input_runs": len(runs)}, indent=2))
            return 0
        parser.error("Unknown command")
    except (ValueError, KeyError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
