import os
from dotenv import load_dotenv


def init_observability() -> bool:
    """Inicializa la configuración de trazabilidad en LangSmith."""
    load_dotenv()

    tracing = os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true"
    api_key = os.getenv("LANGCHAIN_API_KEY", "").strip()
    project = os.getenv("LANGCHAIN_PROJECT", "charcuteria_la_merced").strip()

    if tracing and api_key:
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_API_KEY"] = api_key
        os.environ["LANGCHAIN_PROJECT"] = project
        return True

    return False