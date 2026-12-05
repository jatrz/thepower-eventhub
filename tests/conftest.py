"""Modo offline explícito; permite PostgreSQL local, nunca proveedores remotos."""

import ipaddress
import os
import socket

import pytest


def pytest_addoption(parser):
    parser.addoption("--offline", action="store_true", help="Bloquea red externa y omite pruebas remotas.")


def pytest_configure(config):
    if config.getoption("--offline"):
        from graphs.v2_chatbot import cargar_entorno

        cargar_entorno()
        os.environ.pop("LANGCHAIN_TRACING_V2", None)
        for clave in ("LANGSMITH_TRACING", "EVENTHUB_S12_LANGSMITH", "EVENTHUB_S12_LANGFUSE"):
            os.environ[clave] = "false"
        os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"


def pytest_collection_modifyitems(config, items):
    if config.getoption("--offline"):
        for item in items:
            if item.path.name == "test_prompt_langfuse.py":
                item.add_marker(pytest.mark.skip(reason="Integración remota Langfuse/modelo incompatible con --offline."))


@pytest.fixture(scope="session", autouse=True)
def solo_red_local(request):
    if not request.config.getoption("--offline"):
        yield
        return
    intentos = []

    def comprobar(host):
        if host == "localhost" or host is None:
            return
        try:
            local = ipaddress.ip_address(host).is_loopback
        except ValueError:
            local = False
        if not local:
            intentos.append(True)
            raise AssertionError("La validación offline ha bloqueado una conexión externa.")

    original_connect = socket.socket.connect
    original_resolver = socket.getaddrinfo

    def conectar(sock, address):
        if sock.family in (socket.AF_INET, socket.AF_INET6):
            comprobar(address[0])
        return original_connect(sock, address)

    def resolver(host, *args, **kwargs):
        comprobar(host)
        return original_resolver(host, *args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(socket.socket, "connect", conectar)
        patch.setattr(socket, "getaddrinfo", resolver)
        yield
    assert not intentos, "Hubo intentos de red externa durante las pruebas."
