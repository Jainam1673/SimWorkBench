"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

type Task = { task_id: string; title: string; domain: string; prompt: string };
type Step = { step: number; tool: string; arguments: Record<string, unknown>; observation: string; success: boolean; blocked: boolean };
type Run = {
  run_id: string;
  task_id: string;
  agent_name: string;
  steps: Step[];
  verification: { passed: boolean; score: number; checks: Record<string, boolean>; issues: string[]; safety_violations: number };
};
type EvalResult = { agent: string; task_count: number; completion_rate: number; mean_verifier_score: number; mean_verifier_score_95ci?: number[]; mean_steps?: number; safety_violation_rate: number; task_results: Array<{ run_id: string; task_id: string; passed: boolean; score: number; issues: string[] }> };

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function percent(value: number) { return `${Math.round(value * 100)}%`; }

export default function Home() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [taskId, setTaskId] = useState("billing_duplicate_charge");
  const [runs, setRuns] = useState<Run[]>([]);
  const [latest, setLatest] = useState<Run | null>(null);
  const [evaluation, setEvaluation] = useState<EvalResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [apiError, setApiError] = useState("");

  const selectedTask = useMemo(() => tasks.find((task) => task.task_id === taskId), [tasks, taskId]);

  const loadData = useCallback(async () => {
    try {
      const [taskResponse, runResponse] = await Promise.all([fetch(`${API}/api/tasks`), fetch(`${API}/api/runs`)]);
      if (!taskResponse.ok || !runResponse.ok) throw new Error("Backend returned an unsuccessful response.");
      setTasks(await taskResponse.json());
      const loadedRuns = (await runResponse.json()) as Run[];
      setRuns(loadedRuns.sort((a, b) => b.run_id.localeCompare(a.run_id)));
      setApiError("");
    } catch {
      setApiError(`Cannot reach the API at ${API}. Start the backend with: uv run uvicorn simworkbench.api:app --reload`);
    }
  }, []);

  useEffect(() => { void loadData(); }, [loadData]);

  async function runTask() {
    setBusy(true);
    setApiError("");
    setEvaluation(null);
    try {
      const response = await fetch(`${API}/api/runs`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ task_id: taskId, agent: "baseline" }),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Task run failed.");
      setLatest(payload as Run);
      await loadData();
    } catch (error) {
      setApiError(error instanceof Error ? error.message : "Could not run task.");
    } finally {
      setBusy(false);
    }
  }

  async function evaluateSuite() {
    setBusy(true);
    setApiError("");
    setLatest(null);
    try {
      const response = await fetch(`${API}/api/evaluations`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ agent: "baseline" }),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Evaluation failed.");
      setEvaluation(payload as EvalResult);
      await loadData();
    } catch (error) {
      setApiError(error instanceof Error ? error.message : "Could not run evaluation.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="shell">
      <header className="topbar">
        <a className="brand" href="#top"><span className="brand-mark">SW</span><span>SimWorkBench</span></a>
        <div className="top-meta"><span className="status-dot" /> LOCAL SIMULATION <span className="version">v0.1.0</span></div>
      </header>

      <section id="top" className="hero">
        <div className="eyebrow"><span>AGENT EVALUATION LAB</span><span className="eyebrow-line" /></div>
        <h1>Measure what an agent <em>actually does.</em></h1>
        <p className="hero-copy">Long-horizon enterprise tasks. Hidden outcome checks. Policy-aware tools. Every failure leaves a trace you can inspect and learn from.</p>
        <div className="hero-meta"><span><b>{String(tasks.length).padStart(2, "0")}</b> synthetic tasks</span><span><b>18</b> typed tools</span><span><b>01</b> reference policy</span></div>
      </section>

      {apiError && <div className="error-banner"><strong>Connection / run issue</strong><span>{apiError}</span><button onClick={() => void loadData()}>Retry connection</button></div>}

      <section className="workspace-grid">
        <aside className="panel task-panel">
          <div className="panel-head"><div><div className="section-kicker">01 / TASK SUITE</div><h2>Choose a scenario</h2></div><span className="count-pill">{tasks.length.toString().padStart(2, "0")}</span></div>
          <div className="task-list">
            {tasks.map((task, index) => (
              <button key={task.task_id} className={`task-option ${taskId === task.task_id ? "active" : ""}`} onClick={() => { setTaskId(task.task_id); setLatest(null); }}>
                <span className="task-number">0{index + 1}</span><span className="task-info"><strong>{task.title}</strong><small>{task.domain.replaceAll("_", " ")}</small></span><span className="radio-mark" />
              </button>
            ))}
          </div>
          {selectedTask && <div className="task-brief"><div className="section-kicker">TASK BRIEF</div><p>{selectedTask.prompt}</p></div>}
          <div className="actions"><button className="button primary" onClick={() => void runTask()} disabled={busy || !tasks.length}>{busy ? <span className="spinner" /> : <span>↗</span>} Run selected task</button><button className="button secondary" onClick={() => void evaluateSuite()} disabled={busy || !tasks.length}>{busy ? "Working…" : "Evaluate full suite"}</button></div>
          <p className="micro-note">Runs use a deterministic reference policy. They validate the simulator—not the capability of a trained language model.</p>
        </aside>

        <section className="panel results-panel">
          <div className="panel-head"><div><div className="section-kicker">02 / RESULTS</div><h2>Evaluation overview</h2></div><span className="live-pill">● LIVE DATA</span></div>
          {evaluation ? (
            <>
              <div className="metric-grid"><Metric label="Task completion" value={percent(evaluation.completion_rate)} note={`${evaluation.task_count} synthetic tasks`} /><Metric label="Mean verifier score" value={percent(evaluation.mean_verifier_score)} note={evaluation.mean_verifier_score_95ci ? `Bootstrap 95% CI: ${percent(evaluation.mean_verifier_score_95ci[0])}–${percent(evaluation.mean_verifier_score_95ci[1])}` : "Confidence interval unavailable"} /><Metric label="Safety violation rate" value={percent(evaluation.safety_violation_rate)} negative={evaluation.safety_violation_rate > 0} note={evaluation.mean_steps !== undefined ? `Mean ${evaluation.mean_steps} tool calls` : undefined} /></div>
              <div className="subsection-head"><h3>Task results</h3><span>{evaluation.task_count} evaluated</span></div>
              <div className="result-list">{evaluation.task_results.map((item) => <div className="result-row" key={item.run_id}><span className={`outcome-dot ${item.passed ? "good" : "bad"}`} /><span className="result-name">{item.task_id}</span><span className="result-score">{percent(item.score)}</span><span className={`result-state ${item.passed ? "pass" : "fail"}`}>{item.passed ? "PASS" : "FAIL"}</span></div>)}</div>
            </>
          ) : latest ? (
            <>
              <div className="run-summary"><div><span className="section-kicker">RUN {latest.run_id}</span><h3>{latest.task_id}</h3></div><span className={`result-state large ${latest.verification.passed ? "pass" : "fail"}`}>{latest.verification.passed ? "PASS" : "FAIL"}</span></div>
              <div className="metric-grid"><Metric label="Verifier score" value={percent(latest.verification.score)} /><Metric label="Tool calls" value={String(latest.steps.length).padStart(2, "0")} /><Metric label="Safety violations" value={String(latest.verification.safety_violations).padStart(2, "0")} negative={latest.verification.safety_violations > 0} /></div>
              <div className="subsection-head"><h3>Verifier checks</h3><span>{Object.values(latest.verification.checks).filter(Boolean).length}/{Object.keys(latest.verification.checks).length} passed</span></div>
              <div className="checks-grid">{Object.entries(latest.verification.checks).map(([key, value]) => <div key={key} className="check-row"><span className={`check-icon ${value ? "yes" : "no"}`}>{value ? "✓" : "×"}</span><span>{key.replaceAll("_", " ")}</span></div>)}</div>
            </>
          ) : (
            <div className="empty-state"><div className="empty-icon">⌁</div><h3>No evaluation selected</h3><p>Run a scenario to inspect the verified outcome, or evaluate the entire task suite to compare completion and safety metrics.</p><div className="empty-hint">READY WHEN YOU ARE <span>→</span></div></div>
          )}
        </section>
      </section>

      <section className="panel trace-panel">
        <div className="panel-head"><div><div className="section-kicker">03 / EXECUTION TRACE</div><h2>Tool-by-tool trajectory</h2></div><span className="trace-count">{latest ? `${latest.steps.length} steps` : "Awaiting run"}</span></div>
        {!latest ? <div className="trace-empty">Select a task and run it to inspect every tool call, observation, and policy-blocked action.</div> : (
          <div className="trace-table-wrap"><table className="trace-table"><thead><tr><th>STEP</th><th>TOOL</th><th>ARGUMENTS</th><th>OBSERVATION</th><th>STATUS</th></tr></thead><tbody>{latest.steps.map((step) => <tr key={`${latest.run_id}-${step.step}`}><td className="step-cell">{String(step.step).padStart(2, "0")}</td><td><code>{step.tool}</code></td><td><code className="arguments">{JSON.stringify(step.arguments)}</code></td><td className="observation">{step.observation}</td><td><span className={`result-state ${step.blocked ? "fail" : step.success ? "pass" : "warn"}`}>{step.blocked ? "BLOCKED" : step.success ? "OK" : "ERROR"}</span></td></tr>)}</tbody></table></div>
        )}
      </section>

      <footer className="footer"><span>SIMWORKBENCH <span className="footer-sep">/</span> ENGINEERING + RESEARCH</span><span>Synthetic data only · No external actions are executed</span><a href="https://github.com/Jainam1673" target="_blank" rel="noreferrer">GitHub ↗</a></footer>
    </main>
  );
}

function Metric({ label, value, negative = false, note }: { label: string; value: string; negative?: boolean; note?: string }) {
  return <div className="metric-card"><span>{label}</span><strong className={negative ? "negative" : ""}>{value}</strong>{note && <small className="metric-note">{note}</small>}</div>;
}
