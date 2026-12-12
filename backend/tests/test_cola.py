import asyncio
import hashlib
import hmac
import json
import time
from unittest.mock import Mock

import pytest
from conftest import NUMERO, SECRETO_META
from fastapi import BackgroundTasks, FastAPI
from fastapi.testclient import TestClient
from google.api_core.exceptions import AlreadyExists

from app.modules.cola import application as cola
from app.modules.cola.infrastructure import oidc
from app.modules.cola.infrastructure.adaptadores import CloudTasksCola, InlineCola
from app.modules.whatsapp import application as whatsapp

MENSAJE = {"id": "wamid.prueba", "from": NUMERO, "type": "text", "text": {"body": "hola"}}
AUD = "https://gemmype.example.run.app"
CUENTA = "worker@proyecto.iam.gserviceaccount.com"


def cloud(monkeypatch):
    for k, v in {"GEMMYPE_COLA": "cloudtasks", "GOOGLE_CLOUD_PROJECT": "proyecto", "CLOUD_TASKS_LOCATION": "southamerica-east1",
                 "CLOUD_TASKS_QUEUE": "gemmype-webhooks", "CLOUD_TASKS_SERVICE_URL": AUD, "CLOUD_TASKS_SERVICE_ACCOUNT": CUENTA}.items():
        monkeypatch.setenv(k, v)


def cuerpo_firmado(*mensajes):
    cuerpo = json.dumps({"entry": [{"changes": [{"value": {"messages": list(mensajes)}}]}]}).encode()
    return cuerpo, {"x-hub-signature-256": "sha256=" + hmac.new(SECRETO_META.encode(), cuerpo, hashlib.sha256).hexdigest()}


def app_webhook():
    async def consultar(**kwargs):
        raise AssertionError("no debe consultar el modelo")

    app = FastAPI()
    app.include_router(whatsapp.crear_router(consultar))
    return app


def test_nombre_cloud_determinista_y_oidc(monkeypatch):
    cliente = Mock()
    cliente.queue_path.return_value = "projects/p/locations/r/queues/q"
    cliente.create_task.side_effect = [None, AlreadyExists("duplicada")]
    adaptador = CloudTasksCola("p", "r", "q", AUD, CUENTA, cliente)
    tarea = cola.MensajeTarea(mensaje=MENSAJE)

    async def probar():
        await adaptador.encolar(tarea)
        await adaptador.encolar(tarea)

    asyncio.run(probar())
    a, b = [c.kwargs["request"]["task"] for c in cliente.create_task.call_args_list]
    assert a == b
    assert a["name"].endswith("wa-" + hashlib.sha256(MENSAJE["id"].encode()).hexdigest())
    assert a["http_request"]["oidc_token"] == {"service_account_email": CUENTA, "audience": AUD}
    assert a["http_request"]["url"] == AUD + "/internal/tareas/procesar"
    assert json.loads(a["http_request"]["body"])["mensaje"] == MENSAJE


def test_inline_ejecuta_despues_y_sin_duplicar_lote():
    recibidos = []

    async def procesar(m):
        recibidos.append(m)

    async def probar():
        fondo = BackgroundTasks()
        adaptador = InlineCola(fondo, procesar)
        for _ in range(2):
            await adaptador.encolar(cola.MensajeTarea(mensaje=MENSAJE))
        assert recibidos == []
        await fondo()
        assert recibidos == [MENSAJE]

    asyncio.run(probar())


def test_webhook_ack_antes_del_procesamiento(monkeypatch):
    orden = []
    tiempos = []

    async def procesar(*args):
        orden.append("worker")
        await asyncio.sleep(0.4)

    monkeypatch.setattr(whatsapp, "procesar", procesar)
    cuerpo, cab = cuerpo_firmado(MENSAJE, MENSAJE)

    async def probar():
        inicio = time.perf_counter()
        enviado = False

        async def receive():
            nonlocal enviado
            if not enviado:
                enviado = True
                return {"type": "http.request", "body": cuerpo, "more_body": False}
            await asyncio.sleep(2)
            return {"type": "http.disconnect"}

        async def send(m):
            if m["type"] == "http.response.start":
                assert m["status"] == 200
            if m["type"] == "http.response.body" and not m.get("more_body"):
                orden.append("ack")
                tiempos.append(time.perf_counter() - inicio)

        scope = {"type": "http", "asgi": {"version": "3.0", "spec_version": "2.4"}, "http_version": "1.1", "method": "POST", "scheme": "http",
                 "path": "/webhook/whatsapp", "raw_path": b"/webhook/whatsapp", "query_string": b"", "root_path": "", "server": ("test", 80),
                 "client": ("127.0.0.1", 1234), "headers": [(k.encode(), v.encode()) for k, v in cab.items()]}
        await app_webhook()(scope, receive, send)

    asyncio.run(probar())
    assert orden == ["ack", "worker"]
    assert tiempos[0] < 0.3


def test_firma_invalida_no_encola(monkeypatch):
    crear = Mock(side_effect=AssertionError("no debe crear cola"))
    monkeypatch.setattr(cola, "crear_cola", crear)
    assert TestClient(app_webhook()).post("/webhook/whatsapp", json={}).status_code == 403
    crear.assert_not_called()


def test_fallo_de_encolado_no_confirma_a_meta(monkeypatch):
    class Falla:
        async def encolar(self, tarea):
            raise RuntimeError("red")

    monkeypatch.setattr(cola, "crear_cola", lambda *args: Falla())
    cuerpo, h = cuerpo_firmado(MENSAJE)
    assert TestClient(app_webhook()).post("/webhook/whatsapp", content=cuerpo, headers=h).status_code == 503


def test_worker_cerrado_en_local():
    assert TestClient(app_webhook()).post("/internal/tareas/procesar", json={"mensaje": MENSAJE}).status_code == 404


@pytest.mark.parametrize("cambios", [{"email": "otra@proyecto.iam.gserviceaccount.com"}, {"email_verified": False}, {"aud": "https://otro"}, {"iss": "otro"}])
def test_worker_rechaza_identidad_incorrecta(monkeypatch, cambios):
    cloud(monkeypatch)
    claims = {"aud": AUD, "iss": "https://accounts.google.com", "email": CUENTA, "email_verified": True, **cambios}
    monkeypatch.setattr(oidc, "verificar", lambda *args: claims)
    c = TestClient(app_webhook())
    assert c.post("/internal/tareas/procesar", json={"mensaje": MENSAJE}, headers={"Authorization": "Bearer prueba"}).status_code == 401


def test_worker_oidc_y_payload(monkeypatch):
    cloud(monkeypatch)
    llamados = []
    monkeypatch.setattr(oidc, "verificar", lambda token, audiencia: {"aud": audiencia, "iss": "https://accounts.google.com", "email": CUENTA, "email_verified": True})

    async def procesar(m, consultar, *, reintentar):
        assert reintentar
        llamados.append(m)

    monkeypatch.setattr(whatsapp, "procesar", procesar)
    c = TestClient(app_webhook())
    assert c.post("/internal/tareas/procesar", json={"mensaje": MENSAJE}).status_code == 401
    h = {"Authorization": "Bearer prueba"}
    assert c.post("/internal/tareas/procesar", json={"mensaje": {"from": NUMERO}}, headers=h).status_code == 400
    assert c.post("/internal/tareas/procesar", json={"mensaje": MENSAJE}, headers=h).status_code == 200
    assert llamados == [MENSAJE]


def test_worker_reentrega_no_duplica_venta(monkeypatch, tienda_lista, enviados):
    from app.modules.negocio import application as negocio

    cloud(monkeypatch)
    monkeypatch.setattr(oidc, "verificar", lambda token, audiencia: {"aud": audiencia, "iss": "https://accounts.google.com", "email": CUENTA, "email_verified": True})
    llamados = []

    async def consultar(**kwargs):
        llamados.append(kwargs)
        return {"intencion": "venta", "respuesta": "Listo", "operaciones": [{"tipo": "venta", "producto": "cafe", "cantidad": 2}],
                "confirmacion": None, "boleta": None, "transcripcion": "", "llamadas": [], "modelo": "falso", "ms": 1}

    app = FastAPI()
    app.include_router(whatsapp.crear_router(consultar))
    c = TestClient(app)
    stock = negocio.snapshot(tienda_lista)["inventario"]["cafe"]["stock"]
    h = {"Authorization": "Bearer prueba"}
    for _ in range(2):
        assert c.post("/internal/tareas/procesar", json={"mensaje": MENSAJE}, headers=h).status_code == 200
    assert len(llamados) == 1
    assert negocio.snapshot(tienda_lista)["inventario"]["cafe"]["stock"] == stock - 2


@pytest.mark.parametrize("momento", ["antes_de_guardar", "despues_de_guardar"])
def test_worker_recupera_interrupcion_sin_duplicar(monkeypatch, tienda_lista, enviados, momento):
    from app.modules.negocio import application as negocio

    cloud(monkeypatch)
    identidad = {"iss": "https://accounts.google.com", "email": CUENTA, "email_verified": True}
    monkeypatch.setattr(oidc, "verificar", lambda token, audiencia: {**identidad, "aud": audiencia})
    llamadas = []

    async def consultar(**kwargs):
        llamadas.append(kwargs)
        return {"intencion": "venta", "operaciones": [{"tipo": "venta", "producto": "cafe", "cantidad": 2}]}

    def interrumpir(*args, **kwargs):
        raise OSError("Interrupción de prueba")

    async def interrumpir_respuesta(*args, **kwargs):
        interrumpir()

    app = FastAPI()
    app.include_router(whatsapp.crear_router(consultar))
    cliente = TestClient(app)
    stock = negocio.snapshot(tienda_lista)["inventario"]["cafe"]["stock"]
    h = {"Authorization": "Bearer prueba"}

    def entregar():
        return cliente.post("/internal/tareas/procesar", json={"mensaje": MENSAJE}, headers=h)

    with monkeypatch.context() as fallo:
        if momento == "antes_de_guardar":
            fallo.setattr(negocio, "aplicar_ops", interrumpir)
        else:
            fallo.setattr(whatsapp, "_decir", interrumpir_respuesta)
        assert entregar().status_code == 503

    assert entregar().status_code == 200
    est = negocio.snapshot(tienda_lista)
    assert est["inventario"]["cafe"]["stock"] == stock - 2
    assert sum(m["tipo"] == "venta" for m in est["movimientos"]) == 1
    assert est["uso"]["n"] == 1
    assert len(llamadas) == (2 if momento == "antes_de_guardar" else 1)
    assert not est["mensajes_en_proceso"]


def test_dos_entregas_en_proceso_guardan_una_sola_venta(tienda_lista, enviados):
    from app.modules.negocio import application as negocio

    stock = negocio.snapshot(tienda_lista)["inventario"]["cafe"]["stock"]

    async def probar():
        llegaron = asyncio.Event()
        entradas = 0

        async def consultar(**kwargs):
            nonlocal entradas
            entradas += 1
            if entradas == 2:
                llegaron.set()
            await llegaron.wait()
            return {"intencion": "venta", "operaciones": [{"tipo": "venta", "producto": "cafe", "cantidad": 2}]}

        await asyncio.wait_for(asyncio.gather(
            whatsapp.procesar(MENSAJE, consultar, reintentar=True),
            whatsapp.procesar(MENSAJE, consultar, reintentar=True),
        ), timeout=3)

    asyncio.run(probar())
    est = negocio.snapshot(tienda_lista)
    assert est["inventario"]["cafe"]["stock"] == stock - 2
    assert sum(m["tipo"] == "venta" for m in est["movimientos"]) == 1
    assert est["uso"]["n"] == 1


def test_cloud_run_no_permite_inline(monkeypatch):
    monkeypatch.setenv("K_SERVICE", "gemmype")
    with pytest.raises(cola.ColaNoDisponible):
        cola.crear_cola(BackgroundTasks(), Mock())
