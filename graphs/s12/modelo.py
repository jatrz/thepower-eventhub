"""Adaptador de Gemini en Vertex para LangGraph.

Traduce mensajes y function calls. No ejecuta las herramientas: eso lo hace el
grafo con las funciones reales de EventHub.
"""

from __future__ import annotations

import base64
import json
import re
import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage

from graphs.v2_chatbot import texto_de_mensaje


class ErrorModelo(RuntimeError):
    """Fallo del adaptador. El mensaje no copia la respuesta del proveedor."""

    def __init__(self, categoria: str) -> None:
        self.categoria = categoria
        super().__init__(categoria)


class AdaptadorGemini:
    """Cliente inyectable. ``cliente=None`` construye el cliente real solo al llamar."""

    nombre = "gemini-vertex"

    def __init__(
        self,
        *,
        proyecto: str,
        ubicacion: str,
        modelo: str,
        cliente: Any | None = None,
    ) -> None:
        self.proyecto = proyecto
        self.ubicacion = ubicacion
        self.modelo = modelo
        self._cliente = cliente
        self._herramientas: list[Any] = []

    def bind_tools(self, herramientas: Sequence[Any]) -> AdaptadorGemini:
        copia = AdaptadorGemini(
            proyecto=self.proyecto,
            ubicacion=self.ubicacion,
            modelo=self.modelo,
            cliente=self._cliente,
        )
        copia._herramientas = list(herramientas)
        return copia

    def invoke(self, mensajes: Sequence[BaseMessage]) -> AIMessage:
        sistema, contenidos = contenidos_desde_mensajes(mensajes)
        try:
            respuesta = self._cliente_real().models.generate_content(
                model=self.modelo,
                contents=contenidos,
                config=self._configuracion(sistema, herramientas=self._herramientas),
            )
        except ErrorModelo:
            raise
        except Exception as exc:
            raise ErrorModelo(_categoria(exc)) from None
        return interpretar_respuesta(respuesta)

    def completar_json(
        self,
        *,
        instrucciones: str,
        contenido: str,
        esquema: Mapping[str, Any],
    ) -> dict[str, Any]:
        try:
            respuesta = self._cliente_real().models.generate_content(
                model=self.modelo,
                contents=contenido,
                config=self._configuracion(instrucciones, esquema=esquema),
            )
        except ErrorModelo:
            raise
        except Exception as exc:
            raise ErrorModelo(_categoria(exc)) from None
        texto = getattr(respuesta, "text", None)
        if not isinstance(texto, str) or not texto.strip():
            texto = texto_de_mensaje(interpretar_respuesta(respuesta))
        return json_desde_texto(texto)

    def _cliente_real(self) -> Any:
        if self._cliente is not None:
            return self._cliente
        from google import genai

        self._cliente = genai.Client(
            vertexai=True,
            project=self.proyecto,
            location=self.ubicacion,
        )
        return self._cliente

    def _configuracion(
        self,
        sistema: str,
        *,
        herramientas: Sequence[Any] | None = None,
        esquema: Mapping[str, Any] | None = None,
    ) -> Any:
        from google.genai import types

        opciones: dict[str, Any] = {
            "system_instruction": sistema or None,
            "temperature": 0.0,
            "candidate_count": 1,
            "max_output_tokens": 2048,
            "automatic_function_calling": types.AutomaticFunctionCallingConfig(disable=True),
        }
        if herramientas:
            opciones["tools"] = [types.Tool(function_declarations=declaraciones(herramientas))]
        if esquema is not None:
            opciones["response_mime_type"] = "application/json"
            opciones["response_schema"] = dict(esquema)
        return types.GenerateContentConfig(**opciones)


def declaraciones(herramientas: Sequence[Any]) -> list[Any]:
    """Convierte herramientas LangChain en declaraciones de Gemini, sin ejecutarlas."""
    from google.genai import types

    resultado = []
    for herramienta in herramientas:
        esquema = herramienta.args_schema.model_json_schema()
        esquema.pop("title", None)
        declaracion = types.FunctionDeclaration(
            name=herramienta.name,
            description=herramienta.description,
            parameters_json_schema=esquema,
        )
        resultado.append(declaracion)
    return resultado


def contenidos_desde_mensajes(mensajes: Sequence[BaseMessage]) -> tuple[str, list[Any]]:
    from google.genai import types

    sistema: list[str] = []
    contenidos = []
    for mensaje in mensajes:
        if isinstance(mensaje, SystemMessage):
            sistema.append(texto_de_mensaje(mensaje))
            continue
        if isinstance(mensaje, HumanMessage):
            contenidos.append(
                types.Content(role="user", parts=[types.Part(text=texto_de_mensaje(mensaje) or " ")])
            )
            continue
        if isinstance(mensaje, AIMessage):
            partes = []
            texto = texto_de_mensaje(mensaje)
            if texto:
                partes.append(types.Part(text=texto))
            firmas = list((mensaje.additional_kwargs or {}).get("thought_signatures") or [])
            for indice, llamada in enumerate(mensaje.tool_calls):
                opciones: dict[str, Any] = {
                    "function_call": types.FunctionCall(
                        name=str(llamada.get("name")),
                        args=dict(llamada.get("args") or {}),
                        id=str(llamada.get("id")) if llamada.get("id") else None,
                    )
                }
                firma = _firma(firmas[indice]) if indice < len(firmas) else None
                if firma is not None:
                    opciones["thought_signature"] = firma
                partes.append(types.Part(**opciones))
            contenidos.append(types.Content(role="model", parts=partes or [types.Part(text=" ")]))
            continue
        if isinstance(mensaje, ToolMessage):
            contenidos.append(
                types.Content(
                    role="user",
                    parts=[
                        types.Part(
                            function_response=types.FunctionResponse(
                                name=mensaje.name or "herramienta",
                                response={"resultado": texto_de_mensaje(mensaje)},
                            )
                        )
                    ],
                )
            )
    return "\n\n".join(parte for parte in sistema if parte), contenidos


def interpretar_respuesta(respuesta: Any) -> AIMessage:
    partes = _partes(respuesta)
    if not partes:
        texto = getattr(respuesta, "text", None)
        return AIMessage(content=texto.strip() if isinstance(texto, str) else "")
    textos: list[str] = []
    llamadas = []
    firmas: list[str] = []
    for indice, parte in enumerate(partes):
        funcion = getattr(parte, "function_call", None)
        nombre = getattr(funcion, "name", None) if funcion is not None else None
        if nombre:
            args = getattr(funcion, "args", None) or {}
            if not isinstance(args, dict):
                args = dict(args)
            identificador = getattr(funcion, "id", None) or f"call_{uuid.uuid4().hex[:12]}_{indice}"
            llamadas.append({"name": str(nombre), "args": args, "id": str(identificador)})
            firmas.append(_firma_texto(getattr(parte, "thought_signature", None)))
            continue
        texto = getattr(parte, "text", None)
        if isinstance(texto, str) and texto.strip():
            textos.append(texto.strip())
    extra = {"thought_signatures": firmas} if any(firmas) else {}
    return AIMessage(content="\n".join(textos), tool_calls=llamadas, additional_kwargs=extra)


def json_desde_texto(texto: str) -> dict[str, Any]:
    limpio = texto.strip()
    if limpio.startswith("```"):
        limpio = re.sub(r"^```(?:json)?\s*", "", limpio)
        limpio = re.sub(r"\s*```$", "", limpio)
    try:
        datos = json.loads(limpio)
    except json.JSONDecodeError as exc:
        raise ErrorModelo("json_invalido") from exc
    if not isinstance(datos, dict):
        raise ErrorModelo("json_no_objeto")
    return datos


def _categoria(exc: Exception) -> str:
    estado = getattr(exc, "status", None)
    nombre = type(exc).__name__
    if isinstance(estado, str) and estado.replace("_", "").isalnum():
        return f"{nombre}:{estado}"
    return nombre


def _firma(valor: Any) -> bytes | None:
    if isinstance(valor, (bytes, bytearray)) and valor:
        return bytes(valor)
    if isinstance(valor, str) and valor:
        try:
            decodificada = base64.b64decode(valor, validate=True)
        except ValueError:
            return None
        return decodificada or None
    return None


def _firma_texto(valor: Any) -> str:
    firma = _firma(valor)
    if firma is None:
        return ""
    return base64.b64encode(firma).decode("ascii")


def _partes(respuesta: Any) -> list[Any]:
    candidatos = getattr(respuesta, "candidates", None) or []
    if not candidatos:
        return []
    contenido = getattr(candidatos[0], "content", None)
    return list(getattr(contenido, "parts", None) or [])
