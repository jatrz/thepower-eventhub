"""Síntesis con Google Cloud Text-to-Speech. No fabrica audio si el proveedor falla."""

from __future__ import annotations

from typing import Any


class ErrorVoz(RuntimeError):
    def __init__(self, categoria: str) -> None:
        self.categoria = categoria
        super().__init__(categoria)


class SintetizadorGoogle:
    nombre = "google-cloud-texttospeech"

    def __init__(self, *, proyecto: str, voz: str, idioma: str, cliente: Any | None = None) -> None:
        self.proyecto = proyecto
        self.voz = voz
        self.idioma = idioma
        self._cliente = cliente

    def sintetizar(self, texto: str) -> bytes:
        if not texto.strip():
            raise ErrorVoz("texto_vacio")
        try:
            from google.cloud import texttospeech
        except ImportError as exc:
            raise ErrorVoz("sdk_no_instalado") from exc
        cliente = self._cliente or self._crear_cliente()
        try:
            respuesta = cliente.synthesize_speech(
                input=texttospeech.SynthesisInput(text=texto),
                voice=texttospeech.VoiceSelectionParams(
                    language_code=self.idioma,
                    name=self.voz,
                ),
                audio_config=texttospeech.AudioConfig(
                    audio_encoding=texttospeech.AudioEncoding.MP3
                ),
            )
        except ErrorVoz:
            raise
        except Exception as exc:
            raise ErrorVoz(type(exc).__name__) from None
        audio = getattr(respuesta, "audio_content", None)
        if not isinstance(audio, (bytes, bytearray)) or not audio:
            raise ErrorVoz("audio_vacio")
        return bytes(audio)

    def _crear_cliente(self) -> Any:
        from google.api_core.client_options import ClientOptions
        from google.cloud import texttospeech

        return texttospeech.TextToSpeechClient(
            client_options=ClientOptions(quota_project_id=self.proyecto)
        )
