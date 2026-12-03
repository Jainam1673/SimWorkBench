"""FastAPI adapter for the same runtime used by the CLI."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

from .agents import OpenAICompatibleAgent, PlaybookAgent
from .evaluation import bootstrap_mean_ci
from .runner import DEFAULT_RUN_DIR, load_runs, run_task
from .tasks import TASKS, list_tasks

RUN_DIR = Path(os.getenv("SIMWORKBENCH_RUN_DIR", str(DEFAULT_RUN_DIR)))
MODEL_BASE_URL = os.getenv("SIMWORKBENCH_MODEL_BASE_URL", "https://api.openai.com/v1").rstrip("/")
app = FastAPI(
    title="SimWorkBench API",
    version="0.1.0",
    description="Synthetic long-horizon enterprise task environment with programmatic verification.",
)
_origins = [origin.strip() for origin in os.getenv("SIMWORKBENCH_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


class StrictRequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RunRequest(StrictRequestModel):
    task_id: str
    agent: Literal["baseline", "llm"] = "baseline"
    model: str = "gpt-4.1-mini"
    max_steps: int = Field(default=12, ge=1, le=12)


class EvalRequest(StrictRequestModel):
    agent: Literal["baseline", "llm"] = "baseline"
    model: str = "gpt-4.1-mini"
    task_ids: list[str] | None = None


def make_agent(kind: str, model: str):
    if kind == "baseline":
        return PlaybookAgent()
    # Provider endpoints are server-configured; accepting arbitrary URLs from a public
    # request could expose the server's API key through an SSRF-style request.
    return OpenAICompatibleAgent(model=model, base_url=MODEL_BASE_URL, api_key=os.getenv("SIMWORKBENCH_API_KEY"))


@app.get("/api/health")
def health():
    return {"status": "ok", "version": "0.1.0", "synthetic_only": True}


@app.get("/api/tasks")
def tasks():
    return list_tasks()


@app.get("/api/runs")
def runs():
    data = load_runs(RUN_DIR)
    for item in data:
        item.pop("_path", None)
    return data


@app.get("/api/runs/{run_id}")
def get_run(run_id: str):
    for item in load_runs(RUN_DIR):
        if item.get("run_id") == run_id:
            item.pop("_path", None)
            return item
    raise HTTPException(status_code=404, detail="Run not found")


@app.post("/api/runs")
def create_run(request: RunRequest):
    if request.task_id not in TASKS:
        raise HTTPException(status_code=404, detail="Task not found")
    try:
        agent = make_agent(request.agent, request.model)
        run = run_task(request.task_id, agent, max_steps=request.max_steps, persist=True, run_dir=RUN_DIR)
        return run.to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/evaluations")
def create_evaluation(request: EvalRequest):
    task_ids = request.task_ids or list(TASKS)
    unknown = sorted(set(task_ids) - set(TASKS))
    if unknown:
        raise HTTPException(status_code=400, detail=f"Unknown tasks: {unknown}")
    factory = lambda: make_agent(request.agent, request.model)
    # The evaluation runner's normal CLI path stores every constituent run.
    results = []
    for task_id in task_ids:
        try:
            results.append(run_task(task_id, factory(), persist=True, run_dir=RUN_DIR))
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
    completion = sum(run.verification.passed for run in results) / max(1, len(results))
    scores = [run.verification.score for run in results]
    return {
        "agent": results[0].agent_name if results else request.agent,
        "task_count": len(results),
        "completion_rate": round(completion, 4),
        "mean_verifier_score": round(sum(scores) / max(1, len(scores)), 4),
        "mean_verifier_score_95ci": bootstrap_mean_ci(scores),
        "mean_steps": round(sum(len(r.steps) for r in results) / max(1, len(results)), 2),
        "safety_violation_rate": round(sum(r.verification.safety_violations > 0 for r in results) / max(1, len(results)), 4),
        "task_results": [{"run_id": r.run_id, "task_id": r.task_id, "passed": r.verification.passed, "score": r.verification.score, "issues": r.verification.issues} for r in results],
        "interpretation_note": "Synthetic tasks only; not a claim about frontier models or real-world safety.",
    }
