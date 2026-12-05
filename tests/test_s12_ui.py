"""Contrato visual y de entorno de S12. No llama a proveedores."""

from __future__ import annotations

import ast
import copy
import re
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
import pytest

from graphs.s12.nombres import NODOS_INVESTIGAR, NODOS_PRINCIPALES
from graphs.v2_chatbot import RAIZ_PROYECTO, RUTA_ENV, cargar_entorno
from ui.diagrama import ANCHO, ALTO, _colocar, parsear_mermaid, svg_desde_mermaid
from ui.estilos import CSS
from ui.formato import markdown_seguro, metricas_investigacion
from graphs.s12.deps import dependencias_inertes
from graphs.s12.grafo import compilar_s12

CARPETAS_S12 = ("graphs/s12", "ui", "multimodal")


def test_s12_no_carga_entorno_historico(monkeypatch) -> None:
    llamadas: list[Path] = []

    def falso(ruta, override=True):
        llamadas.append(Path(ruta))
        return False

    monkeypatch.setattr("graphs.v2_chatbot.load_dotenv", falso)
    cargar_entorno()
    assert llamadas == [RUTA_ENV]
    for carpeta in CARPETAS_S12:
        for archivo in (RAIZ_PROYECTO / carpeta).rglob("*.py"):
            texto = archivo.read_text(encoding="utf-8")
            assert "cargar_entorno_historico" not in texto
            assert ".env2" not in texto
            arbol = ast.parse(texto)
            assert all(getattr(nodo, "name", "") != "cargar_entorno_historico" for nodo in ast.walk(arbol))


def test_diagrama_local_conserva_la_topologia() -> None:
    mermaid = (RAIZ_PROYECTO / "diagrams" / "s12_graph.mmd").read_text(encoding="utf-8")
    nodos, aristas = parsear_mermaid(mermaid)
    etiquetas = {nodo.etiqueta for nodo in nodos}
    for nombre in (*NODOS_PRINCIPALES, *NODOS_INVESTIGAR, "__start__", "__end__"):
        if nombre == "investigar":
            continue
        assert nombre in etiquetas
    assert any(nodo.subgrafo == "investigar" for nodo in nodos)
    internos = [nodo for nodo in nodos if nodo.subgrafo == "investigar"]
    assert {nodo.etiqueta for nodo in internos} == set(NODOS_INVESTIGAR)
    assert any(arista.origen.endswith("planificar") and arista.destino.endswith("buscar_web") for arista in aristas)
    assert any(arista.destino.endswith("planificar") for arista in aristas)
    svg = svg_desde_mermaid(mermaid, {"chatbot", "planificar"})
    assert "<script" not in svg.casefold()
    assert "chatbot" in svg
    assert "investigar" in svg
    assert svg.count("<rect") >= len(nodos)
    posiciones = _colocar(nodos, aristas)
    internos_pos = [posiciones[nodo.identificador] for nodo in internos]
    x0 = min(x for x, _y in internos_pos) - 10
    y0 = min(y for _x, y in internos_pos) - 18
    x1 = max(x for x, _y in internos_pos) + ANCHO + 10
    y1 = max(y for _x, y in internos_pos) + ALTO + 10
    for nodo in nodos:
        if nodo.subgrafo:
            continue
        x, y = posiciones[nodo.identificador]
        assert not (x0 <= x + ANCHO / 2 <= x1 and y0 <= y + ALTO / 2 <= y1)


def test_recuperacion_invalida_no_toca_la_sesion() -> None:
    from ui.app import preparar_recuperacion

    assert preparar_recuperacion("", None) == ("invalido", None)
    assert preparar_recuperacion("eventhub_postgres_demo", object()) == ("invalido", None)


def test_css_compacto_sin_escala_global() -> None:
    compacto = CSS.casefold()
    assert "zoom:" not in compacto
    assert "scale(0.75)" not in compacto
    assert "transform: scale" not in compacto
    assert "--eh-texto: 13px" in CSS
    assert "--eh-control: 32px" in CSS
    assert "max-width: 1280px" in CSS
    assert "--eh-burbuja-usuario: #1e3a5f" in CSS
    assert "--color-accent-soft: var(--eh-burbuja-usuario)" in (RAIZ_PROYECTO / "ui" / "estilos.py").read_text(encoding="utf-8")
    assert 'data-theme="light"' in CSS
    estilos = (RAIZ_PROYECTO / "ui" / "estilos.py").read_text(encoding="utf-8")
    assert "eventhub-s12-theme" in estilos
    assert "100vh" not in estilos
    assert "overflow-y: auto" in estilos
    assert ".eh-chat .bubble-wrap" in estilos


def test_formato_no_inserta_html_ajeno() -> None:
    assert "<script" not in markdown_seguro("<script>alert(1)</script>Hola").casefold()
    html = metricas_investigacion(
        {
            "subpreguntas": ["transporte"],
            "detalle_busquedas": [{"consulta": "transporte", "estado": "ok"}],
            "fuentes_recuperadas": [],
            "fuentes_utilizadas": [],
            "investigacion_estado": "completa",
        }
    )
    assert "1 / " in html
    assert "<script" not in html.casefold()


def test_interfaz_no_envia_ejemplos_sola() -> None:
    from ui.app import construir_interfaz

    demo = construir_interfaz(diagrama="graph TD;\n\tchatbot(chatbot)\n")
    etiquetas = [getattr(bloque, "label", None) for bloque in demo.blocks.values()]
    assert {"Conversación", "Imagen", "Micrófono", "Informe", "Diagrama real"} <= set(etiquetas)
    assert any(getattr(bloque, "label", None) == "Ejemplos" for bloque in demo.blocks.values())
    codigo = (RAIZ_PROYECTO / "ui" / "app.py").read_text(encoding="utf-8")
    assert "run_on_click=False" in codigo
    assert "fn=" not in codigo.split("gr.Examples(", 1)[1].split(")", 1)[0]


@pytest.mark.parametrize("ruta", [
    ["preparar_entrada", "chatbot", "consolidar"],
    ["preparar_entrada", "chatbot", "herramientas", "chatbot", "consolidar"],
    ["preparar_entrada", "chatbot", "herramientas", "chatbot", "consolidar", "sintetizar_voz"],
    ["preparar_entrada", "chatbot", "planificar", "buscar_web", "validar_resultados", "sintetizar", "consolidar"],
])
def test_checkpoint_anterior_se_presenta_sin_reescribir_la_traza(ruta: list[str]) -> None:
    from langchain_core.messages import AIMessage, HumanMessage
    from langgraph.checkpoint.memory import InMemorySaver
    from ui.app import _presentar, preparar_recuperacion

    grafo = compilar_s12(dependencias_inertes(), checkpointer=InMemorySaver())
    hilo = f"s12-{uuid.uuid4()}"
    nodos = [{"nombre": nombre, "orden": i + 1, "duracion_s": 0.1} for i, nombre in enumerate(ruta)]
    traza = {"ruta": ruta, "nodos": nodos, "duraciones": {n: 0.1 for n in ruta},
             "nodos_omitidos": ["investigar"], "llamadas": {"gemini": 3, "tavily": 4, "tts": 0}}
    grafo.update_state({"configurable": {"thread_id": hilo}},
                      {"messages": [HumanMessage(content="Consulta"), AIMessage(content="Respuesta")],
                       "turno": 1, "traza_ultimo_turno": traza})
    codigo, estado = preparar_recuperacion(hilo, grafo)
    anterior = copy.deepcopy(estado)
    assert codigo == "ok"
    salida = _presentar(hilo, estado)
    assert estado == anterior
    assert grafo.get_state({"configurable": {"thread_id": hilo}}).values["traza_ultimo_turno"] == traza
    assert salida[26] == hilo
    assert "Tiempo de pared:</strong> No disponible" in salida[21]
    assert f"Suma de nodos:</strong> {len(ruta) * 0.1:.2f} s" in salida[21]
    assert "**gemini:** 3" in salida[22]
    if "planificar" in ruta:
        assert salida[19].count("investigar") == 1
        assert "investigar" not in salida[20]
    else:
        assert "investigar" in salida[20]


def test_svg_y_mermaid_coinciden_con_todas_las_aristas_compiladas() -> None:
    grafo = compilar_s12(dependencias_inertes()).get_graph(xray=True)
    texto = grafo.draw_mermaid()
    _, aristas = parsear_mermaid(texto)
    normalizar = lambda nombre: nombre.replace("\\3a", ":")
    esperado = {(e.source, e.target, e.conditional) for e in grafo.edges}
    assert {(normalizar(e.origen), normalizar(e.destino), e.punteada) for e in aristas} == esperado
    svg = ET.fromstring(svg_desde_mermaid(texto))
    dibujadas = {
        (normalizar(p.attrib["data-origen"]), normalizar(p.attrib["data-destino"]),
         "stroke-dasharray" in p.attrib)
        for p in svg.findall("{http://www.w3.org/2000/svg}path")
    }
    assert dibujadas == esperado
    assert ("herramientas", "chatbot", False) in esperado
    assert not any(a == "herramientas" and b == "consolidar" for a, b, _ in esperado)


def test_aristas_laterales_tienen_carriles_y_puertos_separados() -> None:
    texto = compilar_s12(dependencias_inertes()).get_graph(xray=True).draw_mermaid()
    svg = ET.fromstring(svg_desde_mermaid(texto))
    trazados = []
    for camino in svg.findall("{http://www.w3.org/2000/svg}path"):
        puntos = [tuple(map(float, par)) for par in re.findall(r"[ML]([\d.]+),([\d.]+)", camino.attrib["d"])]
        if len(puntos) == 4 and puntos[0][0] == puntos[-1][0] and puntos[1][0] < puntos[0][0]:
            trazados.append(puntos)
    carriles = sorted(puntos[1][0] for puntos in trazados)
    assert len(carriles) > 1
    assert all(b - a >= 8 for a, b in zip(carriles, carriles[1:]))
    segmentos = [[(a, b) for a, b in zip(puntos, puntos[1:])] for puntos in trazados]
    for indice, primeros in enumerate(segmentos):
        for segundos in segmentos[indice + 1:]:
            for a, b in primeros:
                for c, d in segundos:
                    if a[0] == b[0] == c[0] == d[0]:
                        assert max(min(a[1], b[1]), min(c[1], d[1])) >= min(max(a[1], b[1]), max(c[1], d[1]))
                    if a[1] == b[1] == c[1] == d[1]:
                        assert max(min(a[0], b[0]), min(c[0], d[0])) >= min(max(a[0], b[0]), max(c[0], d[0]))


def test_aristas_que_saltan_nodos_no_atraviesan_cajas_intermedias() -> None:
    from ui.diagrama import _trazar_aristas

    nodos, aristas = parsear_mermaid(compilar_s12(dependencias_inertes()).get_graph(xray=True).draw_mermaid())
    posiciones = _colocar(nodos, aristas)
    for arista, puntos in _trazar_aristas(aristas, posiciones):
        origen, destino = posiciones[arista.origen], posiciones[arista.destino]
        if origen[0] != destino[0]:
            continue
        for a, b in zip(puntos, puntos[1:]):
            for nombre, (x, y) in posiciones.items():
                if nombre in {arista.origen, arista.destino}:
                    continue
                if a[0] == b[0]:
                    assert not (x < a[0] < x + ANCHO and max(min(a[1], b[1]), y) < min(max(a[1], b[1]), y + ALTO))
                elif a[1] == b[1]:
                    assert not (y < a[1] < y + ALTO and max(min(a[0], b[0]), x) < min(max(a[0], b[0]), x + ANCHO))


def test_metricas_recuperadas_no_confunden_busqueda_con_tiempo_total() -> None:
    html = metricas_investigacion({"subpreguntas": ["consulta"], "busqueda_pared_s": 1.79})
    assert "No disponible" in html
    assert "1.79" not in html
