"""Dibuja el Mermaid real del grafo compilado, sin servicios externos."""

from __future__ import annotations

import html
import math
import re
from dataclasses import dataclass

_NODO = re.compile(
    r"^(?P<id>[A-Za-z0-9_\\:.-]+)"
    r"(?:\(\[<p>(?P<html>.+?)</p>\]\)|\((?P<texto>[^)]*)\))"
    r"(?::::(?P<clase>\w+))?$"
)
_ARISTA = re.compile(
    r"^(?P<origen>[A-Za-z0-9_\\:.-]+)\s+(?P<estilo>-{1,2}\.?->)\s+(?P<destino>[A-Za-z0-9_\\:.-]+);$"
)
_SUB = re.compile(r"^subgraph\s+(?P<nombre>\S+)$")

ANCHO = 168
ALTO = 32
SEP_X = 28
SEP_Y = 28
MARGEN = 48
_ORDEN_PRINCIPAL = ("__start__", "preparar_entrada", "chatbot", "herramientas", "consolidar", "sintetizar_voz", "__end__")
_ORDEN_SUBGRAFO = ("planificar", "buscar_web", "validar_resultados", "sintetizar")


@dataclass(frozen=True)
class NodoGrafo:
    identificador: str
    etiqueta: str
    clase: str
    subgrafo: str | None


@dataclass(frozen=True)
class AristaGrafo:
    origen: str
    destino: str
    punteada: bool


def parsear_mermaid(texto: str) -> tuple[list[NodoGrafo], list[AristaGrafo]]:
    """Extrae nodos y aristas literales. No añade conexiones."""
    nodos: list[NodoGrafo] = []
    aristas: list[AristaGrafo] = []
    vistos: set[str] = set()
    subgrafo: str | None = None
    for cruda in texto.splitlines():
        linea = cruda.strip()
        if not linea or linea.startswith("---") or linea.startswith("config:") or linea.startswith("flowchart:"):
            continue
        if linea == "end":
            subgrafo = None
            continue
        sub = _SUB.match(linea)
        if sub:
            subgrafo = sub.group("nombre")
            continue
        if linea.startswith("classDef") or linea.startswith("graph "):
            continue
        arista = _ARISTA.match(linea)
        if arista:
            aristas.append(
                AristaGrafo(
                    arista.group("origen"),
                    arista.group("destino"),
                    "." in arista.group("estilo"),
                )
            )
            continue
        nodo = _NODO.match(linea)
        if nodo and nodo.group("id") not in vistos:
            etiqueta = nodo.group("html") or nodo.group("texto") or nodo.group("id")
            vistos.add(nodo.group("id"))
            nodos.append(
                NodoGrafo(nodo.group("id"), html.unescape(etiqueta), nodo.group("clase") or "", subgrafo)
            )
    return nodos, aristas


def svg_desde_mermaid(texto: str, activos: set[str] | None = None) -> str:
    """SVG local con la misma topología que el Mermaid compilado."""
    nodos, aristas = parsear_mermaid(texto)
    if not nodos:
        return _vacio("El grafo compilado no ha devuelto nodos.")
    posiciones = _colocar(nodos, aristas)
    activos_norm = {item.strip() for item in (activos or set()) if item}
    ancho = max(x + ANCHO for x, _y in posiciones.values()) + MARGEN
    alto = max(y + ALTO for _x, y in posiciones.values()) + MARGEN + 8
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" '
        f'role="img" aria-label="Diagrama real del grafo S12">',
        '<rect width="100%" height="100%" fill="var(--eh-fondo, #0b1220)"/>',
        _subgrafos(nodos, posiciones),
        _marcador(),
    ]
    for arista, puntos in _trazar_aristas(aristas, posiciones):
        partes.append(_arista(puntos, arista.punteada, arista.origen, arista.destino))
    for nodo in nodos:
        partes.append(_nodo(nodo, posiciones[nodo.identificador], activos_norm))
    partes.append("</svg>")
    svg = "".join(partes)
    if "<script" in svg.casefold():
        raise RuntimeError("svg_inseguro")
    return svg


def png_desde_svg_layout(texto: str, activos: set[str] | None = None) -> bytes:
    """PNG local con la misma colocación. No llama a mermaid.ink."""
    from PIL import Image, ImageDraw

    nodos, aristas = parsear_mermaid(texto)
    posiciones = _colocar(nodos, aristas)
    if not posiciones:
        imagen = Image.new("RGB", (320, 48), "#0b1220")
        return _png(imagen)
    ancho = max(x + ANCHO for x, _y in posiciones.values()) + MARGEN
    alto = max(y + ALTO for _x, y in posiciones.values()) + MARGEN
    imagen = Image.new("RGB", (ancho, alto), "#0b1220")
    draw = ImageDraw.Draw(imagen)
    for nombre, puntos in _puntos_subgrafo(nodos, posiciones).items():
        x0 = min(x for x, _y in puntos) - 10
        y0 = min(y for _x, y in puntos) - 18
        x1 = max(x for x, _y in puntos) + ANCHO + 10
        y1 = max(y for _x, y in puntos) + ALTO + 10
        draw.rounded_rectangle((x0, y0, x1, y1), radius=8, outline="#7c6cf0", width=2)
        draw.text((x0 + 8, y0 + 2), nombre, fill="#c4b5fd")
    for arista, puntos in _trazar_aristas(aristas, posiciones):
        for inicio, fin in zip(puntos, puntos[1:]):
            distancia = math.dist(inicio, fin)
            if arista.punteada and distancia:
                for avance in range(0, math.ceil(distancia), 9):
                    a = tuple(inicio[i] + (fin[i] - inicio[i]) * avance / distancia for i in (0, 1))
                    b = tuple(inicio[i] + (fin[i] - inicio[i]) * min(avance + 5, distancia) / distancia for i in (0, 1))
                    draw.line((a, b), fill="#7f93b0", width=2)
            else:
                draw.line((inicio, fin), fill="#7f93b0", width=2)
        inicio, fin = puntos[-2:]
        distancia = math.dist(inicio, fin)
        dx, dy = ((fin[i] - inicio[i]) / distancia for i in (0, 1))
        draw.polygon((fin, (fin[0] - 7 * dx + 3 * dy, fin[1] - 7 * dy - 3 * dx),
                      (fin[0] - 7 * dx - 3 * dy, fin[1] - 7 * dy + 3 * dx)), fill="#7f93b0")
    activos_norm = {item.strip() for item in (activos or set()) if item}
    for nodo in nodos:
        x, y = posiciones[nodo.identificador]
        activo = nodo.etiqueta in activos_norm or nodo.identificador in activos_norm
        draw.rounded_rectangle((x, y, x + ANCHO, y + ALTO), radius=6, fill="#1e3a5f" if activo else "#182338", outline="#3b82f6" if activo else "#2a3c56", width=2)
        draw.text((x + 8, y + 8), nodo.etiqueta[:22], fill="#e8eef8")
    return _png(imagen)


def _png(imagen) -> bytes:
    import io

    buffer = io.BytesIO()
    imagen.save(buffer, format="PNG")
    return buffer.getvalue()


def _colocar(nodos: list[NodoGrafo], aristas: list[AristaGrafo]) -> dict[str, tuple[int, int]]:
    """Coloca el subgrafo en su propia columna. No cambia las aristas."""
    del aristas
    principales = sorted((nodo for nodo in nodos if not nodo.subgrafo), key=_orden_principal)
    internos = sorted((nodo for nodo in nodos if nodo.subgrafo), key=_orden_subgrafo)
    posiciones: dict[str, tuple[int, int]] = {}
    for indice, nodo in enumerate(principales):
        posiciones[nodo.identificador] = (MARGEN, MARGEN + indice * (ALTO + SEP_Y))
    ancla = next((posiciones[nodo.identificador][1] for nodo in principales if nodo.etiqueta == "chatbot"), MARGEN)
    columna = MARGEN + ANCHO + 96
    for indice, nodo in enumerate(internos):
        posiciones[nodo.identificador] = (columna, ancla + indice * (ALTO + SEP_Y))
    return posiciones


def _orden_principal(nodo: NodoGrafo) -> tuple[int, str]:
    try:
        return (_ORDEN_PRINCIPAL.index(nodo.etiqueta), nodo.identificador)
    except ValueError:
        return (len(_ORDEN_PRINCIPAL), nodo.identificador)


def _orden_subgrafo(nodo: NodoGrafo) -> tuple[int, str]:
    try:
        return (_ORDEN_SUBGRAFO.index(nodo.etiqueta), nodo.identificador)
    except ValueError:
        return (len(_ORDEN_SUBGRAFO), nodo.identificador)


def _retroceso(arista: AristaGrafo, orden: list[str]) -> bool:
    if arista.origen not in orden or arista.destino not in orden:
        return False
    return orden.index(arista.destino) < orden.index(arista.origen)


def _puntos_subgrafo(nodos: list[NodoGrafo], posiciones: dict[str, tuple[int, int]]) -> dict[str, list[tuple[int, int]]]:
    grupos: dict[str, list[tuple[int, int]]] = {}
    for nodo in nodos:
        if nodo.subgrafo and nodo.identificador in posiciones:
            grupos.setdefault(nodo.subgrafo, []).append(posiciones[nodo.identificador])
    return grupos


def _subgrafos(nodos: list[NodoGrafo], posiciones: dict[str, tuple[int, int]]) -> str:
    grupos = _puntos_subgrafo(nodos, posiciones)
    partes = []
    for nombre, puntos in grupos.items():
        x0 = min(x for x, _y in puntos) - 10
        y0 = min(y for _x, y in puntos) - 18
        x1 = max(x for x, _y in puntos) + ANCHO + 10
        y1 = max(y for _x, y in puntos) + ALTO + 10
        partes.append(
            f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="8" '
            'fill="var(--eh-investigar-fondo, rgba(124,108,240,0.08))" stroke="var(--eh-investigar, #7c6cf0)" stroke-dasharray="4 3"/>'
            f'<text x="{x0 + 8}" y="{y0 + 12}" fill="var(--eh-investigar, #c4b5fd)" font-size="11" '
            f'font-family="Segoe UI, sans-serif">{html.escape(nombre)}</text>'
        )
    return "".join(partes)


def _marcador() -> str:
    return (
        '<defs><marker id="eh-flecha" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto">'
        '<path d="M0,0 L7,3 L0,6 Z" fill="var(--eh-suave, #7f93b0)"/></marker></defs>'
    )


def _puntos_arista(origen: tuple[int, int], destino: tuple[int, int]) -> list[tuple[float, float]]:
    x1, y1 = origen
    x2, y2 = destino
    if x1 == x2 and y2 - y1 == ALTO + SEP_Y:
        return [(x1 + ANCHO / 2, y1 + ALTO), (x2 + ANCHO / 2, y2)]
    if x1 == x2:
        inicio = (x1, y1 + ALTO / 2)
        fin = (x2, y2 + ALTO / 2)
        lateral = x1 - (40 if y2 > y1 else 22)
        return [inicio, (lateral, inicio[1]), (lateral, fin[1]), fin]
    if x2 > x1:
        inicio = (x1 + ANCHO, y1 + ALTO / 2)
        fin = (x2, y2 + ALTO / 2)
    else:
        inicio = (x1, y1 + ALTO / 2)
        fin = (x2 + ANCHO, y2 + ALTO / 2)
    medio = (inicio[0] + fin[0]) / 2
    return [inicio, (medio, inicio[1]), (medio, fin[1]), fin]


def _trazar_aristas(
    aristas: list[AristaGrafo], posiciones: dict[str, tuple[int, int]],
) -> list[tuple[AristaGrafo, list[tuple[float, float]]]]:
    validas = [a for a in aristas if a.origen in posiciones and a.destino in posiciones]
    laterales = [
        a for a in validas
        if posiciones[a.origen][0] == posiciones[a.destino][0]
        and posiciones[a.destino][1] - posiciones[a.origen][1] != ALTO + SEP_Y
    ]
    puertos: dict[str, list[int]] = {}
    for indice, arista in enumerate(laterales):
        for nombre in (arista.origen, arista.destino):
            puertos.setdefault(nombre, []).append(indice)
    trazadas = []
    for arista in validas:
        origen, destino = posiciones[arista.origen], posiciones[arista.destino]
        puntos = _puntos_arista(origen, destino)
        if arista in laterales:
            indice = laterales.index(arista)
            lateral = origen[0] - MARGEN * (indice + 1) / (len(laterales) + 1)
            extremos = []
            for nombre in (arista.origen, arista.destino):
                x, y = posiciones[nombre]
                conexiones = puertos[nombre]
                extremos.append((x, y + ALTO * (conexiones.index(indice) + 1) / (len(conexiones) + 1)))
            inicio, fin = extremos
            puntos = [inicio, (lateral, inicio[1]), (lateral, fin[1]), fin]
        trazadas.append((arista, puntos))
    return trazadas


def _arista(
    puntos: list[tuple[float, float]], punteada: bool, nombre_origen: str, nombre_destino: str,
) -> str:
    camino = " ".join(f"{'M' if i == 0 else 'L'}{x},{y}" for i, (x, y) in enumerate(puntos))
    estilo = ' stroke-dasharray="5 4"' if punteada else ""
    return (
        f'<path data-origen="{html.escape(nombre_origen)}" data-destino="{html.escape(nombre_destino)}" '
        f'd="{camino}" fill="none" stroke="var(--eh-suave, #7f93b0)" stroke-width="1.5" '
        f'stroke-linejoin="round"{estilo} marker-end="url(#eh-flecha)">'
        f'<title>{html.escape(nombre_origen)} → {html.escape(nombre_destino)}'
        f'{" (condicional)" if punteada else ""}</title></path>'
    )


def _nodo(nodo: NodoGrafo, posicion: tuple[int, int], activos: set[str]) -> str:
    x, y = posicion
    activo = nodo.etiqueta in activos or nodo.identificador in activos
    borde = "var(--eh-acento, #3b82f6)" if activo else "var(--eh-investigar, #7c6cf0)" if nodo.subgrafo else "var(--eh-linea, #2a3c56)"
    fondo = "var(--eh-superficie-3, #1e3a5f)" if activo else "var(--eh-superficie-2, #182338)"
    return (
        f'<rect x="{x}" y="{y}" width="{ANCHO}" height="{ALTO}" rx="6" fill="{fondo}" stroke="{borde}"/>'
        f'<text x="{x + ANCHO / 2}" y="{y + 21}" text-anchor="middle" fill="var(--eh-tinta, #e8eef8)" font-size="12" '
        f'font-family="Segoe UI, sans-serif">{html.escape(nodo.etiqueta)}</text>'
    )


def _centro(posicion: tuple[int, int]) -> tuple[float, float]:
    return posicion[0] + ANCHO / 2, posicion[1]


def _vacio(mensaje: str) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 48" role="img">'
        f'<rect width="100%" height="100%" fill="#0b1220"/>'
        f'<text x="12" y="28" fill="#93a4bd" font-size="13" font-family="Segoe UI, sans-serif">{html.escape(mensaje)}</text>'
        "</svg>"
    )
