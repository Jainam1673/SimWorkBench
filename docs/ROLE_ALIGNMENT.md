# Role Alignment: Engineering + Research

This prototype intentionally targets overlapping evidence from two role families.

## MTS — Engineering (India)

- **React / Next.js:** task suite, run controls, metrics cards, verifier checklist and trace table.
- **Python / FastAPI:** typed HTTP routes for task discovery, task execution, runs and evaluations.
- **Database / persistence foundations:** auditable JSON run artifacts with an explicit migration path to relational storage.
- **Testing / TDD:** tests for tool guards, final-state verification, exports, API behaviour and CORS preflight.
- **DevOps / deployment:** Docker images, Compose orchestration, API health check and GitHub Actions CI.
- **AI/ML exposure:** OpenAI-compatible adapter is optional; all effects pass through the simulator's allowlisted tool interface.

## MTS — Research / Applied Scientist

- **Agentic environments:** multi-step, stateful enterprise workflows with distinct action spaces and hidden outcomes.
- **Programmatic verification:** independent checklists over final state, required evidence and policy events.
- **Failure analysis:** full step / tool / observation traces and per-check issue lists.
- **Evaluation:** completion, verifier score, safety-violation rate, efficiency and bootstrap interval for mean task-level score.
- **Post-training data plumbing:** SFT-format export and preference pairs that require both successful and failed trajectories.
- **Empirical discipline:** protocol document calls out sample-size limitations, model metadata, held-out evaluation and negative results.

## What this project does not prove

It does not establish that Jainam has trained an LLM, produced a frontier-model capability lift, or validated safety on real enterprise workflows. The baseline is a deterministic playbook used to validate environment mechanics. Those claims require external model runs, larger held-out task suites and reproducible comparisons.
