# 🥓 Charcutería La Merced - Sistema Multi-Agente IA

Sistema de grado de producción basado en arquitectura multi-agente asíncrona para la gestión, cálculo de insumos, recetas y costos en la producción artesanal de chacinados.

🛠️ Stack Tecnológico
Lenguaje: Python 3.12+

Backend: FastAPI (End-points asíncronos con validación Pydantic v2).

Orquestación: LangGraph con Checkpointer en memoria para persistencia de conversaciones por hilo (thread_id).

Base de Conocimiento (RAG): Ingesta de datos técnicos estructurados en Markdown (data/conocimiento_charcuteria.md).

Observabilidad: LangSmith (Trazabilidad completa de ejecuciones).

🚀 Guía de Ejecución Local (Un Solo Comando)
Configurar las credenciales: Duplicá el archivo .env.example, renombralo a .env y completá tus API Keys de OpenAI y LangSmith.

Ejecutar el proyecto:

En Windows: Hacé doble clic o ejecutá en tu terminal:

DOS
.\run.bat
En Linux / Mac / Terminal general:

Bash
source venv/bin/activate
uvicorn app.main:app --reload
Probar la API:
Accedé a la documentación interactiva en el navegador:http://127.0.0.1:8000/docs

---

## 📊 Diagrama de Flujo del Grafo de Agentes

```text
[ Usuario / API (FastAPI) ]
           │
           ▼
    { Supervisor } ──(Enruta)──► [ Agente de Insumos & Recetas ]
           │                                      │
           │ (Control / Pausa)                    ▼
           └──────────────────► [ Base de Conocimiento (RAG Local) ]
                                          │
                                          ▼
                                [ Agente de Costos ]