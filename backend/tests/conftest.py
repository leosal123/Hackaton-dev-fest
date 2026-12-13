import hashlib
import hmac
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import main
from app.modules.acceso import application as acceso
from app.modules.negocio import application as negocio
from app.modules.negocio.infrastructure import repo_json
from app.modules.panel import application as panel_api
from app.modules.trazas import application as trazas
from app.modules.trazas.infrastructure import repo_local as repo_trazas_local
from app.modules.whatsapp import application as whatsapp

NUMERO = "51900000001"
SECRETO_META = "secreto-test"
CLAVE_PANEL = "clave-panel-de-prueba-123"
CABECERA_ADMIN = {"x-panel-clave": CLAVE_PANEL}

ENTORNO = {
    "WHATSAPP_VERIFY_TOKEN": "tok-test",
    "META_APP_SECRET": SECRETO_META,
    "WHATSAPP_ALLOWED_NUMBERS": NUMERO,
    "GEMINI_API_KEY": "x",
    "PANEL_CLAVE": CLAVE_PANEL,
    "PANEL_SECRETO": "secreto-de-panel-muy-largo-123456",
    "PUBLIC_URL": "https://demo.example.run.app",
    "PANEL_PUBLIC_URL": "https://frontend.example.invalid/",
    "CUOTA_DIA": "40",
    "MCP_ALLOWED_HOSTS": "testserver,localhost:*,127.0.0.1:*",
    "MCP_ALLOWED_ORIGINS": "http://testserver,http://localhost:*,http://127.0.0.1:*",
    "GEMMYPE_COLA": "inline",
    "K_SERVICE": "",
}
VARIABLES_AUSENTES = ("ENABLE_DEMO_API", "REGISTRO_ABIERTO", "MAX_TIENDAS", "PANEL_NUMERO", "GEMMYPE_STORE", "GEMINI_API_KEY_1", "GEMINI_API_KEY_2", "OPENCODE_GO")


def _limpiar_estado_en_memoria():
    negocio._cache_conteo.update(ts=0.0, n=0)
    panel_api._cache.clear()
    panel_api._fallos_ip.clear()
    panel_api._fallos_global.clear()
    whatsapp._ventana.clear()


@pytest.fixture(autouse=True)
def entorno(monkeypatch, tmp_path):
    for nombre, valor in ENTORNO.items():
        monkeypatch.setenv(nombre, valor)
    for nombre in VARIABLES_AUSENTES:
        monkeypatch.delenv(nombre, raising=False)
    monkeypatch.setattr(repo_json, "RUTA", tmp_path / "estado.json")
    monkeypatch.setattr(negocio, "USAR_FIRESTORE", False)
    monkeypatch.setattr(repo_trazas_local, "RUTA", tmp_path / "trazas.json")
    monkeypatch.setattr(trazas, "USAR_FIRESTORE", False)
    _limpiar_estado_en_memoria()
    yield
    _limpiar_estado_en_memoria()


@pytest.fixture
def enviados(monkeypatch):
    registro = []

    async def enviar_texto(a, t):
        registro.append(("texto", t))
        return True

    async def enviar_botones(a, p, o):
        registro.append(("botones", p, o))
        return True

    async def enviar_lista(a, c, b, f):
        registro.append(("lista", c, f))
        return True

    monkeypatch.setattr(whatsapp, "enviar_texto", enviar_texto)
    monkeypatch.setattr(whatsapp, "enviar_botones", enviar_botones)
    monkeypatch.setattr(whatsapp, "enviar_lista", enviar_lista)
    return registro


class GeminiFalso:
    def __init__(self):
        self.respuestas = []
        self.perfil = None

    async def __call__(self, texto, catalogo, fiados, media=None, perfil=None, seguimiento=None):
        self.perfil = perfil
        return self.respuestas.pop(0)


@pytest.fixture
def gemini():
    return GeminiFalso()


class Conversacion:
    def __init__(self, cliente, numero=NUMERO):
        self.cliente, self.numero, self._n = cliente, numero, 0

    def post_de(self, numero, **msg):
        self._n += 1
        msg.setdefault("id", f"m{self._n}")
        msg["from"] = numero
        cuerpo = json.dumps({"entry": [{"changes": [{"value": {"messages": [msg]}}]}]}).encode()
        h = {"x-hub-signature-256": "sha256=" + hmac.new(SECRETO_META.encode(), cuerpo, hashlib.sha256).hexdigest()}
        assert self.cliente.post("/webhook/whatsapp", content=cuerpo, headers=h).status_code == 200

    def post(self, **msg):
        self.post_de(self.numero, **msg)

    def texto(self, t):
        self.post(type="text", text={"body": t})

    def lista(self, i):
        self.post(type="interactive", interactive={"list_reply": {"id": i, "title": "x"}})

    def boton(self, i):
        self.post(type="interactive", interactive={"button_reply": {"id": i, "title": "x"}})


@pytest.fixture
def cliente_webhook(enviados, gemini):
    app = FastAPI()
    app.include_router(whatsapp.crear_router(gemini))
    app.get("/api/panel")(panel_api.panel)
    app.get("/api/tiendas")(panel_api.tiendas)
    return TestClient(app)


@pytest.fixture
def chat(cliente_webhook):
    return Conversacion(cliente_webhook)


@pytest.fixture
def cliente_app(enviados):
    with TestClient(main.app) as cliente:
        yield cliente


@pytest.fixture
def chat_app(cliente_app):
    return Conversacion(cliente_app)


@pytest.fixture
def tienda_lista():
    def preparar(est):
        negocio.aplicar_rubro(est, "cafeteria")
        est["perfil"].update(nombre="Café Don Pepe", etapa="listo")
        negocio.aplicar_ops(est, [{"tipo": "fiado", "producto": "cafe", "cantidad": 5, "cliente": "Carlos"}], "texto")
        negocio.log_chat(est, "dueno", "Le fié 5 cafés a Carlos")
        negocio.log_traza(est, {"modelo": "m", "ms": 10, "intencion": "fiado", "llamadas": [{"nombre": "registrar_fiado", "args": {"producto": "cafe"}}]}, "texto")

    negocio.transaccion(NUMERO, preparar)
    panel_api._cache.clear()
    return NUMERO


@pytest.fixture
def cabecera_dueno(tienda_lista):
    return {"x-panel-token": acceso.crear_token(tienda_lista, 0)}
