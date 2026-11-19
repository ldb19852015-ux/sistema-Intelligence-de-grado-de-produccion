import asyncio
import os
from typing import TypedDict

from dotenv import load_dotenv
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_community.vectorstores import Chroma
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from app.observability import init_observability

# Cargar variables de entorno
load_dotenv()
init_observability()
memory = MemorySaver()

# Instanciar LLM y Embeddings
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR_INSUMOS = os.path.join(BASE_DIR, "data", "vector_db_insumos")
DB_DIR_COSTOS = os.path.join(BASE_DIR, "data", "vector_db_costos")

# Esquema explícito del Estado para que LangGraph no descarte variables entre nodos
class AgentState(TypedDict, total=False):
    task: str
    messages: list
    query: str
    insumos_result: str
    costos_result: str
    final_response: str

def _inicializar_vector_store(data_path, persist_dir):
    """Carga los documentos .md, aplica chunking y genera o carga el vector store de forma persistente."""
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=600, chunk_overlap=100)
    
    # 1. Si ya existe la base vectorial, la cargamos directamente
    if os.path.exists(persist_dir) and len(os.listdir(persist_dir)) > 0:
        print(f"[RAG] Cargando Chroma existente desde: {persist_dir}")
        return Chroma(persist_directory=persist_dir, embedding_function=embeddings)
    
    # 2. Si no existe, indexamos los .md de la carpeta
    print(f"[RAG] Indexando documentos .md desde: {data_path}")
    if not os.path.exists(data_path):
        print(f"[ERROR RAG] La carpeta no existe: {data_path}")
        return None

    loader = DirectoryLoader(
        data_path, 
        glob="**/*.md", 
        loader_cls=TextLoader, 
        loader_kwargs={"encoding": "utf-8"}
    )
    docs = loader.load()
    print(f"[RAG] Documentos cargados: {len(docs)}")
    
    if not docs:
        return None
        
    chunks = text_splitter.split_documents(docs)
    print(f"[RAG] Chunks generados: {len(chunks)}")
    vector_store = Chroma.from_documents(chunks, embeddings, persist_directory=persist_dir)
    return vector_store

async def obtener_recuperador_insumos():
    ruta_dir = os.path.join(BASE_DIR, "data", "insumos")
    vector_store = await asyncio.to_thread(_inicializar_vector_store, ruta_dir, DB_DIR_INSUMOS)
    return vector_store.as_retriever(search_kwargs={"k": 4}) if vector_store else None

async def obtener_recuperador_costos():
    ruta_dir = os.path.join(BASE_DIR, "data", "costos")
    vector_store = await asyncio.to_thread(_inicializar_vector_store, ruta_dir, DB_DIR_COSTOS)
    return vector_store.as_retriever(search_kwargs={"k": 4}) if vector_store else None

def build_agent_graph():
    workflow = StateGraph(AgentState)

    async def supervisor_node(state: AgentState):
        query = state.get("task", "")
        if not query:
            messages = state.get("messages", [])
            if messages:
                last_msg = messages[-1]
                query = last_msg.get("content", "") if isinstance(last_msg, dict) else getattr(last_msg, "content", str(last_msg))
        print(f"[NODO SUPERVISOR] Query recibida: {query}")
        return {"query": query}

    async def insumos_agent_node(state: AgentState):
        query = state.get("query", "")
        retriever = await obtener_recuperador_insumos()
        
        contexto = "No se encontraron documentos de insumos."
        if retriever:
            docs_relacionados = await asyncio.to_thread(retriever.invoke, query)
            print(f"[NODO INSUMOS] Chunks recuperados: {len(docs_relacionados)}")
            contexto = "\n\n---\n\n".join([d.page_content for d in docs_relacionados])

        prompt = f"""
        Eres el Agente de Insumos y Recetas de 'Charcutería La Merced'.
        Usa estrictamente los siguientes fragmentos recuperados por similitud vectorial (RAG):
        {contexto}

        Solicitud del cliente: {query}
        Detalla los insumos exactos, proporciones por kg, tipo de tripa y tiempos requeridos.
        """
        response = await llm.ainvoke([
            SystemMessage(content="Eres un maestro charcutero experto en formulación de chacinados."),
            HumanMessage(content=prompt)
        ])
        return {"insumos_result": response.content}

    async def costos_agent_node(state: AgentState):
        query = state.get("query", "")
        insumos = state.get("insumos_result", "")
        retriever = await obtener_recuperador_costos()
        
        contexto_costos = "No se encontraron documentos de costos."
        if retriever:
            docs_relacionados = await asyncio.to_thread(retriever.invoke, query)
            print(f"[NODO COSTOS] Chunks recuperados: {len(docs_relacionados)}")
            contexto_costos = "\n\n---\n\n".join([d.page_content for d in docs_relacionados])

        prompt = f"""
        Eres el Agente de Costos y Presupuestos de 'Charcutería La Merced'.
        Usa estrictamente los siguientes fragmentos recuperados de costos (RAG):
        {contexto_costos}

        Basado en el análisis de insumos anterior:
        {insumos}
        Para la solicitud del usuario: {query}
        Proporciona un desglose detallado de costos unitarios, costo total de elaboración, costo por kg terminado y rendimiento comercial basándote en los datos reales.
        """
        response = await llm.ainvoke([
            SystemMessage(content="Eres un analista de costos especializado en producción artesanal de chacinados."),
            HumanMessage(content=prompt)
        ])
        return {"costos_result": response.content}

    async def assistant_node(state: AgentState):
        insumos = state.get("insumos_result", "")
        costos = state.get("costos_result", "")
        
        respuesta_final = (
            f"💬 **Asistente Charcutería La Merced:**\n\n"
            f"🥩 **Insumos y Receta (RAG Vectorial):**\n{insumos}\n\n"
            f"💰 **Análisis de Costos (RAG Vectorial):**\n{costos}\n\n"
            f"¿Te puedo ayudar con algo más para este lote?"
        )
        return {"final_response": respuesta_final}

    # Definir nodos y flujo del grafo
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("insumos_agent", insumos_agent_node)
    workflow.add_node("costos_agent", costos_agent_node)
    workflow.add_node("assistant", assistant_node)

    workflow.set_entry_point("supervisor")
    workflow.add_edge("supervisor", "insumos_agent")
    workflow.add_edge("insumos_agent", "costos_agent")
    workflow.add_edge("costos_agent", "assistant")
    workflow.add_edge("assistant", END)

    return workflow.compile(checkpointer=memory)