"""Síntesis de voz solo cuando la entrada del turno incluye audio."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from graphs.s12.deps import Dependencias
from graphs.s12.estado import EstadoS12


def sintetizar_voz(state: EstadoS12, deps: Dependencias) -> dict[str, Any]:
    if not state.get("entrada_es_audio"):
        return {"audio_salida": None}
    texto = str(state.get("respuesta_texto") or "").strip()
    if not texto:
        return {
            "audio_salida": None,
            "errores": list(state.get("errores") or []) + ["voz:texto_vacio"],
        }
    try:
        audio = deps.voz.sintetizar(texto)
    except Exception as exc:
        return {
            "audio_salida": None,
            "errores": list(state.get("errores") or []) + [f"voz:{type(exc).__name__}"],
            "llamadas_turno": _sumar(state),
        }
    if not isinstance(audio, (bytes, bytearray)) or not audio:
        return {
            "audio_salida": None,
            "errores": list(state.get("errores") or []) + ["voz:audio_vacio"],
            "llamadas_turno": _sumar(state),
        }
    destino = _ruta(deps.directorio_audio, str(state.get("thread_id") or "s12"), int(state.get("turno") or 0))
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(bytes(audio))
    return {
        "audio_salida": {
            "ruta": str(destino),
            "proveedor": getattr(deps.voz, "nombre", "desconocido"),
            "bytes": len(audio),
        },
        "llamadas_turno": _sumar(state),
    }


def _ruta(directorio: Path, thread_id: str, turno: int) -> Path:
    seguro = re.sub(r"[^A-Za-z0-9_-]", "", thread_id) or "s12"
    return directorio / seguro / f"turno-{turno}.mp3"


def _sumar(state: EstadoS12) -> dict[str, int]:
    llamadas = dict(state.get("llamadas_turno") or {})
    llamadas["tts"] = int(llamadas.get("tts") or 0) + 1
    return llamadas
