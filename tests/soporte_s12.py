"""Dobles de prueba. No representan ejecuciones reales de proveedores."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import AIMessage


class ModeloGuion:
    nombre = "doble-chat"

    def __init__(self, respuestas: list[Any]) -> None:
        self.respuestas = list(respuestas)
        self.invocaciones: list[list[Any]] = []
        self.herramientas: list[Any] = []

    def bind_tools(self, herramientas: list[Any]) -> ModeloGuion:
        self.herramientas = list(herramientas)
        return self

    def invoke(self, mensajes: list[Any]) -> AIMessage:
        self.invocaciones.append(list(mensajes))
        if not self.respuestas:
            return AIMessage(content="Sin guion de prueba.")
        item = self.respuestas.pop(0)
        if isinstance(item, AIMessage):
            return item
        if isinstance(item, dict) and item.get("tool"):
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": item["tool"],
                        "args": item.get("args") or {},
                        "id": item.get("id") or f"call_{item['tool']}",
                    }
                ],
            )
        return AIMessage(content=str(item))


class CompletadorGuion:
    def __init__(self, salidas: list[dict[str, Any]]) -> None:
        self.salidas = list(salidas)
        self.llamadas: list[dict[str, Any]] = []

    def __call__(self, *, instrucciones: str, contenido: str, esquema: dict[str, Any]) -> dict[str, Any]:
        self.llamadas.append({"instrucciones": instrucciones, "contenido": contenido, "esquema": esquema})
        if not self.salidas:
            raise RuntimeError("sin_guion")
        return self.salidas.pop(0)


class VisionGuion:
    nombre = "doble-vision"

    def __init__(self, salida: dict[str, Any] | Exception) -> None:
        self.salida = salida
        self.llamadas = 0

    def extraer(self, datos: bytes, mime: str) -> dict[str, Any]:
        self.llamadas += 1
        if isinstance(self.salida, Exception):
            raise self.salida
        return self.salida


class TranscriptorGuion:
    nombre = "doble-stt"

    def __init__(self, texto: str | Exception) -> None:
        self.texto = texto
        self.llamadas = 0

    def transcribir(self, datos: bytes, mime: str) -> str:
        self.llamadas += 1
        if isinstance(self.texto, Exception):
            raise self.texto
        return self.texto


class VozGuion:
    nombre = "doble-tts"

    def __init__(self, audio: bytes | Exception = b"audio-de-prueba") -> None:
        self.audio = audio
        self.llamadas = 0

    def sintetizar(self, texto: str) -> bytes:
        self.llamadas += 1
        if isinstance(self.audio, Exception):
            raise self.audio
        return self.audio


class BusquedaGuion:
    nombre = "doble-busqueda"

    def __init__(self, resultados: list[dict[str, str]] | None = None, espera_s: float = 0) -> None:
        self.resultados = list(resultados or [])
        self.espera_s = espera_s
        self.llamadas: list[dict[str, Any]] = []

    def buscar(self, consulta: str, *, limite: int = 5, timeout_s: float = 15) -> list[dict[str, str]]:
        import time

        self.llamadas.append({"consulta": consulta, "limite": limite, "timeout_s": timeout_s})
        time.sleep(self.espera_s)
        return self.resultados[:limite]
