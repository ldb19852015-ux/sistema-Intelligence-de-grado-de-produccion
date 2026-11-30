PS C:\Users\agust\sistema-Intelligence-de-grado-de-produccion> (Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned) ; (& c:\Users\agust\sistema-Intelligence-de-grado-de-produccion\venv\Scripts\Activate.ps1)
(venv) PS C:\Users\agust\sistema-Intelligence-de-grado-de-produccion> python -c "import os, redis; from dotenv import load_dotenv; load_dotenv(); r = redis.from_url(os.getenv('REDIS_URL')); print('PING:', r.ping())"
PING: True
(venv) PS C:\Users\agust\sistema-Intelligence-de-grado-de-produccion> python tests/test_observability.py
Proyecto LangSmith: charcuteria_la_merced
Tracing activo (LANGCHAIN_TRACING_V2): true
Redis URL: redis://default:AVK5bHhjTtEXWc1KXYgMbEwLwQIhTWZT@kittens-turbosnug-collar-72761.db.redis.io:13474

--- [Prueba 1 - Salame tradicional] thread_id=obs-test-1-4cb76792 ---
[NODO SUPERVISOR] Query: '20 kilogramos de salame tradicional' -> producto=salame, peso=20.0kg, base=inicial
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_insumos
C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\app\tools.py:40: LangChainDeprecationWarning: The class `Chroma` was deprecated in LangChain 0.2.9 and will be removed in 1.0. An updated version of the class exists in the `langchain-chroma package and should be used instead. To use it run `pip install -U `langchain-chroma` and import as `from `langchain_chroma import Chroma``.
  return Chroma(persist_directory=persist_dir, embedding_function=_embeddings)
[TOOL INSUMOS] Chunks recuperados: 4
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_costos
[TOOL COSTOS] Chunks recuperados: 4
Estado completado: True | Checkpoint ID: 1f1ed0e7-2533-6f4a-8004-8a4b4d4891b4

--- [Prueba 2 - Bondiola curada] thread_id=obs-test-2-0c21d817 ---
[NODO SUPERVISOR] Query: '15 kilogramos de bondiola curada' -> producto=bondiola, peso=15.0kg, base=inicial
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_insumos
[TOOL INSUMOS] Chunks recuperados: 4
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_costos
[TOOL COSTOS] Chunks recuperados: 4
Estado completado: True | Checkpoint ID: 1f1ed0e8-4320-6b40-8004-9a006241b402

--- [Prueba 3 - Chorizo criollo] thread_id=obs-test-3-09848845 ---
[NODO SUPERVISOR] Query: '25 kilogramos de chorizo criollo' -> producto=chorizo_criollo, peso=25.0kg, base=inicial
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_insumos
[TOOL INSUMOS] Chunks recuperados: 4
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_costos
[TOOL COSTOS] Chunks recuperados: 4
Estado completado: True | Checkpoint ID: 1f1ed0e9-5c39-690b-8004-47c00b6b0822

--- [Prueba 4 - Jamón cocido] thread_id=obs-test-4-94b70898 ---
[NODO SUPERVISOR] Query: '12 kilogramos de jamón cocido' -> producto=jamon_cocido, peso=12.0kg, base=inicial
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_insumos
[TOOL INSUMOS] Chunks recuperados: 4
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_costos
[TOOL COSTOS] Chunks recuperados: 4
Estado completado: True | Checkpoint ID: 1f1ed0ea-7baa-6535-8004-102a40fbc83b

--- [Prueba 5 - Persistencia entre hilos/reinicio] thread_id=obs-test-5-134357bb ---
[NODO SUPERVISOR] Query: '30 kilogramos de salame con cálculo de merma y costos' -> producto=salame, peso=30.0kg, base=inicial
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_insumos
[TOOL INSUMOS] Chunks recuperados: 4
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_costos
[TOOL COSTOS] Chunks recuperados: 4
Estado completado: True | Checkpoint ID: 1f1ed0eb-d461-6a35-8004-3c90ce5ccb38

[OK Persistencia Redis] Releído thread_id=obs-test-5-134357bb -> Checkpoint ID: 1f1ed0eb-d461-6a35-8004-3c90ce5ccb38
[OK Pydantic InsumosToolInput] Rechazó entrada inválida: 1 error(es).
[OK Pydantic CostosToolInput] Validó entrada correctamente.
[OK AsyncRedisSaver] Checkpoints persistidos en Redis.
(venv) PS C:\Users\agust\sistema-Intelligence-de-grado-de-produccion> 