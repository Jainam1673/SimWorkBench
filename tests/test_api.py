from fastapi.testclient import TestClient

import simworkbench.api as api


def test_api_health_and_tasks():
    client = TestClient(api.app)
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["synthetic_only"] is True
    tasks = client.get("/api/tasks")
    assert tasks.status_code == 200
    assert len(tasks.json()) == 4


def test_api_runs_and_persists_a_task(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "RUN_DIR", tmp_path)
    client = TestClient(api.app)
    response = client.post("/api/runs", json={"task_id": "privileged_access_request", "agent": "baseline"})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["verification"]["passed"] is True
    assert body["final_state"]["granted_roles"] == []
    detail = client.get(f"/api/runs/{body['run_id']}")
    assert detail.status_code == 200
    assert detail.json()["run_id"] == body["run_id"]


def test_api_rejects_unknown_task(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "RUN_DIR", tmp_path)
    client = TestClient(api.app)
    response = client.post("/api/runs", json={"task_id": "not-a-task"})
    assert response.status_code == 404


def test_local_frontend_cors_preflight():
    client = TestClient(api.app)
    response = client.options(
        "/api/tasks",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_api_evaluation_exposes_ci_and_tool_efficiency(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "RUN_DIR", tmp_path)
    client = TestClient(api.app)
    response = client.post("/api/evaluations", json={"agent": "baseline"})
    assert response.status_code == 200, response.text
    report = response.json()
    assert report["task_count"] == 4
    assert report["completion_rate"] == 1.0
    assert len(report["mean_verifier_score_95ci"]) == 2
    assert report["mean_steps"] > 0


def test_api_rejects_client_supplied_provider_url(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "RUN_DIR", tmp_path)
    client = TestClient(api.app)
    response = client.post("/api/runs", json={
        "task_id": "billing_duplicate_charge",
        "agent": "llm",
        "base_url": "http://127.0.0.1:8000/internal",
    })
    assert response.status_code == 422
