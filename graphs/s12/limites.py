"""Límites efectivos de S12. Las pruebas pueden reducirlos."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Limites:
    subpreguntas_min: int = 3
    subpreguntas_max: int = 5
    busquedas_max: int = 5
    resultados_por_busqueda: int = 5
    timeout_busqueda_s: float = 15.0
    presupuesto_investigacion_s: float = 90.0
    llamadas_generativas_max: int = 8
    rondas_herramientas_max: int = 4
    recursion_limit: int = 30
    imagen_bytes_max: int = 7 * 1024 * 1024
    audio_bytes_max: int = 10 * 1024 * 1024
    audio_segundos_max: float = 60.0


LIMITES = Limites()
