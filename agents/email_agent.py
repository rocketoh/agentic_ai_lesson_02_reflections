"""Agente de emails que implementa el Reflection Design Pattern.

Flujo (Agentic AI, Módulo 2 — Andrew Ng):
    1. GENERAR v1   → primera versión del email.
    2. EVALUAR v1   → rúbrica externa (feedback externo).
    3. REFLEXIONAR  → el LLM analiza la evaluación y produce un plan de mejora.
    4. GENERAR v2   → versión mejorada aplicando el plan.
    5. EVALUAR v2   → confirma la mejora con la misma rúbrica.
"""

import time
from typing import Any, Callable, Dict, Optional

from config import settings
from prompts import email_prompts
from tools.ollama_client import OllamaClient
from tools.rubric_evaluator import RubricEvaluator


class EmailAgent:
    """Orquesta el ciclo generar → evaluar → reflexionar → regenerar → evaluar.

    Attributes:
        client: Cliente de Ollama para generación y reflexión.
        evaluator: Evaluador con rúbrica (feedback externo).
    """

    def __init__(
        self,
        client: Optional[OllamaClient] = None,
        evaluator: Optional[RubricEvaluator] = None,
    ) -> None:
        """Inicializa el agente con sus dependencias.

        Args:
            client: Cliente de Ollama. Si es None, se crea uno con la configuración.
            evaluator: Evaluador de rúbrica. Si es None, se crea con la rúbrica por defecto.
        """
        self.client = client or OllamaClient()
        self.evaluator = evaluator or RubricEvaluator(self.client)

    def ejecutar(
        self,
        solicitud: str,
        on_progreso: Optional[Callable[[str], None]] = None,
    ) -> Dict[str, Any]:
        """Ejecuta el ciclo completo de reflexión sobre una solicitud de email.

        Args:
            solicitud: Descripción del email que necesita el usuario.
            on_progreso: Callback opcional que recibe mensajes de avance
                (útil para mostrar progreso en consola sin acoplar el agente a print).

        Returns:
            Diccionario con las claves:
                - "email_v1": primera versión del email.
                - "evaluacion_v1": evaluación estructurada de la v1.
                - "reflexion": plan de mejora producido por el modelo.
                - "email_final": versión mejorada del email.
                - "evaluacion_final": evaluación estructurada de la versión final.
                - "tiempos": segundos que tomó cada paso y el total.
        """
        notificar = on_progreso or (lambda _: None)
        tiempos: Dict[str, float] = {}
        inicio_total = time.perf_counter()

        # 1. GENERAR v1
        notificar("[1/5] Generando versión 1 del email...")
        inicio = time.perf_counter()
        email_v1 = self.client.completar(
            system=email_prompts.SYSTEM_GENERADOR,
            user=email_prompts.prompt_generacion(solicitud),
            model=settings.PRIMARY_MODEL,
        )
        tiempos["generacion_v1"] = time.perf_counter() - inicio

        # 2. EVALUAR v1 (feedback externo con rúbrica)
        notificar("[2/5] Evaluando versión 1 con la rúbrica...")
        inicio = time.perf_counter()
        evaluacion_v1 = self.evaluator.evaluar(email_v1)
        tiempos["evaluacion_v1"] = time.perf_counter() - inicio

        # 3. REFLEXIONAR sobre la evaluación
        notificar("[3/5] Reflexionando sobre la evaluación...")
        inicio = time.perf_counter()
        reflexion = self.client.completar(
            system=email_prompts.SYSTEM_REFLEXION,
            user=email_prompts.prompt_reflexion(
                email_v1, self.evaluator.formatear(evaluacion_v1)
            ),
            model=settings.REFLECTION_MODEL,
        )
        tiempos["reflexion"] = time.perf_counter() - inicio

        # 4. GENERAR v2 aplicando el plan de mejora
        notificar("[4/5] Generando versión mejorada...")
        inicio = time.perf_counter()
        email_final = self.client.completar(
            system=email_prompts.SYSTEM_GENERADOR,
            user=email_prompts.prompt_regeneracion(solicitud, email_v1, reflexion),
            model=settings.PRIMARY_MODEL,
        )
        tiempos["generacion_v2"] = time.perf_counter() - inicio

        # 5. EVALUAR v2 para confirmar la mejora
        notificar("[5/5] Evaluando la versión final...")
        inicio = time.perf_counter()
        evaluacion_final = self.evaluator.evaluar(email_final)
        tiempos["evaluacion_v2"] = time.perf_counter() - inicio

        tiempos["total"] = time.perf_counter() - inicio_total

        return {
            "email_v1": email_v1,
            "evaluacion_v1": evaluacion_v1,
            "reflexion": reflexion,
            "email_final": email_final,
            "evaluacion_final": evaluacion_final,
            "tiempos": tiempos,
        }
