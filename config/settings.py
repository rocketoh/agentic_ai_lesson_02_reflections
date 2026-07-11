"""Configuración centralizada del proyecto.

Carga las variables de entorno desde el archivo .env y expone
la configuración que usan el resto de los módulos.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Directorio raíz del proyecto (carpeta que contiene main.py)
BASE_DIR: Path = Path(__file__).resolve().parent.parent

# Carga el .env ubicado en la raíz del proyecto
load_dotenv(BASE_DIR / ".env")

# --- Servidor Ollama ---
OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")

# --- Modelos ---
# PRIMARY_MODEL: genera los emails (v1 y v2)
# REFLECTION_MODEL: evalúa con la rúbrica y reflexiona sobre el feedback
PRIMARY_MODEL: str = os.getenv("PRIMARY_MODEL", "mistral:latest")
REFLECTION_MODEL: str = os.getenv("REFLECTION_MODEL", "mistral:latest")

# --- Parámetros de generación ---
TEMPERATURE: float = float(os.getenv("TEMPERATURE", "0.7"))
MAX_TOKENS: int = int(os.getenv("MAX_TOKENS", "1500"))

# --- Rúbrica (feedback externo, editable por el usuario) ---
RUBRIC_PATH: Path = Path(os.getenv("RUBRIC_PATH", str(BASE_DIR / "config" / "rubric.json")))


def validar_configuracion() -> None:
    """Valida que la configuración mínima esté presente.

    Raises:
        ValueError: Si el archivo de rúbrica no existe.
    """
    if not RUBRIC_PATH.exists():
        raise ValueError(
            f"No se encontró el archivo de rúbrica en {RUBRIC_PATH}. "
            "Verifica que config/rubric.json exista o ajusta RUBRIC_PATH en el .env."
        )
