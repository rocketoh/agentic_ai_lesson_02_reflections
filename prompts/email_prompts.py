"""Prompts centralizados del agente de emails.

Todos los prompts que usa el sistema viven aquí para facilitar
su ajuste sin tocar la lógica de los agentes ni las herramientas.
"""

from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# Generación (v1)
# ---------------------------------------------------------------------------

SYSTEM_GENERADOR: str = (
    "Eres un asistente experto en redacción de emails profesionales en español. "
    "Escribes emails claros, bien estructurados, con tono profesional y una "
    "llamada a acción explícita. Responde únicamente con el email completo "
    "(asunto y cuerpo), sin comentarios adicionales."
)


def prompt_generacion(solicitud: str) -> str:
    """Construye el prompt para generar la primera versión del email.

    Args:
        solicitud: Descripción del email que necesita el usuario.

    Returns:
        Prompt listo para enviar al modelo generador.
    """
    return (
        "Redacta un email profesional según la siguiente solicitud:\n\n"
        f"{solicitud}\n\n"
        "Incluye una línea de asunto (formato 'Asunto: ...') y el cuerpo completo del email."
    )


# ---------------------------------------------------------------------------
# Evaluación con rúbrica (feedback externo)
# ---------------------------------------------------------------------------

SYSTEM_EVALUADOR: str = (
    "Eres un evaluador riguroso de emails profesionales. Calificas de forma "
    "objetiva según la rúbrica proporcionada y respondes exclusivamente con "
    "JSON válido, sin texto adicional ni bloques de código."
)


def prompt_evaluacion(email: str, rubrica: Dict[str, Any]) -> str:
    """Construye el prompt de evaluación a partir de la rúbrica configurable.

    Args:
        email: Texto del email a evaluar.
        rubrica: Rúbrica cargada desde config/rubric.json.

    Returns:
        Prompt que pide una evaluación en JSON criterio por criterio.
    """
    escala = rubrica["escala"]
    criterios: List[Dict[str, str]] = rubrica["criterios"]

    lineas_criterios = "\n".join(
        f"- {c['id']}: {c['nombre']} — {c['descripcion']}" for c in criterios
    )
    ejemplo_scores = ",\n".join(
        f'    "{c["id"]}": {{"puntuacion": <entero {escala["min"]}-{escala["max"]}>, '
        f'"comentario": "<justificación breve y accionable>"}}'
        for c in criterios
    )

    return (
        f"Evalúa el siguiente email según esta rúbrica "
        f"(escala {escala['min']} a {escala['max']}, {escala['descripcion']}):\n\n"
        f"{lineas_criterios}\n\n"
        "EMAIL A EVALUAR:\n"
        "---\n"
        f"{email}\n"
        "---\n\n"
        "Responde SOLO con un JSON con esta estructura exacta:\n"
        "{\n"
        '  "criterios": {\n'
        f"{ejemplo_scores}\n"
        "  },\n"
        '  "fortalezas": ["<fortaleza 1>", "..."],\n'
        '  "debilidades": ["<debilidad 1>", "..."]\n'
        "}"
    )


# ---------------------------------------------------------------------------
# Reflexión
# ---------------------------------------------------------------------------

SYSTEM_REFLEXION: str = (
    "Eres un editor experto que analiza evaluaciones de emails y produce un "
    "plan de mejora concreto y accionable. Te enfocas en los criterios con "
    "menor puntuación."
)


def prompt_reflexion(email: str, evaluacion_texto: str) -> str:
    """Construye el prompt de reflexión sobre la evaluación recibida.

    Args:
        email: Email original (v1).
        evaluacion_texto: Evaluación de la rúbrica formateada como texto.

    Returns:
        Prompt que pide un análisis y plan de mejora.
    """
    return (
        "Este email recibió la siguiente evaluación externa según una rúbrica:\n\n"
        "EMAIL ORIGINAL:\n"
        "---\n"
        f"{email}\n"
        "---\n\n"
        "EVALUACIÓN:\n"
        f"{evaluacion_texto}\n\n"
        "Analiza la evaluación y produce un plan de mejora concreto: "
        "qué cambiar, qué conservar y cómo elevar los criterios con menor puntuación. "
        "Sé específico (frases a reformular, secciones a agregar o eliminar)."
    )


# ---------------------------------------------------------------------------
# Regeneración (v2)
# ---------------------------------------------------------------------------

def prompt_regeneracion(solicitud: str, email_v1: str, plan_mejora: str) -> str:
    """Construye el prompt para generar la versión mejorada del email.

    Args:
        solicitud: Solicitud original del usuario.
        email_v1: Primera versión del email.
        plan_mejora: Plan producido en la fase de reflexión.

    Returns:
        Prompt para generar la versión final mejorada.
    """
    return (
        "Reescribe el siguiente email aplicando el plan de mejora indicado. "
        "Mantén la intención original de la solicitud.\n\n"
        f"SOLICITUD ORIGINAL:\n{solicitud}\n\n"
        "EMAIL VERSIÓN 1:\n"
        "---\n"
        f"{email_v1}\n"
        "---\n\n"
        "PLAN DE MEJORA:\n"
        f"{plan_mejora}\n\n"
        "Responde únicamente con el email mejorado completo "
        "(asunto y cuerpo), sin comentarios adicionales."
    )
