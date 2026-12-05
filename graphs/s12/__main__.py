"""Genera el diagrama real sin llamar a proveedores."""

from pathlib import Path

from graphs.s12.grafo import diagrama_mermaid
from graphs.v2_chatbot import RAIZ_PROYECTO


def main() -> None:
    texto = diagrama_mermaid()
    destino = RAIZ_PROYECTO / "diagrams" / "s12_graph.mmd"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(texto, encoding="utf-8")
    copia = RAIZ_PROYECTO / "evidencias" / "s12" / "grafo.mmd"
    copia.parent.mkdir(parents=True, exist_ok=True)
    copia.write_text(texto, encoding="utf-8")
    print(destino.as_posix())


if __name__ == "__main__":
    main()
