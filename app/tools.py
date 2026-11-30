import asyncio
import os

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

try:
    from langchain_chroma import Chroma
except ImportError:
    from langchain_community.vectorstores import Chroma

from app.schemas import (
    CostoItem,
    CostosToolInput,
    CostosToolOutput,
    IngredienteCalculado,
    InsumosToolInput,
    InsumosToolOutput,
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(dotenv_path=os.path.join(BASE_DIR, ".env"))

DB_DIR_INSUMOS = os.path.join(BASE_DIR, "data", "vector_db_insumos")
DB_DIR_COSTOS = os.path.join(BASE_DIR, "data", "vector_db_costos")

_llm_tools = ChatOpenAI(model="gpt-4o-mini", temperature=0.2)
_embeddings = OpenAIEmbeddings(model="text-embedding-3-small")


def _inicializar_vector_store(data_path: str, persist_dir: str) -> Chroma | None:
    """Carga o crea de forma persistente un índice vectorial Chroma a partir de archivos .md."""
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=600, chunk_overlap=100)

    if os.path.exists(persist_dir) and len(os.listdir(persist_dir)) > 0:
        print(f"[RAG] Cargando Chroma existente desde: {persist_dir}")
        return Chroma(persist_directory=persist_dir, embedding_function=_embeddings)

    print(f"[RAG] Indexando documentos .md desde: {data_path}")
    if not os.path.exists(data_path):
        print(f"[ERROR RAG] La carpeta no existe: {data_path}")
        return None

    from langchain_community.document_loaders import DirectoryLoader, TextLoader

    loader = DirectoryLoader(
        data_path,
        glob="**/*.md",
        loader_cls=TextLoader,
        loader_kwargs={"encoding": "utf-8"},
    )
    docs = loader.load()
    if not docs:
        return None

    chunks = text_splitter.split_documents(docs)
    print(f"[RAG] Chunks generados: {len(chunks)}")
    return Chroma.from_documents(chunks, _embeddings, persist_directory=persist_dir)


def _calcular_pesos_base(producto: str, peso_kg: float, base_calculo: str) -> tuple[float, float, float]:
    """Devuelve (peso_inicial_kg, peso_final_kg, rendimiento_pct)."""
    rendimientos = {
        "bondiola": 66.0,
        "chorizo_criollo": 100.0,
        "jamon_cocido": 115.0,
        "salame": 70.0,
    }
    rend_pct = rendimientos.get(producto, 100.0)
    factor = rend_pct / 100.0

    if base_calculo == "final":
        peso_final = round(peso_kg, 2)
        peso_inicial = round(peso_kg / factor, 2)
    else:
        peso_inicial = round(peso_kg, 2)
        peso_final = round(peso_kg * factor, 2)

    return peso_inicial, peso_final, rend_pct


def _calcular_ingredientes_deterministas(producto: str, peso_inicial_kg: float) -> list[IngredienteCalculado]:
    """Calcula cantidades deterministas según las fórmulas porcentuales de cada receta."""
    tablas: dict[str, list[tuple[str, float]]] = {
        "bondiola": [
            ("Bondiola de cerdo", 100.0),
            ("Blendy Bondiolas y Jamones Crudos", 5.0),
            ("Sal fina", 2.8),
            ("Azúcar", 1.0),
            ("Sal de cura", 0.3),
        ],
        "chorizo_criollo": [
            ("Carne vacuna", 40.0),
            ("Carne de cerdo", 40.0),
            ("Tocino", 20.0),
            ("Sal", 2.0),
            ("Pimienta", 0.3),
            ("Comino", 0.2),
            ("Ají molido", 0.2),
            ("Nuez moscada", 0.1),
            ("Vinagre", 10.0),
        ],
        "jamon_cocido": [
            ("Carne de cerdo", 100.0),
            ("Agua", 50.0),
            ("Sal", 2.0),
            ("Azúcar", 0.5),
            ("Tripolifosfato de sodio", 0.5),
            ("Sal de cura", 0.3),
            ("Eritorbato de sodio", 0.1),
        ],
        "salame": [
            ("Carne de cerdo", 90.0),
            ("Tocino", 10.0),
            ("Sal común", 2.5),
            ("Azúcar", 0.5),
            ("Pimienta negra molida", 0.5),
            ("Polifosfato de sodio", 0.25),
            ("Sal de cura", 0.25),
            ("Starter Benetti", 0.05),
            ("Vino tinto semi hervido", 3.0),
        ],
    }

    resultado: list[IngredienteCalculado] = []
    for nombre, pct in tablas.get(producto, []):
        cant_kg = round(peso_inicial_kg * (pct / 100.0), 4)
        cant_g = round(cant_kg * 1000.0, 2)
        resultado.append(
            IngredienteCalculado(
                nombre=nombre,
                porcentaje=pct,
                cantidad_kg=cant_kg,
                cantidad_g=cant_g,
            )
        )
    return resultado


def _calcular_costos_deterministas(
    producto: str,
    peso_inicial_kg: float,
    peso_final_kg: float,
    margen_objetivo_pct: float,
) -> tuple[list[CostoItem], float, float, float, float, list[str]]:
    """Calcula costos a partir de las tablas de precios de data/costos/*.md."""
    precios_por_producto: dict[str, list[tuple[str, str, float, float]]] = {
        "bondiola": [
            ("Bondiola de cerdo", "kg", 15000.0, peso_inicial_kg * 1.0),
            ("Blendy Bondiolas y Jamones Crudos", "kg", 20640.0, peso_inicial_kg * 0.05),
            ("Sal fina", "kg", 2500.0, peso_inicial_kg * 0.028),
            ("Azúcar", "kg", 2500.0, peso_inicial_kg * 0.01),
            ("Sal de cura", "kg", 10251.0, peso_inicial_kg * 0.003),
        ],
        "chorizo_criollo": [
            ("Carne vacuna", "kg", 20000.0, peso_inicial_kg * 0.40),
            ("Carne de cerdo", "kg", 10000.0, peso_inicial_kg * 0.40),
            ("Tocino", "kg", 6000.0, peso_inicial_kg * 0.20),
            ("Sal", "kg", 2500.0, peso_inicial_kg * 0.02),
            ("Pimienta", "kg", 38000.0, peso_inicial_kg * 0.003),
            ("Comino", "kg", 35000.0, peso_inicial_kg * 0.002),
            ("Ají molido", "kg", 36900.0, peso_inicial_kg * 0.002),
            ("Nuez moscada", "kg", 23765.0, peso_inicial_kg * 0.001),
            ("Vinagre", "litro", 1000.0, peso_inicial_kg * 0.10),
        ],
        "jamon_cocido": [
            ("Carne de cerdo", "kg", 10000.0, peso_inicial_kg * 1.0),
            ("Sal", "kg", 2500.0, peso_inicial_kg * 0.02),
            ("Azúcar", "kg", 2500.0, peso_inicial_kg * 0.005),
            ("Tripolifosfato de sodio", "kg", 10189.0, peso_inicial_kg * 0.005),
            ("Sal de cura", "kg", 10251.0, peso_inicial_kg * 0.003),
        ],
        "salame": [
            ("Carne de cerdo picada", "kg", 11000.0, peso_inicial_kg * 0.90),
            ("Tocino", "kg", 6000.0, peso_inicial_kg * 0.10),
            ("Sal común", "kg", 2500.0, peso_inicial_kg * 0.025),
            ("Azúcar", "kg", 2500.0, peso_inicial_kg * 0.005),
            ("Pimienta negra", "kg", 38000.0, peso_inicial_kg * 0.005),
            ("Polifosfato de sodio", "kg", 10189.0, peso_inicial_kg * 0.0025),
            ("Sal de cura", "kg", 10251.0, peso_inicial_kg * 0.0025),
            ("Starter Benetti", "kg", 2127680.0, peso_inicial_kg * 0.0005),
            ("Vino tinto", "litro", 2500.0, peso_inicial_kg * 0.03),
        ],
    }

    items: list[CostoItem] = []
    total_elab = 0.0

    for nombre, unidad, precio_u, cant in precios_por_producto.get(producto, []):
        cant_red = round(cant, 4)
        sub = round(cant_red * precio_u, 2)
        total_elab = round(total_elab + sub, 2)
        items.append(
            CostoItem(
                insumo=nombre,
                unidad_precio=unidad,
                precio_unitario=precio_u,
                cantidad_utilizada=cant_red,
                subtotal=sub,
            )
        )

    costo_kg_elab = round(total_elab / peso_inicial_kg, 2) if peso_inicial_kg > 0 else 0.0
    costo_kg_term = round(total_elab / peso_final_kg, 2) if peso_final_kg > 0 else 0.0
    precio_sugerido = round(costo_kg_term * (1.0 + margen_objetivo_pct / 100.0), 2)

    exclusiones = [
        "No incluye energía eléctrica, refrigeración, mano de obra, envases, bolsas ni etiquetas.",
        "Agua (en jamón cocido) y tripas por metro (cuando aplique) se consideran según disponibilidad/metros del lote.",
    ]
    return items, total_elab, costo_kg_elab, costo_kg_term, precio_sugerido, exclusiones


@tool("formular_insumos_tool", args_schema=InsumosToolInput)
async def formular_insumos_tool(
    producto: str,
    peso_kg: float,
    base_calculo: str = "inicial",
    consulta_adicional: str = "",
) -> dict:
    """Calcula insumos, proporciones y rendimiento a partir del RAG de recetas y devuelve un esquema Pydantic validado."""
    validated_in = InsumosToolInput(
        producto=producto,
        peso_kg=peso_kg,
        base_calculo=base_calculo,
        consulta_adicional=consulta_adicional,
    )

    ruta_dir = os.path.join(BASE_DIR, "data", "insumos")
    vector_store = await asyncio.to_thread(_inicializar_vector_store, ruta_dir, DB_DIR_INSUMOS)
    contexto = "No se encontraron documentos de insumos."
    if vector_store:
        retriever = vector_store.as_retriever(search_kwargs={"k": 4})
        query_rag = f"{validated_in.producto} {validated_in.peso_kg} kg {validated_in.consulta_adicional}".strip()
        docs = await asyncio.to_thread(retriever.invoke, query_rag)
        print(f"[TOOL INSUMOS] Chunks recuperados: {len(docs)}")
        if docs:
            contexto = "\n\n---\n\n".join([d.page_content for d in docs])

    peso_ini, peso_fin, rend_pct = _calcular_pesos_base(
        validated_in.producto, validated_in.peso_kg, validated_in.base_calculo
    )
    merma_pct = round(100.0 - rend_pct, 2)
    ingredientes = _calcular_ingredientes_deterministas(validated_in.producto, peso_ini)

    prompt = f"""
    Eres el Agente de Insumos y Recetas de 'Charcutería La Merced'.
    Usa estrictamente los siguientes fragmentos recuperados por RAG:
    {contexto}

    Producto: {validated_in.producto} | Peso inicial: {peso_ini} kg | Peso final estimado: {peso_fin} kg.
    Resume los puntos clave de formulación, tripa y tiempos requeridos en español claro.
    """
    resp = await _llm_tools.ainvoke(
        [
            SystemMessage(content="Eres un maestro charcutero experto en formulación de chacinados."),
            HumanMessage(content=prompt),
        ]
    )

    output = InsumosToolOutput(
        producto=validated_in.producto,
        peso_inicial_kg=peso_ini,
        peso_final_estimado_kg=peso_fin,
        rendimiento_porcentaje=rend_pct,
        merma_porcentaje=merma_pct,
        ingredientes=ingredientes,
        observaciones_tecnicas=[
            f"Rendimiento configurado: {rend_pct}% (merma esperada: {merma_pct}%).",
            "Redondeo aplicado según reglas de receta.",
        ],
        resumen_rag=resp.content,
    )
    return output.model_dump()


@tool("calcular_costos_tool", args_schema=CostosToolInput)
async def calcular_costos_tool(
    producto: str,
    peso_inicial_kg: float,
    peso_final_kg: float,
    margen_objetivo_porcentaje: float = 35.0,
    insumos_resumen: str = "",
) -> dict:
    """Calcula costos unitarios, totales, por kg terminado y precio sugerido usando RAG de costos y Pydantic."""
    validated_in = CostosToolInput(
        producto=producto,
        peso_inicial_kg=peso_inicial_kg,
        peso_final_kg=peso_final_kg,
        margen_objetivo_porcentaje=margen_objetivo_porcentaje,
        insumos_resumen=insumos_resumen,
    )

    ruta_dir = os.path.join(BASE_DIR, "data", "costos")
    vector_store = await asyncio.to_thread(_inicializar_vector_store, ruta_dir, DB_DIR_COSTOS)
    contexto_costos = "No se encontraron documentos de costos."
    if vector_store:
        retriever = vector_store.as_retriever(search_kwargs={"k": 4})
        docs = await asyncio.to_thread(retriever.invoke, f"costos {validated_in.producto}")
        print(f"[TOOL COSTOS] Chunks recuperados: {len(docs)}")
        if docs:
            contexto_costos = "\n\n---\n\n".join([d.page_content for d in docs])

    items, total_elab, costo_kg_elab, costo_kg_term, precio_sugerido, exclusiones = (
        _calcular_costos_deterministas(
            validated_in.producto,
            validated_in.peso_inicial_kg,
            validated_in.peso_final_kg,
            validated_in.margen_objetivo_porcentaje,
        )
    )

    prompt = f"""
    Eres el Agente de Costos y Presupuestos de 'Charcutería La Merced'.
    Usa estrictamente estos fragmentos de costos (RAG):
    {contexto_costos}

    Datos calculados:
    - Costo total elaboración: ${total_elab:,.2f}
    - Costo por kg elaborado: ${costo_kg_elab:,.2f}
    - Costo por kg terminado: ${costo_kg_term:,.2f}
    - Precio sugerido ({validated_in.margen_objetivo_porcentaje}% margen): ${precio_sugerido:,.2f}/kg
    Contexto de insumos: {validated_in.insumos_resumen}

    Redactá un análisis financiero conciso y claro en español.
    """
    resp = await _llm_tools.ainvoke(
        [
            SystemMessage(content="Eres un analista de costos de chacinados artesanales."),
            HumanMessage(content=prompt),
        ]
    )

    output = CostosToolOutput(
        producto=validated_in.producto,
        items=items,
        costo_total_elaboracion=total_elab,
        costo_por_kg_elaborado=costo_kg_elab,
        costo_por_kg_terminado=costo_kg_term,
        precio_venta_sugerido_kg=precio_sugerido,
        exclusiones_y_notas=exclusiones,
        resumen_costos=resp.content,
    )
    return output.model_dump()