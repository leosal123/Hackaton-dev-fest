import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi.testclient import TestClient
from google import genai

from app import main
from app.modules.acceso import application as acceso
from app.modules.mcp.constructor import desde_gemini


@pytest.mark.parametrize("vertex", [False, True])
def test_constructor_admite_ambos_proveedores(
    monkeypatch, vertex
):
    monkeypatch.setenv(
        "GOOGLE_GENAI_USE_VERTEXAI",
        str(vertex),
    )

    monkeypatch.setenv(
        "GOOGLE_CLOUD_PROJECT",
        "proyecto-prueba",
    )

    monkeypatch.setenv(
        "GOOGLE_CLOUD_LOCATION",
        "global",
    )

    monkeypatch.setenv(
        "GEMINI_API_KEY",
        "" if vertex else "clave-prueba",
    )

    generar = AsyncMock(
        return_value=SimpleNamespace(
            text=json.dumps({"nombre": "stock_bajo"})
        )
    )

    class ClienteAsync:
        models = SimpleNamespace(
            generate_content=generar
        )

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

    cliente = Mock(
        return_value=SimpleNamespace(
            aio=ClienteAsync()
        )
    )

    monkeypatch.setattr(genai, "Client", cliente)

    resultado = asyncio.run(
        desde_gemini("Mostrar stock bajo")
    )

    assert resultado == {"nombre": "stock_bajo"}
    assert generar.await_count == 1

    if vertex:
        cliente.assert_called_once_with(
            vertexai=True,
            project="proyecto-prueba",
            location="global",
        )
    else:
        cliente.assert_called_once_with(
            vertexai=False,
            api_key="clave-prueba",
        )


def test_constructor_vertex_sin_proyecto(monkeypatch):
    monkeypatch.setenv(
        "GOOGLE_GENAI_USE_VERTEXAI", "TRUE"
    )

    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "")
    monkeypatch.setenv("GOOGLE_CLOUD_LOCATION", "global")

    cliente = Mock()

    monkeypatch.setattr(genai, "Client", cliente)

    with pytest.raises(ValueError, match="Vertex AI"):
        asyncio.run(desde_gemini("Consultar stock"))

    cliente.assert_not_called()


def test_mcp_http_autenticado_y_reinicio(tienda_lista):
    token = acceso.crear_token(
        tienda_lista,
        0,
        alcance="mcp",
    )

    cabeceras = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2026-07-28",
        "MCP-Method": "tools/call",
        "MCP-Name": "ver_inventario",
    }

    cuerpo = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "ver_inventario",
            "arguments": {},
            "_meta": {
                "io.modelcontextprotocol/protocolVersion":
                    "2026-07-28",
                "io.modelcontextprotocol/clientInfo": {
                    "name": "gemmype-test",
                    "version": "1.0",
                },
                "io.modelcontextprotocol/clientCapabilities": {},
            },
        },
    }

    # Dos ciclos de vida independientes.
    for _ in range(2):
        with TestClient(main.app) as cliente:
            respuesta = cliente.post(
                "/mcp",
                headers=cabeceras,
                json=cuerpo,
            )

            assert respuesta.status_code == 200, respuesta.text

            datos = respuesta.json()

            assert "error" not in datos, datos
            assert not datos["result"].get("isError", False)
            assert "cafe" in str(datos["result"])
            assert "mcp-session-id" not in respuesta.headers

            assert cliente.get("/api/salud").status_code == 200
