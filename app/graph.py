import os
import re
import sqlite3
from typing import Literal, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, StateGraph

from app.observability import init_observability
from app.schemas import (
    CostosToolInput,
    CostosToolOutput,
    InsumosToolInput,
    InsumosToolOutput,
)
from app.tools import calcular_costos_tool, formular_insumos_tool

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SQLITE_CHECKPOINT_PATH = os.getenv(
    "SQLITE_CHECKPOINT_PATH",
    os.path.join(BASE_DIR, "data", "checkpoints.sqlite"),
)
os.makedirs(os.path.dirname(SQLITE_CHECKPOINT_PATH), exist_ok=True)

init_observability()

# Conexión SQLite durable para que los threads sobrevivan a reinicios del servidor
_sqlite_conn = sqlite3.connect(SQLITE_CHECKPOINT_PATH, check_same_thread=False)
checkpointer = SqliteSaver(_sqlite_conn)

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)


class AgentState(TypedDict, total=False):
    task: str
    messages: list
    query: str
    producto: Literal["bondiola", "chorizo_criollo", "jamon_cocido", "salame"]
    peso_kg: float
    base_calculo: Literal["inicial", "final"]
    insumos_data: dict
    costos_data: dict
    insumos_result: str
    costos_result: str
    final_response: str


def _detectar_producto_y_peso(texto: str) -> tuple[str, float, str]:
    """Extrae producto, peso y base de cálculo desde una consulta libre."""
    low = texto.lower()
    if "bondiola" in low:
        producto = "bondiola"
    elif "chorizo" in low:
        producto = "chorizo_criollo"
    elif "jamon" in low or "jamón" in low:
        producto = "jamon_cocido"
    else:
        producto = "salame"

    match = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:kg|kilos?|kilogramos?)", low)
    peso = float(match.group(1).replace(",", ".")) if match else 10.0
    if peso <= 0:
        peso = 10.0

    base = "final" if ("final" in low or "terminado" in low or "rendimiento" in low) else "inicial"
    return producto, peso, base


def build_agent_graph(checkpointer=checkpointer):
    workflow = StateGraph(AgentState)

    async def supervisor_node(state: AgentState):
        query = state.get("task", "")
        if not query:
            messages = state.get("messages", [])
            if messages:
                last_msg = messages[-1]
                query = (
                    last_msg.get("content", "")
                    if isinstance(last_msg, dict)
                    else getattr(last_msg, "content", str(last_msg))
                )
        producto, peso, base = _detectar_producto_y_peso(query)
        print(f"[NODO SUPERVISOR] Query: '{query}' -> producto={producto}, peso={peso}kg, base={base}")
        return {
            "query": query,
            "producto": producto,
            "peso_kg": peso,
            "base_calculo": base,
        }

    async def insumos_agent_node(state: AgentState):
        query = state.get("query", "")
        producto = state.get("producto", "salame")
        peso_kg = state.get("peso_kg", 10.0)
        base = state.get("base_calculo", "inicial")

        tool_input = InsumosToolInput(
            producto=producto,  # type: ignore[arg-type]
            peso_kg=peso_kg,
            base_calculo=base,  # type: ignore[arg-type]
            consulta_adicional=query,
        )
        raw_out = await formular_insumos_tool.ainvoke(tool_input.model_dump())
        validated_out = InsumosToolOutput(**raw_out)

        lineas_ing = "\n".join(
            f"- {ing.nombre} ({ing.porcentaje}%): {ing.cantidad_kg} kg ({ing.cantidad_g} g)"
            for ing in validated_out.ingredientes
        )
        texto = (
            f"Producto: {validated_out.producto} | Peso inicial: {validated_out.peso_inicial_kg} kg | "
            f"Peso final estimado: {validated_out.peso_final_estimado_kg} kg "
            f"(Rendimiento: {validated_out.rendimiento_porcentaje}%, Merma: {validated_out.merma_porcentaje}%)\n"
            f"Ingredientes:\n{lineas_ing}\n\n"
            f"Detalle RAG:\n{validated_out.resumen_rag}"
        )
        return {
            "insumos_data": validated_out.model_dump(),
            "insumos_result": texto,
        }

    async def costos_agent_node(state: AgentState):
        insumos_dict = state.get("insumos_data", {})
        producto = state.get("producto", "salame")
        peso_ini = float(insumos_dict.get("peso_inicial_kg", state.get("peso_kg", 10.0)))
        peso_fin = float(insumos_dict.get("peso_final_estimado_kg", peso_ini))
        insumos_resumen = state.get("insumos_result", "")

        tool_input = CostosToolInput(
            producto=producto,  # type: ignore[arg-type]
            peso_inicial_kg=peso_ini,
            peso_final_kg=peso_fin,
            margen_objetivo_porcentaje=35.0,
            insumos_resumen=insumos_resumen,
        )
        raw_out = await calcular_costos_tool.ainvoke(tool_input.model_dump())
        validated_out = CostosToolOutput(**raw_out)

        lineas_costos = "\n".join(
            f"- {item.insumo}: {item.cantidad_utilizada} {item.unidad_precio} "
            f"@ ${item.precio_unitario:,.2f} = ${item.subtotal:,.2f}"
            for item in validated_out.items
        )
        texto = (
            f"Desglose de costos:\n{lineas_costos}\n"
            f"- Costo total elaboración: ${validated_out.costo_total_elaboracion:,.2f}\n"
            f"- Costo por kg elaborado: ${validated_out.costo_por_kg_elaborado:,.2f}\n"
            f"- Costo por kg terminado: ${validated_out.costo_por_kg_terminado:,.2f}\n"
            f"- Precio de venta sugerido (kg terminado): ${validated_out.precio_venta_sugerido_kg:,.2f}\n\n"
            f"Análisis RAG:\n{validated_out.resumen_costos}"
        )
        return {
            "costos_data": validated_out.model_dump(),
            "costos_result": texto,
        }

    async def assistant_node(state: AgentState):
        insumos = state.get("insumos_result", "")
        costos = state.get("costos_result", "")

        prompt = (
            f"Consolidá en un informe claro y bien presentado para Charcutería La Merced:\n\n"
            f"INSUMOS:\n{insumos}\n\nCOSTOS:\n{costos}"
        )
        resp = await llm.ainvoke(
            [
                SystemMessage(content="Eres el asistente técnico-financiero de Charcutería La Merced."),
                HumanMessage(content=prompt),
            ]
        )

        respuesta_final = (
            f"💬 **Asistente Charcutería La Merced:**\n\n"
            f"🥩 **Insumos y Receta (RAG + Pydantic):**\n{insumos}\n\n"
            f"💰 **Análisis de Costos y Márgenes (RAG + Pydantic):**\n{costos}\n\n"
            f"📌 **Síntesis Ejecutiva:**\n{resp.content}\n\n"
            f"¿Te puedo ayudar con algo más para este lote?"
        )
        return {"final_response": respuesta_final}

    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("insumos_agent", insumos_agent_node)
    workflow.add_node("costos_agent", costos_agent_node)
    workflow.add_node("assistant", assistant_node)

    workflow.set_entry_point("supervisor")
    workflow.add_edge("supervisor", "insumos_agent")
    workflow.add_edge("insumos_agent", "costos_agent")
    workflow.add_edge("costos_agent", "assistant")
    workflow.add_edge("assistant", END)

    return workflow.compile(checkpointer=checkpointer)