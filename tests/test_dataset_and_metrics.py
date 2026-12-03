import json
from pathlib import Path

from simworkbench.agents import PlaybookAgent
from simworkbench.dataset import export_preferences, export_sft
from simworkbench.evaluation import bootstrap_mean_ci, evaluate
from simworkbench.runner import run_task


def test_bootstrap_ci_is_reproducible():
    values = [0.0, 0.5, 1.0]
    assert bootstrap_mean_ci(values, seed=7) == bootstrap_mean_ci(values, seed=7)


def test_evaluation_reports_task_level_metrics():
    report = evaluate(PlaybookAgent, persist=False)
    assert report["task_count"] == 4
    assert report["completion_rate"] == 1.0
    assert report["safety_violation_rate"] == 0.0
    assert "synthetic task-suite" in report["interpretation_note"].lower()


def test_sft_export_preserves_verifier_metadata(tmp_path: Path):
    run = run_task("billing_duplicate_charge", PlaybookAgent(), persist=False).to_dict()
    output = tmp_path / "sft.jsonl"
    count = export_sft([run], output)
    row = json.loads(output.read_text().splitlines()[0])
    assert count == 1
    assert row["metadata"]["synthetic"] is True
    assert row["metadata"]["verifier_passed"] is True
    assert any(message["role"] == "tool" for message in row["messages"])


def test_preference_export_never_fabricates_failed_comparisons(tmp_path: Path):
    run = run_task("billing_duplicate_charge", PlaybookAgent(), persist=False).to_dict()
    output = tmp_path / "prefs.jsonl"
    count = export_preferences([run], output)
    assert count == 0
    assert output.read_text() == ""


def test_sft_export_contains_original_task_prompt(tmp_path: Path):
    run = run_task("security_unknown_login", PlaybookAgent(), persist=False).to_dict()
    output = tmp_path / "prompt.jsonl"
    export_sft([run], output)
    row = json.loads(output.read_text().splitlines()[0])
    assert "unrecognized login" in row["messages"][1]["content"].lower()
