"""Cliente para modelos locales servidos por Ollama.

Encapsula la comunicación con el servidor local de Ollama para que
el resto del proyecto no dependa directamente de su SDK.
"""

from typing import Dict, List, Optional

import ollama

from config import settings


class OllamaClientError(Exception):
    """Error al comunicarse con el servidor de Ollama."""


class OllamaClient:
    """Cliente ligero sobre el SDK oficial de Ollama.

    Attributes:
        client: Instancia del SDK de Ollama apuntando al host configurado.
    """

    def __init__(self, host: Optional[str] = None) -> None:
        """Inicializa el cliente.

        Args:
            host: URL del servidor de Ollama. Si es None, se toma de la configuración
                (por defecto http://localhost:11434).
        """
        self.client = ollama.Client(host=host or settings.OLLAMA_HOST)

    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Envía una conversación al modelo local y devuelve el texto de respuesta.

        Args:
            messages: Lista de mensajes con formato {"role": ..., "content": ...}.
            model: Modelo a usar (ej. "mistral:latest"). Por defecto, PRIMARY_MODEL.
            temperature: Temperatura de muestreo. Por defecto, la de la configuración.
            max_tokens: Máximo de tokens de salida. Por defecto, el de la configuración.

        Returns:
            Contenido de texto de la respuesta del modelo.

        Raises:
            OllamaClientError: Si el servidor no responde, el modelo no está
                instalado o la respuesta llega vacía.
        """
        nombre_modelo = model or settings.PRIMARY_MODEL
        try:
            respuesta = self.client.chat(
                model=nombre_modelo,
                messages=messages,
                options={
                    "temperature": temperature if temperature is not None else settings.TEMPERATURE,
                    "num_predict": max_tokens or settings.MAX_TOKENS,
                },
            )
        except ollama.ResponseError as exc:
            if "not found" in str(exc).lower():
                raise OllamaClientError(
                    f"El modelo '{nombre_modelo}' no está instalado en Ollama. "
                    f"Instálalo con: ollama pull {nombre_modelo}"
                ) from exc
            raise OllamaClientError(f"Error del servidor de Ollama: {exc}") from exc
        except ConnectionError as exc:
            raise OllamaClientError(
                f"No se pudo conectar a Ollama en {settings.OLLAMA_HOST}. "
                "Verifica que Ollama esté en ejecución (comando: ollama serve)."
            ) from exc
        except Exception as exc:
            raise OllamaClientError(f"Error al llamar a Ollama: {exc}") from exc

        contenido = respuesta["message"]["content"]
        if not contenido:
            raise OllamaClientError("Ollama devolvió una respuesta vacía.")

        return contenido.strip()

    def completar(
        self,
        system: str,
        user: str,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> str:
        """Atajo para una llamada simple system + user.

        Args:
            system: Instrucción de sistema.
            user: Mensaje del usuario.
            model: Modelo a usar (opcional).
            temperature: Temperatura de muestreo (opcional).

        Returns:
            Texto de respuesta del modelo.
        """
        return self.chat(
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            model=model,
            temperature=temperature,
        )
