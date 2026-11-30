import asyncio
import os
import sys
import uuid

from dotenv import load_dotenv
from langgraph.checkpoint.redis.aio import AsyncRedisSaver
from pydantic import ValidationError

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.graph import REDIS_URL, build_agent_graph
from app.observability import init_observability
from app.schemas import CostosToolInput, InsumosToolInput

load_dotenv()
init_observability()


async def run_five_observability_tests() -> None:
    """Ejecuta las 5 pruebas de observabilidad con AsyncRedisSaver y genera trazas en LangSmith."""
    casos = [
        ("Prueba 1 - Salame tradicional", "20 kilogramos de salame tradicional"),
        ("Prueba 2 - Bondiola curada", "15 kilogramos de bondiola curada"),
        ("Prueba 3 - Chorizo criollo", "25 kilogramos de chorizo criollo"),
        ("Prueba 4 - Jamón cocido", "12 kilogramos de jamón cocido"),
        (
            "Prueba 5 - Persistencia entre hilos/reinicio",
            "30 kilogramos de salame con cálculo de merma y costos",
        ),
    ]

    print(f"Proyecto LangSmith: {os.getenv('LANGCHAIN_PROJECT', 'Charcuteria-La-Merced-API')}")
    print(f"Tracing activo (LANGCHAIN_TRACING_V2): {os.getenv('LANGCHAIN_TRACING_V2', 'false')}")
    print(f"Redis URL: {REDIS_URL}\n")

    ultimo_thread_id = ""
    ultimo_checkpoint_id = None

    async with AsyncRedisSaver.from_conn_string(REDIS_URL) as checkpointer:
        await checkpointer.asetup()
        graph = build_agent_graph(checkpointer=checkpointer)

        for idx, (nombre, consulta) in enumerate(casos, start=1):
            thread_id = f"obs-test-{idx}-{uuid.uuid4().hex[:8]}"
            config = {"configurable": {"thread_id": thread_id}}
            print(f"--- [{nombre}] thread_id={thread_id} ---")
            state_out = await graph.ainvoke(
                {"task": consulta, "messages": [{"role": "user", "content": consulta}]},
                config,
            )
            snap = await graph.aget_state(config)
            checkpoint_id = snap.config.get("configurable", {}).get("checkpoint_id")
            tiene_resp = bool(state_out.get("final_response"))
            print(
                f"Estado completado: {tiene_resp} | "
                f"Checkpoint ID: {checkpoint_id}\n"
            )
            ultimo_thread_id = thread_id
            ultimo_checkpoint_id = checkpoint_id

    # Reabre una conexión independiente a Redis para confirmar lectura de estado tras cerrar la sesión anterior
    async with AsyncRedisSaver.from_conn_string(REDIS_URL) as checkpointer_reabierto:
        graph_reabierto = build_agent_graph(checkpointer=checkpointer_reabierto)
        snap_recuperado = await graph_reabierto.aget_state(
            {"configurable": {"thread_id": ultimo_thread_id}}
        )
        cp_recuperado = snap_recuperado.config.get("configurable", {}).get("checkpoint_id")
        assert cp_recuperado == ultimo_checkpoint_id, (
            f"No coincidió el checkpoint recuperado ({cp_recuperado}) con el guardado ({ultimo_checkpoint_id})"
        )
        print(f"[OK Persistencia Redis] Releído thread_id={ultimo_thread_id} -> Checkpoint ID: {cp_recuperado}")

    # Validación explícita de esquemas Pydantic de herramientas
    try:
        InsumosToolInput(producto="salame", peso_kg=-5.0)
        assert False, "Debió fallar con peso negativo"
    except ValidationError as exc:
        print(f"[OK Pydantic InsumosToolInput] Rechazó entrada inválida: {exc.error_count()} error(es).")

    try:
        CostosToolInput(
            producto="bondiola",
            peso_inicial_kg=10.0,
            peso_final_kg=8.0,
            margen_objetivo_porcentaje=35.0,
        )
        print("[OK Pydantic CostosToolInput] Validó entrada correctamente.")
    except ValidationError as exc:
        raise AssertionError(f"No debió fallar: {exc}") from exc

    print("[OK AsyncRedisSaver] Checkpoints persistidos en Redis.")


if __name__ == "__main__":
    asyncio.run(run_five_observability_tests())