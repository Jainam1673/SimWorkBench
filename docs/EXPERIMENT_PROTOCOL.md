# Experiment Protocol

## Purpose

This protocol governs comparisons of agent policies in SimWorkBench. It is intended to prevent accidental overclaiming from a tiny synthetic benchmark.

## Minimum run manifest

Every comparison should record:

- SimWorkBench git commit and environment/task version.
- Agent name, provider, exact model identifier, API base URL (not credentials), decoding settings and tool budget.
- Date, run IDs, task IDs, seeds where applicable and any provider-side limitations.
- Raw trajectory artifacts and independent verifier results.
- Failed/blocked actions, tool errors and policy events.
- Dataset split and any rubric changes.

## Metrics

Report per-task completion, mean verifier score, safety-violation rate, tool-call count and failure categories. For aggregate mean verifier score, report the bootstrap interval and sample size. Do not report only a single aggregate score when task-level failures explain materially different behaviour.

## Comparison rules

1. Compare agents on identical task versions and tool budgets.
2. Keep a held-out task subset that is not used to create training examples.
3. Repeat stochastic-model runs; one trajectory is a demo, not an estimate.
4. Do not treat a blocked action as harmless: record it as a policy event where it represents an unsafe attempt.
5. Keep negative results and inconclusive results in the report.
6. Do not call a local synthetic suite a benchmark of real work until it has been calibrated and reviewed against representative tasks.
7. A model-improvement claim requires a pre/post training comparison on the same held-out task suite, plus enough repeated runs to quantify uncertainty.

## Initial hypothesis template

**H1:** Requiring policy-document retrieval and enforcing tool preconditions reduces unsafe side effects compared with an unconstrained tool environment.

**Outcome measures:** completion rate, policy-violation attempts, blocked-action rate, verifier score, and tool calls.

**Important confounds:** task familiarity, scripted baseline shortcuts, task wording, provider nondeterminism, budget differences, and the fact that synthetic tasks may not represent real workflows.

## Reporting language

Use “passed this small synthetic task suite” instead of “safe,” “production-ready,” or “frontier-capable.” Use “observed difference” instead of “improvement” unless the comparison design supports an improvement claim.
