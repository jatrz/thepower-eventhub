"""Estado tipado del grafo principal de S12.

Los campos de un turno se reinician en ``preparar_entrada``. La evidencia visual
y los mensajes se acumulan. No hay campos para bytes de imagen o audio.
"""

from __future__ import annotations

from typing import Annotated, Any

from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class EstadoS12(TypedDict, total=False):
    """Estado compartido por el grafo principal y el subgrafo investigar."""

    messages: Annotated[list, add_messages]
    thread_id: str
    turno: int
    modalidad: str
    entrada_es_audio: bool
    entrada_turno: dict[str, Any]
    transcripcion: str | None
    evidencia_visual: list[dict[str, Any]]
    evidencia_turno: dict[str, Any] | None
    respuesta_texto: str
    audio_salida: dict[str, Any] | None
    consulta_investigacion: str | None
    subpreguntas: list[str]
    resultados_web: list[dict[str, Any]]
    fuentes_recuperadas: list[dict[str, str]]
    fuentes_utilizadas: list[dict[str, str]]
    informe: str
    no_verificado: list[str]
    investigacion_parcial: bool
    investigacion_estado: str
    deadline_investigacion: float | None
    rondas_herramientas: int
    herramientas_turno: list[str]
    llamadas_generativas: int
    llamadas_turno: dict[str, int]
    duraciones: dict[str, float]
    inicio_turno_s: float
    nodos_ejecutados: list[dict[str, Any]]
    nodos_omitidos: list[str]
    errores: list[str]
    error_fatal: bool
    ruta: str
    traza_ultimo_turno: dict[str, Any]
    busqueda_pared_s: float
    busqueda_suma_s: float
    detalle_busquedas: list[dict[str, Any]]
