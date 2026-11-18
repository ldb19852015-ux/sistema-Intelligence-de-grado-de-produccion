# 🥓 Charcutería La Merced - Sistema Multi-Agente IA

Sistema de grado de producción basado en una arquitectura multi-agente asíncrona con recuperación aumentada por generación (**RAG Vectorial**). Diseñado para la formulación, cálculo de insumos, mermas, tiempos de maduración y análisis financiero de costos en la producción artesanal de chacinados.

---

## 🛠️ Stack Tecnológico

* **Lenguaje:** Python 3.12+
* **Backend & API:** FastAPI (Endpoints asíncronos con tareas en segundo plano `BackgroundTasks` y validación estricta con Pydantic).
* **Orquestación Multi-Agente:** LangGraph con persistencia de estado mediante `MemorySaver` (`thread_id`) y flujo *Human-in-the-loop* (aprobación de tareas).
* **Pipeline RAG & Base Vectorial:** 
  * **Base de Datos Vectorial:** ChromaDB con persistencia local en disco (`data/vector_db_insumos` y `data/vector_db_costos`).
  * **Embeddings:** OpenAI (`text-embedding-3-small`).
  * **Chunking:** `RecursiveCharacterTextSplitter` (`chunk_size=600`, `chunk_overlap=100`) sobre documentos técnicos en Markdown.
* **LLM:** OpenAI (`gpt-4o-mini`).
* **Observabilidad:** LangSmith (`LANGCHAIN_TRACING_V2`).

---

## 🔗 Enlaces de Monitoreo y Auditoría de Punta a Punta

* **Documentación Interactiva (Swagger UI):** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
* **Esquema OpenAPI:** [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json)
* **Trazabilidad y Telemetría (LangSmith):** [https://smith.langchain.com/](https://smith.langchain.com/) *(Proyecto: `Charcuteria-La-Merced-API`)*
* **Base Vectorial (ChromaDB Local):** No requiere servidor externo; las colecciones vectoriales se almacenan y persisten automáticamente en `/data/vector_db_insumos` y `/data/vector_db_costos`, reportando métricas de indexación y recuperación (`top_k=4`) directamente en la consola del servidor.

---

## 🚀 Guía de Ejecución Local

### 1. Configurar variables de entorno
Duplicá el archivo `.env.example`, renombralo a `.env` en la raíz del proyecto y completá tus credenciales:

```env
OPENAI_API_KEY=sk-...
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=lsv2_...
LANGCHAIN_PROJECT=Charcuteria-La-Merced-API
```

### 2. Iniciar el servidor
* **En Windows (Ejecución automatizada):**
  ```dos
  .\run.bat
  ```
* **En Linux / Mac / Terminal manual:**
  ```bash
  source venv/bin/activate
  pip install -r requirements.txt
  uvicorn app.main:app --reload
  ```

---

## 🧪 Guía Rápida de Prueba (Endpoints)

### 1. Crear una nueva tarea de producción (`POST /tasks/`)
```bash
curl -X 'POST' \
  'http://127.0.0.1:8000/tasks/' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "task": "20 kilogramos de salame"
}'
```

### 2. Consultar estado de la tarea (`GET /tasks/{job_id}`)
```bash
curl -X 'GET' \
  'http://127.0.0.1:8000/tasks/{job_id}' \
  -H 'accept: application/json'
```

### 3. Aprobar y ejecutar flujo completo (`POST /tasks/{job_id}/approve`)
```bash
curl -X 'POST' \
  'http://127.0.0.1:8000/tasks/{job_id}/approve' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "approved": true
}'
```

---

## 📊 Diagrama de Arquitectura y Flujo

```text
[ Cliente / API REST (FastAPI) ]
               │
               ▼  (POST /tasks/ -> Encola BackgroundTask)
       { Supervisor Node }
               │
               ▼
  [ Agente de Insumos & Recetas ] ◄───► [ ChromaDB: Vector Store Insumos ]
               │                         (Chunks: 600 | Overlap: 100)
               ▼
  [ Agente de Costos & Márgenes ] ◄───► [ ChromaDB: Vector Store Costos ]
               │                         (Embeddings: text-embedding-3-small)
               ▼
       [ Assistant Node ] ──► (Consolida reporte final)
               │
               ▼  (POST /tasks/{job_id}/approve -> Checkpointer MemorySaver)
[ Respuesta Final Estructurada ]
```