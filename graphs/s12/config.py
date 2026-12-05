"""Configuración de S12. No imprime secretos ni modifica el SDK global de gcloud."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from graphs.v2_chatbot import RAIZ_PROYECTO, cargar_entorno

DIRECTORIO_AUDIO = RAIZ_PROYECTO / "var" / "s12-audio"
PROYECTO_DEFECTO = "eventhub-gemini-claude-ft"
UBICACION_DEFECTO = "us"
MODELO_DEFECTO = "gemini-3.1-flash-lite"
VOZ_DEFECTO = "es-ES-Neural2-B"
IDIOMA_DEFECTO = "es-ES"
ADC_DEFECTO = "/home/jtrillo/.config/gcloud-eventhub/application_default_credentials.json"


class ErrorConfiguracionS12(RuntimeError):
    """Falta un dato local necesario. El mensaje no incluye secretos."""


@dataclass(frozen=True, slots=True)
class ConfiguracionS12:
    proyecto: str
    ubicacion: str
    modelo: str
    credenciales: str
    postgres_uri: str
    tavily_configurada: bool
    voz: str
    idioma: str
    langfuse: bool
    langsmith: bool

    def publica(self) -> dict[str, object]:
        """Estado visible. No incluye URI, claves ni contenido de credenciales."""
        return {
            "proyecto": self.proyecto,
            "ubicacion": self.ubicacion,
            "modelo": self.modelo,
            "credenciales_presentes": Path(self.credenciales).is_file(),
            "postgres_configurado": bool(self.postgres_uri),
            "tavily_configurada": self.tavily_configurada,
            "voz": self.voz,
            "idioma": self.idioma,
            "langfuse": self.langfuse,
            "langsmith": self.langsmith,
        }


def cargar_configuracion() -> ConfiguracionS12:
    """Lee ``.env`` del proyecto y fija el ADC solo en este proceso."""
    cargar_entorno()
    credenciales = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", ADC_DEFECTO).strip() or ADC_DEFECTO
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = credenciales
    proyecto = os.getenv("VERTEX_PROJECT", PROYECTO_DEFECTO).strip() or PROYECTO_DEFECTO
    os.environ.setdefault("GOOGLE_CLOUD_QUOTA_PROJECT", os.getenv("GOOGLE_CLOUD_QUOTA_PROJECT", proyecto).strip() or proyecto)
    if not Path(credenciales).is_file():
        raise ErrorConfiguracionS12(
            "No se encuentra el archivo ADC de S12. "
            "No se ha modificado la configuración global de gcloud."
        )
    return ConfiguracionS12(
        proyecto=proyecto,
        ubicacion=os.getenv("VERTEX_LOCATION", UBICACION_DEFECTO).strip() or UBICACION_DEFECTO,
        modelo=os.getenv("VERTEX_MODEL", MODELO_DEFECTO).strip() or MODELO_DEFECTO,
        credenciales=credenciales,
        postgres_uri=os.getenv("EVENTHUB_S12_POSTGRES_URI", "").strip(),
        tavily_configurada=bool(os.getenv("TAVILY_API_KEY", "").strip()),
        voz=os.getenv("TTS_VOICE", VOZ_DEFECTO).strip() or VOZ_DEFECTO,
        idioma=os.getenv("TTS_LANGUAGE", IDIOMA_DEFECTO).strip() or IDIOMA_DEFECTO,
        langfuse=_flag("EVENTHUB_S12_LANGFUSE"),
        langsmith=_flag("EVENTHUB_S12_LANGSMITH"),
    )


def exigir_postgres() -> str:
    configuracion = cargar_configuracion()
    if not configuracion.postgres_uri:
        raise ErrorConfiguracionS12(
            "EVENTHUB_S12_POSTGRES_URI no está configurada. El valor no se muestra."
        )
    return configuracion.postgres_uri


def _flag(nombre: str) -> bool:
    return os.getenv(nombre, "").strip().casefold() in {"1", "true", "si", "sí", "yes"}
