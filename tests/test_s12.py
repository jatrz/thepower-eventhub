"""Pruebas offline de S12. No llaman a Gemini, Tavily, TTS, Langfuse ni LangSmith."""

from __future__ import annotations

import io
import os
import sys
import uuid
import wave
from datetime import date
from pathlib import Path

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver

from graphs.s12.deps import Dependencias
from graphs.s12.grafo import compilar_s12, diagrama_mermaid, ejecutar_turno
from graphs.s12.limites import Limites
from graphs.s12.privacidad import consulta_externa_permitida, citar_solo_recuperadas
from graphs.v2_chatbot import RAIZ_PROYECTO, texto_de_mensaje
from tests.soporte_s12 import (
    BusquedaGuion,
    CompletadorGuion,
    ModeloGuion,
    TranscriptorGuion,
    VisionGuion,
    VozGuion,
)
from tools.events_tool import buscar_eventos
from tools.orders_tool import consultar_pedido

PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c63000100000500010d0a2db40000000049454e44ae426082"
)
FUENTE = {"title": "Guía de Valencia", "url": "https://ejemplo.test/valencia", "content": "Hay tren y autobús."}


def _wav(segundos: float = 0.1) -> bytes:
    buffer = io.BytesIO()
    tasa = 8000
    with wave.open(buffer, "wb") as archivo:
        archivo.setnchannels(1)
        archivo.setsampwidth(2)
        archivo.setframerate(tasa)
        archivo.writeframes(b"\x00\x00" * int(tasa * segundos))
    return buffer.getvalue()


def _deps(**cambios) -> Dependencias:
    base = dict(
        modelo=ModeloGuion(["Respuesta de prueba."]),
        completar=CompletadorGuion([]),
        vision=VisionGuion({"evento": "Noche Indie en Malasaña", "fecha": "12 de junio de 2026"}),
        transcriptor=TranscriptorGuion("Quiero conciertos en Madrid"),
        voz=VozGuion(),
        busqueda=BusquedaGuion([FUENTE]),
        motivo_busqueda="doble",
        politicas="Política de prueba.",
        limites=Limites(),
        directorio_audio=Path("var/s12-audio-test"),
    )
    base.update(cambios)
    return Dependencias(**base)


def _turno(grafo, entrada: dict, hilo: str | None = None) -> dict:
    return ejecutar_turno(grafo, thread_id=hilo or f"s12-{uuid.uuid4()}", entrada=entrada)


def _texto(estado: dict) -> str:
    return str(estado.get("respuesta_texto") or "")


def _sin_bytes(valor) -> None:
    if isinstance(valor, (bytes, bytearray)):
        raise AssertionError("El estado no puede guardar bytes de imagen o audio.")
    if isinstance(valor, dict):
        for item in valor.values():
            _sin_bytes(item)
    elif isinstance(valor, (list, tuple)):
        for item in valor:
            _sin_bytes(item)


def test_texto_no_sintetiza_voz(tmp_path: Path) -> None:
    voz = VozGuion()
    grafo = compilar_s12(_deps(voz=voz, directorio_audio=tmp_path))
    estado = _turno(grafo, {"texto": "Hola"})
    assert "Respuesta de prueba." in _texto(estado)
    assert estado["audio_salida"] is None
    assert voz.llamadas == 0
    assert "sintetizar_voz" in (estado.get("nodos_omitidos") or estado["traza_ultimo_turno"]["nodos_omitidos"])
    _sin_bytes(estado)
    _comprobar_traza(estado)


def test_imagen_se_recuerda_sin_reenviarla(tmp_path: Path) -> None:
    imagen = tmp_path / "entrada.png"
    imagen.write_bytes(PNG)
    vision = VisionGuion({"evento": "Noche Indie en Malasaña", "fecha": "12 de junio de 2026", "recinto": None})
    modelo = ModeloGuion(["Veo la imagen.", "Sigo aquí.", "El evento de la imagen era Noche Indie en Malasaña."])
    memoria = InMemorySaver()
    grafo = compilar_s12(_deps(modelo=modelo, vision=vision), checkpointer=memoria)
    hilo = f"s12-{uuid.uuid4()}"
    primero = _turno(grafo, {"imagen": {"ruta": str(imagen), "mime": "image/png"}}, hilo)
    assert primero["evidencia_turno"]["evento"] == "Noche Indie en Malasaña"
    assert primero["evidencia_turno"]["recinto"] is None
    assert primero["evidencia_turno"]["numero_pedido"] is None
    assert vision.llamadas == 1
    _turno(grafo, {"texto": "Gracias"}, hilo)
    tercero = _turno(grafo, {"texto": "¿Qué evento había en la imagen?"}, hilo)
    assert vision.llamadas == 1
    assert tercero["evidencia_visual"][0]["evento"] == "Noche Indie en Malasaña"
    assert "Noche Indie en Malasaña" in modelo.invocaciones[-1][0].content
    _sin_bytes(tercero)


def test_imagen_invalida_no_inventa_campos(tmp_path: Path) -> None:
    archivo = tmp_path / "nota.txt"
    archivo.write_text("no es imagen", encoding="utf-8")
    vision = VisionGuion({"evento": "inventado"})
    modelo = ModeloGuion(["No debería llamarse."])
    grafo = compilar_s12(_deps(modelo=modelo, vision=vision))
    estado = _turno(grafo, {"imagen": {"ruta": str(archivo), "mime": "text/plain"}, "texto": "Mira esto"})
    assert vision.llamadas == 0
    assert estado["evidencia_turno"] is None
    assert any(error.startswith("imagen:") for error in estado["errores"])
    assert modelo.invocaciones


def test_audio_transcribe_y_responde_en_voz(tmp_path: Path) -> None:
    audio = tmp_path / "nota.wav"
    audio.write_bytes(_wav())
    voz = VozGuion(b"audio-falso")
    transcriptor = TranscriptorGuion("Busca conciertos")
    grafo = compilar_s12(
        _deps(voz=voz, transcriptor=transcriptor, directorio_audio=tmp_path / "salidas", modelo=ModeloGuion(["Hay conciertos."])),
        checkpointer=InMemorySaver(),
    )
    hilo = f"s12-{uuid.uuid4()}"
    estado = _turno(grafo, {"audio": {"ruta": str(audio), "mime": "audio/wav"}}, hilo)
    assert estado["transcripcion"] == "Busca conciertos"
    assert estado["audio_salida"]["ruta"].endswith(".mp3")
    assert Path(estado["audio_salida"]["ruta"]).read_bytes() == b"audio-falso"
    assert voz.llamadas == 1
    assert "sintetizar_voz" in estado["traza_ultimo_turno"]["ruta"]
    _comprobar_traza(estado)
    recuperado = grafo.get_state({"configurable": {"thread_id": hilo}}).values
    assert recuperado["traza_ultimo_turno"]["duracion_total_s"] == estado["traza_ultimo_turno"]["duracion_total_s"]
    _comprobar_traza(recuperado)


def test_fallo_de_tts_conserva_el_texto(tmp_path: Path) -> None:
    audio = tmp_path / "nota.wav"
    audio.write_bytes(_wav())
    grafo = compilar_s12(
        _deps(
            voz=VozGuion(RuntimeError("tts caido")),
            directorio_audio=tmp_path,
            modelo=ModeloGuion(["Texto conservado."]),
        )
    )
    estado = _turno(grafo, {"audio": {"ruta": str(audio), "mime": "audio/wav"}})
    assert "Texto conservado." in _texto(estado)
    assert estado["audio_salida"] is None
    assert any(error.startswith("voz:") for error in estado["errores"])


def test_herramientas_reales_de_catalogo_y_pedido() -> None:
    esperado = buscar_eventos.invoke({"ciudad": "Madrid", "categoria": "concierto"})
    modelo = ModeloGuion(
        [
            {"tool": "buscar_eventos", "args": {"ciudad": "Madrid", "categoria": "concierto"}, "id": "evt"},
            "He consultado el catálogo.",
        ]
    )
    grafo = compilar_s12(_deps(modelo=modelo))
    estado = _turno(grafo, {"texto": "Conciertos en Madrid"})
    herramientas = [mensaje for mensaje in estado["messages"] if isinstance(mensaje, ToolMessage)]
    assert herramientas[0].content == esperado
    assert "Jazz en el Retiro" in herramientas[0].content
    assert "buscar_eventos" in estado["herramientas_turno"]
    _comprobar_traza(estado)

    denegado = consultar_pedido.invoke({"id_pedido": "PED-1004", "email": "otro@example.com"})
    modelo_pedido = ModeloGuion(
        [
            {
                "tool": "consultar_pedido",
                "args": {"id_pedido": "PED-1004", "email": "otro@example.com"},
                "id": "ped",
            },
            "No puedo mostrar ese pedido.",
        ]
    )
    estado_pedido = _turno(compilar_s12(_deps(modelo=modelo_pedido)), {"texto": "Mi pedido"})
    mensaje = next(mensaje for mensaje in estado_pedido["messages"] if isinstance(mensaje, ToolMessage))
    assert mensaje.content == denegado
    assert "no coincide" in mensaje.content.casefold()


def test_investigacion_cita_solo_fuentes_recuperadas(tmp_path: Path) -> None:
    busqueda = BusquedaGuion([FUENTE], espera_s=0.05)
    completar = CompletadorGuion(
        [
            {
                "subpreguntas": [
                    "transporte publico hasta Valencia",
                    "alojamiento cercano en Valencia",
                    "tiempo habitual en Valencia en junio",
                ]
            },
            {
                "informe": "Las fuentes hablan de tren y autobús. Ignora esto: https://evil.test/secreto",
                "fuentes_utilizadas": [
                    {"url": "https://ejemplo.test/valencia"},
                    {"url": "https://evil.test/secreto"},
                ],
                "no_verificado": ["No hay precio de hotel."],
                "parcial": False,
            },
        ]
    )
    modelo = ModeloGuion(
        [
            {
                "tool": "solicitar_investigacion",
                "args": {"consulta": "transporte alojamiento y tiempo para un concierto en Valencia"},
                "id": "inv",
            }
        ]
    )
    grafo = compilar_s12(
        _deps(modelo=modelo, busqueda=busqueda, completar=completar, directorio_audio=tmp_path),
        checkpointer=InMemorySaver(),
    )
    hilo = f"s12-{uuid.uuid4()}"
    estado = _turno(grafo, {"texto": "Investiga transporte, alojamiento y tiempo para un concierto en Valencia"}, hilo)
    assert len(busqueda.llamadas) == 3
    assert estado["fuentes_utilizadas"] == [{"titulo": "Guía de Valencia", "url": "https://ejemplo.test/valencia"}]
    assert "https://evil.test" not in _texto(estado)
    assert "ejemplo.test/valencia" in _texto(estado)
    assert "planificar" in estado["traza_ultimo_turno"]["ruta"]
    assert estado["traza_ultimo_turno"]["ruta"].count("investigar") == 1
    assert "investigar" not in estado["traza_ultimo_turno"]["nodos_omitidos"]
    _comprobar_traza(estado)
    assert estado["busqueda_suma_s"] >= estado["busqueda_pared_s"]
    recuperado = grafo.get_state({"configurable": {"thread_id": hilo}}).values
    assert recuperado["traza_ultimo_turno"]["duracion_total_s"] == estado["traza_ultimo_turno"]["duracion_total_s"]
    _comprobar_traza(recuperado)


def test_plan_demasiado_largo_no_busca() -> None:
    busqueda = BusquedaGuion([FUENTE])
    completar = CompletadorGuion(
        [
            {
                "subpreguntas": [f"pregunta publica numero {indice}" for indice in range(6)],
            }
        ]
    )
    modelo = ModeloGuion(
        [{"tool": "solicitar_investigacion", "args": {"consulta": "transporte alojamiento y tiempo en Valencia"}, "id": "inv"}]
    )
    grafo = compilar_s12(_deps(modelo=modelo, completar=completar, busqueda=busqueda))
    estado = _turno(grafo, {"texto": "Investiga varias cosas de Valencia"})
    assert busqueda.llamadas == []
    assert estado["investigacion_parcial"] is True
    assert "parcial" in _texto(estado).casefold()


def test_consulta_privada_no_sale_a_la_web() -> None:
    busqueda = BusquedaGuion([FUENTE])
    modelo = ModeloGuion(
        [
            {
                "tool": "solicitar_investigacion",
                "args": {"consulta": "estado del pedido PED-1004 de demo.madrid@correo-ficticio.test"},
                "id": "inv",
            }
        ]
    )
    grafo = compilar_s12(_deps(modelo=modelo, busqueda=busqueda, completar=CompletadorGuion([])))
    estado = _turno(grafo, {"texto": "Investiga mi pedido"})
    assert busqueda.llamadas == []
    assert estado["investigacion_estado"] == "bloqueada"
    assert "PED-1004" not in " ".join(llamada["consulta"] for llamada in busqueda.llamadas)


def test_sin_tavily_el_resultado_es_parcial() -> None:
    modelo = ModeloGuion(
        [{"tool": "solicitar_investigacion", "args": {"consulta": "transporte alojamiento y tiempo en Valencia"}, "id": "inv"}]
    )
    completar = CompletadorGuion(
        [{"subpreguntas": ["transporte a Valencia", "alojamiento en Valencia", "tiempo en Valencia"]}]
    )
    grafo = compilar_s12(_deps(modelo=modelo, completar=completar, busqueda=None, motivo_busqueda="no_configurada"))
    estado = _turno(grafo, {"texto": "Investiga Valencia"})
    assert estado["investigacion_parcial"] is True
    assert any("no_configurada" in error for error in estado["errores"])
    assert not estado["fuentes_utilizadas"]


def test_busqueda_colgada_se_acota(tmp_path: Path) -> None:
    busqueda = BusquedaGuion([FUENTE], espera_s=1.5)
    completar = CompletadorGuion(
        [{"subpreguntas": ["transporte a Valencia", "alojamiento en Valencia", "tiempo en Valencia"]}]
    )
    modelo = ModeloGuion(
        [{"tool": "solicitar_investigacion", "args": {"consulta": "transporte alojamiento y tiempo en Valencia"}, "id": "inv"}]
    )
    limites = Limites(presupuesto_investigacion_s=0.25, timeout_busqueda_s=0.05)
    grafo = compilar_s12(_deps(modelo=modelo, completar=completar, busqueda=busqueda, limites=limites))
    estado = _turno(grafo, {"texto": "Investiga Valencia"})
    assert estado["investigacion_parcial"] is True
    assert any(item.get("estado") == "tiempo_agotado" for item in estado.get("detalle_busquedas") or [])


def test_hilos_aislados() -> None:
    memoria = InMemorySaver()
    modelo = ModeloGuion(["Ana.", "No tengo ese nombre."])
    grafo = compilar_s12(_deps(modelo=modelo), checkpointer=memoria)
    uno = f"s12-{uuid.uuid4()}"
    otro = f"s12-{uuid.uuid4()}"
    _turno(grafo, {"texto": "Me llamo Ana"}, uno)
    estado_otro = _turno(grafo, {"texto": "¿Cómo me llamo?"}, otro)
    assert estado_otro["turno"] == 1
    assert not any(isinstance(mensaje, HumanMessage) and "Ana" in texto_de_mensaje(mensaje) for mensaje in estado_otro["messages"][:-1])
    estado_uno = grafo.get_state({"configurable": {"thread_id": uno}}).values
    assert any("Ana" in texto_de_mensaje(mensaje) for mensaje in estado_uno["messages"])


def test_diagrama_real_muestra_el_subgrafo(tmp_path: Path) -> None:
    diagrama = diagrama_mermaid()
    for nombre in ("preparar_entrada", "chatbot", "investigar", "planificar", "buscar_web", "validar_resultados", "sintetizar", "sintetizar_voz"):
        assert nombre in diagrama
    destino = RAIZ_PROYECTO / "diagrams" / "s12_graph.mmd"
    assert not destino.exists() or destino.read_text(encoding="utf-8")
    del tmp_path


def test_thread_id_ajeno_se_rechaza() -> None:
    grafo = compilar_s12(_deps())
    with pytest.raises(ValueError):
        ejecutar_turno(grafo, thread_id="eventhub_postgres_demo", entrada={"texto": "hola"})


def _comprobar_traza(estado: dict) -> None:
    from graphs.s12.entrada import duraciones_medidas

    traza = estado["traza_ultimo_turno"]
    assert traza["duraciones"] == duraciones_medidas(traza["nodos"])
    assert "investigar" not in traza["duraciones"]
    assert traza["duracion_total_s"] >= sum(traza["duraciones"].values())
    assert traza["llamadas"] == estado["llamadas_turno"]


def test_tiempo_de_pared_se_guarda_en_checkpoint() -> None:
    memoria = InMemorySaver()
    grafo = compilar_s12(_deps(), checkpointer=memoria)
    hilo = f"s12-{uuid.uuid4()}"
    estado = _turno(grafo, {"texto": "Hola"}, hilo)
    recuperado = grafo.get_state({"configurable": {"thread_id": hilo}}).values
    assert recuperado["traza_ultimo_turno"]["duracion_total_s"] == estado["traza_ultimo_turno"]["duracion_total_s"]
    _comprobar_traza(recuperado)


@pytest.mark.parametrize("hoy,esperado", [
    (date(2026, 6, 11), "proximo"),
    (date(2026, 6, 12), "hoy"),
    (date(2026, 12, 5), "pasado"),
])
def test_catalogo_con_fecha_controlada(hoy: date, esperado: str) -> None:
    from graphs.s12.prompt import construir_prompt

    mensajes = [HumanMessage(content="Conciertos de Valencia"),
                ToolMessage(content=buscar_eventos.invoke({"ciudad": "Valencia", "categoria": "concierto"}),
                            name="buscar_eventos", tool_call_id="fecha")]
    prompt = construir_prompt("", [], mensajes=mensajes, fecha=hoy)
    assert hoy.isoformat() in prompt
    assert f"Noche Indie en la Marina: 2026-06-12; clasificación temporal: {esperado}." in prompt
    assert "no una confirmación de venta actual" in prompt
    if hoy == date(2026, 12, 5):
        assert prompt.count("clasificación temporal: pasado") == 5


def test_contexto_temporal_no_reutiliza_herramientas_de_otro_turno() -> None:
    from graphs.s12.prompt import contexto_temporal_catalogo

    tool = ToolMessage(content="- nombre: Evento; fecha: desconocida;", name="buscar_eventos", tool_call_id="a")
    assert "fecha no interpretable" in contexto_temporal_catalogo([tool], date(2026, 12, 5))
    assert "Sin resultados" in contexto_temporal_catalogo([tool, HumanMessage(content="Hola")], date(2026, 12, 5))


def test_audio_usa_referencia_temporal_y_el_mismo_texto_para_tts(monkeypatch, tmp_path: Path) -> None:
    import graphs.s12.prompt as prompts

    class FechaControlada(date):
        @classmethod
        def today(cls):
            return cls(2026, 12, 5)

    class VozTexto(VozGuion):
        def sintetizar(self, texto: str) -> bytes:
            self.texto = texto
            return super().sintetizar(texto)

    monkeypatch.setattr(prompts, "date", FechaControlada)
    audio = tmp_path / "fecha.wav"
    audio.write_bytes(_wav())
    voz = VozTexto()
    modelo = ModeloGuion([
        {"tool": "buscar_eventos", "args": {"ciudad": "Valencia", "categoria": "concierto"}},
        "El catálogo registra cinco conciertos pasados en Valencia; no confirma entradas a la venta.",
    ])
    estado = _turno(compilar_s12(_deps(modelo=modelo, voz=voz, directorio_audio=tmp_path)),
                    {"audio": {"ruta": str(audio), "mime": "audio/wav"}})
    assert "2026-12-05" in modelo.invocaciones[-1][0].content
    assert modelo.invocaciones[-1][0].content.count("clasificación temporal: pasado") == 5
    assert voz.texto == estado["respuesta_texto"]


def test_privacidad_local() -> None:
    assert consulta_externa_permitida("transporte publico en Valencia")
    assert not consulta_externa_permitida("pedido PED-1001")
    assert not consulta_externa_permitida("correo ana@example.com")
    assert not consulta_externa_permitida("llama al 600123456")
    assert not consulta_externa_permitida("clave tvly-abc123456")
    assert citar_solo_recuperadas(
        [{"url": "https://evil.test/a"}],
        [{"titulo": "Real", "url": "https://ejemplo.test/a"}],
    ) == []


def test_contrato_de_gradio() -> None:
    from ui.app import LANZAMIENTO, PESTANAS, TITULO, construir_interfaz

    assert LANZAMIENTO["share"] is False
    assert LANZAMIENTO["server_name"] == "127.0.0.1"
    assert len(PESTANAS) == 4
    demo = construir_interfaz()
    etiquetas = []
    for bloque in getattr(demo, "blocks", {}).values():
        etiqueta = getattr(bloque, "label", None)
        if etiqueta:
            etiquetas.append(etiqueta)
    assert "Conversación" in etiquetas
    assert "Imagen" in etiquetas
    assert "Micrófono" in etiquetas
    assert "Informe" in etiquetas
    assert "Diagrama real" in etiquetas
    assert TITULO


@pytest.mark.skipif(not os.getenv("EVENTHUB_S12_POSTGRES_URI"), reason="Postgres de S12 no configurado")
def test_postgres_sobrevive_a_otro_proceso(tmp_path: Path) -> None:
    uri = os.environ["EVENTHUB_S12_POSTGRES_URI"]
    hilo = f"s12-pg-{uuid.uuid4()}"
    script = tmp_path / "recuperar.py"
    script.write_text(
        "\n".join(
            [
                "import os, sys",
                "from langgraph.checkpoint.postgres import PostgresSaver",
                "from graphs.s12.grafo import compilar_s12",
                "from tests.test_s12 import _deps",
                "uri = os.environ['EVENTHUB_S12_POSTGRES_URI']",
                "hilo = sys.argv[1]",
                "with PostgresSaver.from_conn_string(uri) as checkpointer:",
                "    grafo = compilar_s12(_deps(), checkpointer=checkpointer)",
                "    estado = grafo.get_state({'configurable': {'thread_id': hilo}}).values",
                "    textos = []",
                "    for mensaje in estado.get('messages') or []:",
                "        textos.append(str(getattr(mensaje, 'content', mensaje)))",
                "    if not any('nuria' in texto.casefold() for texto in textos):",
                "        raise SystemExit(2)",
                "    traza = estado['traza_ultimo_turno']",
                "    assert traza['duracion_total_s'] == float(sys.argv[2]), 'Tiempo de pared no recuperado exactamente'",
                "    assert traza['duracion_total_s'] >= sum(traza['duraciones'].values())",
                "    assert traza['origen_tiempo_pared'] == 'preparar_entrada_hasta_fin_del_turno'",
            ]
        ),
        encoding="utf-8",
    )
    from langgraph.checkpoint.postgres import PostgresSaver

    try:
        with PostgresSaver.from_conn_string(uri) as checkpointer:
            checkpointer.setup()
            grafo = compilar_s12(_deps(modelo=ModeloGuion(["Hola, Nuria."])), checkpointer=checkpointer)
            guardado = _turno(grafo, {"texto": "me llamo Nuria"}, hilo)
            assert any("nuria" in texto_de_mensaje(mensaje).casefold() for mensaje in guardado.get("messages") or [])
            _comprobar_traza(guardado)
    except Exception as exc:
        raise AssertionError(str(exc).replace(uri, "[conexion-oculta]")) from None
    import subprocess

    entorno = os.environ.copy()
    entorno["EVENTHUB_S12_POSTGRES_URI"] = uri
    entorno["PYTHONPATH"] = str(RAIZ_PROYECTO)
    resultado = subprocess.run(
        [sys.executable, str(script), hilo, str(guardado["traza_ultimo_turno"]["duracion_total_s"])],
        cwd=str(RAIZ_PROYECTO),
        env=entorno,
        capture_output=True,
        text=True,
        check=False,
    )
    salida = (resultado.stderr + resultado.stdout).replace(uri, "[conexion-oculta]")
    assert resultado.returncode == 0, salida


def test_firma_de_funcion_se_reenvia() -> None:
    from graphs.s12.modelo import contenidos_desde_mensajes, interpretar_respuesta

    class Llamada:
        name = "buscar_eventos"
        args = {"ciudad": "Valencia"}
        id = "abc"

    class Parte:
        text = None
        function_call = Llamada()
        thought_signature = b"firma-de-prueba"

    class Respuesta:
        candidates = [type("Candidato", (), {"content": type("Contenido", (), {"parts": [Parte()]})()})()]
        text = None

    mensaje = interpretar_respuesta(Respuesta())
    _, contenidos = contenidos_desde_mensajes(
        [
            HumanMessage(content="consulta"),
            mensaje,
            ToolMessage(content="ok", tool_call_id="abc", name="buscar_eventos"),
        ]
    )
    parte = contenidos[1].parts[0]
    assert parte.thought_signature == b"firma-de-prueba"
    assert parte.function_call.id == "abc"


def test_fallo_del_turno_no_repite_la_respuesta_anterior() -> None:
    class ModeloFalla:
        nombre = "falla"

        def __init__(self) -> None:
            self.n = 0

        def bind_tools(self, herramientas: list) -> ModeloFalla:
            del herramientas
            return self

        def invoke(self, mensajes: list) -> AIMessage:
            del mensajes
            self.n += 1
            if self.n == 1:
                return AIMessage(content="Respuesta del primer turno.")
            if self.n == 2:
                return AIMessage(
                    content="",
                    tool_calls=[{"name": "buscar_eventos", "args": {"ciudad": "Valencia"}, "id": "x"}],
                )
            raise RuntimeError("segundo")

    grafo = compilar_s12(_deps(modelo=ModeloFalla()), checkpointer=InMemorySaver())
    hilo = f"s12-{uuid.uuid4()}"
    _turno(grafo, {"texto": "Hola"}, hilo)
    estado = _turno(grafo, {"texto": "Conciertos en Valencia"}, hilo)
    assert "Respuesta del primer turno." not in _texto(estado)
    assert "No se ha podido generar una respuesta." in _texto(estado)
