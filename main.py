"""Punto de entrada del Reflection Design Pattern Email Agent.

Uso:
    python main.py "Email para pedir una reunión con el equipo de ventas el viernes"
    python main.py            (modo interactivo: pide la solicitud por consola)
"""

import sys

# En Windows la consola puede usar cp1252, que no soporta emojis ni "★";
# se fuerza UTF-8 en la salida para evitar UnicodeEncodeError.
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")

from agents.email_agent import EmailAgent
from config import settings
from tools.ollama_client import OllamaClientError
from tools.rubric_evaluator import RubricEvaluatorError

SEPARADOR = "=" * 70
ANCHO_RECUADRO = 62


def recuadro(titulo: str, lineas: list) -> str:
    """Dibuja un recuadro estilo consola de los 90 con caracteres de caja.

    Args:
        titulo: Título centrado en la cabecera del recuadro.
        lineas: Líneas de contenido del cuerpo.

    Returns:
        Recuadro completo como texto multilínea.
    """
    interior = ANCHO_RECUADRO - 2
    filas = [
        "╔" + "═" * interior + "╗",
        "║" + titulo.center(interior) + "║",
        "╠" + "═" * interior + "╣",
    ]
    for linea in lineas:
        filas.append("║ " + linea.ljust(interior - 2)[: interior - 2] + " ║")
    filas.append("╚" + "═" * interior + "╝")
    return "\n".join(filas)


def mostrar_banner() -> None:
    """Muestra el recuadro inicial con los modelos configurados."""
    print(
        recuadro(
            "REFLECTION EMAIL AGENT",
            [
                f"MODELO PRINCIPAL  ..... {settings.PRIMARY_MODEL}",
                f"MODELO REFLECTION ..... {settings.REFLECTION_MODEL}",
                f"TEMPERATURE       ..... {settings.TEMPERATURE}",
                f"MAX_TOKENS        ..... {settings.MAX_TOKENS}",
                f"SERVIDOR OLLAMA   ..... {settings.OLLAMA_HOST}",
            ],
        )
    )


def mostrar_tiempos(tiempos: dict) -> None:
    """Muestra el tiempo de cada iteración y el total en un recuadro.

    Args:
        tiempos: Diccionario de tiempos devuelto por EmailAgent.ejecutar().
    """
    etiquetas = [
        ("generacion_v1", "[1/5] Generación v1"),
        ("evaluacion_v1", "[2/5] Evaluación v1"),
        ("reflexion", "[3/5] Reflexión"),
        ("generacion_v2", "[4/5] Generación v2"),
        ("evaluacion_v2", "[5/5] Evaluación final"),
    ]
    lineas = [
        f"{nombre} ".ljust(40, ".") + f" {tiempos.get(clave, 0.0):7.2f} s"
        for clave, nombre in etiquetas
    ]
    lineas.append("─" * (ANCHO_RECUADRO - 4))
    lineas.append("TIEMPO TOTAL ".ljust(40, ".") + f" {tiempos.get('total', 0.0):7.2f} s")
    print("\n" + recuadro("TIEMPOS DE REDACCIÓN", lineas))


def obtener_solicitud() -> str:
    """Obtiene la solicitud del email desde argumentos o entrada interactiva.

    Returns:
        Descripción del email solicitado por el usuario.
    """
    if len(sys.argv) > 1:
        return " ".join(sys.argv[1:])
    return input("¿Qué email necesitas? Describe destinatario, propósito y contexto:\n> ").strip()


def mostrar_resultado(resultado: dict, agente: EmailAgent) -> None:
    """Muestra la versión 1 y la versión final con sus evaluaciones.

    Args:
        resultado: Diccionario devuelto por EmailAgent.ejecutar().
        agente: Agente usado (para formatear evaluaciones con su rúbrica).
    """
    print(f"\n{SEPARADOR}\n📧 VERSIÓN 1 (inicial)\n{SEPARADOR}")
    print(resultado["email_v1"])
    print(f"\n--- Evaluación v1 ---")
    print(agente.evaluator.formatear(resultado["evaluacion_v1"]))

    print(f"\n{SEPARADOR}\n✨ VERSIÓN FINAL (tras reflexión)\n{SEPARADOR}")
    print(resultado["email_final"])
    print(f"\n--- Evaluación final ---")
    print(agente.evaluator.formatear(resultado["evaluacion_final"]))

    promedio_v1 = resultado["evaluacion_v1"].get("promedio", 0.0)
    promedio_final = resultado["evaluacion_final"].get("promedio", 0.0)
    delta = round(promedio_final - promedio_v1, 2)
    signo = "+" if delta >= 0 else ""
    print(f"\n{SEPARADOR}")
    print(f"📊 MEJORA: {promedio_v1} → {promedio_final} ({signo}{delta})")
    print(SEPARADOR)

    mostrar_tiempos(resultado["tiempos"])


def main() -> int:
    """Ejecuta el ciclo completo del agente y muestra los resultados.

    Returns:
        Código de salida del proceso (0 = éxito, 1 = error).
    """
    try:
        settings.validar_configuracion()
    except ValueError as exc:
        print(f"❌ Error de configuración: {exc}")
        return 1

    mostrar_banner()

    solicitud = obtener_solicitud()
    if not solicitud:
        print("❌ No se proporcionó ninguna solicitud.")
        return 1

    print()

    try:
        agente = EmailAgent()
        resultado = agente.ejecutar(solicitud, on_progreso=print)
    except (OllamaClientError, RubricEvaluatorError) as exc:
        print(f"\n❌ {exc}")
        return 1

    mostrar_resultado(resultado, agente)
    return 0


if __name__ == "__main__":
    sys.exit(main())
