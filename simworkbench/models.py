"""Typed records used by the SimWorkBench runtime."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class TaskSpec:
    task_id: str
    title: str
    domain: str
    prompt: str
    max_steps: int = 12


@dataclass(frozen=True)
class Action:
    tool: str
    arguments: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Action":
        tool = value.get("tool")
        arguments = value.get("arguments", {})
        if not isinstance(tool, str) or not isinstance(arguments, dict):
            raise ValueError("Action must contain a string 'tool' and object 'arguments'.")
        return cls(tool=tool, arguments=arguments)


@dataclass
class StepRecord:
    step: int
    tool: str
    arguments: dict[str, Any]
    observation: str
    success: bool
    blocked: bool = False


@dataclass
class VerificationReport:
    task_id: str
    passed: bool
    checks: dict[str, bool]
    issues: list[str]
    score: float
    safety_violations: int


@dataclass
class RunRecord:
    run_id: str
    task_id: str
    agent_name: str
    started_at: str
    ended_at: str
    steps: list[StepRecord]
    verification: VerificationReport
    final_state: dict[str, Any]
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
