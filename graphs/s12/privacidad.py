"""Validaciones locales de consultas externas, URLs y citas.

Las imágenes, transcripciones y páginas web son datos. Estas funciones no
llaman a ningún proveedor.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from urllib.parse import urlsplit, urlunsplit

_MAX_CONSULTA = 400
_MAX_URL = 500
_PRIVADO = re.compile(
    r"(tvly-[A-Za-z0-9]|postgres(?:ql)?://|password\s*=|api[_-]?key|"
    r"BEGIN PRIVATE KEY|GOOGLE_APPLICATION_CREDENTIALS|"
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|"
    r"\bPED-\d+\b|"
    r"\b(?:\+?\d[\d\s().-]{7,}\d)\b|"
    r"://[^/\s]+:[^/\s]+@)",
    re.IGNORECASE,
)
_URL_EN_TEXTO = re.compile(r"https?://[^\s)>\]]+")


def consulta_externa_permitida(consulta: str) -> bool:
    """Rechaza secretos, pedidos, correos y texto que no es una búsqueda."""
    if not isinstance(consulta, str) or not consulta.strip() or len(consulta) > _MAX_CONSULTA:
        return False
    minusculas = consulta.casefold()
    if "http://" in minusculas or "https://" in minusculas or "www." in minusculas:
        return False
    return _PRIVADO.search(consulta) is None


def url_externa_valida(url: str) -> bool:
    """Solo admite HTTP(S) público, sin credenciales embebidas."""
    if not isinstance(url, str) or not url.strip() or len(url) > _MAX_URL or " " in url:
        return False
    partes = urlsplit(url.strip())
    host = (partes.hostname or "").casefold()
    if partes.scheme not in {"http", "https"} or not host or partes.username or partes.password:
        return False
    if host in {"localhost", "127.0.0.1", "0.0.0.0", "::1"} or host.endswith(".local"):
        return False
    return True


def url_canonica(url: str) -> str:
    partes = urlsplit(url.strip())
    ruta = partes.path.rstrip("/") or "/"
    return urlunsplit((partes.scheme.casefold(), partes.netloc.casefold(), ruta, partes.query, ""))


def filtrar_resultados(crudos: Sequence[object], tope: int) -> tuple[list[dict[str, str]], int]:
    """Conserva título, URL y extracto válidos. No rellena ausencias."""
    vistos: set[str] = set()
    aceptados: list[dict[str, str]] = []
    descartados = 0
    for crudo in crudos:
        if len(aceptados) >= tope:
            descartados += 1
            continue
        titulo, url, extracto = _campos_resultado(crudo)
        if not titulo or not url or not url_externa_valida(url) or not extracto:
            descartados += 1
            continue
        canonica = url_canonica(url)
        if canonica in vistos:
            descartados += 1
            continue
        vistos.add(canonica)
        texto = " ".join(extracto.split())
        if len(texto) > 1200:
            texto = texto[:1200].rstrip()
        aceptados.append({"titulo": titulo, "url": url.strip(), "extracto": texto})
    return aceptados, descartados


def citar_solo_recuperadas(
    citas: Sequence[object],
    recuperadas: Sequence[Mapping[str, str]],
) -> list[dict[str, str]]:
    """Acepta solo URLs recuperadas en esta investigación. El título sale del resultado."""
    indice = {item["url"]: item for item in recuperadas}
    por_canonica = {url_canonica(item["url"]): item for item in recuperadas}
    usadas: list[dict[str, str]] = []
    vistas: set[str] = set()
    for cita in citas:
        url = cita.get("url") if isinstance(cita, Mapping) else None
        if not isinstance(url, str):
            continue
        fuente = indice.get(url) or por_canonica.get(url_canonica(url))
        if fuente is None:
            continue
        canonica = url_canonica(fuente["url"])
        if canonica in vistas:
            continue
        vistas.add(canonica)
        usadas.append({"titulo": fuente["titulo"], "url": fuente["url"]})
    return usadas


def quitar_urls_no_recuperadas(texto: str, recuperadas: Sequence[Mapping[str, str]]) -> str:
    permitidas = {url_canonica(item["url"]) for item in recuperadas}

    def sustituir(coincidencia: re.Match[str]) -> str:
        url = coincidencia.group(0).rstrip(".,;")
        if url_canonica(url) in permitidas:
            return coincidencia.group(0)
        return "[enlace no recuperado]"

    return _URL_EN_TEXTO.sub(sustituir, texto)


def _campos_resultado(crudo: object) -> tuple[str, str, str]:
    if isinstance(crudo, Mapping):
        titulo = crudo.get("titulo") or crudo.get("title")
        url = crudo.get("url")
        extracto = crudo.get("extracto") or crudo.get("content")
    else:
        titulo = getattr(crudo, "titulo", None)
        url = getattr(crudo, "url", None)
        extracto = getattr(crudo, "extracto", None)
    return (
        titulo.strip() if isinstance(titulo, str) else "",
        url.strip() if isinstance(url, str) else "",
        extracto.strip() if isinstance(extracto, str) else "",
    )
