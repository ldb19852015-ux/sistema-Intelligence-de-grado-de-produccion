from app.graph import build_agent_graph

agent_graph = build_agent_graph()

async def run_background_task(job_id: str, task_description: str):
    """
    Procesa la tarea en segundo plano utilizando el grafo multi-agente de forma asíncrona
    y actualiza el estado correspondiente en memoria.
    """
    from app.main import job_store  # Importación local para evitar referencias circulares
    
    try:
        config = {"configurable": {"thread_id": job_id}}
        # Invocación asíncrona del grafo con la consulta del usuario
        result = await agent_graph.ainvoke({"messages": [{"role": "user", "content": task_description}]}, config)
        
        # Guardar resultado exitoso
        job_store[job_id] = {
            "status": "DONE",
            "task": task_description,
            "result": str(result)
        }
    except Exception as e:
        # Guardar estado de error si algo falla
        job_store[job_id] = {
            "status": "FAILED",
            "task": task_description,
            "error": str(e)
        }