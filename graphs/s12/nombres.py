"""Nombres estables de los nodos. El diagrama se genera desde el grafo, no desde aquí."""

NODO_PREPARAR = "preparar_entrada"
NODO_CHATBOT = "chatbot"
NODO_HERRAMIENTAS = "herramientas"
NODO_INVESTIGAR = "investigar"
NODO_PLANIFICAR = "planificar"
NODO_BUSCAR = "buscar_web"
NODO_VALIDAR = "validar_resultados"
NODO_SINTETIZAR = "sintetizar"
NODO_CONSOLIDAR = "consolidar"
NODO_VOZ = "sintetizar_voz"

NODOS_PRINCIPALES = (
    NODO_PREPARAR,
    NODO_CHATBOT,
    NODO_HERRAMIENTAS,
    NODO_INVESTIGAR,
    NODO_CONSOLIDAR,
    NODO_VOZ,
)
NODOS_INVESTIGAR = (
    NODO_PLANIFICAR,
    NODO_BUSCAR,
    NODO_VALIDAR,
    NODO_SINTETIZAR,
)
HERRAMIENTAS_REALES = ("buscar_eventos", "consultar_pedido")
HERRAMIENTA_INVESTIGAR = "solicitar_investigacion"
