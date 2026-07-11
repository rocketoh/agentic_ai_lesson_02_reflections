"""Evaluador de emails con rúbrica configurable (feedback externo).

La rúbrica se carga desde un archivo JSON (config/rubric.json por defecto),
de modo que el usuario puede editar criterios y escala sin tocar código.
"""

import json
import re
from pathlib import Path
from typing import Any, Dict, Optional

from config import settings
from prompts import email_prompts
from tools.ollama_client import OllamaClient


class RubricEvaluatorError(Exception):
    """Error durante la evaluación con rúbrica."""


class RubricEvaluator:
    """Evalúa emails criterio por criterio usando una rúbrica externa.

    Attributes:
        rubrica: Rúbrica cargada desde el archivo JSON.
        client: Cliente de Ollama usado como juez.
    """

    def __init__(
        self,
        client: OllamaClient,
        rubric_path: Optional[Path] = None,
    ) -> None:
        """Inicializa el evaluador cargando la rúbrica.

        Args:
            client: Cliente de Ollama para invocar al modelo evaluador.
            rubric_path: Ruta al JSON de la rúbrica. Por defecto, settings.RUBRIC_PATH.

        Raises:
            RubricEvaluatorError: Si la rúbrica no existe o es JSON inválido.
        """
        self.client = client
        ruta = rubric_path or settings.RUBRIC_PATH
        try:
            with open(ruta, encoding="utf-8") as f:
                self.rubrica: Dict[str, Any] = json.load(f)
        except FileNotFoundError as exc:
            raise RubricEvaluatorError(f"No se encontró la rúbrica en {ruta}.") from exc
        except json.JSONDecodeError as exc:
            raise RubricEvaluatorError(f"La rúbrica en {ruta} no es JSON válido: {exc}") from exc

    def evaluar(self, email: str) -> Dict[str, Any]:
        """Evalúa un email con la rúbrica y devuelve la evaluación estructurada.

        Args:
            email: Texto del email a evaluar.

        Returns:
            Diccionario con "criterios" (puntuación y comentario por criterio),
            "fortalezas", "debilidades" y "promedio".

        Raises:
            RubricEvaluatorError: Si la respuesta del modelo no se puede interpretar.
        """
        respuesta = self.client.completar(
            system=email_prompts.SYSTEM_EVALUADOR,
            user=email_prompts.prompt_evaluacion(email, self.rubrica),
            model=settings.REFLECTION_MODEL,
            temperature=0.2,  # evaluación: baja temperatura para consistencia
        )
        evaluacion = self._parsear_json(respuesta)
        evaluacion["promedio"] = self._calcular_promedio(evaluacion)
        return evaluacion

    def _parsear_json(self, texto: str) -> Dict[str, Any]:
        """Extrae y parsea el JSON de la respuesta del modelo.

        Args:
            texto: Respuesta cruda del modelo.

        Returns:
            Evaluación como diccionario.

        Raises:
            RubricEvaluatorError: Si no se encuentra JSON válido en la respuesta.
        """
        # Elimina posibles fences de código (```json ... ```)
        limpio = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto.strip())
        # Aísla el primer objeto JSON por si el modelo agregó texto alrededor
        inicio, fin = limpio.find("{"), limpio.rfind("}")
        if inicio == -1 or fin == -1:
            raise RubricEvaluatorError(f"El evaluador no devolvió JSON: {texto[:200]}")
        try:
            return json.loads(limpio[inicio : fin + 1])
        except json.JSONDecodeError as exc:
            raise RubricEvaluatorError(f"JSON de evaluación inválido: {exc}") from exc

    def _calcular_promedio(self, evaluacion: Dict[str, Any]) -> float:
        """Calcula la puntuación promedio de todos los criterios.

        Args:
            evaluacion: Evaluación parseada con la clave "criterios".

        Returns:
            Promedio redondeado a 2 decimales, o 0.0 si no hay puntuaciones.
        """
        criterios = evaluacion.get("criterios", {})
        puntuaciones = [
            c["puntuacion"]
            for c in criterios.values()
            if isinstance(c, dict) and isinstance(c.get("puntuacion"), (int, float))
        ]
        if not puntuaciones:
            return 0.0
        return round(sum(puntuaciones) / len(puntuaciones), 2)

    def formatear(self, evaluacion: Dict[str, Any]) -> str:
        """Convierte una evaluación en texto legible (para consola y reflexión).

        Args:
            evaluacion: Evaluación devuelta por evaluar().

        Returns:
            Texto con estrellas por criterio, promedio, fortalezas y debilidades.
        """
        maximo = self.rubrica["escala"]["max"]
        nombres = {c["id"]: c["nombre"] for c in self.rubrica["criterios"]}
        lineas = []
        for cid, datos in evaluacion.get("criterios", {}).items():
            puntuacion = datos.get("puntuacion", 0)
            estrellas = "★" * int(puntuacion) + "☆" * (maximo - int(puntuacion))
            nombre = nombres.get(cid, cid)
            lineas.append(f"  {estrellas} ({puntuacion}/{maximo}) {nombre}: {datos.get('comentario', '')}")
        lineas.append(f"\n  PROMEDIO: {evaluacion.get('promedio', 0.0)}/{maximo}")
        if evaluacion.get("fortalezas"):
            lineas.append("  Fortalezas: " + "; ".join(evaluacion["fortalezas"]))
        if evaluacion.get("debilidades"):
            lineas.append("  Debilidades: " + "; ".join(evaluacion["debilidades"]))
        return "\n".join(lineas)
