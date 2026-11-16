import os
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from app.observability import init_observability

# Cargar las variables de entorno del archivo .env de forma segura
load_dotenv()

init_observability()
memory = MemorySaver()

# Instanciar el LLM de OpenAI
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)

# Función asíncrona para cargar el conocimiento local (RAG basado en archivos)
async def cargar_conocimiento_local_async():
    ruta_archivo = os.path.join("data", "conocimiento_charcuteria.md")
    if os.path.exists(ruta_archivo):
        with open(ruta_archivo, "r", encoding="utf-8") as f:
            return f.read()
    return "Base de datos estándar de Charcutería La Merced."

def build_agent_graph():
    workflow = StateGraph(dict)

    async def supervisor_node(state):
        messages = state.get("messages", [])
        if messages:
            last_msg = messages[-1]
            if isinstance(last_msg, dict):
                query = last_msg.get("content", "")
            else:
                query = getattr(last_msg, "content", str(last_msg))
        else:
            query = state.get("task", "")
        return {"query": query}

    async def insumos_agent_node(state):
        base_conocimiento = await cargar_conocimiento_local_async()
        query = state.get("query", "")
        
        prompt = f"""
        Eres el Agente de Insumos y Recetas de 'Charcutería La Merced'.
        Usa estrictamente la siguiente base de conocimiento técnica de la casa:
        {base_conocimiento}

        Analiza la siguiente solicitud específica del usuario y detalla los insumos, proporciones, tipo de tripa y tiempos requeridos:
        Solicitud: {query}
        """
        # Comunicación asíncrona con el LLM (ainvoke)
        response = await llm.ainvoke([
            SystemMessage(content="Eres un maestro charcutero experto en formulación de chacinados."),
            HumanMessage(content=prompt)
        ])
        return {"insumos_result": response.content}

    async def costos_agent_node(state):
        query = state.get("query", "")
        insumos = state.get("insumos_result", "")
        
        prompt = f"""
        Eres el Agente de Costos y Presupuestos de 'Charcutería La Merced'.
        Basado en el análisis de insumos anterior:
        {insumos}
        Para la solicitud del usuario: {query}
        Proporciona un desglose estimado de costos, merma y rendimiento comercial.
        """
        # Comunicación asíncrona con el LLM (ainvoke)
        response = await llm.ainvoke([
            SystemMessage(content="Eres un analista de costos especializado en producción artesanal."),
            HumanMessage(content=prompt)
        ])
        return {"costos_result": response.content}

    async def assistant_node(state):
        insumos = state.get("insumos_result", "")
        costos = state.get("costos_result", "")
        
        respuesta_final = (
            f"💬 **Asistente Charcutería La Merced:**\n\n"
            f"🥩 **Insumos y Receta:**\n{insumos}\n\n"
            f"💰 **Análisis de Costos:**\n{costos}\n\n"
            f"¿Te puedo ayudar con algo más para este lote?"
        )
        return {"final_response": respuesta_final}

    # Agregar nodos al grafo
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("insumos_agent", insumos_agent_node)
    workflow.add_node("costos_agent", costos_agent_node)
    workflow.add_node("assistant", assistant_node)

    # Definir flujo de ejecución
    workflow.set_entry_point("supervisor")
    workflow.add_edge("supervisor", "insumos_agent")
    workflow.add_edge("insumos_agent", "costos_agent")
    workflow.add_edge("costos_agent", "assistant")
    workflow.add_edge("assistant", END)

    return workflow.compile(checkpointer=memory)