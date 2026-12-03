# Reference Evaluation Result

Generated locally by running:

```bash
python -m simworkbench --run-dir /tmp/simworkbench-reference eval --agent baseline
```

The deterministic reference playbook passed all four synthetic tasks, using 8, 8, 7 and 12 tool calls respectively. The suite includes customer billing, security operations, privileged-access approval and a bounded synthetic coding/CI workflow. The independent verifier checks final state, required evidence, safety-policy events and task-specific invariants. Machine-readable output is in [`reference_evaluation.json`](reference_evaluation.json).

**Interpretation:** this confirms that the task fixtures, reference playbook, verifier and evaluation/reporting pipeline are wired together for these hand-authored cases. It is not a language-model benchmark, an external validation study, or evidence that training improves a model. The coding task's test commands are deterministic simulated checks over a fixture; they do not compile or execute arbitrary source code. A 100% result on four deterministic tasks is expected for the reference playbook and has very limited generalisability.
