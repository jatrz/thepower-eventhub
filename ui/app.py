"""Interfaz local de EventHub — Multimodal & Deep Research.

No comparte enlaces públicos ni ejecuta proveedores al construir la pantalla.
"""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Any

import gradio as gr
from langchain_core.messages import AIMessage, HumanMessage

from graphs.s12.grafo import diagrama_mermaid, ejecutar_turno
from graphs.s12.entrada import calcular_omitidos, duraciones_medidas, ruta_ejecutada
from graphs.v2_chatbot import RAIZ_PROYECTO, texto_de_mensaje
from ui.diagrama import png_desde_svg_layout, svg_desde_mermaid
from ui.estilos import CABECERA, CSS, HEAD_TEMA
from ui.formato import (
    barras_duracion,
    busquedas_legibles,
    errores_legibles,
    evidencia_legible,
    evidencias_recordadas,
    fuentes_legibles,
    llamadas_legibles,
    markdown_seguro,
    metricas_investigacion,
    subpreguntas_legibles,
)

TITULO = "EventHub — Multimodal & Deep Research"
PESTANAS = ("Chat multimodal", "Deep Research", "Pipeline", "Memoria y sesión")
LANZAMIENTO = {
    "server_name": "127.0.0.1",
    "server_port": 7860,
    "share": False,
    "inbrowser": False,
    "show_error": True,
}
EJEMPLOS = [
    ["¿Qué conciertos hay en Valencia?"],
    ["Investiga cómo ir de Valencia a un festival cercano, dónde alojarse y qué llevar según el clima habitual."],
]
DIRECTORIO_DIAGRAMA = RAIZ_PROYECTO / "evidencias" / "s12"
_MERMAID: str | None = None


def nuevo_thread_id() -> str:
    return f"s12-{uuid.uuid4()}"


def preparar_recuperacion(identificador: str | None, grafo) -> tuple[str, dict[str, Any] | None]:
    """Lee un hilo guardado. No llama a proveedores ni modifica PostgreSQL."""
    hilo = str(identificador or "").strip()
    if grafo is None or not hilo.startswith("s12-"):
        return "invalido", None
    try:
        estado = grafo.get_state({"configurable": {"thread_id": hilo}})
    except Exception:
        return "fallo", None
    valores = dict(getattr(estado, "values", None) or {})
    if not valores.get("messages") and not valores.get("turno"):
        return "vacio", None
    return "ok", valores


def tema() -> gr.Theme:
    return gr.themes.Base(primary_hue="blue", neutral_hue="slate").set(
        body_background_fill="#0b1220",
        body_background_fill_dark="#0b1220",
        body_text_color="#e2e8f0",
        body_text_color_dark="#e2e8f0",
        body_text_color_subdued="#94a3b8",
        body_text_color_subdued_dark="#94a3b8",
        body_text_size="13px",
        background_fill_primary="#121a2b",
        background_fill_primary_dark="#121a2b",
        background_fill_secondary="#172235",
        background_fill_secondary_dark="#172235",
        block_background_fill="#121a2b",
        block_background_fill_dark="#121a2b",
        block_border_color="#334155",
        block_label_background_fill="#121a2b",
        block_label_text_color="#94a3b8",
        block_label_text_size="12px",
        block_title_text_color="#e2e8f0",
        block_title_text_size="13px",
        block_padding="4px 6px",
        block_radius="8px",
        layout_gap="6px",
        input_background_fill="#223044",
        input_background_fill_dark="#223044",
        input_border_color="#334155",
        input_text_size="13px",
        input_padding="4px 8px",
        input_radius="6px",
        button_large_text_size="13px",
        button_large_padding="4px 12px",
        button_small_text_size="12px",
        button_small_padding="2px 8px",
        button_primary_background_fill="#2563eb",
        button_primary_background_fill_dark="#2563eb",
        button_primary_text_color="#f8fbff",
        button_secondary_background_fill="#172235",
        button_secondary_background_fill_dark="#172235",
        button_secondary_text_color="#e2e8f0",
        button_secondary_text_color_dark="#e2e8f0",
        border_color_primary="#334155",
        border_color_primary_dark="#334155",
        color_accent="#2563eb",
        color_accent_soft="#1e3a5f",
        color_accent_soft_dark="#1e3a5f",
        link_text_color="#60a5fa",
        link_text_color_dark="#60a5fa",
        code_background_fill="#223044",
        code_background_fill_dark="#223044",
        shadow_drop="none",
    )


def _vista_fixture() -> dict[str, Any] | None:
    """Contenido local solo para comprobar el tema. No ejecuta el agente ni escribe en PostgreSQL."""
    if os.getenv("EVENTHUB_S12_VISTA", "").strip() != "fixture":
        return None
    base = RAIZ_PROYECTO / "evidencias" / "s12"
    informe = (base / "informe_deep_research.md").read_text(encoding="utf-8") if (base / "informe_deep_research.md").exists() else ""
    transcripcion = (base / "transcripcion.txt").read_text(encoding="utf-8") if (base / "transcripcion.txt").exists() else ""
    fuentes = json.loads((base / "fuentes.json").read_text(encoding="utf-8")) if (base / "fuentes.json").exists() else []
    if isinstance(fuentes, dict):
        fuentes = fuentes.get("fuentes") or fuentes.get("items") or []
    aviso = "Vista local de comprobación visual. No es una ejecución del agente ni altera la memoria."
    chat = [
        {"role": "user", "content": "¿Qué conciertos hay en Valencia? Adjunto una entrada de demostración."},
        {
            "role": "assistant",
            "content": (
                f"**{aviso}**\n\n"
                "En el catálogo local hay conciertos en Valencia. Resumen de comprobación:\n\n"
                "- **Evento visible:** demostración ficticia\n"
                "- **Fecha:** la que figure en la imagen, sin inventar ausencias\n"
                "- Consulta amplia: desplazamiento, alojamiento y qué llevar\n\n"
                "```\nthread de prueba visual\n```\n\n"
                "Fuente de ejemplo: [documentación pública](https://www.wikidata.org/)."
            ),
        },
    ]
    evidencia = {
        "evento": "Entrada ficticia de demostración",
        "fecha": "visible en la imagen local",
        "recinto": "visible en la imagen local",
        "numero_pedido": "no reenviar a búsquedas externas",
        "verificado_por_herramienta": False,
        "aviso": aviso,
    }
    return {
        "chat": chat,
        "modalidad": "imagen + texto",
        "transcripcion": transcripcion.strip() or "Transcripción local de comprobación.",
        "evidencia_md": evidencia_legible(evidencia, vacio="Sin evidencia."),
        "evidencia": evidencia,
        "imagen": str(base / "entrada_ficticia.png") if (base / "entrada_ficticia.png").exists() else None,
        "audio": str(base / "audio_respuesta.mp3") if (base / "audio_respuesta.mp3").exists() else None,
        "metricas": metricas_investigacion(
            {
                "subpreguntas": ["transporte", "alojamiento", "clima"],
                "detalle_busquedas": [{"consulta": "transporte Valencia", "estado": "ok", "duracion_s": 1.2}],
                "fuentes_recuperadas": fuentes[:4] if isinstance(fuentes, list) else [],
                "fuentes_utilizadas": fuentes[:2] if isinstance(fuentes, list) else [],
                "investigacion_estado": "completa",
                "busqueda_pared_s": 4.2,
            }
        ),
        "subpreguntas": subpreguntas_legibles(["Cómo llegar desde Valencia", "Alojamiento cercano", "Qué llevar según el clima"]),
        "busquedas": busquedas_legibles([{"consulta": "transporte desde Valencia", "estado": "ok", "duracion_s": 1.2}]),
        "informe": f"**{aviso}**\n\n{markdown_seguro(informe) or 'Informe local de comprobación.'}",
        "fuentes": fuentes_legibles(fuentes if isinstance(fuentes, list) else [], vacio="Sin fuentes locales."),
        "consulta": "Desplazamiento desde Valencia, alojamiento y recomendaciones. Vista local.",
        "recuperados": "Resultados locales de comprobación. No son una búsqueda nueva.",
        "limites": {"busquedas_max": 5, "aviso": aviso},
        "ruta": "preparar_entrada → chatbot → investigar → consolidar",
        "omitidos": "Sin nodos omitidos en esta vista local.",
        "duraciones": barras_duracion({"preparar_entrada": 0.4, "chatbot": 1.1, "investigar": 2.4}, 4.2),
        "llamadas": llamadas_legibles({"gemini": 2, "tavily": 3, "tts": 1}),
        "herramientas": "- **buscar_eventos**",
        "errores": "Sin errores en esta vista local.",
        "nodos": ["preparar_entrada", "chatbot", "investigar", "consolidar"],
        "turnos": 2,
        "recordada": evidencias_recordadas([{**evidencia, "turno": 1}]),
        "descarga": [str(base / "grafo.svg"), str(base / "grafo.png")],
        "thread": "s12-vista-local",
    }


def construir_interfaz(grafo=None, diagrama: str | None = None) -> gr.Blocks:
    """Construye las cuatro áreas. ``grafo=None`` permite probar el contrato sin arrancar."""
    mermaid = diagrama if diagrama is not None else _mermaid()
    vista = _vista_fixture() or {}
    with gr.Blocks(title=TITULO, analytics_enabled=False, fill_height=False, fill_width=True) as demo:
        gr.HTML(CABECERA, elem_classes=["eh-cabecera-wrap"])
        hilo = gr.State(vista.get("thread") or nuevo_thread_id())
        with gr.Tabs():
            with gr.Tab(PESTANAS[0]):
                with gr.Row(elem_classes=["eh-chat-layout"]):
                    with gr.Column(scale=7):
                        gr.HTML(
                            '<div class="eh-bienvenida"><strong>Bienvenida</strong>'
                            "<p>Puedes escribir, adjuntar una entrada o enviar una nota de voz. "
                            "Este mensaje no forma parte de la memoria del agente.</p></div>"
                        )
                        chat = gr.Chatbot(
                            value=vista.get("chat"),
                            label="Conversación",
                            height=280,
                            buttons=["copy"],
                            feedback_options=[],
                            layout="bubble",
                            elem_classes=["eh-chat"],
                        )
                        with gr.Row():
                            texto = gr.Textbox(
                                label="Mensaje",
                                lines=1,
                                max_lines=1,
                                scale=5,
                                placeholder="Escribe una consulta y pulsa Enter",
                            )
                            enviar = gr.Button("Enviar", variant="primary", scale=1)
                        gr.Examples(
                            examples=EJEMPLOS,
                            inputs=[texto],
                            label="Ejemplos",
                            example_labels=None,
                            examples_per_page=2,
                            run_on_click=False,
                        )
                    with gr.Column(scale=3, elem_classes=["eh-lado"]):
                        modalidad = gr.Textbox(
                            label="Modalidad del último turno",
                            interactive=False,
                            value=vista.get("modalidad", "Sin turno"),
                            lines=1,
                        )
                        estado_turno = gr.Markdown(vista.get("estado", "Listo."))
                        with gr.Row():
                            imagen = gr.Image(
                                value=vista.get("imagen"),
                                label="Imagen",
                                type="filepath",
                                sources=["upload"],
                                height=92,
                                elem_classes=["eh-imagen"],
                            )
                            audio_micro = gr.Audio(
                                label="Micrófono",
                                sources=["microphone"],
                                type="filepath",
                                editable=False,
                                waveform_options={"waveform_color": "#3b82f6", "show_recording_waveform": True},
                                elem_classes=["eh-audio", "eh-micro"],
                            )
                        gr.HTML(
                            '<p class="eh-nota">La grabación se hace en el navegador. Si no hay permiso o dispositivo, sube un archivo.</p>'
                        )
                        with gr.Row():
                            audio_archivo = gr.Audio(
                                label="Archivo de audio",
                                sources=["upload"],
                                type="filepath",
                                waveform_options={"show_recording_waveform": False},
                                elem_classes=["eh-audio"],
                            )
                            respuesta_audio = gr.Audio(
                                value=vista.get("audio"),
                                label="Respuesta sonora",
                                type="filepath",
                                interactive=False,
                                waveform_options={"show_recording_waveform": False},
                                elem_classes=["eh-audio"],
                            )
                        transcripcion = gr.Textbox(
                            value=vista.get("transcripcion", ""),
                            label="Transcripción",
                            lines=2,
                            max_lines=2,
                            interactive=False,
                        )
                        evidencia_md = gr.Markdown(vista.get("evidencia_md", "Todavía no hay evidencia visual en este turno."))
                        with gr.Accordion("Evidencia técnica", open=bool(vista)):
                            evidencia = gr.JSON(value=vista.get("evidencia"), label="Evidencia visual del turno")
            with gr.Tab(PESTANAS[1]):
                metricas = gr.HTML(vista.get("metricas") or metricas_investigacion({}))
                with gr.Row():
                    subpreguntas = gr.Markdown(vista.get("subpreguntas", "No hay subpreguntas en este turno."))
                    busquedas = gr.Markdown(vista.get("busquedas", "No hay búsquedas registradas."))
                informe = gr.Markdown(vista.get("informe", "El informe aparecerá aquí cuando investigar termine."), label="Informe")
                fuentes = gr.Markdown(vista.get("fuentes", "No hay fuentes citadas."))
                with gr.Accordion("Resultados recuperados y detalles técnicos", open=bool(vista)):
                    consulta = gr.Textbox(value=vista.get("consulta", ""), label="Consulta investigada", interactive=False)
                    recuperados = gr.Markdown(vista.get("recuperados", "No hay resultados recuperados."))
                    parcial = gr.Textbox(label="Resultado parcial", interactive=False, value="No")
                    limites = gr.JSON(value=vista.get("limites"), label="Límites y tiempos")
            with gr.Tab(PESTANAS[2]):
                diagrama_html = gr.HTML(_html_diagrama(mermaid), elem_classes=["eh-diagrama"])
                descarga = gr.File(
                    value=vista.get("descarga"),
                    label="Descargar diagrama",
                    interactive=False,
                    file_count="multiple",
                )
                with gr.Accordion("Código Mermaid", open=False):
                    diagrama_box = gr.Code(label="Diagrama real", value=mermaid, language="markdown")
                with gr.Row():
                    ruta = gr.Markdown(vista.get("ruta", "Sin ruta todavía."))
                    omitidos = gr.Markdown(vista.get("omitidos", "Sin nodos omitidos."))
                duraciones_html = gr.HTML(vista.get("duraciones") or barras_duracion({}, None))
                with gr.Row():
                    llamadas = gr.Markdown(vista.get("llamadas", llamadas_legibles({})))
                    herramientas = gr.Markdown(vista.get("herramientas", "Sin herramientas."))
                    errores = gr.Markdown(vista.get("errores", "Sin errores en el último turno."))
                with gr.Accordion("Trazas técnicas", open=bool(vista)):
                    nodos = gr.JSON(value=vista.get("nodos"), label="Nodos ejecutados")
            with gr.Tab(PESTANAS[3]):
                with gr.Row():
                    thread_box = gr.Textbox(label="thread_id", value=vista.get("thread"))
                    turnos = gr.Number(label="Turnos", value=vista.get("turnos"), interactive=False, precision=0)
                    persistencia = gr.Textbox(label="Persistencia", value="PostgresSaver, hilos s12-", interactive=False)
                aviso_sesion = gr.Markdown("El aislamiento por `thread_id` no autentica usuarios.")
                evidencia_recordada_md = gr.Markdown(
                    vista.get("recordada", "Esta conversación todavía no tiene evidencia visual recordada.")
                )
                with gr.Accordion("JSON recordado", open=bool(vista)):
                    evidencia_recordada = gr.JSON(value=vista.get("evidencia"), label="Evidencia visual recordada")
                with gr.Row():
                    nuevo = gr.Button("Nueva conversación", variant="primary")
                    recuperar_id = gr.Textbox(label="Recuperar thread_id", scale=3)
                    recuperar = gr.Button("Recuperar conversación")
        salidas = [
            hilo, chat, modalidad, estado_turno, transcripcion, evidencia_md, evidencia, respuesta_audio,
            metricas, subpreguntas, busquedas, informe, fuentes, consulta, recuperados, parcial, limites,
            diagrama_html, diagrama_box, ruta, omitidos, duraciones_html, llamadas, herramientas, errores, nodos,
            thread_box, turnos, aviso_sesion, evidencia_recordada_md, evidencia_recordada,
        ]
        entradas_limpias = [texto, imagen, audio_micro, audio_archivo]

        def enviar_turno(hilo_actual, mensaje, imagen_ruta, micro, archivo):
            if grafo is None:
                raise gr.Error("La interfaz de prueba no tiene un grafo cargado.")
            yield _procesando(hilo_actual)
            audio = micro or archivo
            try:
                resultado = ejecutar_turno(
                    grafo,
                    thread_id=hilo_actual,
                    entrada={
                        "texto": mensaje or "",
                        "imagen": {"ruta": imagen_ruta, "mime": ""} if imagen_ruta else None,
                        "audio": {"ruta": audio, "mime": ""} if audio else None,
                    },
                )
            except Exception:
                yield _fallo(hilo_actual, "No se ha podido completar el turno. No se muestran detalles internos.")
                return
            yield _cerrar_turno(hilo_actual, resultado)

        enviar.click(enviar_turno, [hilo, texto, imagen, audio_micro, audio_archivo], [*salidas, *entradas_limpias])
        texto.submit(enviar_turno, [hilo, texto, imagen, audio_micro, audio_archivo], [*salidas, *entradas_limpias])

        def nueva():
            identificador = nuevo_thread_id()
            return (
                identificador,
                [],
                identificador,
                "Nueva conversación. El hilo anterior sigue en PostgreSQL.",
                "Todavía no hay evidencia visual en este turno.",
                None,
                "Esta conversación todavía no tiene evidencia visual recordada.",
                None,
                "",
                None,
                None,
                None,
            )

        nuevo.click(
            nueva,
            outputs=[
                hilo,
                chat,
                thread_box,
                aviso_sesion,
                evidencia_md,
                evidencia,
                evidencia_recordada_md,
                evidencia_recordada,
                *entradas_limpias,
            ],
        )

        def cargar(identificador):
            codigo, valores = preparar_recuperacion(identificador, grafo)
            if codigo != "ok":
                avisos = {
                    "invalido": "El thread_id debe empezar por s12-. La sesión actual no se ha modificado.",
                    "fallo": "No se ha podido recuperar esa conversación. La sesión actual se conserva.",
                    "vacio": "No hay una conversación guardada con ese thread_id. La sesión actual se conserva.",
                }
                salida = [gr.skip()] * len(salidas)
                salida[28] = avisos[codigo]
                return (*salida, gr.skip(), gr.skip(), gr.skip(), gr.skip())
            presentado = _presentar(str(identificador).strip(), valores or {})
            presentado[28] = "Conversación recuperada desde PostgreSQL."
            return (*presentado, gr.skip(), gr.skip(), gr.skip(), gr.skip())

        def al_abrir(hilo_actual):
            try:
                rutas = _rutas_diagrama(_mermaid())
            except Exception:
                rutas = gr.skip()
            return hilo_actual or nuevo_thread_id(), rutas

        recuperar.click(cargar, [recuperar_id], [*salidas, *entradas_limpias])
        demo.load(al_abrir, [hilo], [thread_box, descarga])
    return demo


def _procesando(hilo_actual: str) -> tuple[Any, ...]:
    base = _presentar(hilo_actual, {})
    base[3] = "Procesando el turno…"
    return (*base, gr.skip(), gr.skip(), gr.skip(), gr.skip())


def _cerrar_turno(hilo_actual: str, estado: dict[str, Any]) -> tuple[Any, ...]:
    return (*_presentar(hilo_actual, estado), "", None, None, None)


def _fallo(hilo_actual: str, mensaje: str) -> tuple[Any, ...]:
    return _cerrar_turno(hilo_actual, {"errores": [mensaje]})


def _presentar(thread_id: str, estado: dict[str, Any]) -> list[Any]:
    traza = dict(estado.get("traza_ultimo_turno") or {})
    audio = (estado.get("audio_salida") or {}).get("ruta")
    nodos_medidos = list(traza.get("nodos") or estado.get("nodos_ejecutados") or [])
    ruta_nodos = ruta_ejecutada(list(traza.get("ruta") or [n["nombre"] for n in nodos_medidos]))
    omitidos = calcular_omitidos({"nodos_ejecutados": [{"nombre": n} for n in ruta_nodos]})
    duraciones = duraciones_medidas(nodos_medidos) if nodos_medidos else traza.get("duraciones") or estado.get("duraciones")
    pared = traza.get("duracion_total_s")
    mermaid = _mermaid()
    errores = list(traza.get("errores") or estado.get("errores") or [])
    estado_txt = "Listo." if not errores else errores_legibles(errores)
    if estado.get("modalidad"):
        estado_txt = f"Modalidad: {estado.get('modalidad')}. {estado_txt}"
    return [
        thread_id,
        _chat(estado.get("messages") or []),
        estado.get("modalidad") or "Sin turno",
        estado_txt,
        estado.get("transcripcion") or "",
        evidencia_legible(estado.get("evidencia_turno"), vacio="Todavía no hay evidencia visual en este turno."),
        estado.get("evidencia_turno"),
        audio,
        metricas_investigacion(estado),
        subpreguntas_legibles(estado.get("subpreguntas")),
        busquedas_legibles(estado.get("detalle_busquedas")),
        markdown_seguro(estado.get("informe")) or "El informe aparecerá aquí cuando investigar termine.",
        fuentes_legibles(estado.get("fuentes_utilizadas"), vacio="No hay fuentes citadas."),
        estado.get("consulta_investigacion") or "",
        fuentes_legibles(estado.get("fuentes_recuperadas"), vacio="No hay resultados recuperados."),
        "Sí, el último turno es parcial." if estado.get("investigacion_parcial") or traza.get("parcial") else "No",
        {
            "pared_busqueda_s": estado.get("busqueda_pared_s"),
            "suma_busquedas_s": estado.get("busqueda_suma_s"),
            "duracion_total_s": pared,
        },
        _html_diagrama(mermaid, set(ruta_nodos)),
        mermaid,
        _lista("Ruta", ruta_nodos, "Sin ruta todavía."),
        _lista("Nodos omitidos", omitidos, "Sin nodos omitidos."),
        barras_duracion(duraciones, pared if isinstance(pared, (int, float)) else None,
                        busqueda_pared=estado.get("busqueda_pared_s"), busqueda_suma=estado.get("busqueda_suma_s")),
        llamadas_legibles(traza.get("llamadas") or estado.get("llamadas_turno")),
        _lista("Herramientas", traza.get("herramientas") or estado.get("herramientas_turno"), "Sin herramientas."),
        errores_legibles(errores),
        traza.get("nodos") or estado.get("nodos_ejecutados") or [],
        thread_id,
        estado.get("turno") or 0,
        "Conversación en curso." if estado else "El aislamiento por `thread_id` no autentica usuarios.",
        evidencias_recordadas(estado.get("evidencia_visual")),
        estado.get("evidencia_visual") or [],
    ]


def _chat(mensajes: list[Any]) -> list[dict[str, str]]:
    visible = []
    for mensaje in mensajes:
        if isinstance(mensaje, HumanMessage):
            visible.append({"role": "user", "content": texto_de_mensaje(mensaje)})
        elif isinstance(mensaje, AIMessage) and not mensaje.tool_calls:
            visible.append({"role": "assistant", "content": texto_de_mensaje(mensaje)})
    return visible


def _lista(titulo: str, valores: Any, vacio: str) -> str:
    items = list(valores or [])
    if not items:
        return vacio
    return f"**{titulo}**\n" + "\n".join(f"- {markdown_seguro(str(item))}" for item in items)


def _html_diagrama(mermaid: str, activos: set[str] | None = None) -> str:
    return f'<div class="eh-diagrama">{svg_desde_mermaid(mermaid, activos)}</div>'


def _mermaid() -> str:
    global _MERMAID
    if _MERMAID is None:
        _MERMAID = diagrama_mermaid()
    return _MERMAID


def guardar_diagrama(directorio: Path = DIRECTORIO_DIAGRAMA) -> tuple[Path, Path]:
    """Guarda SVG y PNG del grafo real, sin resaltado de un turno."""
    directorio.mkdir(parents=True, exist_ok=True)
    mermaid = _mermaid()
    svg = directorio / "grafo.svg"
    png = directorio / "grafo.png"
    svg.write_text(svg_desde_mermaid(mermaid), encoding="utf-8")
    png.write_bytes(png_desde_svg_layout(mermaid))
    (directorio / "grafo.mmd").write_text(mermaid, encoding="utf-8")
    return svg, png


def _rutas_diagrama(mermaid: str) -> list[str]:
    svg, png = guardar_diagrama()
    del mermaid
    return [str(svg), str(png)]


def _diagrama_seguro() -> str:
    try:
        return diagrama_mermaid()
    except Exception as exc:
        return f"No se ha podido generar el diagrama: {type(exc).__name__}"


def main() -> None:
    from graphs.s12.config import DIRECTORIO_AUDIO, exigir_postgres
    from graphs.s12.grafo import compilar_s12, dependencias_produccion
    from langgraph.checkpoint.postgres import PostgresSaver

    uri = exigir_postgres()
    with PostgresSaver.from_conn_string(uri) as checkpointer:
        checkpointer.setup()
        grafo = compilar_s12(dependencias_produccion(), checkpointer=checkpointer)
        guardar_diagrama()
        construir_interfaz(grafo).launch(
            theme=tema(),
            css=CSS,
            head=HEAD_TEMA,
            footer_links=[],
            allowed_paths=[str(DIRECTORIO_DIAGRAMA), str(DIRECTORIO_AUDIO)],
            **LANZAMIENTO,
        )


if __name__ == "__main__":
    main()
