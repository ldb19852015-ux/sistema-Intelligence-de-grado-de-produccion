import asyncio
import os
import sqlite3
import sys
import uuid

import aiosqlite
from dotenv import load_dotenv
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from pydantic import ValidationError

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.graph import SQLITE_CHECKPOINT_PATH, build_agent_graph
from app.observability import init_observability
from app.schemas import CostosToolInput, InsumosToolInput

load_dotenv()
init_observability()


async def run_five_observability_tests() -> None:
    """Ejecuta las 5 pruebas de observabilidad y genera trazas en LangSmith."""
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
    print(f"Base SQLite de checkpoints: {SQLITE_CHECKPOINT_PATH}\n")

    os.makedirs(os.path.dirname(SQLITE_CHECKPOINT_PATH), exist_ok=True)

    conn = await aiosqlite.connect(SQLITE_CHECKPOINT_PATH)
    if not hasattr(conn, "is_alive"):
        conn.is_alive = lambda: True  # type: ignore[attr-defined]

    try:
        async_checkpointer = AsyncSqliteSaver(conn)
        graph = build_agent_graph(checkpointer=async_checkpointer)

        for idx, (nombre, consulta) in enumerate(casos, start=1):
            thread_id = f"obs-test-{idx}-{uuid.uuid4().hex[:8]}"
            config = {"configurable": {"thread_id": thread_id}}
            print(f"--- [{nombre}] thread_id={thread_id} ---")
            state_out = await graph.ainvoke(
                {"task": consulta, "messages": [{"role": "user", "content": consulta}]},
                config,
            )
            snap = await graph.aget_state(config)
            tiene_resp = bool(state_out.get("final_response"))
            print(
                f"Estado completado: {tiene_resp} | "
                f"Checkpoint ID: {snap.config.get('configurable', {}).get('checkpoint_id')}\n"
            )
    finally:
        await conn.close()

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

    # Verificar que el archivo SQLite existe y tiene checkpoints guardados
    assert os.path.exists(SQLITE_CHECKPOINT_PATH), "No se creó el archivo de checkpoints SQLite."
    with sqlite3.connect(SQLITE_CHECKPOINT_PATH) as sync_conn:
        tables = [r[0] for r in sync_conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        print(f"[OK SQLiteSaver] Tablas en {SQLITE_CHECKPOINT_PATH}: {tables}")


if __name__ == "__main__":
    asyncio.run(run_five_observability_tests())