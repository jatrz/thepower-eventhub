"""Proveedor Tavily inyectable. El grafo no lo llama si la consulta no está autorizada."""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from typing import Protocol

from graphs.s12.privacidad import consulta_externa_permitida, filtrar_resultados

TIMEOUT_DEFECTO = 15.0
MAX_RESULTADOS = 5


class ErrorBusqueda(RuntimeError):
    def __init__(self, categoria: str) -> None:
        self.categoria = categoria
        super().__init__(categoria)


class ProveedorBusqueda(Protocol):
    nombre: str

    def buscar(
        self,
        consulta: str,
        *,
        limite: int = MAX_RESULTADOS,
        timeout_s: float = TIMEOUT_DEFECTO,
    ) -> Sequence[object]:
        """Devuelve resultados propios o lanza ErrorBusqueda."""


class ProveedorTavily:
    nombre = "tavily"

    def __init__(self, cliente: object, *, timeout_s: float = TIMEOUT_DEFECTO) -> None:
        self._cliente = cliente
        self._timeout_s = timeout_s

    def buscar(
        self,
        consulta: str,
        *,
        limite: int = MAX_RESULTADOS,
        timeout_s: float | None = None,
    ) -> tuple[dict[str, str], ...]:
        if not consulta_externa_permitida(consulta):
            raise ErrorBusqueda("bloqueada")
        tope = min(MAX_RESULTADOS, limite if isinstance(limite, int) and limite > 0 else MAX_RESULTADOS)
        espera = self._timeout_s if timeout_s is None else min(self._timeout_s, max(0.05, timeout_s))
        try:
            respuesta = self._cliente.search(  # type: ignore[attr-defined]
                consulta,
                search_depth="basic",
                max_results=tope,
                include_answer=False,
                include_raw_content=False,
                timeout=espera,
            )
        except ErrorBusqueda:
            raise
        except Exception as exc:
            raise ErrorBusqueda(_categoria(exc)) from None
        if not isinstance(respuesta, Mapping) or not isinstance(respuesta.get("results"), list):
            raise ErrorBusqueda("respuesta_invalida")
        aceptados, _ = filtrar_resultados(respuesta["results"], tope)
        return tuple(aceptados)


def proveedor_tavily_desde_entorno() -> tuple[ProveedorBusqueda | None, str]:
    """Crea el cliente solo si hay clave. No inventa resultados ni imprime la clave."""
    clave = os.getenv("TAVILY_API_KEY", "").strip()
    if not clave:
        return None, "no_configurada"
    try:
        from tavily import TavilyClient
    except ImportError:
        return None, "no_instalado"
    return ProveedorTavily(TavilyClient(api_key=clave)), "tavily"


def _categoria(exc: BaseException) -> str:
    nombre = type(exc).__name__
    if nombre in {"InvalidAPIKeyError", "MissingAPIKeyError", "Unauthorized"}:
        return "autenticacion"
    if nombre in {"UsageLimitExceededError", "Timeout", "ReadTimeout", "ConnectTimeout"}:
        return "tiempo_agotado" if "Timeout" in nombre else "cuota"
    texto = str(exc).casefold()
    if "timed out" in texto or "timeout" in texto:
        return "tiempo_agotado"
    if "429" in texto or "quota" in texto:
        return "cuota"
    return "respuesta_invalida"
