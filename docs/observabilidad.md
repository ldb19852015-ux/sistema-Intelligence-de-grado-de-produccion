PS C:\Users\agust\sistema-Intelligence-de-grado-de-produccion> (Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned) ; (& c:\Users\agust\sistema-Intelligence-de-grado-de-produccion\venv\Scripts\Activate.ps1)
(venv) PS C:\Users\agust\sistema-Intelligence-de-grado-de-produccion> pip check
>> python -c "import app.main; print('IMPORT OK')"
>> python tests/test_observability.py
No broken requirements found.
C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\venv\Lib\site-packages\langgraph\checkpoint\base\__init__.py:18: LangChainPendingDeprecationWarning: The default value of `allowed_objects` will change in a future version. Pass an explicit value (e.g., allowed_objects='messages' or allowed_objects='core') to suppress this warning.
  from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
IMPORT OK
C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\venv\Lib\site-packages\langgraph\checkpoint\base\__init__.py:18: LangChainPendingDeprecationWarning: The default value of `allowed_objects` will change in a future version. Pass an explicit value (e.g., allowed_objects='messages' or allowed_objects='core') to suppress this warning.
  from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
Proyecto LangSmith: charcuteria_la_merced
Tracing activo (LANGCHAIN_TRACING_V2): true
Base SQLite de checkpoints: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\checkpoints.sqlite

--- [Prueba 1 - Salame tradicional] thread_id=obs-test-1-df8dc763 ---
[NODO SUPERVISOR] Query: '20 kilogramos de salame tradicional' -> producto=salame, peso=20.0kg, base=inicial
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_insumos
C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\app\tools.py:40: LangChainDeprecationWarning: The class `Chroma` was deprecated in LangChain 0.2.9 and will be removed in 1.0. An updated version of the class exists in the :class:`~langchain-chroma package and should be used instead. To use it run `pip install -U :class:`~langchain-chroma` and import as `from :class:`~langchain_chroma import Chroma``.
  return Chroma(persist_directory=persist_dir, embedding_function=_embeddings)
[TOOL INSUMOS] Chunks recuperados: 4
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_costos
[TOOL COSTOS] Chunks recuperados: 4
Estado completado: True | Checkpoint ID: 1f1ed03c-c4fb-6b1c-8004-e50a50598340

--- [Prueba 2 - Bondiola curada] thread_id=obs-test-2-5110ddc0 ---
[NODO SUPERVISOR] Query: '15 kilogramos de bondiola curada' -> producto=bondiola, peso=15.0kg, base=inicial
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_insumos
[TOOL INSUMOS] Chunks recuperados: 4
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_costos
[TOOL COSTOS] Chunks recuperados: 4
Estado completado: True | Checkpoint ID: 1f1ed03d-ec37-6f2b-8004-612804641ce9

--- [Prueba 3 - Chorizo criollo] thread_id=obs-test-3-d160001f ---
[NODO SUPERVISOR] Query: '25 kilogramos de chorizo criollo' -> producto=chorizo_criollo, peso=25.0kg, base=inicial
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_insumos
[TOOL INSUMOS] Chunks recuperados: 4
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_costos
[TOOL COSTOS] Chunks recuperados: 4
Estado completado: True | Checkpoint ID: 1f1ed03f-1347-6b14-8004-e0f3f986a713

--- [Prueba 4 - Jamón cocido] thread_id=obs-test-4-1e0e0722 ---
[NODO SUPERVISOR] Query: '12 kilogramos de jamón cocido' -> producto=jamon_cocido, peso=12.0kg, base=inicial
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_insumos
[TOOL INSUMOS] Chunks recuperados: 4
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_costos
[TOOL COSTOS] Chunks recuperados: 4
Estado completado: True | Checkpoint ID: 1f1ed040-3f5c-6f8a-8004-111308fd4d71

--- [Prueba 5 - Persistencia entre hilos/reinicio] thread_id=obs-test-5-9325b70e ---
[NODO SUPERVISOR] Query: '30 kilogramos de salame con cálculo de merma y costos' -> producto=salame, peso=30.0kg, base=inicial
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_insumos
[TOOL INSUMOS] Chunks recuperados: 4
[RAG] Cargando Chroma existente desde: C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\vector_db_costos
[TOOL COSTOS] Chunks recuperados: 4
Estado completado: True | Checkpoint ID: 1f1ed042-00cb-6695-8004-d19d69e02c5e

[OK Pydantic InsumosToolInput] Rechazó entrada inválida: 1 error(es).
[OK Pydantic CostosToolInput] Validó entrada correctamente.
[OK SQLiteSaver] Tablas en C:\Users\agust\sistema-Intelligence-de-grado-de-produccion\data\checkpoints.sqlite: ['checkpoints', 'writes']
(venv) PS C:\Users\agust\sistema-Intelligence-de-grado-de-produccion>