"""Nodo preparar_entrada. Normaliza la modalidad y no guarda bytes en el estado."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage

from graphs.s12.deps import Dependencias
from graphs.s12.estado import EstadoS12
from graphs.s12.nombres import NODOS_INVESTIGAR, NODOS_PRINCIPALES
from multimodal.comun import (
    ErrorEntrada,
    duracion_wav,
    leer_archivo,
    mime_audio,
    mime_imagen,
)

CAMPOS_VISUALES = ("evento", "fecha", "recinto", "numero_pedido")


def preparar_entrada(state: EstadoS12, config: dict[str, Any], deps: Dependencias) -> dict[str, Any]:
    thread_id = str(config.get("configurable", {}).get("thread_id", ""))
    if not thread_id.startswith("s12-"):
        raise ValueError("thread_id_invalido")
    entrada = dict(state.get("entrada_turno") or {})
    texto = str(entrada.get("texto") or "").strip()
    errores: list[str] = []
    llamadas = {"gemini": 0, "tavily": 0, "tts": 0}
    modalidad = "texto" if texto else "vacia"
    transcripcion = None
    evidencia_turno = None
    evidencia = list(state.get("evidencia_visual") or [])
    partes_usuario: list[str] = []
    entrada_es_audio = False

    imagen = entrada.get("imagen")
    if isinstance(imagen, dict) and imagen.get("ruta"):
        modalidad = "imagen" if modalidad == "vacia" else "imagen_texto"
        try:
            datos, mime = _leer_imagen(str(imagen["ruta"]), str(imagen.get("mime") or ""), deps)
            _consumir_llamada(state, deps, llamadas)
            crudo = deps.vision.extraer(datos, mime)
            evidencia_turno = normalizar_extraccion(crudo, turno=int(state.get("turno") or 0) + 1)
            evidencia.append(evidencia_turno)
            partes_usuario.append("Se adjuntó una imagen. La evidencia estructurada queda en el estado.")
        except ErrorEntrada as exc:
            errores.append(f"imagen:{exc.categoria}")
        except Exception as exc:
            errores.append(f"imagen:{type(exc).__name__}")

    audio = entrada.get("audio")
    if isinstance(audio, dict) and audio.get("ruta"):
        entrada_es_audio = True
        modalidad = "audio" if modalidad in {"vacia", "texto"} else f"{modalidad}_audio"
        try:
            datos, mime = _leer_audio(str(audio["ruta"]), str(audio.get("mime") or ""), deps)
            _consumir_llamada(state, deps, llamadas)
            transcripcion = deps.transcriptor.transcribir(datos, mime).strip()
            if not transcripcion:
                errores.append("audio:transcripcion_vacia")
            else:
                partes_usuario.append(f"Transcripción: {transcripcion}")
        except ErrorEntrada as exc:
            errores.append(f"audio:{exc.categoria}")
        except Exception as exc:
            errores.append(f"audio:{type(exc).__name__}")

    if texto:
        partes_usuario.insert(0, texto)
    contenido = "\n".join(parte for parte in partes_usuario if parte).strip()
    cambio: dict[str, Any] = _reinicio_turno(thread_id, state, modalidad, entrada_es_audio)
    cambio.update(
        {
            "transcripcion": transcripcion,
            "evidencia_visual": evidencia,
            "evidencia_turno": evidencia_turno,
            "errores": errores,
            "llamadas_turno": llamadas,
            "llamadas_generativas": llamadas["gemini"],
            "error_fatal": not contenido,
        }
    )
    if contenido:
        cambio["messages"] = [HumanMessage(content=contenido)]
    else:
        cambio["errores"] = errores or ["entrada_vacia"]
        cambio["respuesta_texto"] = "No se ha recibido una entrada utilizable."
    return cambio


def normalizar_extraccion(datos: object, *, turno: int) -> dict[str, Any]:
    origen = datos if isinstance(datos, dict) else {}
    resultado: dict[str, Any] = {"turno": turno}
    ausentes: list[str] = []
    for campo in CAMPOS_VISUALES:
        valor = origen.get(campo)
        if isinstance(valor, str) and valor.strip():
            resultado[campo] = valor.strip()
        else:
            resultado[campo] = None
            ausentes.append(campo)
    otros = []
    for item in origen.get("otros") or []:
        if isinstance(item, dict) and isinstance(item.get("campo"), str) and isinstance(item.get("valor"), str):
            if item["campo"].strip() and item["valor"].strip():
                otros.append({"campo": item["campo"].strip(), "valor": item["valor"].strip()})
    resultado["otros"] = otros
    resultado["ausentes"] = ausentes
    resultado["verificado_por_herramienta"] = False
    return resultado


def calcular_omitidos(state: EstadoS12) -> list[str]:
    ejecutados = set(ruta_ejecutada([item["nombre"] for item in state.get("nodos_ejecutados") or []]))
    omitidos = [nombre for nombre in (*NODOS_PRINCIPALES, *NODOS_INVESTIGAR) if nombre not in ejecutados]
    return omitidos


def ruta_ejecutada(nombres: list[str]) -> list[str]:
    ruta = list(nombres)
    if "investigar" not in ruta:
        for indice, nombre in enumerate(ruta):
            if nombre in NODOS_INVESTIGAR:
                ruta.insert(indice, "investigar")
                break
    return ruta


def duraciones_medidas(nodos: list[dict[str, Any]]) -> dict[str, float]:
    duraciones: dict[str, float] = {}
    for nodo in nodos:
        nombre = nodo["nombre"]
        duraciones[nombre] = duraciones.get(nombre, 0.0) + nodo["duracion_s"]
    return duraciones


def _reinicio_turno(
    thread_id: str,
    state: EstadoS12,
    modalidad: str,
    entrada_es_audio: bool,
) -> dict[str, Any]:
    return {
        "thread_id": thread_id,
        "turno": int(state.get("turno") or 0) + 1,
        "modalidad": modalidad,
        "entrada_es_audio": entrada_es_audio,
        "respuesta_texto": "",
        "audio_salida": None,
        "consulta_investigacion": None,
        "subpreguntas": [],
        "resultados_web": [],
        "fuentes_recuperadas": [],
        "fuentes_utilizadas": [],
        "informe": "",
        "no_verificado": [],
        "investigacion_parcial": False,
        "investigacion_estado": "no_ejecutada",
        "deadline_investigacion": None,
        "rondas_herramientas": 0,
        "herramientas_turno": [],
        "llamadas_generativas": 0,
        "duraciones": {},
        "nodos_ejecutados": [],
        "nodos_omitidos": [],
        "error_fatal": False,
        "ruta": "",
        "busqueda_pared_s": 0.0,
        "busqueda_suma_s": 0.0,
        "detalle_busquedas": [],
        "traza_ultimo_turno": {},
    }


def _leer_imagen(ruta: str, mime: str, deps: Dependencias) -> tuple[bytes, str]:
    datos = leer_archivo(ruta, max_bytes=deps.limites.imagen_bytes_max)
    return datos, mime_imagen(mime, ruta)


def _leer_audio(ruta: str, mime: str, deps: Dependencias) -> tuple[bytes, str]:
    datos = leer_archivo(ruta, max_bytes=deps.limites.audio_bytes_max)
    mime_ok = mime_audio(mime, ruta)
    if mime_ok in {"audio/wav", "audio/x-wav"}:
        duracion = duracion_wav(datos)
        if duracion is not None and duracion > deps.limites.audio_segundos_max:
            raise ErrorEntrada("audio_demasiado_largo")
        if duracion == 0:
            raise ErrorEntrada("audio_vacio")
    return datos, mime_ok


def _consumir_llamada(state: EstadoS12, deps: Dependencias, llamadas: dict[str, int]) -> None:
    if int(state.get("llamadas_generativas") or 0) + llamadas["gemini"] >= deps.limites.llamadas_generativas_max:
        raise RuntimeError("limite_llamadas")
    llamadas["gemini"] += 1
