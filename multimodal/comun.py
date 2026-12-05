"""Utilidades de archivos temporales. No llama a proveedores."""

from __future__ import annotations

import wave
from pathlib import Path

IMAGENES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
}
AUDIOS = {
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/mpeg": ".mp3",
    "audio/mp3": ".mp3",
    "audio/webm": ".webm",
    "audio/mp4": ".m4a",
    "audio/x-m4a": ".m4a",
}


class ErrorEntrada(ValueError):
    def __init__(self, categoria: str) -> None:
        self.categoria = categoria
        super().__init__(categoria)


def leer_archivo(ruta: str, *, max_bytes: int) -> bytes:
    path = Path(ruta)
    if not path.is_file():
        raise ErrorEntrada("archivo_ausente")
    datos = path.read_bytes()
    if not datos:
        raise ErrorEntrada("archivo_vacio")
    if len(datos) > max_bytes:
        raise ErrorEntrada("archivo_demasiado_grande")
    return datos


def mime_imagen(mime: str, ruta: str) -> str:
    normalizado = (mime or _mime_por_sufijo(ruta, IMAGENES)).casefold()
    if normalizado not in IMAGENES:
        raise ErrorEntrada("formato_imagen_no_soportado")
    return normalizado


def mime_audio(mime: str, ruta: str) -> str:
    normalizado = (mime or _mime_por_sufijo(ruta, AUDIOS)).casefold()
    if normalizado not in AUDIOS:
        raise ErrorEntrada("formato_audio_no_soportado")
    return normalizado


def duracion_wav(datos: bytes) -> float | None:
    path = Path("no-se-usa")
    del path
    try:
        import io

        with wave.open(io.BytesIO(datos), "rb") as archivo:
            frames = archivo.getnframes()
            rate = archivo.getframerate()
        if rate <= 0:
            return None
        return frames / float(rate)
    except (wave.Error, EOFError):
        return None


def _mime_por_sufijo(ruta: str, tabla: dict[str, str]) -> str:
    sufijo = Path(ruta).suffix.casefold()
    for mime, extension in tabla.items():
        if sufijo == extension:
            return mime
    return ""
