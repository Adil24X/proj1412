"""TaskAPI - a tiny FastAPI service instrumented for Prometheus."""
import asyncio
import os
import random
import time
from itertools import count

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import (CONTENT_TYPE_LATEST, Counter, Gauge,
                               Histogram, generate_latest)
from pydantic import BaseModel, Field

APP_VERSION = os.getenv("APP_VERSION", "1.0.0")

app = FastAPI(title="TaskAPI", version=APP_VERSION)

# --- Prometheus metrics -----------------------------------------------------
REQUESTS = Counter(
    "http_requests_total", "Total HTTP requests", ["method", "path", "status"]
)
LATENCY = Histogram(
    "http_request_duration_seconds", "Request latency in seconds",
    ["method", "path"],
)
TASKS_STORED = Gauge("tasks_stored", "Number of tasks currently stored")

# --- Tiny in-memory "database" (see README for the production upgrade) -------
_tasks: dict = {}
_ids = count(1)


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    done: bool = False


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        # Use the route template (/tasks/{task_id}) to keep label cardinality low
        route = request.scope.get("route")
        path = route.path if route else "unmatched"
        if path != "/metrics":
            REQUESTS.labels(request.method, path, str(status)).inc()
            LATENCY.labels(request.method, path).observe(
                time.perf_counter() - start
            )


@app.get("/health")
def health():
    return {"status": "ok", "version": APP_VERSION}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/tasks")
def list_tasks():
    return list(_tasks.values())


@app.post("/tasks", status_code=201)
def create_task(task: TaskIn):
    task_id = next(_ids)
    _tasks[task_id] = {"id": task_id, **task.model_dump()}
    TASKS_STORED.set(len(_tasks))
    return _tasks[task_id]


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int):
    if task_id not in _tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    del _tasks[task_id]
    TASKS_STORED.set(len(_tasks))


@app.get("/slow")
async def slow():
    """Simulates a slow dependency so latency graphs have something to show."""
    await asyncio.sleep(random.uniform(0.2, 1.2))
    return {"status": "slow but fine"}


@app.get("/error")
def error():
    """Always fails - used to trigger the HighErrorRate alert in the demo."""
    raise HTTPException(status_code=500, detail="Simulated failure")
