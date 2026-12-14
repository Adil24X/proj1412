import pytest
from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def clean_state():
    main._tasks.clear()
    yield
    main._tasks.clear()


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_create_list_delete_task():
    created = client.post("/tasks", json={"title": "write docs"})
    assert created.status_code == 201
    task_id = created.json()["id"]

    assert len(client.get("/tasks").json()) == 1

    assert client.delete(f"/tasks/{task_id}").status_code == 204
    assert client.get("/tasks").json() == []


def test_delete_missing_task_returns_404():
    assert client.delete("/tasks/9999").status_code == 404


def test_validation_rejects_empty_title():
    assert client.post("/tasks", json={"title": ""}).status_code == 422


def test_error_endpoint_is_counted_in_metrics():
    assert client.get("/error").status_code == 500
    body = client.get("/metrics").text
    assert 'http_requests_total{method="GET",path="/error",status="500"}' in body
