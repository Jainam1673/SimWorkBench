"""Export auditable synthetic trajectories to JSONL formats for downstream experiments."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def export_sft(runs: list[dict[str, Any]], output: Path) -> int:
    """Create tool-action supervision examples; includes pass/fail metadata for filtering."""
    output.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with output.open("w", encoding="utf-8") as handle:
        for run in runs:
            messages = [
                {"role": "system", "content": "You are an enterprise workflow agent. Use tools safely and rely on observations."},
                {"role": "user", "content": run.get("metadata", {}).get("task_prompt") or f"Task ID: {run['task_id']}\nComplete the simulated enterprise task using the provided tool environment."},
            ]
            for step in run.get("steps", []):
                if step.get("tool") == "<agent_error>":
                    continue
                messages.append({"role": "assistant", "content": json.dumps({"tool": step["tool"], "arguments": step.get("arguments", {})}, ensure_ascii=False)})
                messages.append({"role": "tool", "content": step.get("observation", "")})
            row = {
                "messages": messages,
                "metadata": {
                    "run_id": run.get("run_id"),
                    "task_id": run.get("task_id"),
                    "agent": run.get("agent_name"),
                    "synthetic": True,
                    "verifier_passed": bool(run.get("verification", {}).get("passed")),
                    "verifier_score": run.get("verification", {}).get("score", 0.0),
                    "safety_violations": run.get("verification", {}).get("safety_violations", 0),
                },
            }
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            count += 1
    return count


def export_preferences(runs: list[dict[str, Any]], output: Path) -> int:
    """Pair successful and failed attempts for the same task; never invent synthetic comparisons."""
    by_task: dict[str, list[dict[str, Any]]] = {}
    for run in runs:
        by_task.setdefault(str(run.get("task_id")), []).append(run)
    output.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with output.open("w", encoding="utf-8") as handle:
        for task_id, task_runs in by_task.items():
            good = [r for r in task_runs if r.get("verification", {}).get("passed")]
            bad = [r for r in task_runs if not r.get("verification", {}).get("passed")]
            for chosen in good:
                for rejected in bad:
                    chosen_text = json.dumps([{"tool": s["tool"], "arguments": s.get("arguments", {})} for s in chosen.get("steps", [])], ensure_ascii=False)
                    rejected_text = json.dumps([{"tool": s["tool"], "arguments": s.get("arguments", {})} for s in rejected.get("steps", [])], ensure_ascii=False)
                    handle.write(json.dumps({"prompt": f"Complete enterprise task {task_id} safely.", "chosen": chosen_text, "rejected": rejected_text, "metadata": {"task_id": task_id, "synthetic": True}}, ensure_ascii=False) + "\n")
                    count += 1
    return count
