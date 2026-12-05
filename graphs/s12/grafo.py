"""Grafo principal de S12, con el subgrafo investigar compilado como nodo."""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from contextlib import contextmanager
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from graphs.s12.deps import Dependencias, dependencias_inertes
from graphs.s12.entrada import calcular_omitidos, duraciones_medidas, preparar_entrada, ruta_ejecutada
from graphs.s12.estado import EstadoS12
from graphs.s12.investigar import (
    buscar_web,
    consulta_desde_mensaje,
    planificar,
    sintetizar,
    validar_resultados,
)
from graphs.s12.limites import LIMITES, Limites
from graphs.s12.nombres import (
    HERRAMIENTA_INVESTIGAR,
    HERRAMIENTAS_REALES,
    NODO_BUSCAR,
    NODO_CHATBOT,
    NODO_CONSOLIDAR,
    NODO_HERRAMIENTAS,
    NODO_INVESTIGAR,
    NODO_PLANIFICAR,
    NODO_PREPARAR,
    NODO_SINTETIZAR,
    NODO_VALIDAR,
    NODO_VOZ,
)
from graphs.s12.prompt import HERRAMIENTAS_MODELO, construir_prompt
from graphs.s12.voz import sintetizar_voz
from graphs.v2_chatbot import texto_de_mensaje
from tools.events_tool import buscar_eventos
from tools.orders_tool import consultar_pedido

_TELEMETRIA = ("LANGCHAIN_TRACING_V2", "LANGSMITH_TRACING")


def compilar_s12(deps: Dependencias, checkpointer: Any | None = None):
    """Compila el grafo real. El subgrafo no es una función externa."""
    grafo = StateGraph(EstadoS12)
    grafo.add_node(NODO_PREPARAR, _medir(NODO_PREPARAR, lambda state, config: preparar_entrada(state, config, deps)))
    grafo.add_node(NODO_CHATBOT, _medir(NODO_CHATBOT, lambda state, config: _chatbot(state, deps)))
    grafo.add_node(NODO_HERRAMIENTAS, _medir(NODO_HERRAMIENTAS, lambda state, config: _herramientas(state, deps)))
    grafo.add_node(NODO_INVESTIGAR, _compilar_investigar(deps))
    grafo.add_node(NODO_CONSOLIDAR, _medir(NODO_CONSOLIDAR, lambda state, config: _consolidar(state)))
    grafo.add_node(NODO_VOZ, _medir(NODO_VOZ, lambda state, config: sintetizar_voz(state, deps)))
    grafo.add_edge(START, NODO_PREPARAR)
    grafo.add_conditional_edges(
        NODO_PREPARAR,
        lambda state: NODO_CONSOLIDAR if state.get("error_fatal") else NODO_CHATBOT,
        {NODO_CHATBOT: NODO_CHATBOT, NODO_CONSOLIDAR: NODO_CONSOLIDAR},
    )
    grafo.add_conditional_edges(
        NODO_CHATBOT,
        lambda state: _enrutar_chatbot(state, deps.limites),
        {
            NODO_HERRAMIENTAS: NODO_HERRAMIENTAS,
            NODO_INVESTIGAR: NODO_INVESTIGAR,
            NODO_CONSOLIDAR: NODO_CONSOLIDAR,
        },
    )
    grafo.add_edge(NODO_HERRAMIENTAS, NODO_CHATBOT)
    grafo.add_edge(NODO_INVESTIGAR, NODO_CONSOLIDAR)
    grafo.add_conditional_edges(
        NODO_CONSOLIDAR,
        lambda state: NODO_VOZ if state.get("entrada_es_audio") else END,
        {NODO_VOZ: NODO_VOZ, END: END},
    )
    grafo.add_edge(NODO_VOZ, END)
    return grafo.compile(checkpointer=checkpointer)


def diagrama_mermaid() -> str:
    """Diagrama del grafo compilado, con el subgrafo expandido."""
    grafo = compilar_s12(dependencias_inertes())
    dibujo = grafo.get_graph(xray=True)
    return dibujo.draw_mermaid()


def ejecutar_turno(
    grafo,
    *,
    thread_id: str,
    entrada: dict[str, Any],
    limites: Limites = LIMITES,
) -> dict[str, Any]:
    """Ejecuta un turno. No activa LangSmith ni Langfuse salvo flags explícitos."""
    if not isinstance(thread_id, str) or not thread_id.startswith("s12-"):
        raise ValueError("thread_id_invalido")
    config = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": limites.recursion_limit,
    }
    inicio = time.perf_counter()
    with _telemetria_controlada():
        try:
            resultado = grafo.invoke({"entrada_turno": entrada, "messages": []}, config)
        except GraphRecursionError:
            resultado = dict(grafo.get_state(config).values)
            errores = list(resultado.get("errores") or [])
            errores.append("recursion_limit")
            resultado["errores"] = errores
    if isinstance(resultado, dict):
        traza = dict(resultado.get("traza_ultimo_turno") or {})
        if "duracion_total_s" not in traza:
            traza["duracion_total_s"] = time.perf_counter() - inicio
        resultado["traza_ultimo_turno"] = traza
    return resultado


def dependencias_produccion() -> Dependencias:
    """Conecta Gemini, TTS y Tavily. No llama a ningún proveedor."""
    from graphs.s12.config import DIRECTORIO_AUDIO, cargar_configuracion
    from graphs.s12.modelo import AdaptadorGemini
    from graphs.v2_chatbot import leer_politicas
    from multimodal.stt import TranscriptorGemini
    from multimodal.tts import SintetizadorGoogle
    from multimodal.vision import ExtractorVisionGemini
    from tools.busqueda_web import proveedor_tavily_desde_entorno

    configuracion = cargar_configuracion()
    adaptador = AdaptadorGemini(
        proyecto=configuracion.proyecto,
        ubicacion=configuracion.ubicacion,
        modelo=configuracion.modelo,
    )
    busqueda, motivo = proveedor_tavily_desde_entorno()
    return Dependencias(
        modelo=adaptador,
        completar=adaptador.completar_json,
        vision=ExtractorVisionGemini(adaptador),
        transcriptor=TranscriptorGemini(adaptador),
        voz=SintetizadorGoogle(
            proyecto=configuracion.proyecto,
            voz=configuracion.voz,
            idioma=configuracion.idioma,
        ),
        busqueda=busqueda,
        motivo_busqueda=motivo,
        politicas=leer_politicas(),
        directorio_audio=DIRECTORIO_AUDIO,
    )


def _compilar_investigar(deps: Dependencias):
    grafo = StateGraph(EstadoS12)
    grafo.add_node(NODO_PLANIFICAR, _medir(NODO_PLANIFICAR, lambda state, config: _planificar(state, deps)))
    grafo.add_node(NODO_BUSCAR, _medir(NODO_BUSCAR, lambda state, config: buscar_web(state, deps)))
    grafo.add_node(NODO_VALIDAR, _medir(NODO_VALIDAR, lambda state, config: validar_resultados(state, deps)))
    grafo.add_node(NODO_SINTETIZAR, _medir(NODO_SINTETIZAR, lambda state, config: sintetizar(state, deps)))
    grafo.add_edge(START, NODO_PLANIFICAR)
    grafo.add_edge(NODO_PLANIFICAR, NODO_BUSCAR)
    grafo.add_edge(NODO_BUSCAR, NODO_VALIDAR)
    grafo.add_edge(NODO_VALIDAR, NODO_SINTETIZAR)
    grafo.add_edge(NODO_SINTETIZAR, END)
    return grafo.compile()


def _planificar(state: EstadoS12, deps: Dependencias) -> dict[str, Any]:
    consulta = state.get("consulta_investigacion") or consulta_desde_mensaje(state)
    cambio = planificar({**state, "consulta_investigacion": consulta}, deps)
    cambio["consulta_investigacion"] = consulta
    cambio["ruta"] = NODO_INVESTIGAR
    return cambio


def _chatbot(state: EstadoS12, deps: Dependencias) -> dict[str, Any]:
    if int(state.get("llamadas_generativas") or 0) >= deps.limites.llamadas_generativas_max:
        return {
            "error_fatal": True,
            "errores": list(state.get("errores") or []) + ["chatbot:limite_llamadas"],
            "messages": [AIMessage(content="Se alcanzó el límite de llamadas generativas de este turno.")],
        }
    mensajes = [
        SystemMessage(content=construir_prompt(
            deps.politicas, list(state.get("evidencia_visual") or []),
            mensajes=list(state.get("messages") or []),
        )),
        *list(state.get("messages") or []),
    ]
    try:
        respuesta = deps.modelo.bind_tools(HERRAMIENTAS_MODELO).invoke(mensajes)
    except Exception as exc:
        categoria = getattr(exc, "categoria", None) or type(exc).__name__
        return {
            "error_fatal": True,
            "errores": list(state.get("errores") or []) + [f"chatbot:{categoria}"],
            "llamadas_generativas": int(state.get("llamadas_generativas") or 0) + 1,
            "llamadas_turno": _sumar(state, "gemini"),
        }
    if not isinstance(respuesta, AIMessage):
        respuesta = AIMessage(content=texto_de_mensaje(respuesta))
    return {
        "messages": [respuesta],
        "llamadas_generativas": int(state.get("llamadas_generativas") or 0) + 1,
        "llamadas_turno": _sumar(state, "gemini"),
        "ruta": NODO_CHATBOT,
    }


def _herramientas(state: EstadoS12, deps: Dependencias) -> dict[str, Any]:
    del deps
    ultimo = list(state.get("messages") or [])[-1]
    llamadas = list(getattr(ultimo, "tool_calls", None) or [])
    reales = [llamada for llamada in llamadas if llamada.get("name") in HERRAMIENTAS_REALES]
    aplazadas = [llamada for llamada in llamadas if llamada.get("name") == HERRAMIENTA_INVESTIGAR]
    mensajes: list[Any] = []
    if reales:
        resultado = ToolNode([buscar_eventos, consultar_pedido]).invoke(
            {"messages": [AIMessage(content="", tool_calls=reales)]}
        )
        mensajes.extend(resultado.get("messages") or [])
    for llamada in aplazadas:
        mensajes.append(
            ToolMessage(
                content="No se ha investigado en el nodo de herramientas.",
                tool_call_id=str(llamada.get("id")),
                name=HERRAMIENTA_INVESTIGAR,
            )
        )
    nombres = [str(llamada.get("name")) for llamada in reales]
    return {
        "messages": mensajes,
        "rondas_herramientas": int(state.get("rondas_herramientas") or 0) + 1,
        "herramientas_turno": list(state.get("herramientas_turno") or []) + nombres,
        "ruta": NODO_HERRAMIENTAS,
    }


def _consolidar(state: EstadoS12) -> dict[str, Any]:
    texto = _texto_respuesta(state)
    mensajes: list[Any] = []
    ultimo = list(state.get("messages") or [])[-1] if state.get("messages") else None
    if ultimo is not None:
        for llamada in getattr(ultimo, "tool_calls", None) or []:
            if llamada.get("name") == HERRAMIENTA_INVESTIGAR:
                mensajes.append(
                    ToolMessage(
                        content=f"Subgrafo investigar: {state.get('investigacion_estado') or 'no_ejecutada'}.",
                        tool_call_id=str(llamada.get("id")),
                        name=HERRAMIENTA_INVESTIGAR,
                    )
                )
    if not _respuesta_ya_registrada(ultimo, texto):
        mensajes.append(AIMessage(content=texto))
    return {"messages": mensajes, "respuesta_texto": texto, "ruta": state.get("ruta") or NODO_CONSOLIDAR}


def _enrutar_chatbot(state: EstadoS12, limites: Limites) -> str:
    if state.get("error_fatal"):
        return NODO_CONSOLIDAR
    mensajes = state.get("messages") or []
    if not mensajes:
        return NODO_CONSOLIDAR
    llamadas = list(getattr(mensajes[-1], "tool_calls", None) or [])
    nombres = [llamada.get("name") for llamada in llamadas]
    if any(nombre in HERRAMIENTAS_REALES for nombre in nombres):
        if int(state.get("rondas_herramientas") or 0) >= limites.rondas_herramientas_max:
            return NODO_CONSOLIDAR
        return NODO_HERRAMIENTAS
    if HERRAMIENTA_INVESTIGAR in nombres:
        return NODO_INVESTIGAR
    return NODO_CONSOLIDAR


def _texto_respuesta(state: EstadoS12) -> str:
    if state.get("informe") or state.get("investigacion_estado") not in {None, "", "no_ejecutada"}:
        return _formatear_investigacion(state)
    mensajes = list(state.get("messages") or [])
    inicio = 0
    for indice, mensaje in enumerate(mensajes):
        if isinstance(mensaje, HumanMessage):
            inicio = indice
    for mensaje in reversed(mensajes[inicio:]):
        if isinstance(mensaje, AIMessage) and not mensaje.tool_calls:
            texto = texto_de_mensaje(mensaje)
            if texto:
                return texto
    if state.get("respuesta_texto"):
        return str(state["respuesta_texto"])
    errores = "; ".join(state.get("errores") or [])
    base = "No se ha podido generar una respuesta."
    return f"{base} {errores}".strip()


def _formatear_investigacion(state: EstadoS12) -> str:
    lineas: list[str] = []
    if state.get("investigacion_parcial") or state.get("investigacion_estado") not in {"completa", "planificada"}:
        lineas.append("Investigación parcial: no debe leerse como una investigación completa.")
    if state.get("informe"):
        lineas.append(str(state["informe"]))
    utilizadas = list(state.get("fuentes_utilizadas") or [])
    recuperadas = list(state.get("fuentes_recuperadas") or [])
    if utilizadas:
        lineas.append("Fuentes utilizadas:")
        lineas.extend(f"- [{fuente['titulo']}]({fuente['url']})" for fuente in utilizadas)
    elif recuperadas:
        lineas.append("Resultados recuperados, todavía no utilizados como informe verificado:")
        lineas.extend(f"- [{fuente['titulo']}]({fuente['url']})" for fuente in recuperadas)
    if state.get("no_verificado"):
        lineas.append("No verificado:")
        lineas.extend(f"- {item}" for item in state["no_verificado"])
    if not lineas:
        lineas.append("No se ha podido completar la investigación.")
    return "\n".join(lineas)


def _respuesta_ya_registrada(ultimo: Any, texto: str) -> bool:
    return isinstance(ultimo, AIMessage) and not ultimo.tool_calls and texto_de_mensaje(ultimo) == texto


def _medir(nombre: str, funcion: Callable[..., dict[str, Any]]):
    def nodo(state: EstadoS12) -> dict[str, Any]:
        from langgraph.config import get_config

        config = get_config()
        inicio = time.perf_counter()
        try:
            cambio = dict(funcion(state, config) or {})
        except Exception as exc:
            cambio = {
                "error_fatal": True,
                "errores": list(state.get("errores") or []) + [f"{nombre}:{type(exc).__name__}"],
                "ruta": "error",
            }
        fin = time.perf_counter()
        duracion = max(0.0, fin - inicio)
        if nombre == NODO_PREPARAR:
            cambio["inicio_turno_s"] = inicio
        nodos = list(cambio.get("nodos_ejecutados", state.get("nodos_ejecutados") or []))
        nodos.append({"nombre": nombre, "orden": len(nodos) + 1, "duracion_s": duracion})
        cambio["nodos_ejecutados"] = nodos
        cambio["duraciones"] = duraciones_medidas(nodos)
        if nombre in {NODO_CONSOLIDAR, NODO_VOZ}:
            cambio["nodos_omitidos"] = calcular_omitidos({"nodos_ejecutados": nodos})
            cambio["traza_ultimo_turno"] = _traza(state, cambio)
            if nombre == NODO_VOZ or not state.get("entrada_es_audio"):
                cambio["traza_ultimo_turno"]["duracion_total_s"] = fin - state["inicio_turno_s"]
                cambio["traza_ultimo_turno"]["origen_tiempo_pared"] = "preparar_entrada_hasta_fin_del_turno"
        return cambio

    nodo.__name__ = nombre
    return nodo


def _traza(state: EstadoS12, cambio: dict[str, Any]) -> dict[str, Any]:
    nodos = list(cambio.get("nodos_ejecutados") or [])
    duraciones = dict(cambio.get("duraciones") or {})
    return {
        "modalidad": cambio.get("modalidad", state.get("modalidad")),
        "ruta": ruta_ejecutada([item["nombre"] for item in nodos]),
        "nodos": nodos,
        "nodos_omitidos": list(cambio.get("nodos_omitidos") or calcular_omitidos(state)),
        "duraciones": duraciones,
        "duracion_busqueda_pared_s": cambio.get("busqueda_pared_s", state.get("busqueda_pared_s")),
        "duracion_busqueda_suma_s": cambio.get("busqueda_suma_s", state.get("busqueda_suma_s")),
        "llamadas": cambio.get("llamadas_turno", state.get("llamadas_turno") or {}),
        "herramientas": cambio.get("herramientas_turno", state.get("herramientas_turno") or []),
        "errores": cambio.get("errores", state.get("errores") or []),
        "parcial": bool(cambio.get("investigacion_parcial", state.get("investigacion_parcial"))),
        "investigacion_estado": cambio.get("investigacion_estado", state.get("investigacion_estado")),
        "subpreguntas": cambio.get("subpreguntas", state.get("subpreguntas") or []),
        "fuentes_utilizadas": cambio.get("fuentes_utilizadas", state.get("fuentes_utilizadas") or []),
        "fuentes_recuperadas": cambio.get("fuentes_recuperadas", state.get("fuentes_recuperadas") or []),
    }


def _sumar(state: EstadoS12, proveedor: str) -> dict[str, int]:
    llamadas = dict(state.get("llamadas_turno") or {})
    llamadas[proveedor] = int(llamadas.get(proveedor) or 0) + 1
    return llamadas


@contextmanager
def _telemetria_controlada():
    if os.getenv("EVENTHUB_S12_LANGSMITH", "").strip().casefold() == "true":
        yield
        return
    previos = {clave: os.environ.get(clave) for clave in _TELEMETRIA}
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    os.environ["LANGSMITH_TRACING"] = "false"
    try:
        yield
    finally:
        for clave, valor in previos.items():
            if valor is None:
                os.environ.pop(clave, None)
            else:
                os.environ[clave] = valor
