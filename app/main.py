from contextlib import asynccontextmanager
import json
import os
import sqlite3
import uuid
from typing import Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from langgraph.checkpoint.redis.aio import AsyncRedisSaver
from pydantic import BaseModel, Field

from app.graph import REDIS_URL, build_agent_graph
from app.worker import run_background_task

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOBS_DB_PATH = os.getenv("JOBS_DB_PATH", os.path.join(BASE_DIR, "data", "jobs_store.sqlite"))
os.makedirs(os.path.dirname(JOBS_DB_PATH), exist_ok=True)


def _init_jobs_db() -> None:
    with sqlite3.connect(JOBS_DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                job_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                task TEXT NOT NULL,
                result_json TEXT,
                error TEXT
            )
            """
        )
        conn.commit()


def _save_job(
    job_id: str,
    status: str,
    task: str,
    result: Optional[dict | str] = None,
    error: Optional[str] = None,
) -> None:  # noqa: UP045
    _init_jobs_db()
    result_str = json.dumps(result, ensure_ascii=False) if result is not None else None
    with sqlite3.connect(JOBS_DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO jobs (job_id, status, task, result_json, error)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(job_id) DO UPDATE SET
                status = excluded.status,
                task = excluded.task,
                result_json = excluded.result_json,
                error = excluded.error
            """,
            (job_id, status, task, result_str, error),
        )
        conn.commit()


def _get_job(job_id: str) -> dict | None:
    _init_jobs_db()
    with sqlite3.connect(JOBS_DB_PATH) as conn:
        row = conn.execute(
            "SELECT job_id, status, task, result_json, error FROM jobs WHERE job_id = ?",
            (job_id,),
        ).fetchone()
    if not row:
        return None
    parsed_result = None
    if row[3]:
        try:
            parsed_result = json.loads(row[3])
        except json.JSONDecodeError:
            parsed_result = row[3]
    return {
        "job_id": row[0],
        "status": row[1],
        "task": row[2],
        "result": parsed_result,
        "error": row[4],
    }


class TaskRequest(BaseModel):
    task: str = Field(..., min_length=2, description="Descripción del lote o consulta de producción.")


class ApprovalRequest(BaseModel):
    approved: bool = Field(..., description="Confirma si se aprueba la ejecución del lote.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    _init_jobs_db()
    async with AsyncRedisSaver.from_conn_string(REDIS_URL) as saver:
        await saver.asetup()
        app.state.graph = build_agent_graph(checkpointer=saver)
        yield


app = FastAPI(title="API Multi-Agente - Charcutería La Merced", version="1.2.0", lifespan=lifespan)


@app.post("/tasks/")
async def create_task(request_body: TaskRequest, request: Request, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    _save_job(job_id=job_id, status="PENDING", task=request_body.task)
    background_tasks.add_task(run_background_task, job_id, request_body.task, request.app.state.graph)
    return {
        "job_id": job_id,
        "status": "PENDING",
        "message": "Tarea encolada correctamente en segundo plano con persistencia en Redis.",
    }


@app.get("/tasks/{job_id}")
async def get_task_status(job_id: str):
    job_data = _get_job(job_id)
    if not job_data:
        raise HTTPException(status_code=404, detail="Trabajo no encontrado.")
    return job_data


@app.post("/tasks/{job_id}/approve")
async def approve_task(job_id: str, approval: ApprovalRequest, request: Request):
    job_data = _get_job(job_id)
    if not job_data:
        raise HTTPException(status_code=404, detail="Trabajo no encontrado.")
    if not approval.approved:
        _save_job(job_id=job_id, status="REJECTED", task=job_data["task"], result={"approved": False})
        return {"job_id": job_id, "status": "rejected", "approved": False}

    task_description = job_data.get("task") or "20 kg de salame"
    config = {"configurable": {"thread_id": job_id}}
    agent_graph = request.app.state.graph

    try:
        state_snapshot = await agent_graph.aget_state(config)
        existing_values = state_snapshot.values if state_snapshot else {}
        if existing_values and existing_values.get("final_response"):
            _save_job(job_id=job_id, status="DONE", task=task_description, result=existing_values)
            return {"job_id": job_id, "status": "success", "result": existing_values}

        input_data = {
            "task": task_description,
            "messages": [{"role": "user", "content": task_description}],
        }
        result = await agent_graph.ainvoke(input_data, config)
        _save_job(job_id=job_id, status="DONE", task=task_description, result=result)
        return {"job_id": job_id, "status": "success", "result": result}
    except Exception as exc:  # noqa: BLE001
        _save_job(job_id=job_id, status="FAILED", task=task_description, error=str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc