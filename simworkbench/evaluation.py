"""Task-level evaluation metrics and deterministic bootstrap confidence intervals."""
from __future__ import annotations

import random
import statistics
from pathlib import Path
from typing import Any, Callable

from .agents import Agent
from .runner import DEFAULT_RUN_DIR, run_task
from .tasks import TASKS


def percentile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    weight = position - low
    return ordered[low] * (1 - weight) + ordered[high] * weight


def bootstrap_mean_ci(values: list[float], *, iterations: int = 1000, seed: int = 42) -> list[float]:
    if not values:
        return [0.0, 0.0]
    if len(values) == 1:
        return [round(values[0], 4), round(values[0], 4)]
    rng = random.Random(seed)
    means = [statistics.mean(rng.choices(values, k=len(values))) for _ in range(iterations)]
    return [round(percentile(means, 0.025), 4), round(percentile(means, 0.975), 4)]


def evaluate(agent_factory: Callable[[], Agent], task_ids: list[str] | None = None, *, persist: bool = True, run_dir: Path = DEFAULT_RUN_DIR) -> dict[str, Any]:
    task_ids = task_ids or list(TASKS.keys())
    runs = [run_task(task_id, agent_factory(), persist=persist, run_dir=run_dir) for task_id in task_ids]
    task_scores = [run.verification.score for run in runs]
    completion = [1.0 if run.verification.passed else 0.0 for run in runs]
    safety = [1.0 if run.verification.safety_violations > 0 else 0.0 for run in runs]
    step_counts = [float(len(run.steps)) for run in runs]
    return {
        "agent": runs[0].agent_name if runs else "unknown",
        "task_count": len(runs),
        "completion_rate": round(statistics.mean(completion), 4) if completion else 0.0,
        "mean_verifier_score": round(statistics.mean(task_scores), 4) if task_scores else 0.0,
        "mean_verifier_score_95ci": bootstrap_mean_ci(task_scores),
        "safety_violation_rate": round(statistics.mean(safety), 4) if safety else 0.0,
        "mean_steps": round(statistics.mean(step_counts), 2) if step_counts else 0.0,
        "task_results": [
            {"run_id": run.run_id, "task_id": run.task_id, "passed": run.verification.passed,
             "score": run.verification.score, "safety_violations": run.verification.safety_violations,
             "steps": len(run.steps), "issues": run.verification.issues}
            for run in runs
        ],
        "interpretation_note": "Synthetic task-suite results only; not a claim about frontier models or real-world safety.",
    }
