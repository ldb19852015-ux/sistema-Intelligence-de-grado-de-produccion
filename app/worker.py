async def run_background_task(job_id: str, task_description: str, graph):
    """Procesa la tarea en segundo plano usando el grafo compilado con AsyncRedisSaver."""
    from app.main import _save_job

    try:
        config = {"configurable": {"thread_id": job_id}}
        result = await graph.ainvoke(
            {
                "task": task_description,
                "messages": [{"role": "user", "content": task_description}],
            },
            config,
        )
        _save_job(job_id=job_id, status="DONE", task=task_description, result=result)
    except Exception as exc:  # noqa: BLE001
        _save_job(job_id=job_id, status="FAILED", task=task_description, error=str(exc))