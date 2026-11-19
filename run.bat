@echo off
echo Iniciando entorno virtual y servidor FastAPI...
call venv\Scripts\activate
python -m uvicorn app.main:app --reload