import subprocess
import sys

import pytest

from app import config


def test_origenes_cors_explicitos():
    origenes = config.origenes_cors(
        " https://frontend.example.invalid/,"
        "http://localhost:5173,"
        "https://frontend.example.invalid"
    )

    assert origenes == [
        "https://frontend.example.invalid",
        "http://localhost:5173",
    ]


@pytest.mark.parametrize(
    "origen",
    [
        "*",
        "https://*.example.invalid",
        "https://frontend.example.invalid/panel",
        "https://usuario:clave@example.invalid",
        "https://example.invalid?dato=1",
        "https://example.invalid#fragmento",
        "https://example.invalid:99999",
        "ftp://example.invalid",
    ],
)
def test_origenes_inseguros_o_invalidos(origen):
    with pytest.raises(ValueError):
        config.origenes_cors(origen)


@pytest.mark.parametrize(
    "url",
    [
        "",
        "http://example.invalid",
        "https://",
        "https://example.invalid/#t=existente",
        "https://example.invalid/?token=existente",
    ],
)
def test_url_panel_invalida(url):
    assert config.url_panel_publica(url) is None


def test_url_panel_react():
    url = "https://frontend.example.invalid/"
    assert config.url_panel_publica(url) == url


@pytest.mark.parametrize(
    "ruta",
    ["/", "/index.html", "/panel.html", "/panel.js", "/privacidad.html"],
)
def test_api_no_publica_frontend(cliente_app, ruta):
    respuesta = cliente_app.get(ruta)
    assert respuesta.status_code == 404


def test_api_conserva_su_contrato(cliente_app):
    respuesta = cliente_app.get("/openapi.json")

    assert respuesta.status_code == 200

    rutas = respuesta.json()["paths"]

    assert {
        "/api/salud",
        "/api/panel",
        "/api/tiendas",
        "/api/panel/comandos",
        "/api/panel/eventos",
        "/api/mensaje",
    } <= set(rutas)


def test_cors_real_de_la_aplicacion(monkeypatch):
    # Nuevo proceso: CORS se configura al arrancar FastAPI.
    monkeypatch.setenv(
        "CORS_ORIGINS",
        "https://frontend.example.invalid",
    )

    monkeypatch.setenv("GEMMYPE_STORE", "archivo")
    monkeypatch.setenv("GEMMYPE_COLA", "inline")
    monkeypatch.setenv("ENABLE_DEMO_API", "0")
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "FALSE")

    codigo = '''
from fastapi.testclient import TestClient
from app.main import app

cliente = TestClient(app)

origen = "https://frontend.example.invalid"

for ruta, metodo, cabeceras in [
    (
        "/api/panel/comandos",
        "POST",
        "content-type,x-panel-token,x-panel-clave",
    ),
    (
        "/api/panel/eventos",
        "GET",
        "x-panel-token,last-event-id",
    ),
]:
    preflight = cliente.options(
        ruta,
        headers={
            "Origin": origen,
            "Access-Control-Request-Method": metodo,
            "Access-Control-Request-Headers": cabeceras,
        },
    )

    assert preflight.status_code == 200
    assert preflight.headers[
        "access-control-allow-origin"
    ] == origen

rechazado = cliente.options(
    "/api/panel",
    headers={
        "Origin": "https://externo.example.invalid",
        "Access-Control-Request-Method": "GET",
    },
)

assert rechazado.status_code == 400
assert "access-control-allow-origin" not in rechazado.headers

# Un origen autorizado no sustituye la autenticacion.
protegido = cliente.get(
    "/api/panel",
    headers={"Origin": origen},
)

assert protegido.status_code == 401

# La API de simulacion permanece cerrada por defecto.
assert cliente.post(
    "/api/mensaje",
    data={"texto": "hola"},
).status_code == 404
'''

    resultado = subprocess.run(
        [sys.executable, "-c", codigo],
        capture_output=True,
        text=True,
    )

    assert resultado.returncode == 0, resultado.stderr
