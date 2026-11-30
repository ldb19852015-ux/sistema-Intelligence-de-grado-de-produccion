from app.graph import build_agent_graph

agent_graph = build_agent_graph()


async def run_background_task(job_id: str, task_description: str):
    """Procesa la tarea en segundo plano usando el grafo con checkpointer SqliteSaver."""
    from app.main import _save_job

    try:
        config = {"configurable": {"thread_id": job_id}}
        result = await agent_graph.ainvoke(
            {
                "task": task_description,
                "messages": [{"role": "user", "content": task_description}],
            },
            config,
        )
        _save_job(job_id=job_id, status="DONE", task=task_description, result=result)
    except Exception as e:  # noqa: BLE001
        _save_job(job_id=job_id, status="FAILED", task=task_description, error=str(e))