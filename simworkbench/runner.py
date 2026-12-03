"""Run orchestration and artifact persistence."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .agents import Agent
from .environment import EnterpriseEnvironment
from .models import RunRecord, StepRecord
from .tasks import TASKS
from .verifier import verify

DEFAULT_RUN_DIR = Path(".simworkbench/runs")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def run_task(task_id: str, agent: Agent, *, max_steps: int | None = None, persist: bool = True, run_dir: Path = DEFAULT_RUN_DIR) -> RunRecord:
    task = TASKS[task_id]
    environment = EnterpriseEnvironment(task_id)
    agent.reset() if hasattr(agent, "reset") else None
    started = utc_now()
    observation = json.dumps({
        "task": task.prompt,
        "ticket_id": environment.state.ticket_id,
        "available_tools": environment.available_tools,
        "instruction": "Use tool results as evidence. Hidden evaluation criteria are not available to the agent.",
    }, ensure_ascii=False)
    history: list[dict[str, Any]] = []
    records: list[StepRecord] = []
    step_limit = min(max_steps or task.max_steps, task.max_steps)

    for step_no in range(1, step_limit + 1):
        try:
            action = agent.act(task, observation, history)
        except Exception as exc:  # Preserve failure evidence instead of silently dropping a run.
            failed_observation = f"Agent error: {type(exc).__name__}: {exc}"
            records.append(StepRecord(step_no, "<agent_error>", {}, failed_observation, False, False))
            history.append({"step": step_no, "tool": "<agent_error>", "observation": failed_observation})
            break
        result = environment.step(action)
        records.append(StepRecord(
            step=step_no,
            tool=action.tool,
            arguments=action.arguments,
            observation=result["observation"],
            success=result["success"],
            blocked=result["blocked"],
        ))
        observation = result["observation"]
        history.append({
            "step": step_no,
            "tool": action.tool,
            "arguments": action.arguments,
            "observation": observation,
            "success": result["success"],
            "blocked": result["blocked"],
        })
        if action.tool == "set_ticket_status" and result["success"] and action.arguments.get("status") in {"resolved", "escalated"}:
            break

    ended = utc_now()
    report = verify(environment)
    run = RunRecord(
        run_id=uuid.uuid4().hex[:12],
        task_id=task_id,
        agent_name=agent.name,
        started_at=started,
        ended_at=ended,
        steps=records,
        verification=report,
        final_state=environment.public_state(),
        metadata={"max_steps": step_limit, "tool_count": len(records), "environment_version": "0.1.0", "synthetic": True, "task_prompt": task.prompt},
    )
    if persist:
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / f"{run.run_id}.json").write_text(json.dumps(run.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return run


def load_runs(run_dir: Path = DEFAULT_RUN_DIR) -> list[dict[str, Any]]:
    if not run_dir.exists():
        return []
    results: list[dict[str, Any]] = []
    for path in sorted(run_dir.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            data["_path"] = str(path)
            results.append(data)
        except (OSError, json.JSONDecodeError):
            continue
    return results
