import uuid

from fastapi import BackgroundTasks, FastAPI, HTTPException
from pydantic import BaseModel

from app.graph import build_agent_graph
from app.worker import run_background_task

app = FastAPI(title="API Multi-Agente - Charcutería La Merced", version="1.0.0")

# Almacenamiento en memoria RAM para las tareas en entorno local
job_store: dict[str, dict] = {}

agent_graph = build_agent_graph()

class TaskRequest(BaseModel):
    task: str

class ApprovalRequest(BaseModel):
    approved: bool

@app.post("/tasks/")
async def create_task(request: TaskRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    
    # Registrar estado inicial PENDING en memoria
    job_store[job_id] = {"status": "PENDING", "task": request.task}
    
    # Encolar la tarea en segundo plano sin bloquear
    background_tasks.add_task(run_background_task, job_id, request.task)
    
    return {"job_id": job_id, "status": "PENDING", "message": "Tarea encolada correctamente en segundo plano."}

@app.get("/tasks/{job_id}")
async def get_task_status(job_id: str):
    job_data = job_store.get(job_id)
    if not job_data:
        raise HTTPException(status_code=404, detail="Trabajo no encontrado.")
    return job_data

@app.post("/tasks/{job_id}/approve")
async def approve_task(job_id: str, approval: ApprovalRequest):
    job_data = job_store.get(job_id)
    if not job_data:
        raise HTTPException(status_code=404, detail="Trabajo no encontrado.")
    
    # Recuperamos la tarea original guardada al encolar para no perder la query
    task_description = job_data.get("task", "Salame")
    config = {"configurable": {"thread_id": job_id}}
    
    try:
        # Invocación asíncrona pasando la tarea original intacta
        input_data = {
            "task": task_description,
            "messages": [{"role": "user", "content": task_description}]
        }
        result = await agent_graph.ainvoke(input_data, config)
        
        job_store[job_id] = {"status": "DONE", "result": result}
        return {"job_id": job_id, "status": "success", "result": result}
    except Exception as e:  # noqa: BLE001
        job_store[job_id] = {"status": "FAILED", "error": str(e)}
        raise HTTPException(status_code=400, detail=str(e))