import asyncio
import json

from conftest import CABECERA_ADMIN, NUMERO

from app.modules.acceso import application as acceso
from app.modules.negocio import application as negocio
from app.modules.trazas import application as trazas
from app.modules.trazas.infrastructure import sse


def evento(tienda, id_):
    return trazas.iniciar(trazas.PayloadInicio(id=id_, tienda=tienda, resumen="Entrada recibida", ts=1, agente=None, modelo=None,
                                               ms=0, tokens=None, estado="en_curso", paso=0, herramientas=None))


def test_id_ejecucion_estable_y_aislado():
    mid = "wamid.prueba"
    primero = acceso.id_ejecucion(NUMERO, mid)
    assert len(primero) == 64 and primero == acceso.id_ejecucion(NUMERO, mid)
    assert primero != acceso.id_ejecucion(NUMERO, "otro")
    assert primero != acceso.id_ejecucion("51900000002", mid)
    assert mid not in primero and NUMERO not in primero


def test_trama_sse_y_cursor():
    tienda = "a1b2c3d4e5f6"
    evento(tienda, "e1")
    evento(tienda, "e2")
    evento("f6e5d4c3b2a1", "otra")

    async def probar():
        async def vigente():
            return True

        flujo = sse.iterar(tienda, 1, trazas.leer_eventos, vigente, intervalo=0, latido=0)
        try:
            trama = await anext(flujo)
            assert trama.startswith("id: 2\nevent: ejecucion.inicio\ndata: ")
            assert json.loads(trama.split("data: ", 1)[1])["id"] == "e2"
            assert await anext(flujo) == ": ping\n\n"
        finally:
            await flujo.aclose()

    asyncio.run(probar())


def test_stream_desde_ultimas_y_reanuda(cliente_app, tienda_lista, cabecera_dueno, monkeypatch):
    tienda = acceso.id_publico(tienda_lista)
    for i in range(25):
        evento(tienda, str(i))
    evento("f6e5d4c3b2a1", "otra")

    async def finito(tienda, cursor, leer, vigente):
        assert await vigente()
        for e in leer(tienda, cursor, 100):
            yield sse.trama(e)

    monkeypatch.setattr(sse, "iterar", finito)
    r = cliente_app.get("/api/panel/eventos", headers=cabecera_dueno)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
    assert "no-store" in r.headers["cache-control"]
    assert [int(linea[4:]) for linea in r.text.splitlines() if linea.startswith("id: ")] == list(range(6, 26))
    r = cliente_app.get("/api/panel/eventos", headers={**cabecera_dueno, "Last-Event-ID": "23"})
    assert [linea for linea in r.text.splitlines() if linea.startswith("id: ")] == ["id: 24", "id: 25"]
    assert "otra" not in r.text


def test_auth_sse(cliente_app, tienda_lista, cabecera_dueno, monkeypatch):
    tienda = acceso.id_publico(tienda_lista)

    async def finito(tienda, cursor, leer, vigente):
        assert await vigente()
        yield ": ping\n\n"

    monkeypatch.setattr(sse, "iterar", finito)
    assert cliente_app.get("/api/panel/eventos").status_code == 401
    assert cliente_app.get("/api/panel/eventos?tienda=f6e5d4c3b2a1", headers=cabecera_dueno).status_code == 404
    assert cliente_app.get("/api/panel/eventos", headers=CABECERA_ADMIN).status_code == 400
    assert cliente_app.get(f"/api/panel/eventos?tienda={tienda}", headers=CABECERA_ADMIN).status_code == 200
    assert cliente_app.get("/api/panel/eventos", headers={**cabecera_dueno, "Last-Event-ID": "-1"}).status_code == 400
    negocio.transaccion(NUMERO, lambda e: e.__setitem__("panel_gen", 1))
    assert cliente_app.get("/api/panel/eventos", headers=cabecera_dueno).status_code == 401


def test_stream_se_detiene_al_revocar(cliente_app, tienda_lista, cabecera_dueno, monkeypatch):
    async def finito(tienda, cursor, leer, vigente):
        assert await vigente()
        negocio.transaccion(NUMERO, lambda e: e.__setitem__("panel_gen", 1))
        assert not await vigente()
        yield ": cerrado\n\n"

    monkeypatch.setattr(sse, "iterar", finito)
    assert cliente_app.get("/api/panel/eventos", headers=cabecera_dueno).status_code == 200
