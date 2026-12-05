"""Proveedores multimodales de S12. Las pruebas sustituyen estas clases."""

from multimodal.stt import TranscriptorGemini
from multimodal.tts import SintetizadorGoogle
from multimodal.vision import ExtractorVisionGemini

__all__ = ["ExtractorVisionGemini", "TranscriptorGemini", "SintetizadorGoogle"]
