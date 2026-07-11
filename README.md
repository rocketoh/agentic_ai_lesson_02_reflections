# Reflection Design Pattern — Email Agent

Agente que redacta emails profesionales aplicando el **Reflection Design Pattern**
(Agentic AI, Módulo 2 — Andrew Ng), usando **Mistral local vía Ollama**
(sin API key ni costos: todo corre en tu máquina).

## Flujo

1. **GENERAR v1** — el LLM redacta la primera versión del email.
2. **EVALUAR v1** — una rúbrica de 6 criterios (1–5 ★) actúa como *feedback externo*.
3. **REFLEXIONAR** — el LLM analiza la evaluación y produce un plan de mejora.
4. **GENERAR v2** — el LLM reescribe el email aplicando el plan.
5. **EVALUAR v2** — se confirma la mejora con la misma rúbrica.

El resultado muestra la **versión 1**, la **versión final** y ambas evaluaciones.

## Rúbrica (configurable)

Definida en [config/rubric.json](config/rubric.json) — edítala sin tocar código:

| Criterio | Qué mide |
|---|---|
| Claridad del propósito | El objetivo es evidente desde el inicio |
| Estructura y organización | Saludo, cuerpo lógico y cierre |
| Tono profesional | Registro cortés y consistente |
| Gramática y ortografía | Texto libre de errores |
| Llamada a acción | Qué se espera del destinatario |
| Completitud | Toda la información necesaria |

## Requisitos previos

- [Ollama](https://ollama.com/) instalado y en ejecución.
- El modelo Mistral descargado: `ollama pull mistral`

## Instalación

```bash
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

Opcionalmente copia `.env.example` como `.env` para ajustar modelos o parámetros
(no se requiere API key).

## Uso

```bash
python main.py "Email para solicitar una reunión con el equipo de ventas el viernes"
```

o en modo interactivo:

```bash
python main.py
```

## Estructura

```
agents/email_agent.py       # Orquesta el ciclo de reflexión
tools/ollama_client.py      # Cliente del servidor local de Ollama
tools/rubric_evaluator.py   # Evaluador con rúbrica (feedback externo)
prompts/email_prompts.py    # Prompts centralizados
config/settings.py          # Configuración (.env)
config/rubric.json          # Rúbrica editable
main.py                     # Punto de entrada (CLI)
```

## Configuración

Variables en `.env` (todas opcionales):

- `OLLAMA_HOST` — URL del servidor (defecto: `http://localhost:11434`).
- `PRIMARY_MODEL` — modelo generador (defecto: `mistral:latest`).
- `REFLECTION_MODEL` — modelo evaluador/reflexión (defecto: `mistral:latest`).
- `TEMPERATURE`, `MAX_TOKENS` — parámetros de generación.
- `RUBRIC_PATH` — ruta alternativa a la rúbrica.

> Consejo: puedes usar modelos distintos por rol, por ejemplo
> `REFLECTION_MODEL=llama3.1:latest` para que un modelo diferente evalúe y reflexione.
