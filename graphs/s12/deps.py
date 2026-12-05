"""Dependencias de una ejecución. Los dobles de prueba sustituyen a los proveedores."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from graphs.s12.limites import LIMITES, Limites
from tools.busqueda_web import ProveedorBusqueda


class ModeloChat(Protocol):
    def bind_tools(self, herramientas: list[Any]) -> Any: ...

    def invoke(self, mensajes: list[Any]) -> Any: ...


class Vision(Protocol):
    nombre: str

    def extraer(self, datos: bytes, mime: str) -> dict[str, Any]: ...


class Transcriptor(Protocol):
    nombre: str

    def transcribir(self, datos: bytes, mime: str) -> str: ...


class Voz(Protocol):
    nombre: str

    def sintetizar(self, texto: str) -> bytes: ...


Completador = Callable[..., dict[str, Any]]


@dataclass
class Dependencias:
    modelo: ModeloChat
    completar: Completador
    vision: Vision
    transcriptor: Transcriptor
    voz: Voz
    busqueda: ProveedorBusqueda | None = None
    motivo_busqueda: str = "no_configurada"
    politicas: str = ""
    limites: Limites = field(default_factory=lambda: LIMITES)
    directorio_audio: Path = field(default_factory=lambda: Path("var/s12-audio"))


def dependencias_inertes() -> Dependencias:
    def prohibido(*_args: object, **_kwargs: object) -> Any:
        raise RuntimeError("El diagrama no ejecuta proveedores.")

    class _Vacio:
        nombre = "inerte"

        def bind_tools(self, herramientas: list[Any]) -> Any:
            return self

        def invoke(self, mensajes: list[Any]) -> Any:
            return prohibido()

        def extraer(self, datos: bytes, mime: str) -> dict[str, Any]:
            return prohibido()

        def transcribir(self, datos: bytes, mime: str) -> str:
            return prohibido()

        def sintetizar(self, texto: str) -> bytes:
            return prohibido()

    vacio = _Vacio()
    return Dependencias(
        modelo=vacio,
        completar=prohibido,
        vision=vacio,
        transcriptor=vacio,
        voz=vacio,
        busqueda=None,
        motivo_busqueda="diagrama",
    )
