"""Presentación textual de S12. No inventa campos ni inserta HTML de la web."""

from __future__ import annotations

import html
import re
from typing import Any
from urllib.parse import urlparse

from graphs.s12.limites import LIMITES

_ETIQUETA = re.compile(r"</?[A-Za-z][^>]*>")
_SCRIPT = re.compile(r"<\s*script[\s\S]*?</\s*script\s*>", re.IGNORECASE)


def markdown_seguro(texto: str | None) -> str:
    if not texto:
        return ""
    limpio = _SCRIPT.sub("", str(texto))
    return _ETIQUETA.sub("", limpio)


def evidencia_legible(item: dict[str, Any] | None, *, vacio: str) -> str:
    if not item:
        return vacio
    lineas = [
        f"**Evento:** {_visible(item.get('evento'))}",
        f"**Fecha:** {_visible(item.get('fecha'))}",
        f"**Recinto:** {_visible(item.get('recinto'))}",
        f"**Número de pedido:** {_visible(item.get('numero_pedido'))}",
        f"**Verificado por herramienta:** {'sí' if item.get('verificado_por_herramienta') else 'no'}",
    ]
    otros = item.get("otros") or []
    if otros:
        lineas.append("**Otros datos visibles:**")
        for otro in otros:
            if isinstance(otro, dict):
                lineas.append(f"- {_visible(otro.get('campo'))}: {_visible(otro.get('valor'))}")
    ausentes = item.get("ausentes") or []
    if ausentes:
        lineas.append("**No visibles:** " + ", ".join(str(campo) for campo in ausentes))
    return "\n".join(lineas)


def evidencias_recordadas(items: list[dict[str, Any]] | None) -> str:
    if not items:
        return "Esta conversación todavía no tiene evidencia visual recordada."
    return "\n\n".join(
        evidencia_legible(item, vacio="Entrada visual sin campos.")
        + (f"\n\nTurno de origen: {item.get('turno')}" if item.get("turno") else "")
        for item in items
        if isinstance(item, dict)
    )


def metricas_investigacion(estado: dict[str, Any]) -> str:
    if not _hay_investigacion(estado):
        return (
            '<div class="eh-vacio"><strong>Sin investigación en este hilo</strong>'
            "<p>Pide una consulta amplia desde el chat, por ejemplo un desplazamiento, "
            "alojamiento y recomendaciones. El subgrafo investigar se activa solo.</p></div>"
        )
    busquedas = list(estado.get("detalle_busquedas") or [])
    ejecutadas = len(busquedas)
    recuperadas = len(estado.get("fuentes_recuperadas") or [])
    usadas = len(estado.get("fuentes_utilizadas") or [])
    pared = (estado.get("traza_ultimo_turno") or {}).get("duracion_total_s")
    estado_txt = _estado_investigacion(estado)
    tarjetas = [
        ("Subpreguntas", str(len(estado.get("subpreguntas") or []))),
        ("Búsquedas", f"{ejecutadas} / {LIMITES.busquedas_max}"),
        ("Recuperados", str(recuperadas)),
        ("Fuentes citadas", str(usadas)),
        ("Tiempo", _segundos(pared)),
        ("Estado", estado_txt),
    ]
    celdas = "".join(
        f'<article class="eh-metrica"><strong>{html.escape(valor)}</strong><span>{html.escape(nombre)}</span></article>'
        for nombre, valor in tarjetas
    )
    return f'<div class="eh-metricas">{celdas}</div>'


def subpreguntas_legibles(items: list[str] | None) -> str:
    if not items:
        return "No hay subpreguntas en este turno."
    return "\n".join(f"{indice}. {markdown_seguro(texto)}" for indice, texto in enumerate(items, start=1))


def busquedas_legibles(items: list[dict[str, Any]] | None) -> str:
    if not items:
        return "No hay búsquedas registradas."
    lineas = []
    for item in items:
        estado = str(item.get("estado") or "sin estado")
        marca = {"ok": "Correcta", "error": "Error", "omitida": "Omitida"}.get(estado, estado)
        duracion = item.get("duracion_s")
        extra = f" · {_segundos(duracion)}" if isinstance(duracion, (int, float)) else ""
        error = f" — {markdown_seguro(str(item.get('error')))}" if item.get("error") else ""
        lineas.append(f"- **{marca}**{extra}: {markdown_seguro(str(item.get('consulta') or 'Sin consulta'))}{error}")
    return "\n".join(lineas)


def fuentes_legibles(items: list[dict[str, Any]] | None, *, vacio: str) -> str:
    if not items:
        return vacio
    tarjetas = []
    for fuente in items:
        titulo = markdown_seguro(str(fuente.get("titulo") or "Sin título"))
        url = str(fuente.get("url") or "")
        dominio = _dominio(url)
        enlace = f"[{dominio}]({url})" if _url_valida(url) else "Enlace no válido"
        tarjetas.append(f"- **{titulo}** · {enlace}")
    return "\n".join(tarjetas)


def barras_duracion(
    duraciones: dict[str, Any] | None, pared: float | None, *,
    busqueda_pared: float | None = None, busqueda_suma: float | None = None,
) -> str:
    if not duraciones:
        cuerpo = '<p class="eh-nota">No hay duraciones de nodo en este turno.</p>'
    else:
        pares = [(str(nombre), float(valor)) for nombre, valor in duraciones.items() if isinstance(valor, (int, float))]
        maximo = max((valor for _nombre, valor in pares), default=0.0) or 1.0
        filas = []
        for nombre, valor in pares:
            ancho = max(2, round(valor / maximo * 100))
            filas.append(
                f'<div class="eh-barra"><span>{html.escape(nombre)}</span>'
                f'<b><i style="width:{ancho}%"></i></b><em>{valor:.2f} s</em></div>'
            )
        cuerpo = "".join(filas)
    pared_txt = _segundos(pared) if isinstance(pared, (int, float)) else "No disponible en este turno"
    suma = sum(float(v) for v in (duraciones or {}).values() if isinstance(v, (int, float)))
    busquedas = ""
    if busqueda_pared is not None and busqueda_suma is not None and busqueda_suma > 0:
        busquedas = (
            f'<p><strong>Búsquedas en paralelo, pared:</strong> {_segundos(busqueda_pared)} · '
            f'<strong>Suma individual de búsquedas:</strong> {_segundos(busqueda_suma)}</p>'
        )
    return (
        f'<div class="eh-tiempos"><p class="eh-nota">Suma de nodos medidos, sin duplicar el subgrafo padre. '
        f'No es el tiempo de pared.</p>{cuerpo}<p><strong>Suma de nodos:</strong> {suma:.2f} s</p>'
        f'<p><strong>Tiempo de pared:</strong> {html.escape(pared_txt)}</p>{busquedas}</div>'
    )


def llamadas_legibles(llamadas: dict[str, Any] | None) -> str:
    datos = llamadas or {}
    return "\n".join(
        f"- **{nombre}:** {int(datos.get(nombre) or 0)}"
        for nombre in ("gemini", "tavily", "tts")
    )


def errores_legibles(errores: list[str] | None) -> str:
    if not errores:
        return "Sin errores en el último turno."
    return "\n".join(f"- {markdown_seguro(_error(item))}" for item in errores)


def _hay_investigacion(estado: dict[str, Any]) -> bool:
    return bool(estado.get("subpreguntas") or estado.get("informe") or estado.get("detalle_busquedas"))


def _estado_investigacion(estado: dict[str, Any]) -> str:
    if estado.get("errores") and not estado.get("informe"):
        return "error"
    if estado.get("investigacion_parcial"):
        return "parcial"
    return str(estado.get("investigacion_estado") or "sin estado")


def _visible(valor: Any) -> str:
    if valor is None or valor == "":
        return "No visible"
    return markdown_seguro(str(valor))


def _segundos(valor: Any) -> str:
    if not isinstance(valor, (int, float)):
        return "No disponible"
    return f"{valor:.2f} s"


def _dominio(url: str) -> str:
    if not _url_valida(url):
        return "sin dominio"
    return urlparse(url).netloc or "sin dominio"


def _url_valida(url: str) -> bool:
    analizadas = urlparse(url)
    return analizadas.scheme in {"http", "https"} and bool(analizadas.netloc)


def _error(item: str) -> str:
    texto = str(item)
    if texto.startswith("chatbot:"):
        return f"El modelo no ha podido completar la respuesta ({texto.split(':', 1)[1]})."
    if texto.startswith("imagen:"):
        return "No se ha podido leer la imagen. No se han inventado campos."
    if texto.startswith("voz:"):
        return "La respuesta textual está disponible, pero la síntesis de voz ha fallado."
    return texto
